"""Offline regression tests. No files are written outside a temporary directory."""

import copy
import json
import math
from pathlib import Path
import tempfile
import unittest

from dream import House, InspectionError, catalog
from example import build

ROOT = Path(__file__).resolve().parent


def base(size=6):
    h = House("自检")
    r = h.add_floor().room("起居", 0, 0, size, size)
    return h, r


class TestKit(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(catalog.search()), 87)
        m = catalog.get("双列高书柜")
        self.assertIn(m, catalog.search("复古", category="书房"))
        self.assertEqual(m.id, 25)
        self.assertIn("sage", catalog.get(100).variants)

    def test_reject_bad_input(self):
        h, r = base()
        for func in [
            lambda: r.add(999),
            lambda: r.add(25, variant="sage"),
            lambda: r.add(25, scale=0),
            lambda: r.add(11, x=2),
            lambda: r.wallpaper("paint", 100),
            lambda: h.add_floor(3.11),
            lambda: r.floor.stair(1, 2),
            lambda: r.add(2, angle=math.inf),
        ]:
            with self.assertRaises(ValueError):
                func()
        self.assertEqual(len(r.items), 0)
        self.assertEqual(len(h.floors), 1)

    def test_position(self):
        h, r = base()
        a = r.add(25, angle=90, scale=[1, 1, 0.8]).against("north", 0.2).center()
        self.assertAlmostEqual(a.bounds()[2] - a.bounds()[0], 3.0232 * 0.8)
        self.assertAlmostEqual(a.distance_to("north"), 0.2)
        b = r.add(11).right_of(a, 0.22).align(a, "north")
        self.assertAlmostEqual(b.distance_to(a), 0.22)
        self.assertAlmostEqual(a.bounds()[1], b.bounds()[1])
        a.move_to(3, 3, 90)
        b.in_front_of(a, 0.27, facing=90)
        self.assertAlmostEqual(b.distance_to(a), 0.27)
        self.assertGreater(b.x, a.x)

    def test_distribution(self):
        h, r = base()
        objects = [r.add(i) for i in [11, 10, 2]]
        r.distribute(objects, axis="z", gap=0.31)
        for a, b in zip(objects, objects[1:]):
            self.assertAlmostEqual(a.distance_to(b), 0.31)
            self.assertAlmostEqual(a.x, 3)

    def test_free_area(self):
        h, r = base()
        a = r.add(11, 3, 3)
        r.add(11, 3, 3)
        r.add(160, 3, 3)
        self.assertAlmostEqual(r.free_area(), 36 - a.size[0] * a.size[2], places=6)

    def test_no_silent_changes(self):
        h, r = base()
        r.door(3, 6)
        a = r.add(10, 3, 3)
        b = r.add(11, 3, 3)
        snapshot = copy.deepcopy(h.data)
        p = r.find_space(b)
        self.assertEqual(h.data, snapshot)
        self.assertTrue(b.collisions())
        b.avoid()
        self.assertEqual((b.x, b.z, b.angle), p)
        self.assertEqual(a.row, snapshot["levels"][0]["rooms"][0]["items"][0])
        self.assertFalse(b.collisions())
        self.assertTrue(h.inspect().ready)

    def test_too_small(self):
        h, r = base(1.5)
        before = copy.deepcopy(h.data)
        self.assertIsNone(r.find_space(109, angles=[0, 90]))
        with self.assertRaises(ValueError):
            r.place(109)
        self.assertEqual(before, h.data)
        a = r.add(109)
        before = copy.deepcopy(a.row)
        with self.assertRaises(ValueError):
            a.avoid()
        self.assertEqual(before, a.row)

    def test_explicit_angle_search(self):
        h = House("长屋")
        r = h.add_floor().room("餐厨", 0, 0, 2, 6)
        self.assertIsNone(r.find_space(7))
        self.assertEqual(r.place(7, angles=[0, 90]).angle, 90)

    def test_floor_height(self):
        h, r = base()
        low = h.add_floor(2.5).room("阁楼", 0, 0, 5, 5)
        self.assertIsNone(low.find_space(25))

    def test_concave(self):
        h = House("凹角")
        r = h.add_floor().room("L", points=[(0, 0), (6, 0), (6, 2), (2, 2), (2, 5), (0, 5)])
        r.door(1, 5)
        self.assertAlmostEqual(r.free_area(), 18)
        b = r.add(2, 4, 4)
        self.assertTrue(b.collisions())
        b.avoid()
        self.assertTrue(h.inspect().ready)

    def test_diagonal(self):
        h = House("斜墙")
        r = h.add_floor().room("斜角", points=[(0, 0), (6, 0), (6, 2), (2, 6), (0, 6)])
        r.door(1, 6).window(*r.on_wall(2), "small")
        a = r.add(2).against(2, 0.25)
        self.assertAlmostEqual(a.distance_to(2), 0.25)
        self.assertTrue(a.collisions(avoid_windows=True))
        a.avoid()
        self.assertFalse(a.collisions(avoid_windows=True))
        self.assertTrue(h.inspect().ready)

    def test_both_sides_of_door(self):
        h, r = base()
        r.door(6, 3, "passage")
        s = r.floor.room("另一间", 6, 0, 5, 6)
        lamp = s.add(2, 6.5, 3)
        self.assertIn("门口", lamp.collisions()[0])
        lamp.avoid()
        self.assertTrue(h.inspect().ready)

    def test_links(self):
        h, r = base()
        r.door(5, 6)
        s = h.add_floor().room("楼上", 0, 0, 6, 6).door(5, 6)
        s.floor.stair(2, 3)
        s.floor.void(4.5, 2, 1, 1)
        self.assertAlmostEqual(r.free_area(), 36 - 1.52 * 4.30)
        self.assertAlmostEqual(s.free_area(), 36 - 1.52 * 4.30 - 1.26**2)
        for room in [s, r]:
            lamp = room.add(2, 2, 3)
            self.assertIn("links[0]", lamp.collisions()[0])
            lamp.avoid()
        self.assertIsNotNone(r.find_space(2, near=(4.5, 2)))
        self.assertTrue(h.inspect().ready)

    def test_guarded_export(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "住宅.json"
            h, r = base()
            r.door(3, 6)
            h.export(f)
            old = f.read_bytes()
            with self.assertRaises(FileExistsError):
                h.export(f)
            r.add(10, -1, -1)
            with self.assertRaises(InspectionError) as err:
                h.export(f, overwrite=True)
            self.assertTrue(err.exception.report.issues)
            self.assertEqual(old, f.read_bytes())
            draft = h.save_draft(f.with_name("draft.json"))
            self.assertEqual(House.load(draft).data, h.data)

    def test_existing(self):
        for name in ["tea", "tide"]:
            f = ROOT / "examples" / (name + ".json")
            h = House.load(f)
            self.assertTrue(h.inspect().ready)
            self.assertEqual(h.data, json.loads(f.read_text("utf8")))
            a = h.floors[0].rooms[0].items[0]
            a.rotate(135).style("original")
            self.assertEqual(h.data["levels"][0]["rooms"][0]["items"][0][3:5], [135, "original"])

    def test_studio(self):
        h = build()
        report = h.inspect()
        self.assertTrue(report.ready, report.summary())
        self.assertEqual(report["stats"], dict(levels=2, rooms=7, items=33))


if __name__ == "__main__":
    unittest.main()
