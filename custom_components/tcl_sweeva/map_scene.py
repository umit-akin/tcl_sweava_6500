"""Vector floor plan and cleaning path for the Carvis card; independent of HA.

The robot reports a coarse raster (typically 5 cm per pixel). Tracing its regions
into outlines keeps the drawing sharp at any size; it does not add measured detail.
"""
from __future__ import annotations

import hashlib
import math
from itertools import groupby

from .map_image import (
    decode_current_map, render_current_map, room_color, room_shapes, top_down_grid, world_to_raster,
)

UNKNOWN = 127
FLOOR_VALUE = 65  # top_down_grid maps all neutral floor values to this
MAX_EDGES = 200_000
SIMPLIFY_CHUNK = 128  # bounds the work on very long outlines
MAX_MERGE_CANDIDATES = 200
MAX_PATH_POINTS = 50_000
SMOOTHING = 0.4  # pixels
VIEW_PADDING = 5  # pixels


def _region_edges(grid: bytes | bytearray, w: int, h: int) -> dict[int, dict[int, list[int]]]:
    """Directed pixel edges per value, interior on the right. Vertex = y*(w+1)+x."""
    edges: dict[int, dict[int, list[int]]] = {}
    total = 0

    def add(value: int, start: int, end: int) -> None:
        nonlocal total
        if value == UNKNOWN:
            return
        total += 1
        if total > MAX_EDGES:
            raise ValueError("Map outline is too complex")
        edges.setdefault(value, {}).setdefault(start, []).append(end)

    stride = w + 1
    outside = bytes([UNKNOWN]) * w
    above = outside
    for y in range(h + 1):
        row = bytes(grid[y*w:(y+1)*w]) if y < h else outside
        if row != above:
            for x in range(w):
                a, b = above[x], row[x]
                if a != b:
                    left = y*stride + x
                    add(b, left, left + 1)
                    add(a, left + 1, left)
        if y < h:
            x, previous = 0, UNKNOWN
            for value, group in groupby(row):
                top = y*stride + x
                add(value, top + stride, top)
                add(previous, top, top + stride)
                previous = value
                x += sum(1 for _ in group)
            add(previous, y*stride + w, (y+1)*stride + w)
        above = row
    return edges


def _loops(edges: dict[int, list[int]], stride: int, join: bool) -> list[list[tuple[float, float]]]:
    """Join edges to closed loops of edge midpoints, which turns stairs into slopes.

    With join, pixels touching only at a corner form one shape (thin diagonal walls).
    """
    loops = []
    # Start where the direction is unambiguous; shared corners are resolved on the way.
    starts = [v for v, ends in edges.items() if len(ends) == 1] + [v for v, ends in edges.items() if len(ends) > 1]
    for start in starts:
        if start not in edges:
            continue
        vertex, direction, points = start, 0, []
        while True:
            ends = edges[vertex]
            if len(ends) > 1 and direction:
                # A right turn stays on the same pixel, a left turn crosses to the other.
                turn = {1: stride, stride: -1, -1: -stride, -stride: 1}[direction] * (-1 if join else 1)
                index = ends.index(vertex + turn) if vertex + turn in ends else 0
            else:
                index = 0
            end = ends.pop(index)
            if not ends:
                del edges[vertex]
            y0, x0 = divmod(vertex, stride)
            y1, x1 = divmod(end, stride)
            points.append(((x0+x1)/2, (y0+y1)/2))
            direction = end - vertex
            vertex = end
            if vertex == start:
                break
        loops.append(points)
    return loops


def _simplify(points: list[tuple[float, float]], tolerance: float) -> list[tuple[float, float]]:
    """Iterative Douglas-Peucker for an open line."""
    keep = {0, len(points) - 1}
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        (ax, ay), (bx, by) = points[a], points[b]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        worst, index = tolerance, None
        for i in range(a + 1, b):
            px, py = points[i]
            d = abs((px-ax)*dy - (py-ay)*dx) / length if length else math.hypot(px-ax, py-ay)
            if d > worst:
                worst, index = d, i
        if index is not None:
            keep.add(index)
            stack += [(a, index), (index, b)]
    return [points[i] for i in sorted(keep)]


def _reduce(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Simplify in bounded pieces; the last point is left to the next line."""
    result = []
    for i in range(0, len(points) - 1, SIMPLIFY_CHUNK):
        result += _simplify(points[i:i+SIMPLIFY_CHUNK+1], SMOOTHING)[:-1]
    return result


def _outline(edges: dict[int, list[int]], stride: int, join: bool = False) -> str:
    """SVG path data; holes work with fill-rule evenodd."""
    parts = []
    for loop in _loops(edges, stride, join):
        if len(loop) > 4:
            x0, y0 = loop[0]
            far = max(range(len(loop)), key=lambda i: math.hypot(loop[i][0]-x0, loop[i][1]-y0))
            loop = _reduce(loop[:far+1]) + _reduce(loop[far:] + loop[:1])
        parts.append("M" + "L".join(f"{x:g} {y:g}" for x, y in loop) + "Z")
    return "".join(parts)


def _dock_rotation(grid: bytes | bytearray, w: int, h: int, x: float, y: float) -> int:
    """Drawing aid: turn the station towards the most open side. 0 = facing down."""
    best, rotation = -1, 0
    for angle, dx, dy in ((0, 0, 1), (90, -1, 0), (180, 0, -1), (270, 1, 0)):
        free = 0
        for step in range(1, 25):
            px, py = int(x) + dx*step, int(y) + dy*step
            if not (0 <= px < w and 0 <= py < h):
                break
            free += 1 <= grid[py*w+px] <= FLOOR_VALUE
        if free > best:
            best, rotation = free, angle
    return rotation


def _frame(info: dict) -> tuple:
    """Everything that decides where a world position lies on the raster."""
    return tuple(info.get(k) for k in ("mapId", "width", "height", "x_min", "y_min", "resolution"))


def build_scene(data: object) -> dict:
    """Trace the active map. Coordinates are raster pixels with the origin at the top left."""
    info, raw_map, source = decode_current_map(data)
    w, h = info["width"], info["height"]
    grid = top_down_grid(source, w, h)
    known = [(y, row) for y in range(h) if (row := grid[y*w:(y+1)*w]).count(UNKNOWN) < w]
    if not known:
        raise ValueError("The map contains no known area")
    unknown = bytes([UNKNOWN])
    x0 = min(w - len(row.lstrip(unknown)) for _, row in known)
    x1 = max(len(row.rstrip(unknown)) for _, row in known)
    y0, y1 = known[0][0], known[-1][0] + 1
    outlines = {value: _outline(edges, w + 1, join=value == 0) for value, edges in _region_edges(grid, w, h).items()}
    dock = None
    if raw_map.get("chargeHandleState") == "find":
        point = world_to_raster(info, info.get("chargeHandlePos"))
        if point:
            dock = {"x": round(point[0], 2), "y": round(point[1], 2),
                    "rotation": _dock_rotation(grid, w, h, *point)}
    pad = VIEW_PADDING
    return {
        "mapId": info["mapId"], "width": w, "height": h, "resolution": info.get("resolution"),
        "frame": list(_frame(info)),
        "view": [x0 - pad, y0 - pad, x1 - x0 + 2*pad, y1 - y0 + 2*pad],
        "walls": outlines.get(0, ""), "floor": outlines.get(FLOOR_VALUE, ""),
        "rooms": [{"id": i, "color": "#%02x%02x%02x" % room_color(i), "d": outlines[i]}
                  for i in range(1, 65) if i in outlines],
        "dock": dock,
    }


def room_layout(data: object) -> dict[int, dict]:
    """Room centre in world metres and area in square metres, to recognise a room again."""
    info, _, source = decode_current_map(data)
    w, h = info["width"], info["height"]
    size, x_min, y_min = info.get("resolution"), info.get("x_min"), info.get("y_min")
    if not all(_number(v) for v in (size, x_min, y_min)) or size <= 0:
        return {}
    return {
        room_id: {"x": round(x_min + shape["center"][0]*size, 2), "y": round(y_min + (h - shape["center"][1])*size, 2),
                  "area": round(shape["area"]*size*size, 2)}
        for room_id, shape in room_shapes(top_down_grid(source, w, h), w, h).items()
    }


def _number(value: object) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def read_track(raw_map: dict) -> dict:
    """Read the reported path in world millimetres, exactly as the robot sent it."""
    points = raw_map.get("posArray")
    path_id = raw_map.get("pathId")
    track = {"mapId": raw_map.get("mapId"), "pathId": path_id if type(path_id) is int else None, "points": []}
    if points is None or points == []:
        return {**track, "status": "empty"}
    if not isinstance(points, list) or not all(
        isinstance(p, list) and len(p) >= 2 and _number(p[0]) and _number(p[1]) for p in points
    ):
        return {**track, "status": "unsupported_format"}
    # A waiting robot can repeat its position.
    distinct = [p for p, _ in groupby((p[0], p[1]) for p in points[-MAX_PATH_POINTS:])]
    return {**track, "status": "ok", "points": distinct}


def merge_track(old: dict | None, new: dict) -> dict:
    """Extend the known path if the robot only sent its latest part."""
    if (not old or old["status"] != "ok" or new["status"] != "ok" or new["pathId"] is None
            or (old["mapId"], old["pathId"]) != (new["mapId"], new["pathId"])):
        return new
    before, latest = old["points"], new["points"]
    candidates = 0
    for i, point in enumerate(before):
        if point == latest[0]:
            candidates += 1
            if candidates > MAX_MERGE_CANDIDATES:
                break
            size = min(len(before) - i, len(latest))
            if before[i:i+size] == latest[:size]:
                if i + len(latest) <= len(before):
                    return old  # an older or partial copy
                return {**new, "points": (before[:i] + latest)[-MAX_PATH_POINTS:]}
    return new


def place_track(track: dict | None, info: dict) -> dict:
    """Convert to raster pixels. A path that does not fit this map is not drawn."""
    if track is None or track["status"] != "ok":
        return {"status": track["status"] if track else "not_read", "points": []}
    placed = [p for p in (world_to_raster(info, point) for point in track["points"]) if p]
    if len(placed) < 0.9 * len(track["points"]):
        return {"status": "outside_map", "points": []}
    rounded = [[round(x, 1), round(y, 1)] for x, y in placed]
    return {"status": "ok", "points": [p for p, _ in groupby(rounded)]}


def load_map(data: object, drawn: dict | None, track: dict | None, keep_plan: bool = False) -> dict:
    """Decode everything one map response offers; skip redrawing an unchanged map.

    drawn is the "drawn" value of the plan on screen. With keep_plan, new content waits
    for a later read as long as the old drawing uses the same coordinates.
    """
    info, raw_map, _ = decode_current_map(data)
    frame = _frame(info)
    fields = (*frame, info.get("chargeHandlePos"), raw_map.get("chargeHandleState"))
    key = hashlib.sha256(repr(fields).encode() + raw_map["map"].encode()).hexdigest()[:12]
    changed = drawn is None or drawn["key"] != key
    if changed and keep_plan and drawn is not None and drawn["frame"] == frame:
        changed = False
    merged = merge_track(track, read_track(raw_map))
    result = {"track": merged, "path": place_track(merged, info), "changed": changed}
    if result["changed"]:
        result["drawn"] = {"key": key, "frame": frame}
        result["png"], result["visual"] = render_current_map(data)
        result["layout"] = room_layout(data)
        try:
            result["scene"] = build_scene(data)
        except ValueError:
            result["scene"] = None  # the PNG remains available
    return result
