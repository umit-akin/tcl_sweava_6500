"""Data models for devices and their shadow state."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .const import CleaningMode

_CLEANING_MODES = (CleaningMode.AUTO, CleaningMode.SPOT, CleaningMode.EDGE)


def _get(d: dict, *keys: str, default: Any = None) -> Any:
    """Return the first present key (lets camelCase and snake_case both work)."""
    for key in keys:
        if key in d and d[key] is not None:
            return d[key]
    return default


def _to_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes")
    return bool(value)

def _to_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        try:
            return int(value)
        except ValueError:
            return None
    return None


def _int_list(value: Any) -> list[int] | None:
    if isinstance(value, list) and all(type(v) is int for v in value):
        return list(value)
    return None


@dataclass
class RobotInfo:
    """A robot as listed by the cloud (get_things)."""

    device_id: str
    product_key: str
    name: str
    firmware: str | None
    online: bool
    cloud_type: int | None = None

    @classmethod
    def from_thing(cls, d: dict) -> RobotInfo:
        device_id = _get(d, "deviceId", "device_id", default="")
        return cls(
            device_id=device_id,
            product_key=_get(d, "productKey", "product_key", default=""),
            name=_get(d, "nickName", "nick_name", "deviceName", "device_name", default=device_id),
            firmware=_get(d, "firmwareVersion", "firmware_version"),
            online=_to_bool(_get(d, "isOnline", "is_online", default=False)),
            cloud_type=_to_int(_get(d, "cloudType", "cloud_type")),
        )


@dataclass
class RobotState:
    """Reported shadow state of a robot."""

    cleaning_mode: int | None
    suction: int | None
    charging: bool
    battery: int | None
    clean_time_min: int | None
    current_status: int | None = None
    pause_switch: bool = False
    error_codes: list[int] = field(default_factory=list)
    warning_codes: list[int] = field(default_factory=list)
    button_light: bool | None = None
    find_robot: bool = False
    odograph_left: int | None = None
    odograph_right: int | None = None
    brush_status: dict | None = None
    brush_status_ts: int | None = None
    raw_cleaning_mode: int | None = None
    raw_suction_strength: int | None = None
    raw_clean_area: int | float | None = None
    map_id: int | None = None
    choose_region: list[int] | None = None
    choose_point: list[int] | None = None
    design_region_clean_times: int | None = None
    mopping: int | None = None
    mopping_mode: int | None = None

    @classmethod
    def from_shadow(cls, shadow: dict) -> RobotState:
        reported = (shadow.get("state") or {}).get("reported") or {}
        odo = reported.get("odographNum") or {}
        button_light = reported.get("buttonLight")

        brush_ts = None
        brush_meta = ((shadow.get("metadata") or {}).get("reported") or {}).get("brushStatus")
        if isinstance(brush_meta, dict):
            stamps = [
                v["timestamp"]
                for v in brush_meta.values()
                if isinstance(v, dict) and "timestamp" in v
            ]
            brush_ts = max(stamps) if stamps else None

        current_status = _to_int(reported.get("currentStatus"))
        pause_switch = _to_bool(reported.get("pauseSwitch", 0))
        # currentStatus: 3 (şarj oluyor) veya 8 (istasyonda beklemede)
        on_charging = (
            current_status in (3, 8)
            if current_status is not None
            else _to_bool(reported.get("onCharging", 0))
        )

        # battery (yeni model) veya charge (eski model)
        battery = _get(reported, "battery", "charge")
        # fanMode (yeni model) veya suctionStrength (eski model)
        suction = _get(reported, "fanMode", "suctionStrength")
        # currentCleanTime (yeni model) veya cleanTime (eski model)
        clean_time = _get(reported, "currentCleanTime", "cleanTime")

        return cls(
            cleaning_mode=_get(reported, "cleanMode", "cleaningMode"),
            suction=suction,
            charging=on_charging,
            battery=int(battery) if isinstance(battery, (int, float)) else None,
            clean_time_min=int(clean_time) if isinstance(clean_time, (int, float)) else None,
            current_status=current_status,
            pause_switch=pause_switch,
            error_codes=list(reported.get("errorCode") or []),
            warning_codes=list(reported.get("warningCode") or []),
            button_light=None if button_light is None else _to_bool(button_light),
            find_robot=_to_bool(reported.get("findRobot", 0)),
            odograph_left=odo.get("left"),
            odograph_right=odo.get("right"),
            brush_status=reported.get("brushStatus"),
            brush_status_ts=brush_ts,
            raw_cleaning_mode=reported.get("cleaningMode"),
            raw_suction_strength=reported.get("suctionStrength"),
            raw_clean_area=reported.get("cleanArea"),
            map_id=_to_int(_get(reported, "mapId", "map_id")),
            choose_region=_int_list(reported.get("chooseRegion")),
            choose_point=_int_list(reported.get("choosePoint")),
            design_region_clean_times=_to_int(reported.get("designRegionCleanTimes")),
            mopping=_to_int(reported.get("mopping")),
            mopping_mode=_to_int(reported.get("moppingMode")),
        )

    @property
    def activity(self) -> str:
        """cleaning | returning | docked | paused | idle | error (error wins)."""
        if self.error_codes:
            return "error"

        # APK IotDeviceControlActivity.showCurrentStateContent:
        # 1 cleaning, 2 cleaning paused, 3 charging, 6 returning, 7 return paused,
        # 11 self-emptying. Explicit state wins over stale pauseSwitch.
        status = self.current_status
        if status == 4:
            return "error"
        if status == 1:
            return "cleaning"
        if status in (2, 7):
            return "paused"
        if status == 6:
            return "returning"
        if status in (3, 8, 11):
            # Preserve existing model's docked interpretation of 8; the APK
            # displays it as standby. 11 is self-emptying at the station.
            return "docked"
        if status is not None:
            return "idle"

        # Older firmware / shadows without currentStatus only.
        if self.charging:
            return "docked"
        if self.pause_switch:
            return "paused"
        if self.cleaning_mode in _CLEANING_MODES:
            return "cleaning"
        if self.cleaning_mode == CleaningMode.DOCK:
            return "returning"
        if self.cleaning_mode == CleaningMode.IDLE:
            return "paused"
        return "idle"
