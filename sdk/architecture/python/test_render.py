"""Run with DREAM_TEST_WEBGL=1 to exercise an installed headless browser."""

import copy
import json
import os
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from dream import House
from dream_render import _cameras, render


class RendererTests(unittest.TestCase):
    def setUp(self):
        self.house = House.load("examples/tide.json")
        self.original = copy.deepcopy(self.house.data)
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name) / "images"

    def test_schedule(self):
        cameras = list(_cameras(None, [[2], [1, 1]], True))
        self.assertEqual([c["angle"] for c in cameras[:4]], [45, 135, 225, 315])
        self.assertEqual([(c["floor"], c["view"]) for c in cameras[4:]],
                         [(1,"floor"), (1,"top"), (2,"floor"), (2,"top")])

    def test_input_checks(self):
        req = self.house.render_request()
        with self.assertRaises(ValueError):
            render(req, self.out, width=4100)
        with self.assertRaises(ValueError):
            render(dict(req, format="dream/1"), self.out)
        for args in [dict(view="top", floor=-1), dict(view="room", floor=1, roomIndex=-1),
                     dict(zoom=0), dict(angle=float("inf")), dict(view="../bad")]:
            with self.assertRaises(ValueError):
                list(_cameras(dict(req["camera"], **args), [[1]], False))
        req["plan"]["levels"] = []
        with self.assertRaises(ValueError):
            render(req, self.out)
        self.assertFalse(self.out.exists())
        self.house.floors[0].rooms[0].add(25)
        with self.assertRaises(ValueError):
            self.house.render(output=self.out)

    def test_snapshot_and_files(self):
        def capture(data, cameras, width, height, staging):
            from dream_render import _filename
            self.assertEqual(data["project"]["version"], 20)
            for counts, level in zip(data["counts"], data["project"]["levels"]):
                self.assertEqual(sum(counts), len(level["items"]))
                for row in level["items"]:
                    self.assertTrue(data["models"][str(row[0])]["mesh"])
            for c in cameras:
                (staging / _filename(c)).write_bytes(b"mock")

        with patch("dream_render._capture", capture):
            batch = self.house.render(output=self.out)
            self.assertEqual(len(batch), 8)
            first = batch[0]
            first.write_bytes(b"keep")
            single = self.house.render(angle=45, output=self.out)
            self.assertNotEqual(first, single[0])
            self.assertEqual(first.read_bytes(), b"keep")
            r = self.house.floors[1].rooms[0]
            paths = render(r.render_request(angle=-90), self.out)
            self.assertEqual(paths[0].name, "F02-room-00-270deg.png")
            self.assertEqual(self.house.data, self.original)

    def test_assets(self):
        lib = json.loads(Path("renderer/models.json").read_text("utf8"))
        cat = json.loads(Path("catalog.json").read_text("utf8"))["furniture"]
        self.assertEqual(set(lib), set(cat))
        for k, m in lib.items():
            self.assertTrue(m["mesh"])
            self.assertEqual({v["key"] for v in m["variants"]} | {"original"},
                             {v["key"] for v in cat[k]["variants"]})

    @unittest.skipUnless(os.environ.get("DREAM_TEST_WEBGL") == "1", "set DREAM_TEST_WEBGL=1")
    def test_png(self):
        opts = dict(output=self.out, width=640, height=480)
        paths = self.house.render(**opts)
        paths += self.house.floors[0].rooms[0].render(angle=90, zoom=1.2, **opts)
        self.assertEqual(len(set(p.read_bytes() for p in paths)), 9)
        for p in paths:
            data = p.read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II", data[16:24]), (640,480))
            self.assertGreater(len(data), 5000)
        self.assertEqual(self.house.data, self.original)


if __name__ == "__main__":
    unittest.main()
