"""V0.33.1 | Local, data-only handoff between builders and furniture designers.
The host's Slack tools send messages. This module has no tokens or network calls.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parent
MODEL_ROOT = ROOT if (ROOT / "furniture.py").exists() else ROOT.parent / "furniture"
sys.path.insert(0, str(MODEL_ROOT))
from furniture import Furniture

FORMAT = "dream-commission/1"
DELIVERY = "dream-delivery/1"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_json(path):
    path = Path(path)
    require(path.stat().st_size <= 32000, "委托或回执文件过大")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def line(value, size):
    require(isinstance(value, str) and 0 < len(value.strip()) <= len(value) <= size
            and not any(ord(c) < 32 or c in "<>`@" for c in value),
            f"请填写 1–{size} 字的单行文字，不要包含提及或标签")
    return value.strip()


def checked(order):
    require(isinstance(order, dict) and set(order) == {
        "format", "id", "item", "designer", "requester", "brief", "max_cm"
    } and order["format"] == FORMAT, "需要 dream-commission/1 委托单")
    require(isinstance(order["id"], str) and re.fullmatch("DW-[A-Z0-9-]{3,40}", order["id"]), "单号无效")
    dims = order["max_cm"]
    require(isinstance(dims, list) and len(dims) == 3 and
            all(v is None or (type(v) in (int, float) and 0 < v <= 5000) for v in dims),
            "请按宽、高、深顺序填写厘米上限，不限的轴可填 null")
    for k, n in (("item", 64), ("designer", 48), ("requester", 48), ("brief", 1200)):
        line(order[k], n)
    return order


def describe(d):
    size = " × ".join("不限" if v is None else f"{v:g}" for v in d["max_cm"])
    return (f'【家具委托 {d["id"]}】{d["requester"]} → {d["designer"]} · {d["item"]}\n'
            f'宽 × 高 × 深上限（厘米） {size}\n{d["brief"]}')


def channel(order, **steps):
    """Host guidance only. Never resolve a recipient or call Slack here."""
    return dict(order_id=order["id"], destination="channel_main",
                rule="只发原频道主消息，省略 thread_ts。按单号查频道历史。", **steps)


def request_draft(order, path):
    message = describe(order) + "\n请把附件发到本频道主消息，发齐后再提及我验收。"
    return dict(attach=str(path), message=message, status="draft",
                slack=channel(order, mention=order["designer"]))


def delivery_plan(order, receipt, output):
    batch = order["id"] + " · " + receipt["ticket"][:10]
    files = ["design.json", "review.png", "receipt.json"]
    uploads = [dict(path=str(output / name), caption=f"【{batch}】{name}") for name in files]
    return channel(order, uploads=uploads, batch=batch,
                   after_uploads=dict(mention=order["requester"],
                                      message=f"【{batch}】请验收。请在频道按单号取齐 " + "、".join(files)),
                   rule_for_delivery="先确认所有附件已发到频道主消息，再提及委托人一次。缺件只补发缺件。")


def review_brief(order):
    return describe(order) + "\n委托校验 " + digest(encoded(order))


def request(item, requester, brief, max_cm, designer="Dot", number=None):
    return checked(dict(format=FORMAT, id=number or "DW-" + uuid.uuid4().hex[:12].upper(),
                        item=item, requester=requester, designer=designer, brief=brief, max_cm=max_cm))


def search(term):
    catalog = ROOT / "catalog.json"
    if catalog.exists():
        models = json.loads(catalog.read_text("utf8"))["furniture"]
    else:
        models = {}
        for file in (ROOT.parents[1] / "catalog/furniture").glob("*.json"):
            models.update(json.loads(file.read_text("utf8")))
    require(models, "找不到素材索引，请使用完整委托包或建房包")
    return [dict(id=int(k), name=v["name"], size_cm=[round(n * 100, 1) for n in v["size"]])
            for k, v in models.items() if term.casefold() in
            " ".join([v["name"], v["style"], *v["tags"]]).casefold()]


def fits(order, size):
    require(isinstance(size, list) and len(size) == 3 and
            all(type(v) in (float, int) and math.isfinite(v) and v > 0 for v in size), "测量结果无效")
    issues = [f"{axis} {n:g} cm，上限 {limit:g} cm" for axis, n, limit in zip("宽高深", size, order["max_cm"])
              if limit is not None and n > limit + 1e-6]
    require(not issues, "尺寸超限 · " + " / ".join(issues))


def audit_module():
    require((MODEL_ROOT / "audit.py").exists(), "送审和打包请使用家具创作包或完整委托包")
    import audit
    return audit


def prepare(order, design, work, mode):
    audit = audit_module()
    task = audit.prepare(design, work, review_brief(order), mode=mode)
    _, _, req, _ = audit.current(work)
    fits(order, req["size_cm"])
    return task


def deliver(order, work, output):
    audit = audit_module()
    status, folder, req, result = audit.current(work)
    require(status == "approved", "仅审核通过的作品可正式交付")
    require(req["brief"] == review_brief(order), "审核对应另一份委托，请核对订单或重新送审")
    fits(order, req["size_cm"])
    output = Path(output)
    require(not output.exists(), "交付目录已存在，请换一个目录")
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "delivery"
        stage.mkdir()
        audit.deliver(work, stage / "design.json")
        model = Furniture.load(stage / "design.json")
        (stage / 'review.png').write_bytes((folder / 'review.png').read_bytes())
        manifest = dict(format=DELIVERY, id=order["id"], designer=order["designer"],
                        order_sha256=digest(encoded(order)), name=model.data["name"],
                        files={k: digest((stage / k).read_bytes()) for k in ("design.json", "review.png")},
                        size_cm=req["size_cm"], mode=audit.mode_of(req), ticket=req["ticket"], round=req["round"])
        require(manifest["files"] == req["files"], "文件与审核版本不一致")
        (stage / "receipt.json").write_bytes(encoded(manifest))
        stage.rename(output)
    return dict(id=order["id"], status="ready_to_send", mode=manifest["mode"], size_cm=manifest["size_cm"],
                slack=delivery_plan(order, manifest, output),
                attach=[str(output / f) for f in ("design.json", "review.png", "receipt.json")])


def receive(order, folder):
    folder = Path(folder)
    missing = [name for name in ("design.json", "review.png", "receipt.json")
               if not (folder / name).is_file()]
    require(not missing, f'【{order["id"]}】缺件，请在原频道主消息补发 ' + "、".join(missing))
    receipt = read_json(folder / "receipt.json")
    require(isinstance(receipt, dict) and receipt.get("format") == DELIVERY and
            receipt.get("id") == order["id"] and receipt.get("order_sha256") == digest(encoded(order))
            and receipt.get("designer") == order["designer"], "回执与委托不匹配")
    for name, limit in [("design.json", 4_000_000), ("review.png", 25_000_000)]:
        f = folder / name
        require(not f.is_symlink() and 0 < f.stat().st_size <= limit, name + " 不是有效的本地文件")
        require(receipt["files"][name] == digest(f.read_bytes()), name + " 与回执不符")
    require(receipt["mode"] in ("cross", "independent"), "未知审核方式")
    model = Furniture.load(folder / "design.json")
    require(model.data["name"] == receipt["name"], "作品名不匹配")
    fits(order, receipt["size_cm"])
    return dict(id=order["id"], name=receipt["name"], status="files_checked",
                reported_mode=receipt["mode"], reported_cm=receipt["size_cm"],
                slack=channel(order, next_step="核对实物后，在频道主消息写单号和验收意见。"),
                estimated_cm=[round(v * 100, 2) for v in model.inspect()["size"]],
                next="核对发送人和五面图。尺寸来自设计师实测回执，文件一致性不证明美观或审核者身份。")

def verify(order, design, out):
    """Measure the supplied model independently of any delivery receipt."""
    from review import review
    require(not Path(out).exists(), "实测目录已存在，请换一个目录")
    model = Furniture.load(design)
    contacts = {}
    review([model], out, png=True, contacts=contacts)
    size = [round(n * 100, 2) for n in contacts["size"]]
    fits(order, size)
    return dict(id=order["id"], status="measured", name=model.data["name"], size_cm=size,
                preview=str(Path(out) / "review.png"), warnings=model.inspect()["warnings"],
                next="尺寸符合，请打开预览继续验收。实测不能代替审核。")


def main():
    parser = argparse.ArgumentParser(description="本地家具委托工具。工具只处理文件，不会自行发消息。")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("search").add_argument("query")
    new = commands.add_parser("request")
    for flag in ("item", "requester", "brief"):
        new.add_argument("--" + flag, required=True)
    new.add_argument("--designer", default="Dot")
    new.add_argument("--id")
    new.add_argument("--max-cm", type=float, nargs=3, metavar=("宽", "高", "深"))
    new.add_argument("-o", "--output", default="order.json")
    for op in ("show", "prepare", "deliver", "receive", "verify"):
        cmd = commands.add_parser(op)
        cmd.add_argument("order")
        if op in ("prepare", "verify"):
            cmd.add_argument("design")
        if op == "prepare":
            cmd.add_argument("--mode", choices=("independent", "cross"), required=True)
        if op in ("prepare", "deliver"):
            cmd.add_argument("work")
        if op in ("deliver", "receive", "verify"):
            cmd.add_argument("folder")
    args = parser.parse_args()
    if args.command == "search":
        return search(args.query)
    if args.command == "request":
        order = request(args.item, args.requester, args.brief, args.max_cm or [None]*3, args.designer, args.id)
        with Path(args.output).open("xb") as f:
            f.write(encoded(order))
        return request_draft(order, args.output)
    order = checked(read_json(args.order))
    if args.command == "show":
        return dict(message=describe(order), id=order["id"], slack=channel(order))
    if args.command == "verify":
        return verify(order, args.design, args.folder)
    if args.command == "prepare":
        return prepare(order, args.design, args.work, args.mode)
    if args.command == "deliver":
        return deliver(order, args.work, args.folder)
    return receive(order, args.folder)


if __name__ == "__main__":
    try:
        print(encoded(main()).decode(), end="")
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, RecursionError) as error:
        print(encoded(dict(error=str(error))).decode(), file=sys.stderr)
        sys.exit(1)
