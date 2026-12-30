"""Dream Workshop 0.30.3 | data-only furniture and object design."""

from __future__ import annotations

import surfaces
import argparse
import base64
import copy
import json
import math
from pathlib import Path
import re

__version__ = "0.30.3"
ROOT = Path(__file__).resolve().parent
ZERO = (0, 0, 0)
FINISHES = ("wood", "cloth", "metal", "ceramic", "stone", "matte")
SHAPES = {
    "loft": ("start", "end", "rings", "sides"),
    "box": ("size", "radius"),
    "ellipsoid": ("size",),
    "rod": ("start", "end", "radius", "tip"),
    "tube": ("points", "radius", "closed"),
    "lathe": ("profile",),
    "extrude": ("profile", "depth", "bevel"),
}


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _num(x, limit=50):
    return type(x) in (float, int) and abs(x) <= limit


def _vector(v, n=3, limit=50):
    return isinstance(v, (tuple, list)) and len(v) == n and all(_num(x, limit) for x in v)


def _name(s):
    return isinstance(s, str) and 0 < len(s.strip()) <= 64


def _color(s):
    return isinstance(s, str) and re.fullmatch("#[a-fA-F0-9]{6}", s)


def _fields(row, keys):
    _require(isinstance(row, dict) and set(row) == set(keys), "字段应为 " + ", ".join(keys))


def _check_part(p, materials):
    kind = p.get("shape") if isinstance(p, dict) else None
    _require(isinstance(kind, str) and kind in SHAPES, "未知形状")
    _fields(p, ("name", "shape", "material", "center", "rotate", "mirror", *SHAPES[kind]))
    _require(
        _name(p["name"]) and _name(p["material"]) and p["material"] in materials,
        "部件名为空或材质未定义",
    )
    _require(
        _vector(p["center"])
        and _vector(p["rotate"], 3, 36000)
        and p["mirror"] in ("", "x", "z", "xz"),
        "位置、旋转或镜像无效",
    )
    if kind == "loft":
        rings = p["rings"]
        _require(
            type(p["sides"]) is int
            and p["sides"] in (16, 40)
            and _vector(p["start"])
            and _vector(p["end"])
            and isinstance(rings, (list, tuple))
            and 1 <= len(rings) <= 126,
            "曲面端点、截面数或采样数无效",
        )
        last = p["start"]
        for row in rings:
            _require(isinstance(row, (tuple, list)) and len(row) == 4, "截面格式无效")
            center, w, n, cup = row
            _require(
                _vector(center)
                and _vector(w)
                and _vector(n)
                and _num(cup)
                and math.dist(last, center) > 1e-8
                and math.hypot(*surfaces.cross(w, n)) > 1e-14,
                "截面重叠、轴向无效或厚度为零",
            )
            last = center
        _require(math.dist(last, p["end"]) > 1e-8, "末端截面重叠")
        return 2 * p["sides"] * len(rings)
    if kind in ("box", "ellipsoid"):
        _require(_vector(p["size"]) and min(p["size"]) > 0, "宽、高、深必须大于零")
        if kind == "box":
            _require(_num(p["radius"]) and 0 <= p["radius"] <= min(p["size"]) / 2, "圆角半径超限")
            return 300 if p["radius"] else 12
        return 960
    if kind in ("rod", "tube"):
        _require(_num(p["radius"]) and p["radius"] > 0, "半径必须大于零")
        if kind == "rod":
            _require(
                _num(p["tip"])
                and p["tip"] >= 0
                and _vector(p["start"])
                and _vector(p["end"])
                and math.dist(p["start"], p["end"]) > 1e-6,
                "杆端点或末端半径无效",
            )
            return 96
        _require(type(p["closed"]) is bool, "closed 应为布尔值")
    points = p["points" if kind == "tube" else "profile"]
    minimum = 3 if kind == "extrude" or p.get("closed") else 2
    _require(
        isinstance(points, (list, tuple))
        and minimum <= len(points) <= 128
        and all(_vector(q, 3 if kind == "tube" else 2) for q in points),
        "轮廓或路径点数量、坐标不合法",
    )
    _require(all(math.dist(a, b) > 1e-7 for a, b in zip(points, points[1:])), "连续点不能相同")
    if kind == "lathe":
        _require(
            min(x for x, y in points) >= 0 and max(x for x, y in points) > 0, "旋转体半径不合法"
        )
        return 80 * (len(points) - 1)
    if kind == "extrude":
        _require(
            _num(p["depth"])
            and p["depth"] > 0
            and _num(p["bevel"])
            and 0 <= p["bevel"] < p["depth"] / 2,
            "拉伸厚度或倒角无效",
        )
        _require(
            abs(sum(x * v - y * u for (x, y), (u, v) in zip(points, points[1:] + points[:1])))
            > 1e-10,
            "轮廓面积为零",
        )
        return 16 * len(points)
    return 120 * len(points)


def _transform(p, point):
    x, y, z = point
    if "x" in p["mirror"]:
        x = -x
    if "z" in p["mirror"]:
        z = -z
    a, b, c = map(math.radians, p["rotate"])

    def pair(x, y, t):
        return x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)

    x, y = pair(x, y, c)
    z, x = pair(z, x, b)
    y, z = pair(y, z, a)
    return [n + t for n, t in zip((x, y, z), p["center"])]


def _bounds(p):
    kind = p["shape"]
    if kind == "rod":
        a, b = (_transform(p, p[k]) for k in ("start", "end"))
        l = math.dist(a, b)
        points = []
        for pos, r in ((a, p["radius"]), (b, p["tip"])):
            ext = [r * math.sqrt(max(0, 1 - ((x - y) / l) ** 2)) for x, y in zip(a, b)]
            points.extend([[x + s * e for x, e in zip(pos, ext)] for s in [-1, 1]])
    elif kind == "loft":
        points = [_transform(p, v) for v in surfaces.vertices(p)]
    elif kind == "tube":
        points = [
            [x + s * p["radius"] for x in _transform(p, q)] for q in p["points"] for s in (-1, 1)
        ]
    elif kind == "lathe":
        points = [
            _transform(p, (r * math.cos(i * math.pi / 20), y, r * math.sin(i * math.pi / 20)))
            for r, y in p["profile"]
            for i in range(40)
        ]
    elif kind == "extrude":
        points = [
            _transform(p, (x, y, z * p["depth"] / 2)) for x, y in p["profile"] for z in (-1, 1)
        ]
    else:
        w, h, d = [n / 2 for n in p["size"]]
        points = [_transform(p, (x, y, z)) for x in (-w, w) for y in (-h, h) for z in (-d, d)]
    return [[f(q[i] for q in points) for i in range(3)] for f in (min, max)]


def inspect_data(data):
    errors, notes = [], []
    try:
        _fields(data, ("format", "name", "category", "front", "materials", "palettes", "parts"))
        _require(data["format"] == "dream-furniture/1", "需要 dream-furniture/1")
        _require(_name(data["name"]) and _name(data["category"]), "作品名或分类无效")
        _require(data["front"] is None or _num(data["front"], 360), "front 应为角度或 null")
        mats = data["materials"]
        _require(isinstance(mats, dict) and 1 <= len(mats) <= 64, "请定义 1–64 种材质")
        for k, m in mats.items():
            _fields(m, ("finish", "color"))
            _require(
                _name(k) and _color(m["color"]) and m["finish"] in FINISHES, "无效材质 " + str(k)
            )
        palettes = data["palettes"]
        _require(isinstance(palettes, dict) and len(palettes) <= 16, "最多 16 套附加配色")
        for k, row in palettes.items():
            _require(
                _name(k)
                and k != "原色"
                and isinstance(row, dict)
                and row
                and all(m in mats and _color(c) for m, c in row.items()),
                "无效配色 " + str(k),
            )
        parts = data["parts"]
        _require(isinstance(parts, list) and 1 <= len(parts) <= 600, "请提交 1–600 个部件")
    except ValueError as e:
        return dict(ok=False, errors=[str(e)], warnings=notes)
    triangles = 0
    for i, p in enumerate(parts):
        try:
            triangles += _check_part(p, mats)
        except ValueError as e:
            errors.append(f"parts[{i}] {e}")
    if triangles > 300000:
        errors.append("估算超过 30 万三角面，请简化部件")
    if errors:
        return dict(ok=False, errors=errors, warnings=notes)
    boxes = [_bounds(p) for p in parts]
    lo, hi = ([f(b[j][i] for b in boxes) for i in range(3)] for j, f in enumerate((min, max)))
    if lo[1] < -0.01:
        notes.append("有部件低于地面")
    if lo[1] > 0.01:
        notes.append("整体离地，请确认悬空设计")
    if max(hi[i] - lo[i] for i in range(3)) > 12:
        notes.append("跨度超过 12 米，请核对单位")
    for i, (a, b) in enumerate(boxes):
        if a[1] > 0.01 and not any(
            i != j and all(a[k] <= v[k] + 0.006 and u[k] <= b[k] + 0.006 for k in range(3))
            for j, (u, v) in enumerate(boxes)
        ):
            notes.append(f"parts[{i}] {parts[i]['name']} 可能悬空")
    if triangles > 150000:
        notes.append("细节较多，建议降低复杂度")
    return dict(
        ok=True,
        errors=[],
        warnings=notes,
        parts=len(parts),
        triangles=triangles,
        size=[round(y - x, 4) for x, y in zip(lo, hi)],
    )


def _save(path, content, overwrite=False):
    f = Path(path)
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("wb" if overwrite else "xb") as stream:
        stream.write(content)
    return f


class Furniture:
    def __init__(self, name, category="家具", front=0):
        self.data = dict(
            format="dream-furniture/1",
            name=name,
            category=category,
            front=front,
            materials={},
            palettes={},
            parts=[],
        )

    def material(self, key, color, finish="matte"):
        self.data["materials"][key] = dict(color=color, finish=finish)
        return self

    def palette(self, name, colors):
        self.data["palettes"][name] = dict(colors)
        return self

    def _add(self, shape, material, center=ZERO, rotate=ZERO, name=None, **params):
        self.data["parts"].append(
            dict(
                name=name or material,
                shape=shape,
                material=material,
                center=center,
                rotate=rotate,
                mirror="",
                **params,
            )
        )
        return self

    def box(self, material, size, center, radius=0, **opts):
        return self._add("box", material, center, size=size, radius=radius, **opts)

    rounded_box = box

    def ellipsoid(self, material, size, center, **opts):
        return self._add("ellipsoid", material, center, size=size, **opts)

    def rod(self, material, start, end, radius, tip=None, **opts):
        return self._add(
            "rod",
            material,
            start=start,
            end=end,
            radius=radius,
            tip=radius if tip is None else tip,
            **opts,
        )

    def tube(self, material, points, radius, closed=False, **opts):
        return self._add("tube", material, points=points, radius=radius, closed=closed, **opts)

    def lathe(self, material, profile, center=ZERO, **opts):
        return self._add("lathe", material, center, profile=profile, **opts)

    def extrude(self, material, profile, depth, center=ZERO, bevel=0, **opts):
        return self._add(
            "extrude", material, center, profile=profile, depth=depth, bevel=bevel, **opts
        )

    def puff(self, material, left, right, depth, center=ZERO, **opts):
        """Join two XY outlines sampled in the same direction, sharing their tips."""
        _require(
            all(
                isinstance(edge, (list, tuple))
                and 3 <= len(edge) <= 128
                and all(_vector(q, 2) for q in edge)
                for edge in (left, right)
            )
            and len(left) == len(right)
            and math.dist(left[0], right[0]) < 1e-8
            and math.dist(left[-1], right[-1]) < 1e-8
            and _num(depth)
            and depth > 0,
            "两边应有相同数量的 XY 点，共用首尾，厚度须为正",
        )
        return self._add("loft", material, center, **surfaces.cushion(left, right, depth), **opts)

    def _blade(
        self,
        material,
        points,
        width,
        thickness,
        flower,
        *,
        axis=(1, 0, 0),
        cup=0,
        twist=0,
        steps=20,
        **opts,
    ):
        _require(
            isinstance(points, (list, tuple))
            and 2 <= len(points) <= 4
            and all(_vector(q) for q in points)
            and _vector(axis)
            and _num(width)
            and _num(thickness)
            and min(width, thickness) > 0
            and _num(cup)
            and _num(twist, 360)
            and type(steps) is int
            and 4 <= steps <= 64,
            "叶片或花瓣需要 2–4 个三维控制点、正宽厚、有效轴向、扭转角和 4–64 个分段",
        )
        return self._add(
            "loft",
            material,
            **surfaces.blade(points, width, thickness, axis, cup, twist, steps, flower),
            **opts,
        )

    def leaf(self, material, points, width, thickness=0.002, **opts):
        return self._blade(material, points, width, thickness, False, **opts)

    def petal(self, material, points, width, thickness=0.001, **opts):
        return self._blade(material, points, width, thickness, True, **opts)

    def flower_cluster(
        self,
        material,
        center,
        radius,
        *,
        stem,
        core,
        count=19,
        petals=4,
        direction=(0, 1, 0),
        spread=72,
        flower_size=None,
        name="花序",
    ):
        """Build a domed spray with outward-facing florets and radial pedicels."""
        _require(
            _vector(center)
            and _vector(direction)
            and _num(radius)
            and radius > 0
            and _num(spread, 100)
            and spread >= 5
            and type(count) is int
            and 1 <= count <= 90
            and type(petals) is int
            and 3 <= petals <= 8
            and _name(name),
            "花序位置、方向、半径、角度或数量无效",
        )
        keys = [material] if isinstance(material, str) else material
        _require(
            isinstance(keys, (list, tuple))
            and keys
            and all(_name(k) and k in self.data["materials"] for k in [*keys, stem, core]),
            "请先定义花瓣、花梗和花心材质",
        )
        _require(
            len(self.data["parts"]) + count * (petals + 2) <= 600,
            "花序部件过多，请减少小花或花瓣数量",
        )
        normal = surfaces.unit(direction)
        x = surfaces.unit(surfaces.cross(normal, (0, 0, 1) if abs(normal[2]) < 0.9 else (1, 0, 0)))
        z = surfaces.cross(normal, x)
        cap = 1 - math.cos(math.radians(spread))
        size = (
            flower_size if flower_size is not None else radius * math.sqrt(2 * cap / count) * 2.14
        )
        _require(_num(size) and size > 0, "单朵直径应为正数")

        def along(p, v, d):
            return tuple(a + b * d for a, b in zip(p, v))

        for i in range(count):
            a = i * math.pi * (3 - math.sqrt(5))
            h = 1 - cap * i / max(count - 1, 1)
            v = tuple(
                h * n + math.sqrt(1 - h * h) * (u * math.cos(a) + w * math.sin(a))
                for n, u, w in zip(normal, x, z)
            )
            side = surfaces.unit(
                surfaces.cross(v, x if abs(sum(a * b for a, b in zip(v, x))) < 0.92 else z)
            )
            up = surfaces.cross(v, side)
            p = along(center, v, radius * (1 + 0.024 * math.sin(i * 4)))
            length = size * (0.48 + 0.038 * math.cos(3 * i))
            label = f"{name}{i+1}"
            self.rod(stem, center, p, size * 0.034, tip=size * 0.022, name=label + "梗")
            self.ellipsoid(core, [size * 0.185] * 3, along(p, v, size * 0.043), name=label + "心")
            for j in range(petals):
                b = a + j * math.tau / petals
                d = tuple(math.cos(b) * u + math.sin(b) * w for u, w in zip(side, up))
                axis = surfaces.cross(v, d)
                path = [
                    along(along(p, d, length * q), v, length * rise)
                    for q, rise in [(0, 0), (0.54, 0.33), (0.78, 0.25), (1, 0.16)]
                ]
                self.petal(
                    keys[i % len(keys)],
                    path,
                    length * min(1.15, 4.36 / petals),
                    size * 0.028,
                    axis=axis,
                    steps=10,
                    cup=length * 0.16,
                    twist=7 * math.sin(i + j),
                    name=label + "瓣",
                )
        return self

    def add(self, other, offset=ZERO, prefix=""):
        """Reuse another object, importing its materials and palettes by name."""
        _require(other is not self and _vector(offset) and isinstance(prefix, str), "组合参数无效")
        source = other.checked()
        dest = copy.deepcopy(self.data)
        for k, v in source["materials"].items():
            _require(dest["materials"].get(prefix + k, v) == v, "材质冲突，请指定 prefix")
            dest["materials"][prefix + k] = copy.deepcopy(v)
        for name, colors in source["palettes"].items():
            row = dest["palettes"].setdefault(name, {})
            for k, color in colors.items():
                _require(row.get(prefix + k, color) == color, "配色冲突，请指定 prefix")
                row[prefix + k] = color
        for p in copy.deepcopy(source["parts"]):
            p["name"] = prefix + p["name"]
            p["material"] = prefix + p["material"]
            p["center"] = [x + y for x, y in zip(p["center"], offset)]
            dest["parts"].append(p)
        check = inspect_data(dest)
        _require(check["ok"], " / ".join(check["errors"]))
        self.data = dest
        return self

    def repeat(self, name, offset=ZERO, count=2, mirror=""):
        """Copy a named set, counting the original. Mirror about world X=0 or Z=0."""
        _require(
            mirror in ("", "x", "z")
            and type(count) is int
            and 2 <= count <= 600
            and (not mirror or count == 2)
            and _vector(offset),
            "阵列参数无效",
        )
        rows = [p for p in self.data["parts"] if p["name"] == name]
        _require(
            rows and len(rows) * (count - 1) + len(self.data["parts"]) <= 600,
            "找不到部件或阵列超限",
        )
        for i in range(1, count):
            for part in rows:
                p = copy.deepcopy(part)
                xyz = list(p["center"])
                if mirror:
                    axis = 0 if mirror == "x" else 2
                    xyz[axis] *= -1
                    p["mirror"] = "".join(sorted(set(p["mirror"]) ^ {mirror}))
                    p["rotate"] = [v if j == axis else -v for j, v in enumerate(p["rotate"])]
                p["center"] = [v + i * o for v, o in zip(xyz, offset)]
                self.data["parts"].append(p)
        return self

    def inspect(self):
        return inspect_data(self.data)

    def checked(self):
        report = self.inspect()
        _require(report["ok"], " / ".join(report["errors"]))
        return self.data

    def export(self, path="design.json", *, overwrite=False):
        raw = json.dumps(self.checked(), ensure_ascii=False, allow_nan=False, indent=2)
        _require(len(raw.encode()) < 4_000_000, "文件超过 4 MB")
        return _save(path, (raw + "\n").encode(), overwrite)

    @classmethod
    def load(cls, path):
        _require(Path(path).stat().st_size <= 4_000_000, "文件超过 4 MB")
        obj = cls("")
        obj.data = json.loads(Path(path).read_text("utf-8-sig"))
        obj.checked()
        return obj

    def preview(self, path="preview.html", *, overwrite=False):
        return gallery([self], path, overwrite=overwrite)

    def render(
        self,
        output="renders",
        *,
        angle=None,
        view=None,
        palette="原色",
        width=960,
        height=900,
        overwrite=False,
    ):
        _require(view in (None, "front", "top", "side", "back"), "视图无效")
        _require(palette == "原色" or palette in self.data["palettes"], "配色不存在")
        _require(angle is None or _num(angle, 36000), "角度无效")
        front = self.data["front"] or 0
        if view or angle is not None:
            a = (
                angle
                if angle is not None
                else front + dict(front=0, side=90, top=0, back=180)[view]
            )
            views = [
                (
                    "top" if view == "top" else f"{a%360:g}deg",
                    a,
                    90 if view == "top" else 0 if view else 22,
                )
            ]
        else:
            views = [
                ("angled", front + 32, 22),
                ("front", front, 0),
                ("side", front + 90, 0),
                ("back", front + 180, 0),
                ("top", front, 90),
            ]
        return snapshots(
            [self], output, [(n, 0, a, e, palette) for n, a, e in views], width, height, overwrite
        )


def _html(objects, placements=None, title="作品合影", subtitle=None, *, review=None):
    _require(1 <= len(objects) <= 12, "每页 1–12 件作品")
    if placements is not None:
        _require(
            len(placements) == len(objects) and all(_vector(v, 3, 360) for v in placements),
            "每件作品需要一个 [x,z,角度] 摆位",
        )
    payload = dict(
        review=review,
        objects=[o.checked() for o in objects],
        placements=placements,
        title=title,
        subtitle=subtitle or f"共 {len(objects)} 件作品",
    )
    data = base64.b64encode(
        json.dumps(payload, ensure_ascii=False, allow_nan=False).encode()
    ).decode()
    read = lambda f: (ROOT / f).read_text("utf8")
    return (
        read("review.html" if review else "viewer.html")
        .replace("/*BUNDLE*/", read("three.min.js").replace("</script", "<\\/script"))
        .replace("/*VIEWER*/", read("viewer.js"))
        .replace("__DATA__", data)
    )


def gallery(
    objects,
    path="preview.html",
    placements=None,
    *,
    title="作品合影",
    subtitle=None,
    overwrite=False,
):
    return _save(path, _html(objects, placements, title, subtitle).encode(), overwrite)


def snapshots(objects, output, shots, width=1100, height=900, overwrite=False, placements=None):
    try:
        from playwright.sync_api import sync_playwright
        from setup_render import launch_browser
    except ImportError as e:
        raise RuntimeError(
            "PNG 需要 Playwright，请先运行 python setup_render.py 或使用离线 HTML"
        ) from e
    _require(
        all(type(n) is int and 256 <= n <= 3200 for n in [width, height]), "图片宽高须为 256–3200"
    )
    html = _html(objects, placements)
    result = []
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page(offline=True, service_workers="block")
        page.set_content(html)
        for name, index, a, e, palette in shots:
            _require(re.fullmatch(r"[\w.-]+", name) and -1 <= index < len(objects), "视图参数无效")
            raw = page.evaluate("q=>window.takeShot(q)", [index, a, e, palette, width, height])
            png = base64.b64decode(raw, validate=True)
            _require(png.startswith(b"\x89PNG"), "渲染失败")
            result.append(_save(Path(output) / (name + ".png"), png, overwrite))
        browser.close()
    return result


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="检查纯数据作品，生成独立网页或 PNG")
    parser.add_argument("file")
    parser.add_argument("--html")
    parser.add_argument("--png")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    try:
        obj = Furniture.load(args.file)
        print(json.dumps(obj.inspect(), ensure_ascii=False))
        if args.html:
            obj.preview(args.html, overwrite=args.overwrite)
        if args.png:
            obj.render(args.png, overwrite=args.overwrite)
    except (ValueError, OSError, RuntimeError) as exc:
        parser.error(str(exc))
