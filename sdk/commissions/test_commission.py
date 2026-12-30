"""Protocol regression fixtures. No actual artist or reviewer, no Slack network."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import commission as c
import audit
from test_audit import make_lamp, answer, pretend_review


class Flow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.work = self.folder / "audit"
        self.out = self.folder / "result"
        self.order = c.request("云灯", "试作人", "木色灯架", [80, 60, 40])
        self.model = make_lamp(.151).export(self.folder / "lamp.json")
        render = patch("audit.review", pretend_review)
        render.start()
        self.addCleanup(render.stop)

    def ready(self, mode="cross"):
        c.prepare(self.order, self.model, self.work, mode)
        req = audit.current(self.work)[2]
        audit.decide(self.work, answer(req))

    def test_end_to_end(self):
        self.ready()
        result = c.deliver(self.order, self.work, self.out)
        self.assertEqual(len(result["attach"]), 3)
        self.assertEqual(c.receive(self.order, self.out)["status"], "files_checked")
        self.assertEqual(json.loads((self.out / "design.json").read_text("utf8")),
                         json.loads(self.model.read_text("utf8")))
        with self.assertRaises(ValueError):
            c.deliver(self.order, self.work, self.out)

    def test_channel_main_delivery(self):
        draft = c.request_draft(self.order, "order.json")
        self.assertEqual(draft["slack"]["destination"], "channel_main")
        self.assertIn("频道主消息", draft["message"])
        self.ready()
        result = c.deliver(self.order, self.work, self.out)
        plan = result["slack"]
        self.assertEqual(plan["destination"], "channel_main")
        self.assertNotIn("thread_ts", plan)
        self.assertEqual([u["path"] for u in plan["uploads"]], result["attach"])
        for upload in plan["uploads"]:
            self.assertIn(self.order["id"], upload["caption"])
            self.assertIn(plan["batch"], upload["caption"])
            self.assertNotIn("mention", upload)
        self.assertEqual(plan["after_uploads"]["mention"], self.order["requester"])
        self.assertIn(plan["batch"], plan["after_uploads"]["message"])

    def test_missing_file_requests_resend_only(self):
        self.ready()
        c.deliver(self.order, self.work, self.out)
        (self.out / "review.png").unlink()
        with self.assertRaises(ValueError) as exc:
            c.receive(self.order, self.out)
        self.assertIn(self.order["id"], str(exc.exception))
        self.assertIn("review.png", str(exc.exception))
        self.assertNotIn("design.json", str(exc.exception))

    def test_no_delivery_before_review(self):
        c.prepare(self.order, self.model, self.work, "independent")
        with self.assertRaisesRegex(ValueError, "审核"):
            c.deliver(self.order, self.work, self.out)
        self.assertFalse(self.out.exists())

    def test_mismatch(self):
        self.ready("independent")
        changed = dict(self.order, brief="变更灯罩")
        with self.assertRaisesRegex(ValueError, "另一份委托"):
            c.deliver(changed, self.work, self.out)
        c.deliver(self.order, self.work, self.out)
        with self.assertRaisesRegex(ValueError, "不匹配"):
            c.receive(changed, self.out)
        (self.out / "design.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "design.json"):
            c.receive(self.order, self.out)

    def test_oversize(self):
        small = dict(self.order, max_cm=[25, 35, 25])
        with self.assertRaisesRegex(ValueError, "尺寸超限"):
            c.prepare(small, self.model, self.work, "cross")
        audit.decide(self.work, answer(audit.current(self.work)[2]))
        with self.assertRaisesRegex(ValueError, "尺寸超限"):
            c.deliver(small, self.work, self.out)

    def test_verify_without_receipt(self):
        def render(models, folder, **kwargs):
            Path(folder).mkdir()
            return pretend_review(models, Path(folder), **kwargs)
        with patch("review.review", render):
            report = c.verify(self.order, self.model, self.folder / "view")
            self.assertEqual(report["status"], "measured")
            self.assertEqual(report["size_cm"], [76, 56, 32])
            with self.assertRaisesRegex(ValueError, "尺寸超限"):
                c.verify(dict(self.order, max_cm=[20, 60, 40]), self.model, self.folder / "next")

    def test_bounds(self):
        for bad in [dict(id="../temp"), dict(brief="<@bot>"), dict(max_cm=[1, 1, True]),
                    dict(url="https://example.org"), dict(item="a\nb")]:
            with self.assertRaises(ValueError):
                c.checked(dict(self.order, **bad))
        self.assertEqual(len(c.search("")), 87)
        self.assertTrue(any(x["id"] == 1 for x in c.search("椭圆茶几")))


if __name__ == "__main__":
    unittest.main()
