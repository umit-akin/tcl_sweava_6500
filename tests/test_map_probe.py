"""Run synthetic data through the map probe and the HA service stub."""
import asyncio
import base64
import json
import struct
import sys
import time
import types
import unittest
from types import SimpleNamespace
from test_carvis_offline import (
    ROOT, functions, Coordinator, Vacuum, TclApiError, TclAuthError,
    ServiceValidationError
)

pkg = types.ModuleType("carvis_probe_tests")
pkg.__path__ = [str(ROOT)]
sys.modules[pkg.__name__] = pkg
from carvis_probe_tests.map_probe import decode_lz4_block, decode_base64_map, inspect_map_payload

RAW_BLOCK = b"\x4bABCD\x04\x00\x50ABCDE"
DECODED = (b"ABCD" * 5)[:19] + b"ABCDE"


def response(blob):
    return {"mapData": {
        "mapId": 37, "width": 4, "height": 6,
        "map": base64.b64encode(blob).decode(),
        "lz4_len": len(blob), "base64_len": len(base64.b64encode(blob)),
        "SN": "never expose this identifier",
        "chargeHandlePos": [123, 456],
        "area": [{"secret": "never expose this area"}],
        "pathId": 7, "PathSize": 100,
    }}


class DecoderTests(unittest.TestCase):
    def test_lz4_overlap(self):
        self.assertEqual(decode_lz4_block(RAW_BLOCK), DECODED)
        self.assertEqual(len(DECODED), 24)

    def test_literal_extension(self):
        self.assertEqual(decode_lz4_block(b"\xf0\x09" + DECODED), DECODED)

    def test_invalid_and_output_limit(self):
        for value in (b"", b"\xf0", b"\x40abc", b"\x00\x00\x00", b"\x00\x01\x00", b"\x10a\x01"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                decode_lz4_block(value)
        with self.assertRaises(ValueError):
            decode_lz4_block(RAW_BLOCK, 10)
        with self.assertRaises(ValueError):
            decode_base64_map("invalid!")

    def test_base64_alphabets(self):
        self.assertEqual(decode_base64_map("-_8"), (b"\xfb\xff", "urlsafe"))
        self.assertEqual(decode_base64_map("+/8="), (b"\xfb\xff", "standard"))

    def test_variants(self):
        for payload, kind in (
            (bytes(range(24)), "raw_bytes"),
            (RAW_BLOCK, "lz4_raw_block"),
            (struct.pack("<I", 24) + RAW_BLOCK, "lz4_size_prefixed_block"),
        ):
            with self.subTest(kind=kind):
                r = inspect_map_payload(response(payload))
                match = next(c for c in r["candidates"] if c["format"] == kind)
                self.assertEqual(match["decoded_bytes"], 24)
                self.assertTrue(match["matches_width_times_height"])
                self.assertEqual(sum(c["count"] for c in match["top_byte_counts"]), 24)
                output = json.dumps(r)
                for forbidden in ("never expose", "chargeHandlePos", '"map":', response(payload)["mapData"]["map"]):
                    self.assertNotIn(forbidden, output)

    def test_frame_and_unknown(self):
        d = inspect_map_payload(response(b"\x04\x22\x4d\x18" + b"x" * 12))
        self.assertEqual(d["detected_container"], "lz4_frame_magic")
        self.assertFalse(d["candidates"])
        d = inspect_map_payload(response(b"\xff" * 12))
        self.assertFalse(d["candidates"])


class ServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_service_is_read_only(self):
        for name, fn in functions(
            "coordinator.py", "SweevaCoordinator",
            ["map_probe_diagnostics", "async_inspect_map"],
            dict(inspect_map_payload=inspect_map_payload, TclApiError=TclApiError,
                 TclAuthError=TclAuthError, time=time)
        ).items():
            setattr(Coordinator, name, property(fn) if name == "map_probe_diagnostics" else fn)
        c = Coordinator()
        c._map_probe_lock = asyncio.Lock()
        c._map_probe = {"status": "not_read"}
        async def executor(function, *args):
            return function(*args)
        c.hass = SimpleNamespace(async_add_executor_job=executor)
        c.cloud.map_reply = response(RAW_BLOCK)
        vac = Vacuum(c)
        await vac.async_send_command("carvis_map_probe")
        self.assertEqual(c.map_probe_diagnostics["status"], "ok")
        self.assertEqual(len(c.cloud.rest_calls), 1)
        self.assertFalse(c.cloud._iot.calls)
        with self.assertRaises(ServiceValidationError):
            await vac.async_send_command("carvis_map_probe", {"value": 1})
        self.assertEqual(len(c.cloud.rest_calls), 1)
        c.cloud.map_reply = TclApiError("unavailable")
        await vac.async_send_command("carvis_map_probe")
        self.assertEqual(c.map_probe_diagnostics["status"], "unavailable")
        self.assertFalse(c.cloud._iot.calls)


if __name__ == "__main__":
    unittest.main()
