"""Read-only, bounded map format inspection; no floor plan or credentials retained."""
from __future__ import annotations

import base64
import binascii
from collections import Counter

from .map_data import summarize_current_map

# Hard bounds for cloud-controlled input and decompression.
MAX_BASE64_LENGTH = 4 * 1024 * 1024
MAX_OUTPUT = 4 * 1024 * 1024


def decode_base64_map(value: str) -> tuple[bytes, str]:
    """Decode strict standard or URL-safe Base64, optionally unpadded."""
    if not isinstance(value, str) or len(value) > MAX_BASE64_LENGTH:
        raise ValueError("Map Base64 input exceeds size limit or is not text")
    value = "".join(value.split())
    if not value or len(value) % 4 == 1:
        raise ValueError("Invalid Base64 map length")
    urlsafe = "-" in value or "_" in value
    if urlsafe and ("+" in value or "/" in value):
        raise ValueError("Mixed Base64 alphabets")
    if "=" in value and len(value) % 4:
        raise ValueError("Invalid supplied Base64 padding")
    padded = value + "=" * (-len(value) % 4)
    try:
        result = base64.b64decode(padded, altchars=b"-_" if urlsafe else None, validate=True)
    except (ValueError, binascii.Error) as err:
        raise ValueError("Invalid Base64 map data") from err
    if not result:
        raise ValueError("Empty Base64 map data")
    return result, "urlsafe" if urlsafe else "standard"


def decode_lz4_block(data: bytes, max_output: int = MAX_OUTPUT) -> bytes:
    """Decode a raw LZ4 block with strict input/output bounds.

    Format reference: https://github.com/lz4/lz4/blob/dev/doc/lz4_Block_format.md
    This is a format probe, not a claim that the TCL payload uses this layout.
    """
    if not data or not 0 < max_output <= MAX_OUTPUT:
        raise ValueError("Invalid LZ4 block or output limit")
    i = 0
    n = len(data)
    out = bytearray()

    def extend_length(length: int) -> int:
        nonlocal i
        if length == 15:
            while True:
                if i >= n:
                    raise ValueError("Truncated LZ4 length")
                step = data[i]
                i += 1
                length += step
                if length > max_output:
                    raise ValueError("LZ4 length exceeds output limit")
                if step != 255:
                    break
        return length

    while i < n:
        token = data[i]
        i += 1
        literal_len = extend_length(token >> 4)
        if literal_len > n - i:
            raise ValueError("Truncated LZ4 literals")
        if literal_len > max_output - len(out):
            raise ValueError("LZ4 output limit exceeded")
        out.extend(data[i:i + literal_len])
        i += literal_len
        if i == n:  # terminal literal sequence
            return bytes(out)
        if n - i < 2:
            raise ValueError("Truncated LZ4 offset")
        offset = int.from_bytes(data[i:i+2], "little")
        i += 2
        if offset < 1 or offset > len(out):
            raise ValueError("Invalid LZ4 match offset")
        match_len = extend_length(token & 15) + 4
        if match_len > max_output - len(out):
            raise ValueError("LZ4 output limit exceeded")
        chunk = bytes(out[-offset:])
        out.extend((chunk * ((match_len + offset - 1) // offset))[:match_len])
    raise ValueError("Missing terminal LZ4 sequence")


def _profile(data: bytes, pixels: int | None) -> dict:
    counts = Counter(data)
    return {
        "decoded_bytes": len(data),
        "matches_width_times_height": pixels is not None and len(data) == pixels,
        "unique_byte_values": len(counts),
        "top_byte_counts": [{"value": v, "count": count} for v, count in counts.most_common(24)],
    }


def _type_name(value: object, depth: int = 0) -> str:
    if isinstance(value, list) and depth < 3:
        return "list<%s>" % "|".join(sorted({_type_name(v, depth + 1) for v in value[:200]}))
    return type(value).__name__


def describe_records(value: object) -> dict:
    """Describe area records by field name and type. No names or coordinates."""
    if not isinstance(value, list):
        return {"type": type(value).__name__}
    records = [r for r in value[:200] if isinstance(r, dict)]
    fields: dict[str, dict] = {}
    for record in records:
        for key, item in record.items():
            # Unexpected keys could themselves be user text; never echo those.
            key = key if isinstance(key, str) and key.isascii() and key.isidentifier() and len(key) <= 40 else "<other>"
            if key not in fields and len(fields) >= 40:
                continue
            field = fields.setdefault(key, {"types": set(), "filled": 0})
            field["types"].add(_type_name(item))
            field["filled"] += item not in (None, "", [], {})
    return {
        "count": len(value),
        "ids": [r["id"] for r in records if type(r.get("id")) is int][:64],
        "fields": {k: {"types": sorted(f["types"]), "filled": f["filled"]} for k, f in fields.items()},
    }


def describe_path(value: object) -> dict:
    """Describe the reported path format without positions."""
    result = {"type": _type_name(value)}
    if isinstance(value, list):
        result["count"] = len(value)
        result["point_sizes"] = sorted({len(p) for p in value if isinstance(p, (list, dict))})[:10]
    return result


def inspect_map_payload(data: object) -> dict:
    """Return size and aggregate statistics without exposing geometry or raw bytes."""
    meta = summarize_current_map(data)
    sweep_map = data.get("mapData", data.get("sweepMap", data))
    raw, alphabet = decode_base64_map(sweep_map["map"].replace(" ", "+"))
    width, height = meta.get("width"), meta.get("height")
    pixels = width * height if type(width) is int and type(height) is int and 0 < width <= 8192 and 0 < height <= 8192 and width * height <= MAX_OUTPUT else None
    result = {
        "status": "ok",
        "mapId": meta["mapId"],
        "width": width,
        "height": height,
        "expected_grid_bytes_if_one_byte_per_pixel": pixels,
        "base64_text_length": len(sweep_map["map"]),
        "advertised_base64_len": meta.get("base64_len"),
        "advertised_lz4_len": meta.get("lz4_len"),
        "base64_alphabet": alphabet,
        "base64_decoded_bytes": len(raw),
        "pathId": sweep_map.get("pathId") if type(sweep_map.get("pathId")) is int else None,
        "pathSize": sweep_map.get("PathSize") if type(sweep_map.get("PathSize")) is int else None,
        "area_records": {k: describe_records(sweep_map.get(k)) for k in ("area", "autoAreaValue")},
        "path_record": describe_path(sweep_map.get("posArray")),
        "candidates": [],
    }
    if raw.startswith(b"\x04\x22\x4d\x18"):
        result["detected_container"] = "lz4_frame_magic"
        # A frame requires frame support and validation; do not misinterpret it as a block.
        return result
    result["detected_container"] = "unknown"
    if pixels is not None and len(raw) == pixels:
        result["candidates"].append({"format": "raw_bytes", **_profile(raw, pixels)})
    try:
        decoded = decode_lz4_block(raw)
    except ValueError:
        pass
    else:
        result["candidates"].append({"format": "lz4_raw_block", **_profile(decoded, pixels)})
        if len(decoded) == pixels:
            result["raster_room_ids"] = sorted(v for v in set(decoded) if 1 <= v <= 64)
    # Common optional little-endian uncompressed-size prefix. Try only with
    # a plausible explicit bounded size, verify exact length after decode.
    if len(raw) > 4:
        expected = int.from_bytes(raw[:4], "little")
        declared = meta.get("lz4_len")
        if 0 < expected <= MAX_OUTPUT and (expected == pixels or expected == declared):
            try:
                decoded = decode_lz4_block(raw[4:], expected)
            except ValueError:
                pass
            else:
                if len(decoded) == expected:
                    result["candidates"].append({"format": "lz4_size_prefixed_block", **_profile(decoded, pixels)})
    return result
