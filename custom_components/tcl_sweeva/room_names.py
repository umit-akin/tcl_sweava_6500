"""User-assigned room names, stored per map; independent of HA for unit tests.

A robot can renumber rooms on the same map. Each name is therefore stored with the
position and size of its room, and is not shown once they no longer match.
"""
from __future__ import annotations

import math

MAX_ROOM_NAME = 40
MAX_ROOM_ID = 64  # raster room IDs, see map_image
MAX_SHIFT = 1.0  # metres between the stored and current room centre
MAX_AREA_RATIO = 1.6


def load_room_names(stored: object) -> dict[str, dict[str, dict]]:
    """Keep only well-formed entries of a stored file."""
    maps = stored.get("maps") if isinstance(stored, dict) else None
    if not isinstance(maps, dict):
        return {}
    result = {}
    for map_id, rooms in maps.items():
        if isinstance(map_id, str) and isinstance(rooms, dict):
            result[map_id] = {
                room_id: row for room_id, row in rooms.items()
                if isinstance(room_id, str) and isinstance(row, dict) and isinstance(row.get("name"), str)
            }
    return result


def _same_room(row: dict, room: dict | None) -> bool:
    values = [source.get(key) for source in (row, room or {}) for key in ("x", "y", "area")]
    if not all(type(v) in (int, float) and math.isfinite(v) for v in values):
        return False
    x, y, area, now_x, now_y, now_area = values
    if area <= 0 or now_area <= 0:
        return False
    return (math.hypot(now_x - x, now_y - y) <= MAX_SHIFT
            and max(area, now_area) / min(area, now_area) <= MAX_AREA_RATIO)


def match_room_names(rows: dict[str, dict], layout: dict[int, dict]) -> tuple[dict[int, str], dict[int, str]]:
    """Return names that still fit their room, and names that need confirmation."""
    names, outdated = {}, {}
    for room_id, room in layout.items():
        row = rows.get(str(room_id))
        if row is not None:
            (names if _same_room(row, room) else outdated)[room_id] = row["name"]
    return names, outdated


def _room_id(value: object) -> int:
    # Service data arrives as JSON, so mapping keys are normally strings.
    if isinstance(value, str) and value.isascii() and value.isdigit() and len(value) <= 3:
        value = int(value)
    if type(value) is not int or not 1 <= value <= MAX_ROOM_ID:
        raise ValueError("Room IDs must be integers from 1 to 64")
    return value


def update_room_names(rows: dict[str, dict], changes: object, layout: dict[int, dict]) -> dict[str, dict]:
    """Apply name changes for rooms on the displayed map; an empty name clears it."""
    if not isinstance(changes, dict) or not changes:
        raise ValueError("Room names must be a non-empty mapping")
    if not layout:
        raise ValueError("The displayed map has no usable room coordinates")
    # Unconfirmed names end here. Rooms missing from this map keep theirs: a name only
    # returns if the position and size fit again.
    _, outdated = match_room_names(rows, layout)
    result = {key: row for key, row in rows.items() if key not in map(str, outdated)}
    for key, value in changes.items():
        room_id = _room_id(key)
        if room_id not in layout:
            raise ValueError(f"Room {room_id} is not on the displayed map")
        if not isinstance(value, str):
            raise ValueError("Room names must be text")
        name = " ".join(value.split())
        if len(name) > MAX_ROOM_NAME or not name.isprintable():
            raise ValueError(f"Room names must be printable and at most {MAX_ROOM_NAME} characters")
        if name:
            result = {k: row for k, row in result.items()
                      if (k.isdigit() and int(k) in layout) or row["name"].casefold() != name.casefold()}
            result[str(room_id)] = {"name": name, **layout[room_id]}
        else:
            result.pop(str(room_id), None)
    if len({row["name"].casefold() for row in result.values()}) != len(result):
        raise ValueError("Room names must be distinct")
    return result
