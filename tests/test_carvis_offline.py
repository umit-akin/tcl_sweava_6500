"""Offline model, service payload and coordinator tests; no network or HA needed."""
import ast
import asyncio
import json
import logging
import random
import sys
import time
import types
from pathlib import Path
from typing import Any
from types import SimpleNamespace
from contextlib import nullcontext
import runpy

ROOT = Path(__file__).resolve().parent.parent / "custom_components/tcl_sweeva"
map_funcs = runpy.run_path(str(ROOT/"map_data.py"))
summarize_current_map = map_funcs["summarize_current_map"]
valid_map_id = map_funcs["valid_map_id"]


def functions(filename, classname, names, namespace):
    module = ast.parse((ROOT/filename).read_text())
    source = next(n for n in module.body if isinstance(n, ast.ClassDef) and n.name == classname)
    nodes = [n for n in source.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in names]
    assert {n.name for n in nodes} == set(names)
    for n in nodes:
        n.decorator_list = []
    exec(compile(ast.Module(body=nodes,type_ignores=[]),filename,'exec'),namespace)
    return {name:namespace[name] for name in names}


class TclApiError(Exception): pass
class TclAuthError(Exception): pass
class _Expired(Exception): pass
class HomeAssistantError(Exception): pass
class ServiceValidationError(Exception): pass
class ClientError(Exception):
    def __init__(self,code):
        self.response={"Error":{"Code":code}}

class IoT:
    def __init__(self): self.calls=[]
    def publish(self, **kwargs): self.calls.append(kwargs)
class Cloud:
    def __init__(self):
        self._iot=IoT()
        self.map_reply=None
        self.rest_calls=[]
        self.token_checks=0
        self.read_started=None
        self.read_gate=None
    async def _ensure_tokens(self):
        self.token_checks+=1
    async def _rest(self,*args,**kwargs):
        self.rest_calls.append((args,kwargs))
        assert args==("GET","device_url","/v3/thing/current-map/get")
        assert kwargs=={"params":{"device_id":"DEV"}}
        if self.read_gate is not None:
            self.read_started.set()
            await self.read_gate.wait()
        if isinstance(self.map_reply,Exception):raise self.map_reply
        return self.map_reply
    async def _call(self, op): await op()
    async def _iot_call(self, fn, *args): fn(self._iot,*args)

for name,fn in functions("api.py","TclCloud",["async_charge_switch","async_sweep_service","async_get_current_map"],dict(
    Any=Any,TclApiError=TclApiError,ClientError=ClientError,_Expired=_Expired,_parsing=nullcontext,
    random=random,time=time,json=json,_LOGGER=logging.getLogger()
)).items():setattr(Cloud,name,fn)

class Coordinator:
    def __init__(self, cloud_type=0):
        self.clean_plan={"mode":"auto","mapId":None,"regionIds":[],"point":None,"cleanTimes":1}
        self.clean_revision=0
        self.cloud=Cloud()
        self.robot=SimpleNamespace(cloud_type=cloud_type,product_key='PK',device_id='DEV')
        self.data=SimpleNamespace(state=SimpleNamespace(map_id=None,suction=2,mopping=0,mopping_mode=1,current_status=3))
        self.events=[]
        self._map_lock=asyncio.Lock()
        self._map_info={}
        self._map_status="not_read"
        self._map_error=None
        self._map_checked_at=None
        self._last_map_command=None
    def _schedule_command_refresh(self):self.events.append("refresh")
    def async_update_listeners(self):self.events.append("selection")
    async def async_command(self,cmd): self.events.append(cmd)

for name,fn in functions("coordinator.py","SweevaCoordinator",[
    "set_clean_plan","async_resolve_map","async_refresh_current_map","record_map_command","map_diagnostics","async_start_selected","async_sweep_service","async_charge_test"
],dict(CLEAN_MODES=("auto","room","zone","point"),MAX_MAP_ID=2147483647,TclApiError=TclApiError,TclAuthError=TclAuthError,
       HomeAssistantError=HomeAssistantError,ServiceValidationError=ServiceValidationError,
       time=time,_LOGGER=logging.getLogger(),valid_map_id=valid_map_id,summarize_current_map=summarize_current_map)).items():setattr(Coordinator,name,property(fn) if name=="map_diagnostics" else fn)

class Vacuum:
    def __init__(self,coordinator):
        self.coordinator=coordinator; self._stopped=False; self._resume_revision=None; self._active_map_id=None; self._motion_generation=0
    def async_write_ha_state(self): pass
for name,fn in functions("vacuum.py","SweevaVacuum",["_current_control_map","async_start","async_pause","async_stop","async_return_to_base","async_send_command","async_locate"],dict(ServiceValidationError=ServiceValidationError,valid_map_id=valid_map_id)).items():setattr(Vacuum,name,fn)

def last_packet(c, service, values, map_id=1):
    call=c.cloud._iot.calls[-1]; payload=json.loads(call['payload'])
    assert call['topic']=='sys/PK/DEV/thing/service/invoke' and call["qos"]==1 and call["retain"] is False
    assert payload['version']=='1'
    assert payload['payload']['serviceId']==service
    assert payload['payload']['inputParams']=={'msgId':f"android_{payload['timestamp']}",'mapId':map_id,**values},payload
    assert payload['msgId'].startswith('android_')

async def main():
    c=Coordinator();vac=Vacuum(c)
    await vac.async_locate()
    assert c.events[-1]=={"findRobot":1}
    for params in ({"findRobot":1},{"cleanMode":True}):
        try:await vac.async_send_command("carvis_test",params)
        except ServiceValidationError:pass
        else:raise AssertionError("Invalid debug parameters accepted")
    await vac.async_return_to_base()
    last_packet(c,"chargeSwitch",{"value":1})
    await vac.async_start()
    last_packet(c,"houseClean",{"cleanMode":0})
    c.set_clean_plan("room")
    try: await vac.async_start()
    except ServiceValidationError: pass
    else: raise AssertionError("missing room IDs")
    assert len(c.cloud._iot.calls)==2
    c.set_clean_plan("room",{"regionIds":[101,102],"cleanTimes":2})
    assert len(c.cloud._iot.calls)==2
    await vac.async_start()
    last_packet(c,"regionClean",{"cleanMode":2,"regionArray":[101,102],"cleanTimes":2})
    c.set_clean_plan("zone",{"regionIds":[42],"mapId":3})
    await vac.async_start()
    last_packet(c,"regionClean",{"cleanMode":1,"regionArray":[42],"cleanTimes":1},3)
    c.set_clean_plan("point",{"point":[-321,432]})
    await vac.async_start()
    last_packet(c,"pointClean",{"cleanMode":3,"point":[-321,432],"fanMode":2,"mopping":0,"moppingMode":1})
    # Paused clean vs a newly started job.
    c.data.state.current_status=1
    await vac.async_pause()
    last_packet(c,"cleanSwitch",{"value":0})
    c.data.state.current_status=2
    await vac.async_start()
    last_packet(c,"pointClean",{"cleanMode":3,"point":[-321,432],"fanMode":2,"mopping":0,"moppingMode":1})
    c.set_clean_plan("auto")
    await vac.async_start()
    last_packet(c,"houseClean",{"cleanMode":0})
    await vac.async_pause()
    last_packet(c,"cleanSwitch",{"value":0})
    await vac.async_start()
    last_packet(c,"cleanSwitch",{"value":1})
    await vac.async_stop()
    last_packet(c,"cleanSwitch",{"value":2})
    await vac.async_start()
    last_packet(c,"houseClean",{"cleanMode":0})
    c.data.state.current_status=6
    await vac.async_pause()
    last_packet(c,"chargeSwitch",{"value":0})
    await vac.async_return_to_base()
    last_packet(c,"chargeSwitch",{"value":1})
    for mode,value in [("bogus",{}),("room",{"regionIds":[True]}),("room",{"regionIds":[3,3]}),("point",{"point":[1]}),("auto",{"mapId":True})]:
        try:c.set_clean_plan(mode,value)
        except ServiceValidationError:pass
        else:raise AssertionError((mode,value))
    c=Coordinator(1)
    try:await c.async_start_selected()
    except HomeAssistantError:pass
    else:raise AssertionError("EMQ must not publish")
    assert not c.cloud._iot.calls

async def map_tests():
    c=Coordinator();vac=Vacuum(c)
    c.cloud.map_reply={"mapData":{"mapId":37,"mapID":1,"map":"A"*64,
        "chargeHandlePos":[-231,42,999],"chargeHandlePhi":90,"width":80,"height":100,
        "resolution":0.05,"area":[{},{}],"autoAreaValue":[{}],"SN":"sensitive-serial"}}
    await vac.async_send_command("carvis_map_read")
    assert not c.cloud._iot.calls
    d=c.map_diagnostics
    assert d["mapId"]==37 and d["mapID"]==1 and d["chargeHandlePos"]==[-231,42]
    assert d["area_count"]==2 and d["map_length"]==64 and d["map_length"]!=len(d)
    assert "map" not in d and "SN" not in d and "area" not in d
    c.data.state.map_id=1  # stale shadow must not take priority over active API map
    await vac.async_return_to_base()
    last_packet(c,"chargeSwitch",{"value":1},37)
    assert c.map_diagnostics["last_command"]["source"]=="current_map"
    c.data.state.current_status=6
    count=len(c.cloud.rest_calls)
    await vac.async_pause()
    last_packet(c,"chargeSwitch",{"value":0},37)
    assert len(c.cloud.rest_calls)==count  # immediate pause/stop, no map GET
    c.data.state.current_status=3
    c.set_clean_plan("auto")
    await vac.async_start()
    last_packet(c,"houseClean",{"cleanMode":0},37)
    c.set_clean_plan("room",{"mapId":1,"regionIds":[12]})
    count=len(c.cloud._iot.calls)
    try:await vac.async_start()
    except ServiceValidationError:pass
    else:raise AssertionError("mismatched target map")
    assert len(c.cloud._iot.calls)==count
    c.set_clean_plan("room",{"mapId":37,"regionIds":[12]})
    await vac.async_start()
    last_packet(c,"regionClean",{"cleanMode":2,"regionArray":[12],"cleanTimes":1},37)
    # Test map override is preserved, while ordinary dock ignores that draft.
    await vac.async_send_command("carvis_charge_test",{"mapId":1})
    last_packet(c,"chargeSwitch",{"value":1},1)
    assert c.map_diagnostics["last_command"]["source"]=="manual_test"
    await vac.async_return_to_base()
    last_packet(c,"chargeSwitch",{"value":1},37)
    # Alternate wrapper, fresh ID, optional endpoint rejection, reported fallback.
    c.cloud.map_reply={"sweepMap":{"mapId":8,"map":"B"*16}}
    await vac.async_return_to_base()
    last_packet(c,"chargeSwitch",{"value":1},8)
    c.cloud.map_reply=_Expired()
    await vac.async_return_to_base()
    last_packet(c,"chargeSwitch",{"value":1},1)
    assert c.map_diagnostics["status"]=="unavailable"
    assert c.map_diagnostics["last_command"]["source"]=="reported"
    assert "mapId" not in c.map_diagnostics
    c.data.state.map_id=None
    await vac.async_return_to_base()
    last_packet(c,"chargeSwitch",{"value":1},1)
    assert c.map_diagnostics["last_command"]["source"]=="v11_fallback"
    # An active map requires its real mapId and nonempty map, as in the APK.
    for bad in (None,{"mapData":{"mapID":37,"map":"a"*64}},
        {"mapData":{"mapId":37,"map":"x"}},{"mapData":{"mapId":True,"map":"x"*64}}):
        try:summarize_current_map(bad)
        except ValueError:pass
        else:raise AssertionError("invalid map accepted")
    # A stop during the optional map GET cancels a pending return command.
    c.cloud.map_reply={"mapData":{"mapId":4,"map":"C"*32}}
    c.cloud.read_started=asyncio.Event();c.cloud.read_gate=asyncio.Event()
    task=asyncio.create_task(vac.async_return_to_base())
    await c.cloud.read_started.wait()
    await vac.async_stop()
    count=len(c.cloud._iot.calls)
    c.cloud.read_gate.set()
    try:await task
    except ServiceValidationError:pass
    else:raise AssertionError("pending return not canceled")
    assert len(c.cloud._iot.calls)==count
    assert c.cloud.token_checks==len(c.cloud.rest_calls)


def models_test():
    pkg=types.ModuleType("carvis_test_models")
    pkg.__path__=[]
    sys.modules[pkg.__name__]=pkg
    for name in ("const","models"):
        path=ROOT/(name+".py")
        module=types.ModuleType(pkg.__name__+"."+name)
        sys.modules[module.__name__]=module
        exec(compile(path.read_text(),str(path),"exec"),module.__dict__)
    model=sys.modules[pkg.__name__+".models"]
    for status,expected in [(0,"idle"),(1,"cleaning"),(2,"paused"),(3,"docked"),(4,"error"),(5,"idle"),(6,"returning"),(7,"paused"),(8,"docked"),(9,"idle"),(10,"idle"),(11,"docked")]:
        state=model.RobotState.from_shadow({"state":{"reported":{"currentStatus":status,"pauseSwitch":1}}})
        assert state.activity==expected,(status,state.activity)
    state=model.RobotState.from_shadow({"state":{"reported":{"chooseRegion":[1,2],"choosePoint":[3,4]}}})
    assert state.choose_region==[1,2] and state.choose_point==[3,4]


if __name__ == "__main__":
    asyncio.run(main())
    asyncio.run(map_tests())
    models_test()
    print("V12 offline tests passed: V11 behavior, APK map GET, mapId and dock metadata, fallback, manual override, map mismatch, and cancellation.")
