"""Workflow fixtures never call a model or claim real approval."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from furniture import Furniture
from garden import garden
import audit


def make_lamp(offset):
    obj = Furniture("小云台灯", "台灯").material("布", "#faf0df").material("红", "#ed8898")
    obj.rod("布", (0, 0, 0), (0, 0.38, 0), 0.021)
    obj.ellipsoid("布", (0.76, 0.32, 0.32), (0, 0.4, 0), name="灯罩")
    # This blush overlaps the shade's axis-aligned box even when it floats.
    obj.ellipsoid("红", (0.033, 0.023, 0.014), (0.26, 0.35, offset), name="腮红")
    return obj


def pretend_review(models, folder, *, png, contacts):
    (folder / "review.png").write_bytes(b"fixture")
    contacts.update(size=[0.76, 0.56, 0.32], groups=[dict(ids=[0, 1, 2], min=[0, 0, 0])])


def answer(req, decision="pass"):
    mode = audit.mode_of(req)
    return dict(
        mode=mode,
        ticket=req["ticket"],
        decision=decision,
        independent=mode == "independent",
        **(
            {"challenge": dict(view="侧面", part="灯罩", concern="间距", evidence="模拟侧面检查")}
            if mode == "cross"
            else {}
        ),
        summary="模拟回执",
        views={v: "模拟观察" + v for v in audit.VIEWS},
        answers={k: "模拟回复" for k in req["questions"]},
        fixes=(
            []
            if decision == "pass"
            else [dict(view="侧面", part="灯罩", problem="空隙", change="贴合")]
        ),
    )


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.t = Path(temp.name)
        self.work = self.t / "work"
        self.draft = make_lamp(0.151).export(self.t / "draft.json")
        self.out = self.t / "final.json"
        mock = patch("audit.review", pretend_review)
        mock.start()
        self.addCleanup(mock.stop)

    def start(self):
        audit.prepare(self.draft, self.work, "儿童台灯")
        return audit.current(self.work)[2]

    def test_no_shortcut(self):
        req = self.start()
        with self.assertRaises(ValueError):
            audit.deliver(self.work, self.out)
        for change in [
            dict(views={}),
            dict(independent=False),
            dict(ticket="v0"),
            dict(answers={}),
            dict(decision="revise"),
            dict(fixes=[{}]),
        ]:
            with self.assertRaises(ValueError):
                audit.decide(self.work, {**answer(req), **change})
        self.assertEqual(audit.decide(self.work, answer(req, "unverified"))["status"], "unverified")
        self.assertFalse(self.out.exists())
        self.assertEqual(audit.current(self.work)[0], "pending")

    def test_cross_review(self):
        job = audit.prepare(self.draft, self.work, "儿童台灯", mode="cross")
        self.assertEqual(job["mode_label"], "交叉审核")
        req = audit.packet(Path(job["folder"]))
        self.assertEqual(req["mode"], "cross")
        base = answer(req, "revise")
        for change in [
            dict(mode="independent"),
            dict(independent=True),
            dict(independent=0),
            dict(challenge={}),
            dict(challenge=dict(view="侧面")),
            dict(answers={}),
        ]:
            with self.assertRaises(ValueError):
                audit.decide(self.work, {**base, **change})
        self.assertEqual(audit.decide(self.work, base)["status"], "revise")
        fixed = make_lamp(0.105).export(self.t / "fixed.json")
        with self.assertRaises(ValueError):
            audit.prepare(fixed, self.work, mode="independent")
        task = audit.prepare(fixed, self.work)
        self.assertEqual((task["mode"], task["round"]), ("cross", 1))
        req = audit.packet(Path(task["folder"]))
        self.assertIn("prior0", req["questions"])
        with self.assertRaises(ValueError):
            audit.decide(self.work, base)
        done = audit.decide(self.work, answer(req))
        self.assertEqual((done["status"], done["mode_label"]), ("approved", "交叉审核"))
        info = audit.deliver(self.work, self.out, with_details=True)
        self.assertEqual(
            (info["mode"], info["mode_label"], info["round"]), ("cross", "交叉审核", 1)
        )
        self.assertEqual(Furniture.load(self.out).data, Furniture.load(fixed).data)

    def test_unverified_cross(self):
        task = audit.prepare(self.draft, self.work, "台灯", mode="cross")
        req = audit.packet(Path(task["folder"]))
        result = audit.decide(
            self.work, dict(ticket=req["ticket"], decision="unverified", summary="无法看图")
        )
        self.assertEqual(result["status"], "unverified")
        self.assertEqual(result["mode"], "cross")
        with self.assertRaises(ValueError):
            audit.deliver(self.work, self.out)

    def test_default_never_downgrades(self):
        with self.assertRaises(ValueError):
            audit.prepare(self.draft, self.work, "台灯", mode="other")
        req = self.start()
        self.assertEqual(req["mode"], "independent")
        with self.assertRaises(ValueError):
            audit.decide(self.work, answer({**req, "mode": "cross"}))
        for key in ["mode", "independent"]:
            result = answer(req)
            del result[key]
            with self.assertRaises(ValueError):
                audit.decide(self.work, result)
        audit.decide(self.work, answer(req))
        self.assertEqual(
            audit.deliver(self.work, self.out, with_details=True)["mode_label"], "独立审核"
        )

    def test_legacy_independent(self):
        req = self.start()
        req.pop("mode")
        req.pop("ticket")
        req["ticket"] = audit.digest(audit.encoded(req))
        (self.work / "r0/request.json").write_bytes(audit.encoded(req))
        result = answer(req)
        del result["mode"]
        with self.assertRaises(ValueError):
            audit.decide(self.work, {**result, "independent": False})
        self.assertEqual(audit.decide(self.work, result)["mode"], "independent")
        self.assertEqual(audit.deliver(self.work, self.out), self.out)

    def test_cross_submission(self):
        original = self.start()
        other = self.t / "other"
        audit.prepare(self.draft, other, "儿童台灯")
        with self.assertRaises(ValueError):
            audit.decide(other, answer(original))

    def test_rework(self):
        old = self.start()
        audit.decide(self.work, answer(old, "revise"))
        with self.assertRaises(ValueError):
            audit.prepare(self.draft, self.work)
        second = make_lamp(0.105).export(self.t / "second.json")
        audit.prepare(second, self.work)
        req = audit.current(self.work)[2]
        self.assertIn("prior0", req["questions"])
        with self.assertRaises(ValueError):
            audit.decide(self.work, answer(old))
        audit.decide(self.work, answer(req))
        audit.deliver(self.work, self.out)
        self.assertEqual(Furniture.load(second).data, Furniture.load(self.out).data)
        with self.assertRaises(FileExistsError):
            audit.deliver(self.work, self.out)
        with self.assertRaises(ValueError):
            audit.prepare(self.draft, self.work)

    def test_stale(self):
        audit.decide(self.work, answer(self.start()))
        (self.work / "r0" / "review.png").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            audit.deliver(self.work, self.out)

    def test_bound(self):
        self.bound_mode = "independent"
        self.check_limit()

    def test_cross_bound(self):
        self.bound_mode = "cross"
        self.check_limit()

    def check_limit(self):
        rounds = []

        def reviewer(task):
            req = audit.packet(Path(task["folder"]))
            rounds.append(req["round"])
            return answer(req, "revise")

        def revise(task, result):
            return make_lamp(0.151 - 0.01 * len(rounds)).export(self.t / f"rev{len(rounds)}.json")

        result = audit.run(self.draft, self.work, "做台灯", reviewer, revise, mode=self.bound_mode)
        self.assertEqual(result["mode"], self.bound_mode)
        self.assertEqual(rounds, [0, 1, 2, 3])
        self.assertEqual(result["status"], "exhausted")
        with self.assertRaises(ValueError):
            audit.deliver(self.work, self.out)
        with self.assertRaises(ValueError):
            audit.prepare(self.draft, self.work)
        self.assertFalse((self.work / "r4").exists())


class Geometry(unittest.TestCase):
    def test_florets(self):
        obj = garden()
        report = obj.inspect()
        self.assertTrue(report["ok"])
        self.assertFalse(report["warnings"])
        stems = [
            p
            for p in obj.data["parts"]
            if p["name"].startswith("花序") and p["name"].endswith("梗")
        ]
        self.assertEqual(len(stems), 48)
        self.assertGreater(max(p["end"][2] for p in stems), 0.1)
        self.assertLess(min(p["end"][2] for p in stems), -0.1)
        for params in [
            dict(direction=(0, 0, 0)),
            dict(count=90),
            dict(petals=0),
            dict(flower_size=-1),
        ]:
            with self.assertRaises(ValueError):
                obj.flower_cluster("藤紫", (0, 0, 0), 0.1, stem="叶", core="芯", **params)
        self.assertEqual(obj.inspect(), report)

    @unittest.skipUnless(os.getenv("DREAM_TEST_WEBGL") == "1", "optional browser")
    def test_surface_contact(self):
        for i, offset in enumerate((0.151, 0.105)):
            obj = make_lamp(offset)
            self.assertFalse(obj.inspect()["warnings"])
            with tempfile.TemporaryDirectory() as td:
                src = obj.export(Path(td) / "model.json")
                result = audit.prepare(src, Path(td) / "case", "台灯")
                q = result["questions"]
                self.assertIn("scale", q)
                self.assertEqual("contact1" in q, i == 0)

    @unittest.skipUnless(os.getenv("DREAM_TEST_WEBGL") == "1", "optional browser")
    def test_detached_cluster(self):
        obj = garden()
        for i in [0, 1]:
            if i:
                for p in obj.data["parts"]:
                    if p["name"].startswith("花序"):
                        x, y, z = p["center"]
                        p["center"] = (x, y + 0.17, z)
            with tempfile.TemporaryDirectory() as td:
                info = {}
                audit.review([obj], td, png=True, contacts=info)
                self.assertEqual(len(info["groups"]), i + 1)
                if i:
                    self.assertEqual(len(info["groups"][1]["ids"]), 288)


if __name__ == "__main__":
    unittest.main()
