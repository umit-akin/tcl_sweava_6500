
"""Vacuum entity for TCL Sweeva."""
from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

_LOGGER = logging.getLogger(__name__)

from homeassistant.components.vacuum import (
    StateVacuumEntity,
    VacuumActivity,
    VacuumEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SweevaConfigEntry
from .const import CONSUMABLE_LIFETIME_H, CleaningMode
from .coordinator import SweevaCoordinator
from .entity import SweevaEntity
from .map_data import valid_map_id

FAN_SPEEDS = ["quiet", "standard", "strong","turbo"]

_ACTIVITY = {
    "cleaning": VacuumActivity.CLEANING,
    "returning": VacuumActivity.RETURNING,
    "docked": VacuumActivity.DOCKED,
    "paused": VacuumActivity.PAUSED,
    "idle": VacuumActivity.IDLE,
    "error": VacuumActivity.ERROR,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SweevaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities(
        SweevaVacuum(c) for c in entry.runtime_data.coordinators.values()
    )


class SweevaVacuum(SweevaEntity, StateVacuumEntity):
    """The robot as a vacuum."""

    _attr_name = None
    _attr_supported_features = (
        VacuumEntityFeature.START
        | VacuumEntityFeature.PAUSE
        | VacuumEntityFeature.STOP
        | VacuumEntityFeature.RETURN_HOME
        | VacuumEntityFeature.FAN_SPEED
        | VacuumEntityFeature.LOCATE
        | VacuumEntityFeature.SEND_COMMAND
        | VacuumEntityFeature.STATE
    )
    _attr_fan_speed_list = FAN_SPEEDS
    # Room names and label positions stay out of the recorder history.
    _unrecorded_attributes = frozenset({"carvis_map_visual", "carvis_consumables"})

    def __init__(self, coordinator: SweevaCoordinator) -> None:
        super().__init__(coordinator, "vacuum")
        self._stopped = False
        self._resume_revision = None
        self._active_map_id = None
        self._motion_generation = 0
        self._listen_task = None
        self._mqtt_task = None
        self._mqtt_status = "idle"
        self._discovery = {}
        self._listen_status = "idle"
        self._listen_last = {}
        self._listen_count = 0

    @property
    def activity(self) -> VacuumActivity | None:
        return _ACTIVITY[self.coordinator.data.state.activity]

    @property
    def fan_speed(self) -> str | None:
        suction = self.coordinator.data.state.suction
        if suction is None or not 0 <= suction < len(FAN_SPEEDS):
            return None
        return FAN_SPEEDS[suction]

    def _current_control_map(self) -> int:
        """Keep in-flight pause/stop/resume fast: no extra HTTP request."""
        state = self.coordinator.data.state
        # A just-issued command used the selected active map, even if the
        # reported shadow has not caught up. No manual draft is used here.
        for map_id in (
            self._active_map_id,
            state.map_id if state is not None else None,
            self.coordinator.map_diagnostics.get("mapId"),
        ):
            if valid_map_id(map_id):
                return map_id
        return 1

    async def async_start(self) -> None:
        self._motion_generation += 1
        generation = self._motion_generation
        state = self.coordinator.data.state
        # A stale pauseSwitch (including on the dock) is not a paused clean.
        if (state is not None and state.current_status == 2 and not self._stopped
                and self._resume_revision == self.coordinator.clean_revision
                and self.coordinator.clean_plan["mode"] != "point"):
            # APK onClick(continu): cleanSwitch=1 (point cleaning reissues pointClean).
            await self.coordinator.async_sweep_service(
                "cleanSwitch", self._current_control_map(), {"value": 1}
            )
        else:
            self._active_map_id = await self.coordinator.async_start_selected(
                lambda: generation == self._motion_generation
            )
        self._stopped = False
        self._resume_revision = self.coordinator.clean_revision

    async def async_pause(self) -> None:
        self._motion_generation += 1
        state = self.coordinator.data.state
        if state is not None and state.current_status in (6, 7):
            await self.coordinator.async_sweep_service(
                "chargeSwitch", self._current_control_map(), {"value": 0}
            )
            self._stopped = True
            self._resume_revision = None
        else:
            await self.coordinator.async_sweep_service(
                "cleanSwitch", self._current_control_map(), {"value": 0}
            )
            self._stopped = False
            self._resume_revision = self.coordinator.clean_revision

    async def async_stop(self, **kwargs) -> None:
        self._motion_generation += 1
        state = self.coordinator.data.state
        if state is not None and state.current_status in (6, 7):
            await self.coordinator.async_sweep_service(
                "chargeSwitch", self._current_control_map(), {"value": 0}
            )
        else:
            # APK mode-switch handler ends the current task with cleanSwitch=2.
            await self.coordinator.async_sweep_service(
                "cleanSwitch", self._current_control_map(), {"value": 2}
            )
        self._stopped = True
        self._resume_revision = None

    async def async_return_to_base(self, **kwargs) -> None:
        """Use the original APK chargeSwitch with the freshly read active map."""
        self._motion_generation += 1
        generation = self._motion_generation
        map_id, source = await self.coordinator.async_resolve_map()
        if generation != self._motion_generation:
            raise ServiceValidationError("Return canceled by a newer command")
        await self.coordinator.async_charge_test(map_id)
        self._active_map_id = map_id
        self._stopped = True
        self._resume_revision = None
        self.coordinator.record_map_command("chargeSwitch", map_id, source)

    async def async_locate(self, **kwargs) -> None:
        """Use the existing Locate button's findRobot command."""
        await self.coordinator.async_command({"findRobot": 1})

    async def async_set_fan_speed(self, fan_speed: str, **kwargs) -> None:
        if fan_speed not in FAN_SPEEDS:
            raise ServiceValidationError("Invalid fan speed")

        await self.coordinator.async_command({
            "fanMode": FAN_SPEEDS.index(fan_speed)
        })

    async def async_send_command(self, command: str, params=None, **kwargs) -> None:
        if command == "carvis_map_render":
            if params not in (None, {}):
                raise ServiceValidationError("No map-render parameters are needed")
            await self.coordinator.async_render_map()
            self.async_write_ha_state()
            return
        if command == "carvis_room_names":
            if not isinstance(params, dict) or set(params) != {"mapId", "names"}:
                raise ServiceValidationError("mapId and names are required")
            await self.coordinator.async_set_room_names(params["mapId"], params["names"])
            self.async_write_ha_state()
            return
        if command == "carvis_map_probe":
            if params not in (None, {}):
                raise ServiceValidationError("No map-probe parameters are needed")
            await self.coordinator.async_inspect_map()
            self.async_write_ha_state()
            return
        if command == "carvis_map_read":
            if params not in (None, {}):
                raise ServiceValidationError("No map-read parameters are needed")
            await self.coordinator.async_refresh_current_map()
            self.async_write_ha_state()
            return
        if command == "carvis_clean_config":
            if not isinstance(params, dict) or not isinstance(params.get("mode"), str):
                raise ServiceValidationError("Cleaning mode is required")
            plan = dict(params)
            mode = plan.pop("mode")
            self.coordinator.set_clean_plan(mode, plan)
            self.async_write_ha_state()
            return
        if command == "carvis_charge_test":
            if params is not None and (
                not isinstance(params, dict) or set(params) - {"mapId"}
            ):
                raise ServiceValidationError("Only mapId is supported for chargeSwitch")
            self._motion_generation += 1
            generation = self._motion_generation
            state = self.coordinator.data.state
            map_id = (params or {}).get("mapId")
            source = "manual_test"
            if map_id is None:
                info = await self.coordinator.async_refresh_current_map()
                map_id = info["mapId"] if info else (state.map_id if state else None)
                source = "current_map_test" if info else "reported_test"
            if type(map_id) is not int or not 0 <= map_id <= 2147483647:
                raise ServiceValidationError("A known mapId is required; no ID is guessed")
            if generation != self._motion_generation:
                raise ServiceValidationError("Return test canceled by a newer command")
            await self.coordinator.async_charge_test(map_id)
            self._active_map_id = map_id
            self._stopped = True
            self._resume_revision = None
            self.coordinator.record_map_command("chargeSwitch", map_id, source)
            return
        if command == "carvis_discover":
            from .carvis_discovery import discover
            self._discovery = discover(self.coordinator.cloud)
            path = Path(self.hass.config.path("carvis_discovery.json"))
            await self.hass.async_add_executor_job(path.write_text, json.dumps(self._discovery, ensure_ascii=False, indent=2), "utf-8")
            self.async_write_ha_state()
            return
        if command == "carvis_mqtt_start":
            if not self._mqtt_task or self._mqtt_task.done():
                self._mqtt_task = self.hass.async_create_task(self._mqtt_probe())
            return
        if command == "carvis_mqtt_stop":
            if self._mqtt_task and not self._mqtt_task.done():
                self._mqtt_task.cancel()
            return
        if command == "carvis_listen_start":
            if self._listen_task and not self._listen_task.done():
                return
            self._listen_task = self.hass.async_create_task(self._listen_shadow(params or {}))
            return
        if command == "carvis_mark":
            if not self._listen_task or self._listen_task.done():
                raise ServiceValidationError("Start listener first")
            label = str((params or {}).get("label", "marker"))[:120]
            path = Path(self.hass.config.path("carvis_shadow_trace.jsonl"))
            def mark():
                with path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps({"event": "marker", "label": label, "time": datetime.now(timezone.utc).isoformat()}, ensure_ascii=False) + "\n")
            await self.hass.async_add_executor_job(mark)
            return
        if command == "carvis_listen_stop":
            if self._listen_task and not self._listen_task.done():
                self._listen_task.cancel()
                try:
                    await self._listen_task
                except asyncio.CancelledError:
                    pass
            return
        if command != "carvis_test" or not isinstance(params, dict) or not params:
            raise ServiceValidationError("Carvis V7: unsupported command or empty test JSON")
        allowed = {"cleanMode", "currentStatus", "pauseSwitch", "fanMode", "cleaningMode", "suctionStrength"}
        if set(params) - allowed or any(type(v) is not int for v in params.values()):
            raise ServiceValidationError("Only known numeric diagnostic test parameters are allowed")
        await self.coordinator.async_command(dict(params))

    async def _listen_shadow(self, params):
        # Read only: no shadow writes. Bounded to two minutes.
        self._listen_status = "running"
        self._listen_count = 0
        self._listen_last = {}
        path = Path(self.hass.config.path("carvis_shadow_trace.jsonl"))
        previous = None
        known = set()
        interval = 1 if params.get("interval") == 1 else 2
        def flatten(value, prefix=""):
            if isinstance(value, dict) and value:
                for key, item in value.items():
                    yield from flatten(item, f"{prefix}/{key}")
            else:
                yield prefix, value
        def write(record, mode="a"):
            with path.open(mode, encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        last_version = None
        try:
            await self.hass.async_add_executor_job(write, {"event": "start", "time": datetime.now(timezone.utc).isoformat()}, "w")
            end = asyncio.get_running_loop().time() + 120
            while asyncio.get_running_loop().time() < end:
                raw = await self.coordinator.cloud.async_get_shadow(self.coordinator.robot.device_id)
                state = raw.get("state") or {}
                current = {k: state.get(k) or {} for k in ("desired", "reported", "delta")}
                if current != previous or raw.get("version") != last_version:
                    changes = []
                    for section, values in current.items():
                        old = (previous or {}).get(section, {})
                        for key in sorted(set(old) | set(values)):
                            if key not in old or key not in values or old[key] != values[key]:
                                changes.append({"section": section, "key": key, "old": old.get(key), "new": values.get(key), "removed": key not in values})
                    flat = dict(flatten(current))
                    new_paths = sorted(set(flat) - known)
                    known.update(flat)
                    record = {"new_paths": new_paths, "metadata": raw.get("metadata"), "cloud_timestamp": raw.get("timestamp"), "time": datetime.now(timezone.utc).isoformat(), "version": raw.get("version"), "changes": changes, "state": current}
                    await self.hass.async_add_executor_job(write, record)
                    self._listen_count += 1
                    self._listen_last = {"time": record["time"], "changes": [{"section": c["section"], "key": c["key"], "old": str(c["old"])[:180], "new": str(c["new"])[:180]} for c in changes[:30]]}
                    self._listen_last["new_paths"] = new_paths[:100]
                    self._listen_last["known_count"] = len(known)
                    last_version = raw.get("version")
                    previous = current
                    self.async_write_ha_state()
                await asyncio.sleep(interval)
        except asyncio.CancelledError:
            raise
        except Exception:
            self._listen_status = "error"
            _LOGGER.exception("Carvis shadow listener failed")
        finally:
            if self._listen_status != "error":
                self._listen_status = "stopped"
            self.async_write_ha_state()

    async def _mqtt_probe(self):
        path = Path(self.hass.config.path("carvis_mqtt_trace.jsonl"))
        def append(record):
            with path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False, default=str)+"\n")
        async def write(record):
            record["time"] = datetime.now(timezone.utc).isoformat()
            await self.hass.async_add_executor_job(append, record)
            self._mqtt_status = record["event"]
            self.async_write_ha_state()
        try:
            await write({"event":"start"})
            from .carvis_mqtt import listen
            await listen(self, write)
            await write({"event":"finished"})
        except asyncio.CancelledError:
            await write({"event":"stopped"})
            raise
        except Exception as err:
            await write({"event":"error", "type":type(err).__name__, "http_status":getattr(err,"status",None)})

    async def async_will_remove_from_hass(self):
        if self._mqtt_task and not self._mqtt_task.done():
            self._mqtt_task.cancel()
            try:
                await self._mqtt_task
            except asyncio.CancelledError:
                pass
        if self._listen_task and not self._listen_task.done():
            self._listen_task.cancel()
            try:
                await self._listen_task
            except asyncio.CancelledError:
                pass
        await super().async_will_remove_from_hass()

    @property
    def extra_state_attributes(self):
        attrs = dict(super().extra_state_attributes or {})
        state = self.coordinator.data.state
        if state is not None:
            attrs["carvis_test_reported"] = {
                "cleanMode": state.cleaning_mode,
                "currentStatus": state.current_status,
                "pauseSwitch": int(state.pause_switch),
                "fanMode": state.suction,
                "charging": state.charging,
                "battery": state.battery,
                "cleaningMode": state.raw_cleaning_mode,
                "suctionStrength": state.raw_suction_strength,
                "cleanArea": state.raw_clean_area,
                "currentCleanTime": state.clean_time_min,
                "mapId": state.map_id,
                "cloudType": self.coordinator.robot.cloud_type,
                "chooseRegion": state.choose_region,
                "choosePoint": state.choose_point,
                "designRegionCleanTimes": state.design_region_clean_times,
                "mopping": state.mopping,
                "moppingMode": state.mopping_mode,
            }
        attrs["carvis_clean_plan"] = self.coordinator.clean_plan
        attrs["carvis_listener"] = {"status": self._listen_status, "count": self._listen_count, "last": self._listen_last}
        attrs["carvis_mqtt_status"] = self._mqtt_status
        attrs["carvis_map"] = self.coordinator.map_diagnostics
        attrs["carvis_map_probe"] = self.coordinator.map_probe_diagnostics
        attrs["carvis_map_visual"] = self.coordinator.map_visual_diagnostics
        attrs["carvis_map_image_entity"] = self.coordinator.map_image_entity_id
        attrs["carvis_consumables"] = {
            part: round(min(100, max(0, self.coordinator.history.remaining_hours(part) / hours * 100)))
            for part, hours in CONSUMABLE_LIFETIME_H.items()
        }
        attrs["carvis_backend_version"] = "14"
        attrs["carvis_discovery"] = self._discovery
        return attrs
