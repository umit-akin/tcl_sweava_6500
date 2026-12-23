"""Compact metadata for the APK SweepMap model; no raw floorplan is retained."""
from __future__ import annotations

import math

MAX_MAP_ID = 2147483647


def valid_map_id(value: object) -> bool:
    # Zero is only usable as a current-map ID if the map is actually present.
    return type(value) is int and 0 <= value <= MAX_MAP_ID


def _finite_number(value: object) -> bool:
    return (type(value) is int and abs(value) <= 2**63 - 1
            or type(value) is float and math.isfinite(value))


def summarize_current_map(data: object) -> dict:
    """Parse the REST .data wrapper; match the APK's mapId and map enable check."""
    if not isinstance(data, dict):
        raise ValueError("Current-map data is missing or not an object")
    if "mapData" in data:
        sweep_map = data["mapData"]
    elif "sweepMap" in data:
        sweep_map = data["sweepMap"]
    else:
        sweep_map = data
    if not isinstance(sweep_map, dict):
        raise ValueError("SweepMap data is missing or not an object")
    map_id = sweep_map.get("mapId")
    if not valid_map_id(map_id):
        if "mapID" in sweep_map:
            raise ValueError("SweepMap has mapID but no valid mapId (different APK fields)")
        raise ValueError("SweepMap has no valid mapId")
    raw_map = sweep_map.get("map")
    # IotDeviceControlActivity.isMapEnable() requires map.length() >= 16.
    if not isinstance(raw_map, str) or len(raw_map) < 16:
        raise ValueError("SweepMap has no enabled map (map length < 16)")
    result = {"mapId": map_id, "map_length": len(raw_map)}
    for key in ("mapID", "width", "height", "resolution", "x_min", "y_min",
                "chargeHandlePhi", "updateTime", "createTime",
                "lz4_len", "base64_len", "autoAreaId", "DeleteMap"):
        value = sweep_map.get(key)
        if _finite_number(value):
            result[key] = value
    charge_pos = sweep_map.get("chargeHandlePos")
    if (isinstance(charge_pos, list) and len(charge_pos) >= 2
            and all(type(v) is int and -2147483648 <= v <= MAX_MAP_ID
                    for v in charge_pos[:2])):
        result["chargeHandlePos"] = charge_pos[:2]
    for field in ("area", "autoAreaValue"):
        if isinstance(sweep_map.get(field), list):
            result[field + "_count"] = len(sweep_map[field])
    return result
