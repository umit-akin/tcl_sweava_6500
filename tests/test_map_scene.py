"""Vector outlines, reported path handling, run tracking and the card subscription."""
import ast
import asyncio
import json
import logging
import re
import sys
import time
import types
import unittest
from unittest import mock
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from test_carvis_offline import Coordinator, functions, ROOT, TclApiError, TclAuthError
from test_map_image import payload
from carvis_probe_tests.map_probe import inspect_map_payload
from carvis_probe_tests.map_scene import build_scene, load_map, merge_track, place_track, read_track, room_layout
from carvis_probe_tests import map_scene

INFO = {"width": 80, "height": 100, "x_min": -2.0, "y_min": -3.0, "resolution": 0.05}


def area(path):
    """Net area of the outline: outer loops and holes have opposite directions."""
    total = 0
    for loop in re.findall(r"M([^Z]*)Z", path):
        points = [tuple(map(float, p.split())) for p in loop.split("L")]
        total += sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(points, points[1:] + points[:1])) / 2
    return total


def track(points, path_id=5, map_id=37):
    return read_track({"mapId": map_id, "pathId": path_id, "posArray": points})


class SceneTests(unittest.TestCase):
    def test_outline_hole_and_crop(self):
        w, h = 40, 30
        grid = bytearray([127])*(w*h)
        for y in range(5, 25):
            for x in range(10, 30): grid[y*w+x] = 1
        for y in range(10, 15):
            for x in range(15, 20): grid[y*w+x] = 0
        scene = build_scene(payload(bytes(grid), w, h))
        self.assertEqual(scene["view"], [5, 0, 30, 30])
        self.assertEqual(scene["rooms"][0]["d"].count("M"), 2)
        # Every corner loses 1/8 pixel to the midpoint contour; inner corners gain it.
        self.assertAlmostEqual(area(scene["rooms"][0]["d"]), 375)
        self.assertAlmostEqual(area(scene["walls"]), 24.5)
        self.assertLess(scene["rooms"][0]["d"].count("L"), 20)

    def test_touching_corners_stay_separate(self):
        grid = bytes([1, 127, 127, 1])
        self.assertEqual(build_scene(payload(grid*4, 4, 4))["rooms"][0]["d"].count("Z"), 2)
        self.assertEqual(build_scene(payload(grid + bytes([127]*12), 2, 8))["rooms"][0]["d"].count("Z"), 2)

    def test_thin_diagonal_wall_is_one_piece(self):
        for mirrored in (False, True):
            grid = bytearray([127])*900
            for i in range(4, 26): grid[i*30 + (29-i if mirrored else i)] = 0
            walls = build_scene(payload(bytes(grid), 30, 30))["walls"]
            self.assertEqual(walls.count("Z"), 1)
            self.assertAlmostEqual(area(walls), 21.5)

    def test_very_long_outline_is_simplified_in_pieces(self):
        w = h = 400
        grid = bytearray([127])*(w*h)
        for y in range(1, h-1):
            for x in range(1, w-1):
                if x % 3 or y == 1: grid[y*w+x] = 1
        with mock.patch.object(map_scene, "_simplify", wraps=map_scene._simplify) as simplify:
            scene = build_scene(payload(bytes(grid), w, h))
        self.assertLessEqual(max(len(call.args[0]) for call in simplify.call_args_list), 129)
        self.assertEqual(scene["rooms"][0]["d"].count("Z"), 1)

    def test_layout_is_in_world_units(self):
        # 4 x 6 raster, 5 cm pixels, origin at (-2, -3) m; row 0 of the source is the bottom.
        grid = bytes([1]*8 + [2]*16)
        self.assertEqual(room_layout(payload(grid, 4, 6)),
                         {1: {"x": -1.9, "y": -2.95, "area": 0.02}, 2: {"x": -1.9, "y": -2.8, "area": 0.04}})

    def test_empty_map_and_dock_direction(self):
        with self.assertRaises(ValueError):
            build_scene(payload(bytes([127]*24), 4, 6))
        w, h = 80, 100
        grid = bytearray([0])*(w*h)
        for y in range(h):
            for x in range(40, w): grid[y*w+x] = 2
        dock = build_scene(payload(bytes(grid), w, h, chargeHandleState="find", chargeHandlePos=[-50, -500]))["dock"]
        self.assertEqual((dock["x"], dock["y"], dock["rotation"]), (39.0, 50.0, 270))


class PathTests(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(track(None)["status"], "empty")
        self.assertEqual(track([])["status"], "empty")
        for bad in ("x", [1, 2], [[1]], [["1", "2"]], [[1, 2], None], [[True, 1]], [[float("nan"), 1]]):
            with self.subTest(bad=bad):
                self.assertEqual(track(bad)["status"], "unsupported_format")
        self.assertEqual(track([[1, 2, 9]])["points"], [(1, 2)])

    def test_place(self):
        placed = place_track(track([[-1000, -1000], [-1000, -1000], [0, 0]]), INFO)
        self.assertEqual(placed, {"status": "ok", "points": [[20, 60], [40, 40]]})
        self.assertEqual(place_track(track([[-1000, -1000], [900000, 0]]), INFO)["status"], "outside_map")

    def test_merge(self):
        a, b, c, d = [0, 0], [1, 0], [2, 0], [3, 0]
        old = track([a, b, c])
        self.assertEqual(len(merge_track(old, track([a, b, c, d]))["points"]), 4)
        self.assertEqual(merge_track(old, track([b, c, d]))["points"], [(0, 0), (1, 0), (2, 0), (3, 0)])
        self.assertIs(merge_track(old, track([b, c])), old)
        self.assertEqual(merge_track(old, track([d]))["points"], [(3, 0)])
        self.assertEqual(merge_track(old, track([c, d], path_id=6))["points"], [(2, 0), (3, 0)])
        self.assertEqual(merge_track(track([a, b], None), track([b, c], None))["points"], [(1, 0), (2, 0)])

    def test_merge_gives_up_on_endless_candidates(self):
        a, b, c, d, e = ([i, 0] for i in range(5))
        for repeats, expected in ((10, 24), (300, 4)):
            old = track([a, b]*repeats + [a, c, d])
            self.assertEqual(len(merge_track(old, track([a, c, d, e]))["points"]), expected)

    def test_unchanged_map_is_not_redrawn(self):
        data = payload(bytes([1])*8000, 80, 100, pathId=5, posArray=[[-1000, -1000]])
        first = load_map(data, None, None)
        data["mapData"]["posArray"].append([-900, -1000])
        second = load_map(data, first["drawn"], first["track"])
        self.assertTrue(first["changed"] and not second["changed"])
        self.assertNotIn("scene", second)
        self.assertEqual(second["path"]["points"], [[20, 60], [22, 60]])

    def test_new_plan_can_wait_while_the_path_continues(self):
        grid = bytearray([1])*8000
        first = load_map(payload(bytes(grid), 80, 100), None, None)
        grid[5] = 0
        data = payload(bytes(grid), 80, 100, posArray=[[-1000, -1000]])
        waiting = load_map(data, first["drawn"], None, True)
        self.assertFalse(waiting["changed"])
        self.assertEqual(waiting["path"]["points"], [[20, 60]])
        self.assertTrue(load_map(data, first["drawn"], None)["changed"])
        # Another coordinate frame cannot wait: the path would be drawn in the wrong place.
        moved = {**data, "mapData": {**data["mapData"], "x_min": -2.5}}
        self.assertTrue(load_map(moved, first["drawn"], None, True)["changed"])

    def test_probe_describes_path_without_positions(self):
        result = inspect_map_payload(payload(bytes([1])*24, 4, 6, posArray=[[-12345, 54321], [7, 8]]))
        self.assertEqual(result["path_record"], {"type": "list<list<int>>", "count": 2, "point_sizes": [2]})
        self.assertNotIn("12345", json.dumps(result))


class SessionError(TclApiError):
    pass


class OldUpdateFailed(Exception):
    """Home Assistant before 2025.12: no retry_after."""


def tracker(sleep, plan_interval=0):
    """Coordinator with the real tracking code; its clock only moves when a test moves it."""
    clock = SimpleNamespace(now=10_000.0, time=lambda: clock.now, monotonic=lambda: clock.now)
    names = ["_robot_moving", "_ensure_tracking", "_async_track_path", "_async_track_once", "_async_load_map",
             "_notify_map_listeners", "async_add_map_listener", "map_scene_message", "_async_update_data",
             "_scan_interval_s"]
    for name, fn in functions("coordinator.py", "SweevaCoordinator", names, dict(
            asyncio=SimpleNamespace(sleep=sleep), load_map=load_map, TclApiError=TclApiError, TclAuthError=TclAuthError,
            TRACK_INTERVAL=10, TRACK_MAX_INTERVAL=300, TRACK_IDLE_READS=6, TRACK_IDLE_INTERVAL=60, FINAL_READ_ATTEMPTS=3,
            STATE_MAX_AGE=600, LOGIN_RETRY_AFTER=3600, SESSION_RETRY_AFTER=300, THINGS_INTERVAL=600, RUN_LOG_INTERVAL=3600,
            TclSessionError=SessionError, UpdateFailed=OldUpdateFailed, _session_failure=OldUpdateFailed,
            ConfigEntryAuthFailed=RuntimeError, SweevaSnapshot=SimpleNamespace,
            RobotState=SimpleNamespace(from_shadow=lambda shadow: shadow),
            PLAN_INTERVAL=plan_interval, DOMAIN="tcl_sweeva", datetime=datetime, timezone=timezone,
            time=clock, _LOGGER=logging.getLogger(), Callable=object, CALLBACK_TYPE=object)).items():
        setattr(Coordinator, name, property(fn) if name == "map_scene_message" else fn)
    c = Coordinator()
    c.clock, c._state_at, c._track_after, c._session_retry_at = clock, clock.now, 0.0, 0.0
    c._last_run_log = c._last_things = clock.now
    c.update_interval = timedelta(seconds=30)
    c.robot = SimpleNamespace(device_id="DEV", online=True)
    c._shutdown_requested = False
    c._map_render_lock, c._map_visual = asyncio.Lock(), {"status": "not_read"}
    c._map_session, c._map_drawn, c._map_scene, c._map_track, c._track_task = "s", None, None, None, None
    c._map_drawn_at, c._map_read_at, c._map_layout = 0.0, None, {}
    c._map_path, c._map_listeners, c.map_png = {"status": "not_read", "points": []}, set(), None
    async def executor(fn, *args): return fn(*args)
    c.hass = SimpleNamespace(async_add_executor_job=executor)
    c.started, c.messages = [], []
    c.config_entry = SimpleNamespace(async_create_background_task=lambda hass, coro, name:
                                     c.started.append(coro) or SimpleNamespace(done=lambda: False))
    c._state = SimpleNamespace(activity="docked")
    c.remove = c.async_add_map_listener(lambda: c.messages.append(c.map_scene_message))
    return c


def answer(c, replies):
    async def current(_):
        reply = replies.pop(0)
        if isinstance(reply, Exception): raise reply
        return reply
    c.cloud.async_get_current_map = current


def path_reply(count=1, first=1):
    points = [[-1000 + 100*i, -1000] for i in range(count)]
    return payload(bytes([first]) + bytes([1])*7999, 80, 100, pathId=5, posArray=points)


class TrackingTests(unittest.IsolatedAsyncioTestCase):
    async def test_run_is_followed_and_stops(self):
        sleeps = []
        async def sleep(seconds):
            sleeps.append(seconds)
            if len(sleeps) == 4: c._state.activity = "docked"
        c = tracker(sleep)
        c._ensure_tracking()
        self.assertFalse(c.started)
        c._state.activity = "cleaning"
        c._ensure_tracking(); c._ensure_tracking()
        self.assertEqual(len(c.started), 1)
        good = path_reply()
        replies = [good, TclApiError("x"), TclApiError("x"), good, good]
        answer(c, replies)
        await c.started[0]
        self.assertEqual(sleeps, [10, 20, 40, 10])  # backs off, then recovers
        self.assertFalse(replies)  # one final read after the run ended
        self.assertEqual([m["live"] for m in c.messages], [True, True, False, False])
        self.assertTrue(all(m["scene"] and m["path"]["status"] == "ok" for m in c.messages))
        self.assertEqual(c.events.count("selection"), 1)  # entity state changes only with the floor plan
        self.assertFalse(c.cloud._iot.calls)
        c.remove()
        self.assertFalse(c._map_listeners)

    async def test_failed_final_read_still_ends_the_run(self):
        async def sleep(seconds): c._state.activity = "docked"
        c = tracker(sleep)
        c._state.activity = "cleaning"
        c._ensure_tracking()
        replies = [path_reply()] + [TclApiError("x")]*3 + ["never read"]
        answer(c, replies)
        await c.started[0]
        self.assertEqual(replies, ["never read"])
        self.assertEqual([m["live"] for m in c.messages], [True, False])

    async def test_end_during_an_outage_is_reported_at_once(self):
        sleeps = []
        async def sleep(seconds):
            sleeps.append(seconds)
            if len(sleeps) == 6: await self.update(c, "docked")
        c = tracker(sleep)
        await self.update(c, "cleaning")
        self.assertEqual([m["live"] for m in c.messages], [True])
        answer(c, [TclApiError("x")]*8 + [path_reply()])
        await c.started[0]
        self.assertEqual(sleeps, [20, 40, 80, 160, 300, 300, 20, 40])
        self.assertEqual([m["live"] for m in c.messages], [True, False, False, False])

    async def test_refused_password_pauses_reads(self):
        async def sleep(seconds): self.fail("no further read expected")
        c = tracker(sleep)
        await self.update(c, "cleaning")
        answer(c, [TclAuthError("x")])
        with self.assertLogs(level="WARNING"):
            await c.started[0]
        c._track_task = None
        await self.update(c, "cleaning")
        self.assertEqual(len(c.started), 1)
        c.clock.now += 3601
        await self.update(c, "cleaning")
        self.assertEqual(len(c.started), 2)
        c.started[1].close()

    async def test_old_robot_state_is_not_followed(self):
        async def sleep(seconds): c.clock.now += 300
        c = tracker(sleep)
        await self.update(c, "cleaning")
        replies = [path_reply(), path_reply(), path_reply(), "never read"]
        answer(c, replies)
        await c.started[0]
        self.assertEqual(replies, ["never read"])
        self.assertFalse(c.messages[-1]["live"])

    async def test_offline_robot_is_reported_at_once(self):
        async def sleep(seconds): pass
        c = tracker(sleep)
        await self.update(c, "cleaning")
        async def refresh(now): c.robot.online = False
        c._async_refresh_robot = refresh
        c.clock.now += 601
        c._state_at = c.clock.now
        c._last_run_log = c.clock.now
        await c._async_update_data()
        self.assertEqual([m["live"] for m in c.messages], [True, False])
        c.started[0].close()

    async def test_long_poll_interval_keeps_tracking(self):
        async def sleep(seconds): pass
        c = tracker(sleep)
        await self.update(c, "cleaning")
        c.started[0].close()
        c.clock.now += 900
        self.assertFalse(c._robot_moving())
        c.update_interval = timedelta(seconds=900)
        self.assertTrue(c._robot_moving())

    async def test_session_wait_without_retry_after(self):
        async def sleep(seconds): pass
        c = tracker(sleep)
        calls = []
        async def shadow(_):
            calls.append(1)
            raise SessionError("x")
        c.cloud.async_get_shadow = shadow
        for step, expected in ((0, 1), (299, 1), (2, 2)):
            c.clock.now += step
            with self.assertRaises(OldUpdateFailed):
                await c._async_update_data()
            self.assertEqual(len(calls), expected)

    async def update(self, c, activity):
        """One normal poll of the robot."""
        async def shadow(_): return SimpleNamespace(activity=activity, brush_status=None, brush_status_ts=None)
        async def nothing(): pass
        c.cloud.async_get_shadow = shadow
        c._last_things = c._last_run_log = c.clock.now  # only the state read is of interest
        c.history = SimpleNamespace(on_brush_status=lambda *a: None, on_state=lambda *a: False)
        c._async_save_if_changed = nothing
        await c._async_update_data()

    async def test_offline_or_unloaded_robot_is_not_followed(self):
        async def sleep(seconds): c.robot.online = False
        c = tracker(sleep)
        c._state.activity = "cleaning"
        c._shutdown_requested = True
        c._ensure_tracking()
        self.assertFalse(c.started)
        c._shutdown_requested, c.robot.online = False, False
        c._ensure_tracking()
        self.assertFalse(c.started)
        c.robot.online = True
        c._ensure_tracking()
        replies = [path_reply(), path_reply(), "never read"]
        answer(c, replies)
        await c.started[0]
        self.assertEqual(replies, ["never read"])
        self.assertFalse(c.messages[-1]["live"])

    async def test_unchanged_answers_slow_down(self):
        sleeps = []
        async def sleep(seconds):
            sleeps.append(seconds)
            if len(sleeps) == 9: c._state.activity = "docked"
        c = tracker(sleep)
        c._state.activity = "cleaning"
        c._ensure_tracking()
        answer(c, [path_reply()]*8 + [path_reply(2), path_reply(2)])
        await c.started[0]
        self.assertEqual(sleeps, [10]*6 + [60]*2 + [10])

    async def test_plan_is_redrawn_rarely_and_at_the_end(self):
        async def sleep(seconds):
            if len(c.messages) == 2: c._state.activity = "docked"
        c = tracker(sleep, plan_interval=10**9)
        c._map_drawn_at = -10**9
        c._state.activity = "cleaning"
        c._ensure_tracking()
        answer(c, [path_reply(1), path_reply(2, 0), path_reply(3, 0)])
        await c.started[0]
        keys = [m["key"] for m in c.messages]
        self.assertEqual(keys[0], keys[1])
        self.assertNotEqual(keys[1], keys[2])
        self.assertEqual([len(m["path"]["points"]) for m in c.messages[:3]], [1, 2, 3])

    async def test_background_read_does_not_hold_the_command_lock(self):
        async def sleep(seconds): pass
        c = tracker(sleep)
        release, reading = asyncio.Event(), asyncio.Event()
        async def current(_):
            reading.set()
            await release.wait()
            return path_reply()
        c.cloud.async_get_current_map = current
        task = asyncio.create_task(c._async_track_once(final=False))
        await reading.wait()
        self.assertFalse(c._map_lock.locked())  # start and return-to-dock need this lock
        release.set()
        self.assertTrue(await task)


class SessionTests(unittest.TestCase):
    def test_retry_hint_works_on_old_and_new_home_assistant(self):
        tree = ast.parse((ROOT/"coordinator.py").read_text(encoding="utf-8"))
        tree.body = [n for n in tree.body if getattr(n, "name", "") == "_session_failure"]
        class Old(Exception):
            pass
        class New(Exception):
            def __init__(self, message, retry_after=None):
                super().__init__(message)
                self.retry_after = retry_after
        for failure, expected in ((Old, None), (New, 300)):
            space = {"UpdateFailed": failure, "SESSION_RETRY_AFTER": 300}
            exec(compile(tree, "coordinator.py", "exec"), space)
            result = space["_session_failure"](ValueError("x"))
            self.assertIsInstance(result, failure)
            self.assertEqual(getattr(result, "retry_after", None), expected)


class WebsocketTests(unittest.TestCase):
    def test_subscription_and_permissions(self):
        tree = ast.parse((ROOT/"websocket.py").read_text(encoding="utf-8"))
        tree.body = [n for n in tree.body if not isinstance(n, (ast.Import, ast.ImportFrom))]
        registry = {"vacuum.x": SimpleNamespace(platform="tcl_sweeva", unique_id="DEV_vacuum"),
                    "vacuum.other": SimpleNamespace(platform="other", unique_id="DEV_vacuum")}
        api = SimpleNamespace(websocket_command=lambda schema: lambda fn: fn, ERR_UNAUTHORIZED="unauthorized",
                              ERR_NOT_FOUND="not_found", event_message=lambda i, event: {"id": i, "event": event})
        space = dict(websocket_api=api, callback=lambda f: f, HomeAssistant=object, Any=object, DOMAIN="tcl_sweeva", POLICY_READ="read",
                     vol=SimpleNamespace(Required=lambda k: k), er=SimpleNamespace(async_get=lambda h: SimpleNamespace(async_get=registry.get)))
        code = compile(tree, "websocket.py", "exec", flags=__import__("__future__").annotations.compiler_flag)
        exec(code, space)
        listeners = []
        def message(key, scene, points):
            return {"key": key, "scene": scene, "live": True, "path": {"status": "ok", "points": points}}
        robot = SimpleNamespace(map_scene_message=message("a", 1, [[0, 0]]),
                                async_add_map_listener=lambda f: listeners.append(f) or "remove")
        entry = SimpleNamespace(runtime_data=SimpleNamespace(coordinators={"DEV": robot}))
        hass = SimpleNamespace(config_entries=SimpleNamespace(async_loaded_entries=lambda d: [entry]))

        def call(entity, allowed=True):
            log = []
            connection = SimpleNamespace(
                user=SimpleNamespace(permissions=SimpleNamespace(check_entity=lambda e, p: allowed)), subscriptions={},
                send_error=lambda i, code, text: log.append(code), send_result=lambda i: log.append("ok"),
                send_message=lambda m: log.append(m["event"]))
            space["ws_subscribe_map"](hass, connection, {"id": 1, "entity_id": entity})
            return log, connection.subscriptions
        self.assertEqual(call("vacuum.x", False), (["unauthorized"], {}))
        self.assertEqual(call("vacuum.other"), (["not_found"], {}))
        self.assertEqual(call("vacuum.missing"), (["not_found"], {}))
        self.assertFalse(listeners)
        log, subscriptions = call("vacuum.x")
        self.assertEqual(subscriptions, {1: "remove"})
        self.assertEqual(len(listeners), 1)
        self.assertEqual(log.pop(0), "ok")
        # Later updates carry only what is new.
        for key, scene, points in (("a", 1, [[0, 0], [1, 0]]), ("b", 2, [[0, 0], [1, 0]]), ("b", 2, [[5, 5]]), (None, None, []), ("b", 2, [])):
            robot.map_scene_message = message(key, scene, points)
            listeners[0]()
        self.assertEqual([(m["key"], m.get("scene", "-"), m["path"]["from"], m["path"]["points"]) for m in log], [
            ("a", 1, 0, [[0, 0]]), ("a", "-", 1, [[1, 0]]), ("b", 2, 2, []), ("b", "-", 0, [[5, 5]]), (None, None, 0, []), ("b", 2, 0, [])])


if __name__ == "__main__":
    unittest.main()
