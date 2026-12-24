"""TCL Sweeva active-map decoding and original read-only PNG rendering."""
from __future__ import annotations

import colorsys
import math
import struct
import zlib
from collections import Counter
from itertools import groupby

from .map_data import summarize_current_map
from .map_probe import MAX_OUTPUT, decode_base64_map, decode_lz4_block

# Independent palette; no TCL app artwork or style assets.
WALL = (58, 73, 90)
FLOOR = (197, 208, 218)
DOCK_DARK = 128
DOCK_GREEN = 129
DOCK_LIGHT = 130
DOCK_WHITE = 131


def room_color(room_id: int) -> tuple[int, int, int]:
    hue = ((room_id - 1) * 137.508 + 205) % 360 / 360
    light = (0.76, 0.68, 0.81)[(room_id - 1) // 12 % 3]
    return tuple(round(v * 255) for v in colorsys.hls_to_rgb(hue, light, 0.59))


def decode_current_map(data: object) -> tuple[dict, dict, bytes]:
    """Match the supplied APK format; reject inconsistent lengths or dimensions."""
    info = summarize_current_map(data)
    raw_map = data.get("mapData", data.get("sweepMap", data))
    w, h = info.get("width"), info.get("height")
    if type(w) is not int or type(h) is not int or not 0 < w <= 4096 or not 0 < h <= 4096 or w * h > MAX_OUTPUT:
        raise ValueError("Invalid or excessive map dimensions")
    original = raw_map["map"]
    if type(raw_map.get("base64_len")) is not int or len(original) != raw_map["base64_len"]:
        raise ValueError("Base64 length differs from base64_len")
    # The app replaces spaces with SLF4J ANY_NON_NULL_MARKER, which is '+'.
    compressed, alphabet = decode_base64_map(original.replace(" ", "+"))
    if alphabet != "standard":
        raise ValueError("Map must use the standard Base64 alphabet")
    if type(raw_map.get("lz4_len")) is not int or len(compressed) != raw_map["lz4_len"]:
        raise ValueError("Compressed length differs from lz4_len")
    grid = decode_lz4_block(compressed, w * h)
    if len(grid) != w * h:
        raise ValueError("Decoded grid length differs from width × height")
    return info, raw_map, grid


def _finite(value: object) -> bool:
    return type(value) in (int, float) and abs(value) <= 1e12 and math.isfinite(value)


def world_to_raster(info: dict, point: list[int]) -> tuple[float, float] | None:
    """APK world millimetres -> top-left raster, scale=1, display origin=(0,0)."""
    if not isinstance(point, (list, tuple)) or len(point) < 2 or not all(_finite(v) for v in point[:2]):
        return None
    x_min, y_min, res = (info.get(key) for key in ("x_min", "y_min", "resolution"))
    w, h = info.get("width"), info.get("height")
    if not all(_finite(v) for v in (x_min, y_min, res, w, h)) or res <= 0 or res < 1e-9:
        return None
    x = (point[0] / 1000 - x_min) / res
    y = h - (point[1] / 1000 - y_min) / res
    # Only accept positions on the raster or exactly on its outer boundary.
    if not (0 <= x <= w and 0 <= y <= h):
        return None
    return x, y


def point_to_pixel(info: dict, point: list[int]) -> tuple[int, int] | None:
    """Nearest raster pixel of a world position."""
    position = world_to_raster(info, point)
    if position is None:
        return None
    x, y = position
    return min(info["width"] - 1, math.floor(x + 0.5)), min(info["height"] - 1, math.floor(y + 0.5))


def top_down_grid(grid: bytes, w: int, h: int) -> bytearray:
    """Source starts at the bottom row. Flip Y once and remap unknown values."""
    # Palette indexes 65-126 and 128-255 all represent neutral default floor.
    table = bytes(v if 0 <= v <= 64 or v == 127 else 65 for v in range(256))
    mapped = grid.translate(table)
    return bytearray(b"".join(mapped[row*w:(row+1)*w] for row in range(h-1, -1, -1)))


def _draw_dock(pixels: bytearray, w: int, h: int, xy: tuple[int, int]) -> None:
    """Original high-contrast dock symbol. Never changes underlying map metadata."""
    cx, cy = xy
    r = min(12, max(4, round(min(w, h) * 0.032)))
    for y in range(max(0, cy-r), min(h, cy+r+1)):
        for x in range(max(0, cx-r), min(w, cx+r+1)):
            d = math.hypot(x-cx, y-cy)
            if d <= r:
                pixels[y*w+x] = DOCK_DARK if d > r-1 else DOCK_LIGHT if d > r-2 else DOCK_GREEN
    # A simple lightning mark, with two connected strokes.
    segments = [((-0.11, -0.48), (-0.30, 0.02)), ((-0.30, 0.02), (0.25, -0.04)), ((0.25, -0.04), (0.02, 0.49))]
    for (ax, ay), (bx, by) in segments:
        ax, ay, bx, by = ax*r+cx, ay*r+cy, bx*r+cx, by*r+cy
        dx, dy = bx-ax, by-ay
        for y in range(max(0, cy-r), min(h, cy+r+1)):
            for x in range(max(0, cx-r), min(w, cx+r+1)):
                t = max(0.0, min(1.0, ((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
                if math.hypot(x-(ax+t*dx), y-(ay+t*dy)) <= max(0.75, r*0.095):
                    pixels[y*w+x] = DOCK_WHITE


def _palette() -> bytes:
    colors = [FLOOR] * 132
    colors[0] = WALL
    for room_id in range(1, 65):
        colors[room_id] = room_color(room_id)
    colors[127] = (0, 0, 0)
    colors[DOCK_DARK] = (12, 70, 68)
    colors[DOCK_GREEN] = (0, 156, 123)
    colors[DOCK_LIGHT] = (240, 255, 251)
    colors[DOCK_WHITE] = (255, 255, 255)
    return bytes(v for color in colors for v in color)


def _chunk(name: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload)) + name + payload + struct.pack(">I", zlib.crc32(name+payload) & 0xffffffff)


def encode_png(w: int, h: int, pixels: bytearray) -> bytes:
    """PNG (indexed color), no external Python library or file writes."""
    if len(pixels) != w*h:
        raise ValueError("Invalid raster length")
    scanlines = b"".join(b"\x00" + pixels[y*w:(y+1)*w] for y in range(h))
    return (b"\x89PNG\r\n\x1a\n" +
            _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0)) +
            _chunk(b"PLTE", _palette()) +
            _chunk(b"tRNS", bytes([255]*127+[0])) +
            _chunk(b"IDAT", zlib.compress(scanlines, level=6)) +
            _chunk(b"IEND", b""))


def room_shapes(pixels: bytes | bytearray, w: int, h: int) -> dict[int, dict]:
    """Per room: pixel area, centroid, and a relative label point inside the room."""
    runs: dict[int, list[tuple[int, int, int]]] = {}
    for y in range(h):
        x = 0
        for value, group in groupby(pixels[y*w:(y+1)*w]):
            length = sum(1 for _ in group)
            if 1 <= value <= 64:
                runs.setdefault(value, []).append((y, x, length))
            x += length
    shapes = {}
    for room_id, items in runs.items():
        area = sum(n for _, _, n in items)
        cy = sum(y * n for y, _, n in items) / area
        cx = sum((x + (n-1)/2) * n for _, x, n in items) / area
        # The centroid of an L-shaped room can be outside it: use its nearest run.
        y, x, n = min(items, key=lambda r: (r[0]-cy)**2 + (max(r[1]-cx, 0, cx-(r[1]+r[2]-1)))**2)
        px = cx if x <= cx <= x+n-1 else x + (n-1)/2
        shapes[room_id] = {"area": area, "center": (cx + 0.5, cy + 0.5),
                           "label": [round((px+0.5)/w, 4), round((y+0.5)/h, 4)]}
    return shapes


def render_current_map(data: object) -> tuple[bytes, dict]:
    """Return a private PNG in memory and a summary with one label point per room."""
    info, raw_map, grid = decode_current_map(data)
    w, h = info["width"], info["height"]
    counts = Counter(grid)
    pixels = top_down_grid(grid, w, h)
    shapes = room_shapes(pixels, w, h)  # before the dock mark covers pixels
    dock_status = "not_found"
    if raw_map.get("chargeHandleState") == "find":
        xy = point_to_pixel(info, info.get("chargeHandlePos"))
        if xy is None:
            dock_status = "invalid_position"
        else:
            _draw_dock(pixels, w, h, xy)
            dock_status = "drawn"
    rooms = [{"id": i, "color": "#%02x%02x%02x" % room_color(i), "label": shapes[i]["label"]} for i in range(1, 65) if counts[i]]
    result = {
        "status": "ok", "mapId": info["mapId"], "width": w, "height": h,
        "resolution": info.get("resolution"), "rooms": rooms,
        "dock": dock_status, "decoded_bytes": len(grid),
        "path_available": isinstance(raw_map.get("posArray"), list) and bool(raw_map["posArray"]),
    }
    return encode_png(w, h, pixels), result
