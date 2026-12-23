"""Data update coordinator for a single TCL Sweeva robot."""
from __future__ import annotations

import asyncio
import logging
import time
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
from .map_image import render_current_map

_LOGGER = logging.getLogger(__name__)

THINGS_INTERVAL = 600  # seconds between get_things refreshes
RUN_LOG_INTERVAL = 3600  # seconds between periodic run-log fetches
COMMAND_REFRESH_DELAYS = (3, 8)  # seconds after a command (robot reports after ~3 s)
SESSION_RETRY_AFTER = 300  # seconds
CLEAN_MODES = ("auto", "room", "zone", "point")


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
        now = time.time()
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
            raise UpdateFailed(
                f"TCL cloud rejected the session: {err}", retry_after=SESSION_RETRY_AFTER
            ) from err
        except TclApiError as err:
            raise UpdateFailed(f"TCL cloud error: {err}") from err

        self._state = state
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
        return dict(self._map_visual)

    async def async_render_map(self) -> None:
        """Explicit read-only refresh. Cache only PNG in RAM, not raw map or raster."""
        if self._map_render_lock.locked():
            return
        async with self._map_render_lock:
            self._map_visual = {"status": "reading"}
            self.async_update_listeners()
            try:
                async with self._map_lock:
                    raw = await self.cloud.async_get_current_map(self.robot.device_id)
                png, info = await self.hass.async_add_executor_job(render_current_map, raw)
            except TclAuthError:
                info = {"status": "unavailable", "error": "TCL authentication rejected"}
                png = None
            except (TclApiError, ValueError) as err:
                info = {"status": "unavailable", "error": str(err)}
                png = None
            except Exception as err:
                info = {"status": "unavailable", "error": type(err).__name__}
                png = None
            self.map_png = png
            self.map_image_updated_at = datetime.now(timezone.utc) if png is not None else None
            self._map_visual = {**info, "checked_at": int(time.time())}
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
