"""Synthetic map payload, PNG and read-only service regression tests."""
import asyncio
import base64
import json
import struct
import time
import unittest
import zlib
from datetime import datetime, timezone
from types import SimpleNamespace
from test_map_probe import RAW_BLOCK, DECODED
from test_carvis_offline import Coordinator, Vacuum, functions, TclApiError, TclAuthError, ServiceValidationError
from carvis_probe_tests.map_scene import load_map
from carvis_probe_tests.map_image import decode_current_map, point_to_pixel, top_down_grid, render_current_map


def literal_lz4(grid):
    n=len(grid)
    if n<15:
        return bytes([n<<4])+grid
    n-=15
    return b"\xf0"+b"\xff"*(n//255)+bytes([n%255])+grid


def payload(grid, w, h, block=None, **fields):
    compressed=literal_lz4(grid) if block is None else block
    raw=base64.b64encode(compressed).decode()
    return {"mapData": {"mapId":37, "width":w, "height":h, "map":raw, "base64_len":len(raw),
        "lz4_len":len(compressed), "x_min":-2.0, "y_min":-3.0, "resolution":0.05,
        "SN":"secret serial", **fields}}


def read_png(png):
    """Validate CRCs, decode scanlines, unpack original palette indexes."""
    assert png[:8]==b"\x89PNG\r\n\x1a\n"
    i=8
    chunks={}
    while i<len(png):
        n=struct.unpack(">I",png[i:i+4])[0]
        tag=png[i+4:i+8]
        value=png[i+8:i+8+n]
        assert zlib.crc32(tag+value)&0xffffffff==struct.unpack(">I",png[i+8+n:i+12+n])[0]
        chunks[tag]=value
        i+=n+12
    w,h,depth,color,*_=struct.unpack(">IIBBBBB",chunks[b"IHDR"])
    assert depth==8 and color==3
    scan=zlib.decompress(chunks[b"IDAT"])
    assert len(scan)==h*(w+1) and all(scan[y*(w+1)]==0 for y in range(h))
    rows=[scan[y*(w+1)+1:(y+1)*(w+1)] for y in range(h)]
    assert chunks[b"tRNS"][127]==0
    return w,h,rows,chunks[b"PLTE"]


class MapImageTests(unittest.TestCase):
    def test_decode_real_block_semantics(self):
        data=payload(DECODED,4,6,RAW_BLOCK)
        self.assertEqual(decode_current_map(data)[2],DECODED)
        # A map exists in the alternative REST wrapper too.
        self.assertEqual(decode_current_map({"sweepMap":data["mapData"]})[2],DECODED)

    def test_space_repair(self):
        grid=bytes([251,255])*12
        data=payload(grid,4,6)
        self.assertIn("+",data["mapData"]["map"])
        data["mapData"]["map"]=data["mapData"]["map"].replace("+"," ")
        self.assertEqual(decode_current_map(data)[2],grid)

    def test_invalid_lengths(self):
        for key,v in (("width",5),("height",0),("base64_len",99),("lz4_len",99),("width",5000),("width",True)):
            data=payload(DECODED,4,6,RAW_BLOCK)
            data["mapData"][key]=v
            with self.subTest(key=key,v=v),self.assertRaises(ValueError):decode_current_map(data)
        data=payload(DECODED,4,6,block=b"\x00"*15)
        with self.assertRaises(ValueError):decode_current_map(data)

    def test_vertical_flip_and_values(self):
        bottom=bytes([0,1,127,255,64,65])
        top=bytes([2,3,4,5,126,128])
        png,meta=render_current_map(payload(bottom+top,6,2))
        w,h,rows,palette=read_png(png)
        self.assertEqual((w,h),(6,2))
        self.assertEqual(rows,[bytes([2,3,4,5,65,65]),bytes([0,1,127,65,64,65])])
        self.assertEqual([r["id"] for r in meta["rooms"]],[1,2,3,4,5,64])
        self.assertEqual(meta["dock"],"not_found")
        self.assertNotIn("secret serial",json.dumps(meta))
        for r in meta["rooms"]:
            self.assertEqual(r["color"],"#"+palette[r["id"]*3:r["id"]*3+3].hex())

    def test_coordinates_and_dock(self):
        w,h=80,100
        grid=bytes([1])*(w*h)
        point=[-1000,-1000]  # x=20, y=60
        data=payload(grid,w,h,chargeHandleState="find",chargeHandlePos=point)
        info,_,_=decode_current_map(data)
        self.assertEqual(point_to_pixel(info,point),(20,60))
        png,meta=render_current_map(data)
        _,_,rows,_=read_png(png)
        self.assertEqual(meta["dock"],"drawn")
        self.assertIn(rows[60][20],range(128,132))
        self.assertEqual(rows[0][0],1)
        data["mapData"]["chargeHandleState"]="lost"
        self.assertEqual(render_current_map(data)[1]["dock"],"not_found")
        data["mapData"].update(chargeHandleState="find",chargeHandlePos=[-999999,111111])
        self.assertEqual(render_current_map(data)[1]["dock"],"invalid_position")

    def test_synthetic_visual(self):
        # Artificial, non-user test floor plan with an asymmetric shape.
        w,h=180,180
        grid=bytearray([127])*(w*h)
        for x0,y0,x1,y1,rid in [(18,20,90,95,1),(90,20,155,69,2),(90,69,155,135,3),
                               (18,95,78,153,4),(78,95,90,153,5)]:
            for y in range(y0,y1):
                for x in range(x0,x1):
                    grid[y*w+x]=0 if x in (x0,x1-1) or y in (y0,y1-1) else rid
        png,meta=render_current_map(payload(grid,w,h,chargeHandleState="find",chargeHandlePos=[1000,1000]))
        self.assertEqual(meta["dock"],"drawn")
        self.assertEqual(len(meta["rooms"]),5)
        read_png(png)


class ImageServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_service_read_only_and_failure_clears_previous_image(self):
        for name,fn in functions("coordinator.py","SweevaCoordinator",["async_render_map","_async_load_map","_notify_map_listeners","map_visual_diagnostics"],
            dict(load_map=load_map,TclAuthError=TclAuthError,TclApiError=TclApiError,
                 match_room_names=lambda rows,layout:({},{}),
                 datetime=datetime,timezone=timezone,time=time)).items():
            setattr(Coordinator,name,property(fn) if name=="map_visual_diagnostics" else fn)
        c=Coordinator()
        c._map_render_lock=asyncio.Lock()
        c._map_visual={"status":"not_read"}
        c.room_names={}
        c._map_session="abc"
        c._map_drawn=c._map_scene=c._map_track=c._map_read_at=None
        c._map_layout,c._manual_reads={},0
        c._map_path={"status":"not_read","points":[]}
        notified=[]
        c._map_listeners={lambda:notified.append(1)}
        c.map_png=None
        c.map_image_updated_at=None
        async def executor(fn,*args):
            await asyncio.sleep(0)  # let requests overlap, as in Home Assistant
            return fn(*args)
        c.hass=SimpleNamespace(async_add_executor_job=executor)
        c.cloud.map_reply=payload(DECODED,4,6,RAW_BLOCK)
        vac=Vacuum(c)
        await vac.async_send_command("carvis_map_render")
        self.assertEqual(len(c.cloud.rest_calls),1)
        self.assertEqual(c.map_visual_diagnostics["status"],"ok")
        self.assertIsNotNone(c.map_image_updated_at)
        self.assertTrue(c.map_visual_diagnostics["scene"].startswith("abc-"))
        self.assertEqual(c._map_path["status"],"empty")
        self.assertEqual(len(notified),1)
        self.assertEqual(c.map_png[:8],b"\x89PNG\r\n\x1a\n")
        self.assertFalse(c.cloud._iot.calls)
        with self.assertRaises(ServiceValidationError):
            await vac.async_send_command("carvis_map_render",{"unknown":1})
        self.assertEqual(len(c.cloud.rest_calls),1)
        # A refresh during a background read waits for its turn; further presses share it.
        await c._map_render_lock.acquire()
        presses=[asyncio.create_task(vac.async_send_command("carvis_map_render")) for _ in range(3)]
        await asyncio.sleep(0)
        self.assertEqual(len(c.cloud.rest_calls),1)
        c._map_render_lock.release()
        await asyncio.gather(*presses)
        self.assertEqual(len(c.cloud.rest_calls),2)
        self.assertEqual(c.map_visual_diagnostics["status"],"ok")
        await asyncio.gather(*(vac.async_send_command("carvis_map_render") for _ in range(4)))
        self.assertEqual(len(c.cloud.rest_calls),3)  # presses at the same moment share one read
        c.cloud.map_reply=TclApiError("unavailable")
        await vac.async_send_command("carvis_map_render")
        self.assertIsNone(c.map_png)
        self.assertIsNone(c.map_image_updated_at)
        self.assertIsNone(c._map_scene)
        self.assertEqual(c.map_visual_diagnostics["status"],"unavailable")
        self.assertFalse(c.cloud._iot.calls)


if __name__=="__main__":
    unittest.main()
