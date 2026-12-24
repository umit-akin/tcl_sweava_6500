"""Data update coordinator for a single TCL Sweeva robot."""
from __future__ import annotations

import asyncio
import logging
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError, ServiceValidationError
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import TclApiError, TclAuthError, TclCloud, TclSessionError
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN
from .history import HistoryTracker
from .models import RobotInfo, RobotState
from .map_data import MAX_MAP_ID, summarize_current_map, valid_map_id
from .map_probe import inspect_map_payload
from .map_scene import load_map
from .room_names import load_room_names, match_room_names, update_room_names

_LOGGER = logging.getLogger(__name__)

THINGS_INTERVAL = 600  # seconds between get_things refreshes
RUN_LOG_INTERVAL = 3600  # seconds between periodic run-log fetches
COMMAND_REFRESH_DELAYS = (3, 8)  # seconds after a command (robot reports after ~3 s)
SESSION_RETRY_AFTER = 300  # seconds
TRACK_INTERVAL = 10  # seconds between map reads while the robot moves
TRACK_MAX_INTERVAL = 300  # after repeated failures
TRACK_IDLE_READS = 6  # reads without news before slowing down
TRACK_IDLE_INTERVAL = 60
FINAL_READ_ATTEMPTS = 3
STATE_MAX_AGE = 600  # an older robot state no longer counts as a running clean
LOGIN_RETRY_AFTER = 3600  # path reads after TCL refused the password
PLAN_INTERVAL = 60  # seconds between plan redraws while the robot moves
CLEAN_MODES = ("auto", "room", "zone", "point")


def _session_failure(err: Exception) -> UpdateFailed:
    message = f"TCL cloud rejected the session: {err}"
    try:
        return UpdateFailed(message, retry_after=SESSION_RETRY_AFTER)
    except TypeError:  # Home Assistant before 2025.12
        return UpdateFailed(message)


@dataclass
class SweevaSnapshot:
    """What entities read from the coordinator."""

    state: RobotState | None
    online: bool
    history: HistoryTracker


class SweevaCoordinator(DataUpdateCoordinator[SweevaSnapshot]):
    """Polls the shadow of one robot and maintains its history."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        cloud: TclCloud,
        robot: RobotInfo,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {robot.name}",
            update_interval=timedelta(
                seconds=entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
        )
        self.cloud = cloud
        self.robot = robot
        self.history = HistoryTracker()
        self._store: Store = Store(hass, 1, f"{DOMAIN}.history.{robot.device_id}")
        self._saved: dict | None = None
        self._rooms_store: Store = Store(hass, 1, f"{DOMAIN}.rooms.{robot.device_id}")
        self._rooms_lock = asyncio.Lock()
        self.room_names: dict[str, dict[str, dict]] = {}
        self._session_retry_at = 0.0  # only used where HA has no retry_after
        self._state: RobotState | None = None
        self._last_things = time.time()  # robot info was just fetched at setup
        self._last_run_log: float | None = None
        self._refresh_cancels: list[CALLBACK_TYPE] = []
        # Selection is local to HA. Selecting a mode never moves the robot.
        self.clean_plan = {"mode": "auto", "mapId": None, "regionIds": [], "point": None, "cleanTimes": 1}
        self.clean_revision = 0
        self._map_lock = asyncio.Lock()
        self._map_probe_lock = asyncio.Lock()
        self._map_probe: dict = {"status": "not_read"}
        self._map_render_lock = asyncio.Lock()
        self._map_visual: dict = {"status": "not_read"}
        # The session prefix lets an open card notice a restart or reload.
        self._map_session = secrets.token_hex(3)
        self._map_drawn: dict | None = None
        self._map_drawn_at = 0.0
        self._state_at = 0.0
        self._track_after = 0.0
        self._map_read_at: int | None = None
        self._map_layout: dict[int, dict] = {}
        self._manual_reads = 0
        self._map_scene: dict | None = None
        self._map_track: dict | None = None
        self._map_path: dict = {"status": "not_read", "points": []}
        self._map_listeners: set[Callable[[], None]] = set()
        self._track_task: asyncio.Task | None = None
        self.map_png: bytes | None = None
        self.map_image_updated_at: datetime | None = None
        self.map_image_entity_id: str | None = None
        self._map_info: dict = {}
        self._map_status = "not_read"
        self._map_error: str | None = None
        self._map_checked_at: int | None = None
        self._last_map_command: dict | None = None

    async def _async_setup(self) -> None:
        stored = await self._store.async_load()
        self.history = HistoryTracker.from_dict(stored)
        self._saved = self.history.to_dict()
        self.room_names = load_room_names(await self._rooms_store.async_load())

    async def _async_save_if_changed(self) -> None:
        current = self.history.to_dict()
        if current != self._saved:
            await self._store.async_save(current)
            self._saved = current

    async def _async_refresh_robot(self, now: float) -> None:
        robots = await self.cloud.async_get_robots()
        self._last_things = now
        found = next((r for r in robots if r.device_id == self.robot.device_id), None)
        if found is None:
            self.robot = replace(self.robot, online=False)
        else:
            self.robot = found

    def _scan_interval_s(self) -> int:
        return int(self.update_interval.total_seconds()) if self.update_interval else 30

    async def _async_fetch_run_log(self, now: float) -> None:
        data = await self.cloud.async_get_run_log(
            self.robot.device_id, self.robot.product_key
        )
        self.history.on_run_log(data, self._scan_interval_s())
        self._last_run_log = now

    async def _async_update_data(self) -> SweevaSnapshot:
        if time.monotonic() < self._session_retry_at:
            raise UpdateFailed("TCL cloud rejected the session; waiting before the next attempt")
        now = time.time()
        was_moving = self._robot_moving()  # before anything here can mark the robot offline
        first = self._last_run_log is None
        try:
            if not first and now - self._last_things >= THINGS_INTERVAL:
                await self._async_refresh_robot(now)
            shadow = await self.cloud.async_get_shadow(self.robot.device_id)
            state = RobotState.from_shadow(shadow)
            prev = self._state

            if first:  # seed the tracker before adopting the robot's own counters
                await self._async_fetch_run_log(now)
            self.history.on_brush_status(state.brush_status, state.brush_status_ts)
            ended = self.history.on_state(prev, state, int(now))
            if not first and (
                ended or now - (self._last_run_log or 0) >= RUN_LOG_INTERVAL
            ):
                await self._async_fetch_run_log(now)
            await self._async_save_if_changed()
        except TclAuthError as err:
            raise ConfigEntryAuthFailed("TCL credentials were rejected") from err
        except TclSessionError as err:
            failure = _session_failure(err)
            if getattr(failure, "retry_after", None) is None:
                self._session_retry_at = time.monotonic() + SESSION_RETRY_AFTER
            raise failure from err
        except TclApiError as err:
            raise UpdateFailed(f"TCL cloud error: {err}") from err

        self._state, self._state_at = state, time.monotonic()
        if self._robot_moving() != was_moving:
            self._notify_map_listeners()  # the path loop may be waiting for its next read
        self._ensure_tracking()
        return SweevaSnapshot(state=state, online=self.robot.online, history=self.history)

    async def async_command(self, desired: dict) -> None:
        """Send a desired state, then refresh shortly after."""
        try:
            await self.cloud.async_set(self.robot.device_id, desired)
        except TclAuthError as err:
            # Reauth only starts automatically from setup/refresh paths.
            self.config_entry.async_start_reauth(self.hass)
            raise HomeAssistantError("TCL credentials were rejected") from err
        except TclApiError as err:
            raise HomeAssistantError(f"Command failed: {err}") from err
        self._schedule_command_refresh()

    @callback
    def set_clean_plan(self, mode: str, params: dict | None = None) -> None:
        """Select a mode and optional targets without sending a device command."""
        if mode not in CLEAN_MODES:
            raise ServiceValidationError("Unsupported cleaning mode")
        if params is None and mode == self.clean_plan["mode"]:
            return
        params = {} if params is None else params
        if not isinstance(params, dict) or set(params) - {"mapId", "regionIds", "point", "cleanTimes"}:
            raise ServiceValidationError("Invalid cleaning plan parameters")
        map_id = params.get("mapId")
        times = params.get("cleanTimes", 1)
        regions = params.get("regionIds", [])
        point = params.get("point")
        if map_id is not None and (type(map_id) is not int or not 0 <= map_id <= MAX_MAP_ID):
            raise ServiceValidationError("Invalid mapId")
        if type(times) is not int or times not in (1, 2):
            raise ServiceValidationError("Choose one or two passes")
        if not isinstance(regions, list) or len(regions) > 100 or any(
            type(v) is not int or not 0 <= v <= MAX_MAP_ID for v in regions
        ) or len(set(regions)) != len(regions):
            raise ServiceValidationError("Region IDs must be distinct nonnegative integers")
        if point is not None and (
            not isinstance(point, list) or len(point) != 2
            or any(type(v) is not int or not -2147483648 <= v <= MAX_MAP_ID for v in point)
        ):
            raise ServiceValidationError("Point must contain two integer map coordinates")
        new_plan = {
            "mode": mode, "mapId": map_id,
            "regionIds": list(regions) if mode in ("room", "zone") else [],
            "point": list(point) if mode == "point" and point is not None else None,
            "cleanTimes": times if mode in ("room", "zone") else 1,
        }
        if new_plan == self.clean_plan:
            return
        self.clean_plan = new_plan
        self.clean_revision += 1
        self.async_update_listeners()

    @property
    def map_diagnostics(self) -> dict:
        state = self.data.state if self.data else None
        return {
            "status": self._map_status,
            "checked_at": self._map_checked_at,
            **self._map_info,
            "reported_mapId": state.map_id if state else None,
            "last_command": self._last_map_command,
            "error": self._map_error,
        }

    async def async_refresh_current_map(self) -> dict | None:
        """Read the active map without affecting otherwise working HA polling."""
        async with self._map_lock:
            try:
                data = await self.cloud.async_get_current_map(self.robot.device_id)
                info = summarize_current_map(data)
            except (TclApiError, TclAuthError, ValueError) as err:
                # No raw cloud response, tokens or raw map geometry in HA state.
                self._map_status = "unavailable"
                self._map_error = str(err) if isinstance(err, (TclApiError, ValueError)) else "TCL authentication rejected"
                self._map_info = {}
                _LOGGER.debug("Optional current-map read failed: %s", self._map_error)
            else:
                self._map_info = info
                self._map_status = "ok"
                self._map_error = None
            self._map_checked_at = int(time.time())
            self.async_update_listeners()
            return dict(self._map_info) if self._map_status == "ok" else None

    @property
    def map_probe_diagnostics(self) -> dict:
        return dict(self._map_probe)

    async def async_inspect_map(self) -> None:
        """Optional V13 format probe. No motion, raw map storage, or auto polling."""
        if self._map_probe_lock.locked():
            return
        async with self._map_probe_lock:
            self._map_probe = {"status": "reading"}
            self.async_update_listeners()
            try:
                # Serialize cloud GET with V12 active-map resolution, not CPU decoding.
                async with self._map_lock:
                    raw = await self.cloud.async_get_current_map(self.robot.device_id)
                info = await self.hass.async_add_executor_job(inspect_map_payload, raw)
            except TclAuthError:
                info = {"status": "unavailable", "error": "TCL authentication rejected"}
            except TclApiError as err:
                info = {"status": "unavailable", "error": str(err)}
            except ValueError as err:
                info = {"status": "unavailable", "error": str(err)}
            except Exception as err:
                info = {"status": "unavailable", "error": type(err).__name__}
            self._map_probe = {**info, "checked_at": int(time.time())}
            self.async_update_listeners()

    @property
    def map_visual_diagnostics(self) -> dict:
        visual = dict(self._map_visual)
        if visual.get("status") == "ok":
            names, outdated = match_room_names(
                self.room_names.get(str(visual["mapId"]), {}), self._map_layout
            )
            layout = self._map_layout
            visual["rooms"] = [
                {**room,
                 # World position: lets an open name form notice renumbered rooms.
                 **({"center": [layout[room["id"]]["x"], layout[room["id"]]["y"]]} if room["id"] in layout else {}),
                 **({"name": names[room["id"]]} if room["id"] in names else {}),
                 **({"old_name": outdated[room["id"]]} if room["id"] in outdated else {})}
                for room in visual["rooms"]
            ]
        return visual

    async def async_set_room_names(self, map_id: object, changes: object) -> None:
        """Store display names locally. Sends nothing to TCL or the robot."""
        async with self._rooms_lock:
            visual = self._map_visual
            if visual.get("status") != "ok":
                raise ServiceValidationError("Refresh the map before naming rooms")
            if type(map_id) is not int or map_id != visual["mapId"]:
                raise ServiceValidationError("The displayed map has changed; refresh it and try again")
            key = str(map_id)
            try:
                names = update_room_names(self.room_names.get(key, {}), changes, self._map_layout)
            except ValueError as err:
                raise ServiceValidationError(str(err)) from err
            updated = {**self.room_names, key: names}
            if not names:
                del updated[key]
            # Write first, so a failed save is never shown as stored.
            await self._rooms_store.async_save({"maps": updated})
            self.room_names = updated
        self.async_update_listeners()

    @property
    def map_scene_message(self) -> dict:
        """Everything the card draws. Kept in RAM and sent only to subscribers."""
        return {
            "key": self._map_visual.get("scene"), "scene": self._map_scene,
            "path": self._map_path, "live": self._robot_moving(), "read_at": self._map_read_at,
        }

    @callback
    def async_add_map_listener(self, listener: Callable[[], None]) -> CALLBACK_TYPE:
        self._map_listeners.add(listener)
        return lambda: self._map_listeners.discard(listener)

    @callback
    def _notify_map_listeners(self) -> None:
        for listener in list(self._map_listeners):
            listener()

    def _robot_moving(self) -> bool:
        # An offline robot keeps its last reported state in the cloud.
        return (self.robot.online and self._state is not None
                and time.monotonic() - self._state_at < max(STATE_MAX_AGE, 3 * self._scan_interval_s())
                and self._state.activity in ("cleaning", "returning"))

    @callback
    def _ensure_tracking(self) -> None:
        """Follow the path during a run; no map requests are made at other times."""
        if self._shutdown_requested:
            return  # a delayed refresh can finish after unloading
        if time.monotonic() < self._track_after:
            return
        if self._robot_moving() and (self._track_task is None or self._track_task.done()):
            self._track_task = self.config_entry.async_create_background_task(
                self.hass, self._async_track_path(), f"{DOMAIN} path"
            )

    async def _async_track_path(self) -> None:
        failures = unchanged = final_reads = 0
        while True:
            moving = self._robot_moving()
            before = self._map_drawn, self._map_path
            loaded = await self._async_track_once(final=not moving)
            # One complete read after the run, repeated a few times if it fails.
            final_reads = 0 if moving else final_reads + 1
            if final_reads and (loaded or final_reads >= FINAL_READ_ATTEMPTS):
                break
            if time.monotonic() < self._track_after:
                break  # each read would send the refused password again
            # Waiting times from an earlier outage do not apply to the final reads.
            failures = 0 if loaded else 1 if final_reads == 1 else failures + 1
            if loaded:
                unchanged = unchanged + 1 if before == (self._map_drawn, self._map_path) else 0
            delay = min(TRACK_INTERVAL * 2**min(failures, 5), TRACK_MAX_INTERVAL)
            if unchanged >= TRACK_IDLE_READS:
                delay = max(delay, TRACK_IDLE_INTERVAL)
            await asyncio.sleep(delay)
        # Also after a failed read: the run is over, so the card must not wait for it.
        self._notify_map_listeners()

    async def _async_track_once(self, final: bool) -> bool:
        """Quiet read: a failure keeps the last good map and path."""
        async with self._map_render_lock:
            recent = time.monotonic() - self._map_drawn_at < PLAN_INTERVAL
            try:
                changed = await self._async_load_map(keep_plan=recent and not final)
            except TclAuthError:
                self._track_after = time.monotonic() + LOGIN_RETRY_AFTER
                _LOGGER.warning("TCL refused the login; the cleaning path is paused for an hour")
                return False
            except (TclApiError, ValueError) as err:
                _LOGGER.debug("Path read failed: %s", type(err).__name__)
                return False
            except Exception:
                _LOGGER.exception("Unexpected path read failure")
                return False
        self._notify_map_listeners()  # first, so a card never asks again for the new plan
        if changed:
            self.async_update_listeners()
        return True

    async def _async_load_map(self, keep_plan: bool = False) -> bool:
        """Read and apply the active map. Returns whether the floor plan changed."""
        # Not under _map_lock: start and return-to-dock wait for that one.
        raw = await self.cloud.async_get_current_map(self.robot.device_id)
        shown = self._map_drawn if self._map_visual.get("status") == "ok" else None
        loaded = await self.hass.async_add_executor_job(load_map, raw, shown, self._map_track, keep_plan)
        self._map_track, self._map_path = loaded["track"], loaded["path"]
        self._map_read_at = int(time.time())
        if loaded["changed"]:
            self._map_drawn, self._map_scene = loaded["drawn"], loaded["scene"]
            self._map_drawn_at = time.monotonic()
            self._map_layout = loaded["layout"]
            self.map_png = loaded["png"]
            self.map_image_updated_at = datetime.now(timezone.utc)
            self._map_visual = {
                **loaded["visual"],
                "scene": f"{self._map_session}-{loaded['drawn']['key']}" if loaded["scene"] else None,
                "checked_at": self._map_read_at,
            }
        return loaded["changed"]

    async def async_render_map(self) -> None:
        """Explicit read-only refresh. Cache only drawings and the path in RAM."""
        manual_reads = self._manual_reads
        async with self._map_render_lock:
            if manual_reads != self._manual_reads:
                return  # another requested refresh finished while this one waited
            self._map_visual = {"status": "reading"}
            self.async_update_listeners()
            try:
                await self._async_load_map()
            except Exception as err:
                if isinstance(err, TclAuthError):
                    error = "TCL authentication rejected"
                else:
                    error = str(err) if isinstance(err, (TclApiError, ValueError)) else type(err).__name__
                self.map_png = self.map_image_updated_at = self._map_scene = None
                self._map_path = {"status": "not_read", "points": []}
                self._map_visual = {"status": "unavailable", "error": error, "checked_at": int(time.time())}
            self._manual_reads += 1  # at the end, so requests made during this read share it
            self._notify_map_listeners()
            self.async_update_listeners()

    async def async_resolve_map(self, explicit: int | None = None) -> tuple[int, str]:
        """Use the actual active map, retaining V11 fallback for unavailable maps."""
        info = await self.async_refresh_current_map()
        if info is not None:
            map_id = info["mapId"]
            if explicit is not None and explicit != map_id:
                raise ServiceValidationError(
                    f"Configured mapId {explicit} differs from the active mapId {map_id}. "
                    "Verify the targets on the active map."
                )
            return map_id, "current_map"
        if explicit is not None:
            if not valid_map_id(explicit):
                raise ServiceValidationError("Invalid mapId")
            return explicit, "manual"
        state = self.data.state if self.data else None
        if state is not None and valid_map_id(state.map_id):
            return state.map_id, "reported"
        return 1, "v11_fallback"  # mapId=1 worked on the user's Sweeva 6500

    @callback
    def record_map_command(self, service: str, map_id: int, source: str) -> None:
        """Record a successful send, not a claim that the robot executed it."""
        self._last_map_command = {
            "service": service, "mapId": map_id, "source": source,
            "sent_at": int(time.time()),
        }
        self.async_update_listeners()

    async def async_start_selected(self, still_current=lambda: True) -> int:
        """Start the selected cleaning service using real targets, never guesses."""
        plan = self.clean_plan
        mode = plan["mode"]
        if mode == "auto":
            service, params = "houseClean", {"cleanMode": 0}
        elif mode in ("room", "zone"):
            if not plan["regionIds"]:
                raise ServiceValidationError("Configure verified room/zone IDs in the Carvis panel first")
            service, params = "regionClean", {
                "cleanMode": 2 if mode == "room" else 1,
                "regionArray": list(plan["regionIds"]),
                "cleanTimes": plan["cleanTimes"],
            }
        elif mode == "point":
            if plan["point"] is None:
                raise ServiceValidationError("Configure verified X/Y map coordinates in the Carvis panel first")
            state = self.data.state if self.data else None
            fan = state.suction if state is not None else None
            if type(fan) is not int or not 0 <= fan <= 3:
                raise ServiceValidationError("Current fanMode is unknown")
            service, params = "pointClean", {
                "cleanMode": 3, "point": list(plan["point"]),
                "fanMode": fan,
                "mopping": state.mopping if state.mopping is not None else 0,
                "moppingMode": state.mopping_mode if state.mopping_mode is not None else 1,
            }
        else:
            raise ServiceValidationError("Unsupported cleaning mode")
        map_id, source = await self.async_resolve_map(plan.get("mapId"))
        # The GET can yield to a configuration change. Never run a stale draft.
        if not still_current():
            raise ServiceValidationError("Start canceled by a newer command")
        if plan is not self.clean_plan:
            raise ServiceValidationError("Cleaning plan changed; press Start again")
        await self.async_sweep_service(service, map_id, params)
        self.record_map_command(service, map_id, source)
        return map_id

    async def async_sweep_service(self, service: str, map_id: int, params: dict) -> None:
        """Send an APK service using the tested AWS channel, then refresh."""
        if self.robot.cloud_type == 1:
            raise HomeAssistantError("EMQ service conversion is not implemented")
        try:
            await self.cloud.async_sweep_service(
                self.robot.product_key, self.robot.device_id, map_id, service, params
            )
        except TclAuthError as err:
            self.config_entry.async_start_reauth(self.hass)
            raise HomeAssistantError("TCL credentials were rejected") from err
        except TclApiError as err:
            raise HomeAssistantError(f"{service} command failed: {err}") from err
        self._schedule_command_refresh()

    async def async_charge_test(self, map_id: int) -> None:
        """Test the APK AWS service path without changing normal vacuum actions."""
        if self.robot.cloud_type == 1:
            raise HomeAssistantError(
                "This robot uses AwsEmqMqttClient (cloudType=1). "
                "The EMQ topic/payload conversion is not implemented in this test."
            )
        try:
            await self.cloud.async_charge_switch(
                self.robot.product_key, self.robot.device_id, map_id
            )
        except TclAuthError as err:
            self.config_entry.async_start_reauth(self.hass)
            raise HomeAssistantError("TCL credentials were rejected") from err
        except TclApiError as err:
            raise HomeAssistantError(f"chargeSwitch test failed: {err}") from err
        self._schedule_command_refresh()

    def _schedule_command_refresh(self) -> None:
        self._cancel_pending_refreshes()
        self._refresh_cancels = [
            async_call_later(self.hass, delay, self._async_delayed_refresh)
            for delay in COMMAND_REFRESH_DELAYS
        ]

    @callback
    def _cancel_pending_refreshes(self) -> None:
        for cancel in self._refresh_cancels:
            cancel()
        self._refresh_cancels = []

    @callback
    def _async_delayed_refresh(self, _now: datetime) -> None:
        # async_refresh, not async_request_refresh: the debouncer would swallow the 8 s one
        self.hass.async_create_task(self.async_refresh())

    async def async_reset_consumable(self, part: str) -> None:
        self.history.reset(part)
        await self._async_save_if_changed()
        self.async_set_updated_data(
            SweevaSnapshot(
                state=self._state, online=self.robot.online, history=self.history
            )
        )

    async def async_shutdown(self) -> None:
        self._cancel_pending_refreshes()
        await super().async_shutdown()
