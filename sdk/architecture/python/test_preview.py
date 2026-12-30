"""Offline regression tests for the V0.27 interfaces."""

import copy
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from dream import House, InspectionError, SpaceError, catalog
from example import build


def home():
    h = House("风与月")
    r = h.add_floor().room("书房", 0, 0, 6, 5)
    r.door(3, 5).window(3, 0)
    return h, r


class PreviewTests(unittest.TestCase):
    def test_all_models(self):
        h, r = home()
        for m in catalog.search():
            self.assertTrue(m.direction_role)
            obj = r.add(m)
            if m.front is None:
                self.assertIsNone(obj.facing)
                with self.assertRaises(ValueError):
                    obj.face("west")
            else:
                for target, deg in zip(["north", "east", "south", "west"], [180, 90, 0, 270]):
                    self.assertAlmostEqual(obj.face(target).facing, deg)
            obj.discard()
        self.assertFalse(h.pending_items())

    def test_direction_and_reanchor(self):
        h, r = home()
        book = r.add(25).against("north", gap=0.17, fraction=0.4).face("south")
        self.assertEqual(book.angle, -90)
        self.assertAlmostEqual(book.distance_to("north"), 0.17)
        self.assertAlmostEqual(book.x, 2.4)
        desk = r.add(26, 4, 3).face("west")
        chair = r.add(27, 2, 3).face(desk)
        self.assertAlmostEqual(chair.facing, 90)
        self.assertAlmostEqual(desk.facing, 270)
        sofa = r.add(0, 2, 2)
        table = r.add(1).in_front_of(sofa)
        self.assertGreater(table.x, sofa.x)
        self.assertEqual(table.z, sofa.z)

    def test_pending_no_phantom(self):
        h, r = home()
        orig = copy.deepcopy(h.data)
        obj = r.add(25)
        self.assertTrue(obj.pending)
        self.assertIsNone(obj.x)
        self.assertEqual(obj.collisions(), [])
        self.assertEqual(orig, h.data)
        self.assertEqual(r.free_area(), 30)
        self.assertEqual(r.find_space(11).x, 3)
        self.assertEqual(h.inspect().issues[0]["code"], "PENDING")
        with TemporaryDirectory() as td:
            p = Path(td) / "check.json"
            with self.assertRaises(InspectionError):
                h.export(p)
            with self.assertRaises(ValueError):
                h.save_draft(p)
            self.assertFalse(p.exists())
        obj.center().move_to(2, 2)
        self.assertFalse(obj.pending)
        self.assertEqual(len(r.items), 1)
        self.assertTrue(h.inspect().ready)
        r.add(2).avoid()
        self.assertEqual(len(r.items), 2)

    def test_shortage(self):
        h = House("小间")
        r = h.add_floor().room("餐厅", 0, 0, 2, 5)
        before = copy.deepcopy(h.data)
        report = r.explain_space(7)
        self.assertAlmostEqual(report["attempts"][0]["shortX"], 1.5074)
        self.assertIsNone(r.find_space(7))
        self.assertEqual(r.last_space_report, report)
        with self.assertRaises(SpaceError) as caught:
            r.place(7)
        self.assertEqual(caught.exception.report, report)
        self.assertEqual(before, h.data)
        obj = r.add(7).move_to(*report["suggestion"]["position"])
        self.assertEqual(obj.angle, 90)
        self.assertFalse(obj.collisions())

    def test_height_and_gap(self):
        h, r = home()
        low = h.add_floor(2.5).room("二楼", 0, 0, 5, 5)
        self.assertAlmostEqual(low.explain_space(25)["heightShort"], 0.042)
        r.add(10, 3, 2.5)
        report = r.explain_space(11, gap=4)
        self.assertEqual(report["suggestion"]["change"], "gap")
        self.assertIn("rooms[0].items[0]", report["blockers"][0])
        self.assertTrue(r.find_space(11, gap=report["suggestion"]["gap"]))

    def test_visual_review(self):
        h, r = home()
        a = r.add(25).against("north").face("north")
        self.assertTrue(h.inspect().ready)
        self.assertEqual(set(h.visual_checks()[0]["tags"]), {"朝墙", "遮窗"})
        a.face("south")
        self.assertEqual(h.visual_checks()[0]["tags"], ["遮窗"])
        a.face("east").against("west")
        self.assertFalse(h.visual_checks())
        r.add(11, 3, 3)
        r.add(11, 3, 3)
        self.assertIn("重叠", h.visual_checks()[0]["tags"])

    def test_safe_svg(self):
        h, r = home()
        h.data["name"] = "</title><script>x</script>"
        r.data["name"] = "A&B"
        r.add(10, 2, 3)
        r.add(11, 2, 3)
        r.add(2)
        before = copy.deepcopy(h.data)
        with TemporaryDirectory() as td:
            p = Path(td) / "a.svg"
            self.assertEqual(h.preview_2d(p), [p])
            doc = ET.parse(p)
            self.assertFalse(doc.findall(".//{*}script"))
            s = p.read_text("utf8")
            self.assertIn("待定位 1 件", s)
            self.assertIn("重叠", s)
            self.assertIn("A&amp;B", s)
            with self.assertRaises(FileExistsError):
                h.preview_2d(p)
            with self.assertRaises(ValueError):
                h.preview_2d(p, floor=0, overwrite=True)
        self.assertEqual(h.data, before)

    def test_split(self):
        h = build()
        self.assertEqual(h.visual_checks(), [])
        with TemporaryDirectory() as td:
            p = Path(td) / "preview.svg"
            a, b = h.preview_2d(p)
            self.assertEqual(a.name, "preview-1F.svg")
            self.assertIn("上↑", a.read_text("utf8"))
            self.assertIn("下↓", b.read_text("utf8"))
            self.assertEqual(h.preview_2d(p, floor=2), [p])
            self.assertEqual(b.read_bytes(), p.read_bytes())
            for f in [a, b]:
                ET.parse(f)

    def test_render_request(self):
        h, r = home()
        a = h.render_request()
        self.assertEqual(a["format"], "dream-render/1")
        self.assertEqual(a["camera"]["view"], "exterior")
        self.assertEqual(h.render_request(floor=1)["camera"]["view"], "floor")
        req = r.render(renderer=lambda q: q, angle=-90, zoom=1.5)
        self.assertEqual(
            req["camera"], dict(view="room", floor=1, roomIndex=0, angle=270, zoom=1.5)
        )
        self.assertEqual(req["plan"], h.data)
        self.assertEqual(json.loads(json.dumps(req)), req)
        req["plan"]["levels"].clear()
        self.assertTrue(h.data["levels"])
        self.assertEqual(h.render_request(view="top", floor=1)["camera"]["angle"], 0)
        with self.assertRaises(ValueError):
            h.render_request(view="top")
        with self.assertRaises(ValueError):
            h.render_request(floor=0)
        with self.assertRaises(ValueError):
            h.render_request(room=home()[1])
        with self.assertRaises(ValueError):
            h.render_request(zoom=0)
        with self.assertRaises(ValueError):
            h.render_request(view="exterior", floor=1)


if __name__ == "__main__":
    unittest.main()
