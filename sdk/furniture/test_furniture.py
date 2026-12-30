import json
import os
from pathlib import Path
import tempfile
import unittest

from examples import collection, PLACEMENTS
from furniture import Furniture, gallery, inspect_data, snapshots


def lamp():
    m = Furniture("月光蘑菇", "庭院灯", None)
    m.material("瓷", "#ddecce", "ceramic").material("灯罩", "#ea9a5c", "cloth")
    m.rod("瓷", (0, 0, 0), (0, 0.36, 0), 0.07, 0.03)
    m.ellipsoid("灯罩", (0.26, 0.16, 0.26), (0, 0.36, 0))
    return m


class Objects(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.t = Path(self.folder.name)

    def test_roundtrip(self):
        for i, m in enumerate(collection()):
            r = m.inspect()
            self.assertTrue(r["ok"])
            self.assertFalse(r["warnings"])
            f = m.export(self.t / f"{i}.json")
            obj = Furniture.load(f)
            self.assertEqual(r, obj.inspect())
            self.assertEqual(obj.data, json.loads(f.read_text("utf8")))
            with self.assertRaises(FileExistsError):
                obj.export(f)
            obj.export(f, overwrite=True)

    def test_shapes(self):
        parts = [p for m in collection() for p in m.data["parts"]]
        self.assertEqual(
            {p["shape"] for p in parts}, {"ellipsoid", "box", "tube", "lathe", "rod", "extrude"}
        )

    def test_props(self):
        m = lamp()
        self.assertEqual(m.inspect()["size"], [0.26, 0.44, 0.26])
        self.assertIsNone(m.data["front"])
        m.palette("清夜", {"瓷": "#194531"})
        m.repeat("灯罩", (0.35, 0, 0), count=4)
        self.assertTrue(m.inspect()["warnings"])
        self.assertEqual(len(m.data["parts"]), 5)

    def test_mirror(self):
        m = Furniture("一对", "摆件")
        m.add(lamp(), (0.4, 0, 0.2))
        for n in ("瓷", "灯罩"):
            m.repeat(n, mirror="x")
        self.assertEqual(m.inspect()["size"], [1.06, 0.44, 0.26])
        self.assertEqual(m.data["parts"][2]["center"], [-0.4, 0, 0.2])

    def test_reuse(self):
        a, b = lamp(), lamp()
        b.material("瓷", "#000000")
        with self.assertRaises(ValueError):
            a.add(b)
        a.add(b, (-1, 0, 0), "副灯")
        self.assertIn("副灯瓷", a.data["materials"])
        self.assertEqual(a.inspect()["parts"], 4)
        self.assertEqual(len(b.data["parts"]), 2)

    def test_rejection(self):
        for change in [
            dict(shape="eval"),
            dict(center=[0, float("nan"), 1]),
            dict(material="不存在"),
            dict(onload="bad"),
            dict(radius=-1),
            dict(start=(0, 0.36, 0)),
            dict(rotate=[0, None, 0]),
        ]:
            m = lamp()
            m.data["parts"][0].update(change)
            with self.assertRaises(ValueError):
                m.export(self.t / "bad.json")
        self.assertFalse((self.t / "bad.json").exists())

    def test_limits(self):
        for n in (None, [], {}, "shell", {"format": "dream/1"}):
            self.assertFalse(inspect_data(n)["ok"])
        m = lamp()
        m.data["parts"] *= 301
        self.assertFalse(m.inspect()["ok"])
        m = lamp()
        m.repeat("灯罩", (0, 0.001, 0), count=350)
        self.assertFalse(m.inspect()["ok"])
        m = lamp().palette("mist", {"missing": "#e7d299"})
        self.assertFalse(m.inspect()["ok"])

    def test_soft_roundtrip(self):
        import night

        for obj in [night.moon(), night.orchid(), night.tower()]:
            r = obj.inspect()
            self.assertTrue(r["ok"], r)
            self.assertFalse(r["warnings"])
            self.assertEqual(
                Furniture.load(obj.export(self.t / (obj.data["name"] + ".json"))).inspect(), r
            )
        new = night.orchid()
        self.assertEqual(
            sum(p["shape"] == "loft" and p["name"] == "叶片" for p in new.data["parts"]), 7
        )
        self.assertLess(
            new.inspect()["parts"],
            Furniture.load(Path(__file__).parent / "before/orchid.json").inspect()["parts"],
        )

    def test_bounds_and_mirror(self):
        obj = Furniture("软垫").material("布", "#abcd12", "cloth")
        obj.puff("布", [(0, 0), (-0.2, 0.3), (0, 0.6)], [(0, 0), (0.2, 0.3), (0, 0.6)], 0.1)
        self.assertEqual(obj.inspect()["size"], [0.4, 0.6, 0.1])
        self.assertEqual(obj.inspect()["triangles"], 80)
        obj.repeat("布", (0.6, 0, 0), mirror="x")
        self.assertEqual(obj.inspect()["size"], [1.0, 0.6, 0.1])
        obj.data["parts"][0]["rotate"] = (0, 90, 0)
        self.assertEqual(obj.inspect()["size"], [0.85, 0.6, 0.4])

    def test_blades(self):
        a = Furniture("叶子").material("绿", "#494949")
        a.leaf("绿", [(0, 0, 0), (0, 0.2, 0)], 0.1, 0.004)
        self.assertEqual(a.inspect()["size"], [0.1, 0.2, 0.004])
        a.petal("绿", [(0, 0, 0), (0, 0.06, 0.03), (0, 0.11, 0.09)], 0.04, cup=0.007, twist=-25)
        self.assertTrue(a.inspect()["ok"])
        for args in [
            dict(steps=100),
            dict(cup=float("nan")),
            dict(axis=(0, 1, 0)),
            dict(thickness=-1),
        ]:
            with self.assertRaises(ValueError):
                a.leaf("绿", [(0, 0, 0), (0, 0.2, 0)], 0.05, **args)
        with self.assertRaises(ValueError):
            a.puff("绿", [(0, 0), (-0.1, 0.2), (0, 0.3)], [(0, 0), (0.1, 0.2), (0, 1)], 0.1)

    def test_bad_ring(self):
        import copy

        obj = lamp().petal("瓷", [(0, 0, 0), (0, 0.2, 0)], 0.1)
        for bad in [
            dict(sides=1e8),
            dict(rings=[]),
            dict(rings=[None]),
            dict(rings=[[(0, 1, 0), (0, 1, 0), (0, 1, 0), 0]]),
            dict(rings=obj.data["parts"][-1]["rings"] * 10),
        ]:
            data = copy.deepcopy(obj.data)
            data["parts"][-1].update(bad)
            self.assertFalse(inspect_data(data)["ok"])
        obj.data["parts"] = [obj.data["parts"][-1]] * 550
        self.assertFalse(obj.inspect()["ok"])

    def test_review(self):
        from review import review

        orig = lamp()
        other = orig.export(self.t / "data.json")
        (html,) = review([orig, other], self.t, labels=["</script>UNSAFE", "新版"])
        self.assertNotIn("UNSAFE", html.read_text("utf8"))
        with self.assertRaises(FileExistsError):
            review([orig], self.t)
        for items, kwargs in [
            ([], {}),
            ([orig] * 4, {}),
            ([orig], dict(labels=[])),
            ([orig], dict(palette="红")),
        ]:
            with self.assertRaises(ValueError):
                review(items, self.t, **kwargs)

    @unittest.skipUnless(os.getenv("DREAM_TEST_WEBGL") == "1", "optional browser")
    def test_review_webgl(self):
        import night
        from review import review

        files = review(
            [Path(__file__).parent / "before/moon-pillow.json", night.moon()], self.t, png=True
        )
        self.assertGreater(files[1].stat().st_size, 50000)

    def test_payload(self):
        m = lamp()
        m.data["name"] = "</script><script>BAD_REQUEST</script>"
        html = m.preview(self.t / "preview.html").read_text("utf8")
        self.assertIn("V0.30.2</span>", html)
        self.assertNotIn("BAD_REQUEST", html)
        self.assertNotIn("__DATA__", html)
        self.assertNotIn("/*VIEWER*/", html)

    @unittest.skipUnless(os.getenv("DREAM_TEST_WEBGL") == "1", "optional browser")
    def test_render(self):
        items = collection()
        fresh = [Furniture.load(m.export(self.t / f"{i}.json")) for i, m in enumerate(items)]
        result = snapshots(
            fresh,
            self.t,
            [
                ("set", -1, 23, 20, "原色"),
                ("white", -1, 23, 20, "月白"),
                ("tea", 0, 25, 22, "原色"),
                ("seat", 1, 30, 15, "梅子"),
                ("chest", 2, 0, 0, "原色"),
            ],
            640,
            512,
            placements=PLACEMENTS,
        )
        self.assertEqual(len({f.read_bytes() for f in result}), 5)
        self.assertTrue(all(f.stat().st_size > 8000 for f in result))
        files = lamp().render(self.t / "lamp", width=400, height=400)
        self.assertEqual(len(files), 5)
        self.assertTrue(all(f.read_bytes().startswith(b"\x89PNG") for f in files))


if __name__ == "__main__":
    unittest.main()
