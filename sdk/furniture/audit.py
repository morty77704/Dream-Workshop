"""Prepare a model for a separate visual reviewer and apply its structured answer.

No model service or credentials. The host provides an independent, vision-capable
agent. A ticket binds evidence to a round, but cannot authenticate a reviewer.
"""

import argparse
import hashlib
import json
import uuid
from pathlib import Path
import shutil
import sys
import tempfile
from furniture import Furniture, _require, _save
from review import review

VIEWS = ("斜视", "正面", "侧面", "背面", "俯视")
LIMIT = 3
ROOT = Path(__file__).resolve().parent
SKILL = ROOT / "skills/dream-art-review/SKILL.md"


def encoded(data):
    return (
        json.dumps(data, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2) + "\n"
    ).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text("utf-8-sig"))


def text(s):
    return isinstance(s, str) and 0 < len(s.strip()) <= 3000


def flags(obj, info):
    """Capture issues as questions. Loose collections and hanging designs exist."""
    groups = info["groups"]
    parts = obj.data["parts"]
    issues = {}
    for i, g in enumerate(groups):
        if g["min"][1] < -0.01:
            issues[f"floor{i}"] = f"组 {i} 最低点 {100*g['min'][1]:.1f} cm，检查是否穿过地面"
        if g["min"][1] > 0.0015:
            names = "、".join(dict.fromkeys(parts[j]["name"] for j in g["ids"][:5]))
            issues[f"contact{i}"] = (
                f"组 {i}（{names}等，共{len(g['ids'])}件）未检测到接地路径，最低点 {100*g['min'][1]:.2f} cm，复核断接、内嵌或有意悬挂"
            )
    if len(groups) > 1 and sum(g["min"][1] <= 0.0015 for g in groups) > 1:
        issues["assembly"] = "有多个独立落地组，核查是否符合套件或支撑设计"
    w, h, d = info["size"]
    category = obj.data["category"] + " " + obj.data["name"]
    if max(w, h, d) < 0.015 or max(w, h, d) > 6 or min(w, h, d) < 0.0005:
        issues["units"] = "外形尺寸异常，请核对米、厘米与用途"
    for word, cap in (
        ("台灯", 0.65),
        ("床头灯", 0.65),
        ("书立", 0.45),
        ("抱枕", 1.2),
        ("盆栽", 1.8),
        ("扶手椅", 1.6),
        ("茶桌", 2.5),
    ):
        if word in category and max(w, h, d) > cap:
            issues["scale"] = f"{word}最大跨度超过 {cap*100:g} cm，请按设计任务核对尺度"
            break
    return issues


def validate(request, result):
    _require(
        isinstance(result, dict) and result.get("ticket") == request["ticket"],
        "意见不属于这一版，请核对 ticket",
    )
    _require(result.get("decision") in ("pass", "revise", "unverified"), "未知审核结论")
    _require(text(result.get("summary")), "缺少审核理由")
    if result["decision"] == "unverified":
        return "unverified"
    _require(result.get("independent") is True, "缺少独立审核声明")
    for key, expected in (("views", VIEWS), ("answers", request["questions"])):
        row = result.get(key)
        _require(
            isinstance(row, dict)
            and set(row) == set(expected)
            and all(text(v) for v in row.values()),
            f"{key} 需逐项回应 {list(expected)}",
        )
    _require(len(set(result["views"].values())) == 5, "各视角须写出具体观察")
    fixes = result.get("fixes")
    _require(isinstance(fixes, list) and len(fixes) <= 12, "fixes 应为最多 12 条的列表")
    for f in fixes:
        _require(
            isinstance(f, dict)
            and f.get("view") in VIEWS
            and all(text(f.get(k)) for k in ("part", "problem", "change")),
            "返工项需要 view、part、problem、change",
        )
    if result["decision"] == "pass":
        _require(not fixes, "有待修正项不能通过")
        return "approved"
    _require(fixes, "退回时请说明具体修改")
    return "exhausted" if request["round"] >= LIMIT else "revise"


def packet(folder):
    req = read_json(folder / "request.json")
    ticket = req.pop("ticket")
    _require(ticket == digest(encoded(req)), "审核请求已变化")
    req["ticket"] = ticket
    for name in ("design.json", "review.png"):
        _require(
            req["files"][name] == digest((folder / name).read_bytes()),
            f"{name} 已变化，请恢复送审版本",
        )
    return req


def current(work):
    work = Path(work)
    previous = None
    for i in range(LIMIT + 1):
        folder = work / f"r{i}"
        if not folder.exists():
            return "new", folder, previous, None
        req = packet(folder)
        _require(
            req["round"] == i and req["parent"] == (previous["ticket"] if previous else None),
            "审核轮次不连续",
        )
        if not (folder / "verdict.json").exists():
            return "pending", folder, req, None
        result = read_json(folder / "verdict.json")
        state = validate(req, result)
        if state != "revise":
            return state, folder, req, result
        previous = dict(req, fixes=result["fixes"])


def prepare(source, work, brief=None):
    state, folder, prev, _ = current(work)
    _require(state == "new", f"当前状态 {state}，请先查看 {folder}")
    if prev:
        _require(brief is None or brief == prev["brief"], "同一任务沿用原始要求")
        brief = prev["brief"]
    _require(text(brief), "首次送审请提供原始设计要求 --brief")
    obj = Furniture.load(source)
    model = (
        json.dumps(
            obj.checked(),
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        )
        + "\n"
    ).encode()
    if prev:
        _require(digest(model) != prev["files"]["design.json"], "请先修改作品，同一份模型无需重审")
    folder.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(dir=folder.parent))
    try:
        _save(stage / "design.json", model)
        info = {}
        review([obj], stage, png=True, contacts=info)
        questions = flags(obj, info)
        if prev:
            for i, f in enumerate(prev["fixes"]):
                questions[f"prior{i}"] = f"复核上轮 {f['view']} · {f['part']} · {f['problem']}"
        req = dict(
            submission=uuid.uuid4().hex,
            round=prev["round"] + 1 if prev else 0,
            parent=prev["ticket"] if prev else None,
            brief=brief,
            files={n: digest((stage / n).read_bytes()) for n in ("design.json", "review.png")},
            size_cm=[round(x * 100, 2) for x in info["size"]],
            groups=info["groups"],
            questions=questions,
            warnings=obj.inspect()["warnings"],
            views=VIEWS,
        )
        req["ticket"] = digest(encoded(req))
        _save(stage / "request.json", encoded(req))
        stage.rename(folder)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return dict(
        status="pending",
        folder=str(folder.resolve()),
        skill=str(SKILL),
        task="请在全新上下文中按所附 SKILL.md 审查该目录的 request.json、review.png 和 design.json，只返回 JSON。",
        questions=questions,
    )


def decide(work, result):
    state, folder, req, _ = current(work)
    _require(state == "pending", "未找到等待审核的版本")
    state = validate(req, result)
    if state != "unverified":
        _save(folder / "verdict.json", encoded(result))
    return dict(
        status=state, round=req["round"], summary=result["summary"], fixes=result.get("fixes", [])
    )


def deliver(work, output):
    state, folder, req, _ = current(work)
    _require(state == "approved", f"审核未通过，当前状态 {state}")
    raw = (folder / "design.json").read_bytes()
    _require(digest(raw) == req["files"]["design.json"], "模型已变化")
    return _save(output, raw)


def run(source, work, brief, reviewer, revise):
    """Optional host bridge. reviewer(packet) -> dict, revise(packet,verdict) -> JSON path."""
    while True:
        task = prepare(source, work, brief)
        result = reviewer(task)
        outcome = decide(work, result)
        if outcome["status"] != "revise":
            return outcome
        source = revise(task, result)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="独立审核与返工，最多三轮修改")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("source")
    p.add_argument("--brief")
    p.add_argument("-o", "--work", required=True)
    p = sub.add_parser("decide")
    p.add_argument("work")
    p.add_argument("answer", help="审核员 JSON 路径，或 - 从标准输入读取")
    p = sub.add_parser("deliver")
    p.add_argument("work")
    p.add_argument("output")
    p = sub.add_parser("status")
    p.add_argument("work")
    args = parser.parse_args()
    try:
        if args.cmd == "prepare":
            out = prepare(args.source, args.work, args.brief)
        elif args.cmd == "decide":
            out = decide(
                args.work,
                (
                    json.loads(sys.stdin.buffer.read())
                    if args.answer == "-"
                    else read_json(args.answer)
                ),
            )
        elif args.cmd == "deliver":
            out = dict(delivered=str(deliver(args.work, args.output)))
        else:
            state, folder, req, result = current(args.work)
            out = dict(
                status="revise" if state == "new" and req else state,
                folder=str(folder),
                fixes=(result or req or {}).get("fixes", []),
            )
        print(encoded(out).decode().strip())
    except (KeyError, ValueError, RuntimeError, OSError) as e:
        parser.error(str(e))
