"""Room names: validation, per-map storage, label points and area-record privacy."""
import asyncio
import json
import runpy
import unittest
from test_carvis_offline import Coordinator, Vacuum, functions, ROOT, ServiceValidationError
from test_map_image import payload
from carvis_probe_tests.map_image import render_current_map
from carvis_probe_tests.map_probe import inspect_map_payload

names_module = runpy.run_path(str(ROOT/"room_names.py"))
load_room_names, match_room_names, update_room_names = (
    names_module[n] for n in ("load_room_names", "match_room_names", "update_room_names"))

for _name, _fn in functions("coordinator.py", "SweevaCoordinator", ["async_set_room_names", "map_visual_diagnostics"],
        dict(ServiceValidationError=ServiceValidationError, match_room_names=match_room_names, update_room_names=update_room_names)).items():
    setattr(Coordinator, _name, property(_fn) if _name == "map_visual_diagnostics" else _fn)


def place(x, y=0.0, size=12.0):
    return {"x": x, "y": y, "area": size}


def row(name, *where):
    return {"name": name, **place(*where)}


class FakeStore:
    def __init__(self): self.saved, self.error = [], None
    async def async_save(self, data):
        if self.error: raise self.error
        self.saved.append(json.loads(json.dumps(data)))


def coordinator(ids=(1, 2, 3), map_id=37):
    c = Coordinator()
    c._rooms_store, c._rooms_lock, c.room_names = FakeStore(), asyncio.Lock(), {}
    c._map_visual = {"status": "ok", "mapId": map_id, "rooms": [{"id": i, "color": "#aabbcc"} for i in ids]}
    c._map_layout = {i: place(i * 5.0) for i in ids}
    return c


class NameTests(unittest.TestCase):
    def test_trim_clear_and_turkish(self):
        layout = {1: place(5), 2: place(10)}
        self.assertEqual(update_room_names({"1": row("Eski", 5)}, {"1": "", "2": "  Çocuk   odası "}, layout),
                         {"2": row("Çocuk odası", 10)})

    def test_names_follow_the_room_not_only_its_number(self):
        rows = {"1": row("Salon", 5), "2": row("Mutfak", 10), "3": row("Kiler", 15)}
        # Small drift is normal; 1 and 2 swapped numbers, 3 was merged into a much larger room.
        self.assertEqual(match_room_names(rows, {1: place(5.3, 0.2, 13.0), 2: place(10), 3: place(15)})[1], {})
        names, outdated = match_room_names(rows, {1: place(10), 2: place(5), 3: place(15, 0, 30)})
        self.assertEqual((names, outdated), ({}, {1: "Salon", 2: "Mutfak", 3: "Kiler"}))
        self.assertEqual(match_room_names(rows, {}), ({}, {}))

    def test_saving_drops_unconfirmed_and_keeps_missing_rooms(self):
        rows = {"1": row("Salon", 50), "2": row("Mutfak", 10), "8": row("Balkon", 2), "9": row("Kiler", 1)}
        self.assertEqual(update_room_names(rows, {"3": "kiler"}, {1: place(5), 2: place(10), 3: place(15)}),
                         {"2": row("Mutfak", 10), "8": row("Balkon", 2), "3": row("kiler", 15)})

    def test_rejected(self):
        layout = {1: place(5), 2: place(10)}
        for changes in ({}, None, [], {"0": "A"}, {"65": "A"}, {"x": "A"}, {"\u00b2": "A"}, {True: "A"}, {"3": "A"}, {"1": 5},
                        {"1": "x"*41}, {"1": "a\u0000b"}, {"1": "Salon", "2": "salon"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                update_room_names({}, changes, layout)
        with self.assertRaisesRegex(ValueError, "coordinates"):
            update_room_names({}, {"1": "Salon"}, {})

    def test_damaged_store(self):
        for bad in (None, [], {}, {"maps": []}):
            self.assertEqual(load_room_names(bad), {})
        stored = {"maps": {"37": {"1": row("Salon", 5), "2": "Eski biçim", "3": {"name": 4}}, "38": None}}
        self.assertEqual(load_room_names(stored), {"37": {"1": row("Salon", 5)}})
        self.assertEqual(match_room_names({"1": {"name": "Salon"}, "2": {"name": "A", "x": "5", "y": 0, "area": 1}},
                                          {1: place(5), 2: place(5)}), ({}, {1: "Salon", 2: "A"}))


class ServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_save_show_and_no_robot_command(self):
        c = coordinator(); vac = Vacuum(c)
        await vac.async_send_command("carvis_room_names", {"mapId": 37, "names": {"1": "Salon", "2": ""}})
        self.assertEqual(c._rooms_store.saved, [{"maps": {"37": {"1": row("Salon", 5.0)}}}])
        self.assertEqual([r.get("name") for r in c.map_visual_diagnostics["rooms"]], ["Salon", None, None])
        self.assertEqual(c.map_visual_diagnostics["rooms"][1]["center"], [10.0, 0.0])
        self.assertNotIn("name", c._map_visual["rooms"][0])
        self.assertFalse(c.cloud._iot.calls)
        self.assertFalse(c.cloud.rest_calls)
        # The robot renumbered the rooms: the name is offered for confirmation, not shown.
        c._map_layout = {1: place(10.0), 2: place(5.0), 3: place(15.0)}
        first = c.map_visual_diagnostics["rooms"][0]
        self.assertEqual((first.get("name"), first["old_name"]), (None, "Salon"))
        c._map_layout = {i: place(i * 5.0) for i in (1, 2, 3)}
        # Another map with the same room IDs must not inherit the names.
        c._map_visual = {**c._map_visual, "mapId": 38}
        self.assertNotIn("name", c.map_visual_diagnostics["rooms"][0])
        c._map_visual["mapId"] = 37
        await vac.async_send_command("carvis_room_names", {"mapId": 37, "names": {"1": ""}})
        self.assertEqual(c._rooms_store.saved[-1], {"maps": {}})

    async def test_rejected_and_failed_save_keep_names(self):
        c = coordinator(); vac = Vacuum(c)
        c.room_names = {"37": {"1": row("Salon", 5.0)}}
        for params in (None, {}, {"mapId": 37}, {"mapId": 38, "names": {"1": "A"}}, {"mapId": "37", "names": {"1": "A"}},
                       {"mapId": 37, "names": {"9": "A"}}, {"mapId": 37, "names": {"1": "A"}, "x": 1}):
            with self.subTest(params=params), self.assertRaises(ServiceValidationError):
                await vac.async_send_command("carvis_room_names", params)
        c._rooms_store.error = OSError("disk")
        with self.assertRaises(OSError):
            await vac.async_send_command("carvis_room_names", {"mapId": 37, "names": {"1": "Mutfak"}})
        c._map_visual = {"status": "not_read"}
        with self.assertRaises(ServiceValidationError):
            await vac.async_send_command("carvis_room_names", {"mapId": 37, "names": {"1": "A"}})
        self.assertEqual(c.room_names, {"37": {"1": row("Salon", 5.0)}})
        self.assertFalse(c._rooms_store.saved)


class MapTests(unittest.TestCase):
    def test_label_is_inside_l_shaped_room(self):
        w, h = 20, 20
        grid = bytearray([127])*(w*h)
        for y in range(h):
            for x in range(w):
                if x < 3 or y < 3: grid[y*w+x] = 7
        rooms = render_current_map(payload(bytes(grid), w, h))[1]["rooms"]
        x, y = rooms[0]["label"]
        px, py = int(x*w), h-1-int(y*h)  # source rows start at the bottom
        self.assertEqual(grid[py*w+px], 7)

    def test_label_orientation(self):
        # Room 1 is the bottom source row, so its label is low on the displayed image.
        grid = bytes([1]*4 + [2]*12)
        by_id = {r["id"]: r["label"] for r in render_current_map(payload(grid, 4, 4))[1]["rooms"]}
        self.assertEqual(by_id, {1: [0.5, 0.875], 2: [0.5, 0.375]})

    def test_area_records_hide_names_and_coordinates(self):
        area = [{"id": 1, "name": "Gizli oda", "vertexs": [[12345, 54321]], "Yatak odam": 1}, {"id": 2, "name": "", "vertexs": []}]
        result = inspect_map_payload(payload(bytes([1, 2]*12), 4, 6, autoAreaValue=area))
        record = result["area_records"]["autoAreaValue"]
        self.assertEqual((record["count"], record["ids"]), (2, [1, 2]))
        self.assertEqual(record["fields"]["name"], {"types": ["str"], "filled": 1})
        self.assertEqual(record["fields"]["vertexs"]["types"], ["list<>", "list<list<int>>"])
        self.assertEqual(result["raster_room_ids"], [1, 2])
        self.assertEqual(result["area_records"]["area"], {"type": "NoneType"})
        text = json.dumps(result, ensure_ascii=False)
        for secret in ("Gizli", "Yatak", "12345", "54321"):
            self.assertNotIn(secret, text)


if __name__ == "__main__":
    unittest.main()
