"""Offline regression coverage for advisory checks, setup and file policies."""

import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from dream import House
from dream_render import _filename
import setup_render


def codes(house, floor=None):
    return {row["code"] for row in house.visual_checks(floor)}


def cabin():
    h = House("原稿")
    room = h.add_floor().room("厨房", 0, 0, 6, 6)
    room.door(0, 3)
    return h, room


class Review(unittest.TestCase):
    def test_double_interior(self):
        h = House("共墙")
        floor = h.add_floor()
        a = floor.room("甲", 0, 0, 4, 5)
        b = floor.room("乙", 4, 0, 4, 5)
        b.door(4, 2.5, "passage")
        self.assertTrue(h.inspect().ready)
        before = copy.deepcopy(h.data)
        self.assertEqual(codes(h), {"NO_ENTRANCE"})
        with TemporaryDirectory() as td:
            path = Path(td) / "out.json"
            h.export(path)
            self.assertEqual(json.loads(path.read_text("utf8")), before)
        self.assertEqual(before, h.data)
        a.door(0, 2)
        self.assertEqual(h.visual_checks(), [])

    def test_diagonal(self):
        h = House("斜墙")
        floor = h.add_floor()
        a = floor.room("左", points=[(0, 0), (6, 0), (0, 6)])
        floor.room("右", points=[(6, 0), (6, 6), (0, 6)])
        a.door(3, 3, "passage")
        self.assertEqual(codes(h), {"NO_ENTRANCE"})
        a.door(2, 0)
        self.assertEqual(codes(h), set())

    def test_window_not_door(self):
        h, a = cabin()
        a.window(6, 3, "small")
        h.floors[0].room("隔壁", 6, 0, 4, 6)
        self.assertEqual(codes(h), {"ISOLATED_ROOM"})
        self.assertEqual(h.visual_checks()[0]["room"], "隔壁")

    def test_disconnected_cluster_and_two_entries(self):
        h, a = cabin()
        b = h.floors[0].room("乙", 6, 0, 5, 6)
        h.floors[0].room("丙", 11, 0, 4, 6)
        b.door(11, 3)
        self.assertEqual(codes(h), {"UNREACHABLE_ROOM"})
        self.assertEqual({e["room"] for e in h.visual_checks()}, {"乙", "丙"})
        b.door(8, 0)
        self.assertEqual(codes(h), set())

    def test_void_not_stair(self):
        h, a = cabin()
        upstairs = h.add_floor()
        upstairs.room("上", 0, 0, 6, 6).door(6, 3)
        upstairs.void(3, 3, 1.5, 1.5)
        self.assertEqual(codes(h, 1), set())
        self.assertEqual(codes(h, 2), {"NO_STAIR", "ISOLATED_ROOM"})
        upstairs.data["links"].clear()
        upstairs.stair(3, 3)
        self.assertEqual(codes(h), set())

    def test_diagnostics(self):
        h, a = cabin()
        a.window(0, 0, "small")
        checks = h.visual_checks()
        self.assertEqual(checks[0]["code"], "WINDOW")
        self.assertIn("windows[0]", checks[0]["path"])
        self.assertTrue(checks[0]["hint"])
        self.assertEqual(checks[0]["severity"], "error")
        self.assertNotIn("NO_ENTRANCE", codes(h))
        h, a = cabin()
        h.floors[0].room("交叠", 5, 2, 4, 4)
        self.assertIn("ROOM_OVERLAP", codes(h))
        with self.assertRaises(ValueError):
            h.visual_checks(0)

    def test_broken_outline_and_unknown_model(self):
        h, r = cabin()
        r.data["rect"][2] = -2
        self.assertIn("OUTLINE", codes(h))
        h, r = cabin()
        r.add(8, 3, 3).row[0] = -999
        self.assertIn("UNKNOWN_ITEM", codes(h))
        self.assertIn("FORMAT", codes(House("空")))

    def test_front_and_rugs(self):
        for model in (8, 17, 123, 29):
            with self.subTest(model=model):
                h, r = cabin()
                cabinet = r.add(model).against("east").face("east")
                self.assertIn("FRONT_SPACE", codes(h))
                cabinet.face("west")
                self.assertNotIn("FRONT_SPACE", codes(h))
        h, r = cabin()
        r.add(8, 3, 2)
        r.add(160, 3, 2.7)
        self.assertNotIn("FRONT_SPACE", codes(h))

    def test_obstacle_and_scale(self):
        h, r = cabin()
        fridge = r.add(8, 3, 2, scale=[1, 1, 1.5])
        other = r.add(11, 3, 3.1)
        checks = h.visual_checks()
        problem = next(row for row in checks if row["code"] == "FRONT_SPACE")
        self.assertEqual(problem["blockers"], [other.model.name])
        self.assertIn("操作受阻", problem["tags"])
        self.assertEqual(fridge.facing, 0)
        other.move_to(4.5, 3.1)
        self.assertNotIn("FRONT_SPACE", codes(h))

    def test_fixed_and_history(self):
        h, r = cabin()

        def render(data, cameras, width, height, staging):
            for c in cameras:
                (staging / _filename(c)).write_bytes(str(width).encode())

        with TemporaryDirectory() as td, patch("dream_render._capture", render):
            opts = dict(output=td, angle=90)
            p = r.render(**opts)[0]
            copy2 = r.render(**opts)[0]
            self.assertNotEqual(p, copy2)
            self.assertEqual(r.render(**opts, width=600, overwrite=True), [p])
            self.assertEqual(p.read_bytes(), b"600")
            self.assertEqual(copy2.read_bytes(), b"1280")
            with patch("dream_render._capture", side_effect=RuntimeError("stop")):
                with self.assertRaises(RuntimeError):
                    r.render(**opts, width=400, overwrite=True)
            self.assertEqual(p.read_bytes(), b"600")
            self.assertEqual(
                h.render(output=td, overwrite=True), h.render(output=td, overwrite=True)
            )

    def test_setup_guards(self):
        with TemporaryDirectory() as td:
            env = Path(td) / "missing"
            with self.assertRaisesRegex(ValueError, "找不到"):
                setup_render.setup(env, check=True)
            self.assertFalse(env.exists())
            env.mkdir()
            (env / "keep").write_text("saved")
            with self.assertRaisesRegex(ValueError, "非空"):
                setup_render.setup(env)
            self.assertEqual((env / "keep").read_text(), "saved")


if __name__ == "__main__":
    unittest.main()
