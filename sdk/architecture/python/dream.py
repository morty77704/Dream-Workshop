"""Dream Workshop 0.26 — an offline Python interface for dream/1 plans."""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from typing import NamedTuple

__version__ = "0.26"
_ROOT = Path(__file__).resolve().parent
_RUGS = {160, 161, 162}
_SIDES = ("north", "east", "south", "west")


def _json(data, pretty=False):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2 if pretty else None)


def _run(script, args, data):
    node = shutil.which("node")
    if not node:
        raise RuntimeError("验房和空间查询需要 Node.js 18+，请检查 node 命令。")
    result = subprocess.run(
        [node, str(_ROOT / script), *args],
        input=_json(data).encode(),
        capture_output=True,
        timeout=60,
    )
    if result.returncode and not (
        script == "inspect.cjs" and result.returncode == 1 and result.stdout
    ):
        raise ValueError((result.stderr or result.stdout).decode("utf8", "replace").strip())
    return json.loads(result.stdout)


def _number(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f"需要有限数值，收到 {v!r}")
    return v


def _gap(n):
    if _number(n) < 0:
        raise ValueError("间距不能为负数")
    return n


def _scale(s):
    values = list(s) if isinstance(s, (list, tuple)) else [s] * 3
    if len(values) != 3 or not all(0.25 <= _number(n) <= 3 for n in values):
        raise ValueError("缩放范围 0.25–3，填写单值或三个数值")
    return values


def _write(path, data, overwrite):
    path = Path(path)
    payload = (_json(data, True) + "\n").encode()
    if not overwrite:
        with path.open("xb") as stream:
            stream.write(payload)
    else:
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                tmp = Path(stream.name)
                stream.write(payload)
            os.replace(tmp, path)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
    return path


class Placement(NamedTuple):
    x: float
    z: float
    angle: float


class Report(dict):
    @property
    def ready(self):
        return self["ready"]

    @property
    def issues(self):
        return self["issues"]

    def summary(self):
        return "\n".join(
            [f"错误 {self['errors']} · 提醒 {self['warnings']} · ready={self.ready}"]
            + [f"{i['where']} {i['path']} {i['message']}  {i['hint']}" for i in self.issues]
        )


class InspectionError(ValueError):
    def __init__(self, report):
        self.report = report
        super().__init__(report.summary())


class Model:
    def __init__(self, key, data):
        self.id = int(key)
        self.name = data["name"]
        self.size = tuple(data["size"])
        self.category = data["category"]
        self.tags = tuple(data["tags"])
        self.style = data["style"]
        self.variants = {v["key"]: v["name"] for v in data["variants"]}

    def __repr__(self):
        return f"{self.id} {self.name} {self.size} {self.style}"


class Catalog:
    def __init__(self):
        data = json.loads((_ROOT / "catalog.json").read_text("utf-8"))
        self.models = {int(k): Model(k, v) for k, v in data["furniture"].items()}
        self.by_name = {m.name: m for m in self.models.values()}
        self.fixtures = data["fixtures"]
        self.materials = {k: {v["id"]: v for v in data[k]} for k in ("walls", "floors", "facades")}

    def get(self, ref):
        if isinstance(ref, Model):
            return ref
        if isinstance(ref, int) and not isinstance(ref, bool) and ref in self.models:
            return self.models[ref]
        if isinstance(ref, str) and ref in self.by_name:
            return self.by_name[ref]
        raise ValueError(f"未收录家具 {ref!r}，请先用 catalog.search() 查询")

    def search(self, query="", category=None):
        return [
            m
            for m in self.models.values()
            if (not category or m.category == category)
            and query.casefold()
            in " ".join(
                [
                    str(m.id),
                    m.name,
                    m.style,
                    m.category,
                    *m.tags,
                    *m.variants.keys(),
                    *m.variants.values(),
                ]
            ).casefold()
        ]

    def finish(self, group, key, variant=0):
        entry = self.materials[group].get(key)
        if not entry or type(variant) is not int or not 0 <= variant < len(entry["variants"]):
            raise ValueError(f'未知材质或色号 {key}:{variant}，请查 catalog.materials["{group}"]')
        return f"{key}:{variant}"


catalog = Catalog()


class House:
    def __init__(self, name, *, roof=None):
        self.data = {"format": "dream/1", "name": name, "levels": []}
        if roof is not None:
            self.data["roof"] = dict(roof)
        self.floors = []

    @classmethod
    def load(cls, path):
        raw = json.loads(Path(path).read_text("utf-8-sig"))
        if not isinstance(raw, dict) or raw.get("format") != "dream/1":
            raise ValueError("请载入 dream/1 设计稿 plan.json")
        house = cls(raw.get("name", ""))
        house.data = raw
        house.floors = [Floor(house, i, data) for i, data in enumerate(raw["levels"])]
        return house

    def add_floor(self, height=2.85, *, facade="lime", variant=0):
        _number(height)
        if (
            (not self.floors and height != 2.85)
            or not 2.5 <= height <= 4.5
            or abs(height * 20 - round(height * 20)) > 1e-7
        ):
            raise ValueError("一楼固定 2.85 米，楼上 2.5–4.5 米，步进 0.05 米")
        data = {"height": height, "facade": catalog.finish("facades", facade, variant), "rooms": []}
        floor = Floor(self, len(self.floors), data)
        self.data["levels"].append(data)
        self.floors.append(floor)
        return floor

    def inspect(self):
        return Report(_run("inspect.cjs", ["-", "--json"], self.data))

    def export(self, path="plan.json", *, overwrite=False):
        report = self.inspect()
        if not report.ready:
            raise InspectionError(report)
        return _write(path, self.data, overwrite)

    def save_draft(self, path="draft.json", *, overwrite=False):
        return _write(path, self.data, overwrite)


class Floor:
    def __init__(self, house, index, data):
        self.house, self.index, self.data = house, index, data
        self.rooms = [Room(self, j, r) for j, r in enumerate(data["rooms"])]

    def room(self, name, x=None, z=None, width=None, depth=None, *, points=None):
        if points is None:
            rect = [_number(n) for n in (x, z, width, depth)]
            if min(width, depth) <= 0:
                raise ValueError("房间宽深必须为正")
            data = {"name": name, "rect": rect}
        else:
            if any(v is not None for v in (x, z, width, depth)):
                raise ValueError("矩形和顶点只能二选一")
            ps = [[_number(a), _number(b)] for a, b in points]
            if len(ps) < 3:
                raise ValueError("至少需要三个顶点")
            data = {"name": name, "points": ps}
        room = Room(self, len(self.rooms), data)
        self.data["rooms"].append(data)
        self.rooms.append(room)
        return room

    def _link(self, **data):
        if not self.index:
            raise ValueError("楼梯和挑空由上层接收")
        self.data.setdefault("links", []).append(data)
        return data

    def stair(self, x, z, turn=0, style="oak"):
        return self._link(type="stair", x=x, z=z, turn=turn, style=style)

    def void(self, x, z, width, depth, style="iron"):
        return self._link(type="void", x=x, z=z, w=width, d=depth, style=style)


class Room:
    def __init__(self, floor, index, data):
        self.floor, self.index, self.data = floor, index, data
        self.items = [Item(self, row) for row in data.get("items", [])]

    @property
    def points(self):
        if "rect" not in self.data:
            return self.data["points"]
        x, z, w, d = self.data["rect"]
        return [(x, z), (x + w, z), (x + w, z + d), (x, z + d)]

    def bounds(self):
        xs, zs = zip(*self.points)
        return min(xs), min(zs), max(xs), max(zs)

    def _edge(self, side):
        if isinstance(side, str):
            if "rect" not in self.data:
                raise ValueError("多边形请用从 0 开始的墙序号")
            side = _SIDES.index(side)
        if type(side) is not int or not 0 <= side < len(self.points):
            raise ValueError("墙序号超出范围")
        return side

    def edge(self, side):
        k = self._edge(side)
        return self.points[k], self.points[(k + 1) % len(self.points)]

    def on_wall(self, side, fraction=0.5):
        if not 0 <= _number(fraction) <= 1:
            raise ValueError("墙上位置为 0 到 1 的比例")
        a, b = self.edge(side)
        return tuple(round(p + (q - p) * fraction, 8) for p, q in zip(a, b))

    def wallpaper(self, key, variant=0, *, side=None):
        code = catalog.finish("walls", key, variant)
        if side is None:
            self.data["wall"] = code
        else:
            self.data.setdefault("accents", {})[str(self._edge(side))] = code
        return self

    def flooring(self, key, variant=0, angle=0):
        self.data.update(floor=catalog.finish("floors", key, variant), angle=angle)
        return self

    def patch(self, x, z, w, d, key, variant=0, angle=0):
        return self._append("patches", [x, z, w, d, catalog.finish("floors", key, variant), angle])

    def _append(self, key, row):
        self.data.setdefault(key, []).append(row)
        return self

    def door(self, x, z, kind="oak", opened=False):
        return self._append("doors", [x, z, kind, opened])

    def window(self, x, z, kind="classic", curtains=False):
        return self._append("windows", [x, z, kind, curtains])

    def railing(self, side, style="oak"):
        return self._append("rails", [self._edge(side), style])

    def _new(self, ref, x, z, angle, variant, scale):
        model = catalog.get(ref)
        if (x is None) != (z is None):
            raise ValueError("X、Z 必须同时提供")
        if x is None:
            l, t, r, b = self.bounds()
            x, z = (l + r) / 2, (t + b) / 2
        _scale(scale)
        row = [
            model.id,
            _number(x),
            _number(z),
            _number(angle),
            variant,
            list(scale) if isinstance(scale, (tuple, list)) else scale,
        ]
        return Item(self, row).style(variant)

    def _attach(self, item):
        self.items.append(item)
        self._append("items", item.row)
        return item

    def add(self, ref, x=None, z=None, angle=0, variant="original", scale=1):
        return self._attach(self._new(ref, x, z, angle, variant, scale))

    def _query(self, op, **params):
        return _run(
            "space.cjs",
            [],
            dict(
                op=op, plan=self.floor.house.data, floor=self.floor.index, room=self.index, **params
            ),
        )

    def free_area(self):
        return self._query("free")

    def find_space(self, item, *, near=None, angles=None, gap=0.04, step=0.1, avoid_windows=True):
        if not isinstance(item, Item):
            item = self._new(item, None, None, 0, "original", 1)
        if item.room is not self:
            raise ValueError("请传入本房间的家具或模型编号")
        if not 0.025 <= _number(step) <= 1:
            raise ValueError("搜索步长 0.025–1 米")
        res = self._query("find", **item._params(near, angles, gap, avoid_windows), step=step)
        return Placement(*res) if res is not None else None

    def place(self, ref, *, variant="original", scale=1, **options):
        item = self._new(ref, None, None, 0, variant, scale)
        item.avoid(**options)
        return self._attach(item)

    def distribute(self, items, axis="x", gap=0.1, center=None):
        items = list(items)
        if (
            axis not in ("x", "z")
            or not items
            or any(i.room is not self for i in items)
            or len(set(items)) != len(items)
        ):
            raise ValueError("请提供同室的不同家具，轴为 x 或 z")
        k = 0 if axis == "x" else 1
        l, t, r, b = self.bounds()
        x, z = ((l + r) / 2, (t + b) / 2) if center is None else map(_number, center)
        lengths = [i.extents()[k] * 2 for i in items]
        pos = (x, z)[k] - (sum(lengths) + _gap(gap) * (len(items) - 1)) / 2
        for item, n in zip(items, lengths):
            item.move_to(pos + n / 2, z) if k == 0 else item.move_to(x, pos + n / 2)
            pos += n + gap
        return items


class Item:
    def __init__(self, room, row):
        self.room, self.row = room, row
        self._wall = None

    @property
    def model(self):
        return catalog.get(self.row[0])

    @property
    def x(self):
        return self.row[1]

    @property
    def z(self):
        return self.row[2]

    @property
    def angle(self):
        return self.row[3] if len(self.row) > 3 else 0

    @property
    def size(self):
        factors = _scale(self.row[5] if len(self.row) > 5 else 1)
        return tuple(v * s for v, s in zip(self.model.size, factors))

    def _set(self, k, value):
        while len(self.row) <= k:
            self.row.append((0, "original", 1)[len(self.row) - 3])
        self.row[k] = value
        return self

    def style(self, variant):
        for key, name in self.model.variants.items():
            if variant in (key, name):
                return self._set(4, key)
        raise ValueError(f"{self.model.name} 可用款式 {list(self.model.variants)}")

    def rotate(self, angle):
        return self._set(3, _number(angle))

    def move_to(self, x, z, angle=None):
        x, z = _number(x), _number(z)
        if angle is not None:
            self.rotate(angle)
        self.row[1:3] = [x, z]
        self._wall = None
        return self

    def extents(self):
        w, _, d = self.size
        a = math.radians(self.angle)
        c, s = abs(math.cos(a)), abs(math.sin(a))
        return (w * c + d * s) / 2, (w * s + d * c) / 2

    def bounds(self):
        u, v = self.extents()
        return self.x - u, self.z - v, self.x + u, self.z + v

    def distance_to(self, target):
        l, t, r, b = self.bounds()
        if isinstance(target, Item):
            if self.room.floor is not target.room.floor:
                raise ValueError("只计算同层距离")
            x, z, u, v = target.bounds()
            return math.hypot(max(0, x - r, l - u), max(0, z - b, t - v))
        # Minimize point-to-box distance along the actual finite wall segment.
        (x, z), (u, v) = self.room.edge(target)

        def dist(f):
            a, c = x + (u - x) * f, z + (v - z) * f
            return math.hypot(max(0, l - a, a - r), max(0, t - c, c - b))

        lo, hi = 0.0, 1.0
        for _ in range(65):
            a, c = (2 * lo + hi) / 3, (lo + 2 * hi) / 3
            if dist(a) <= dist(c):
                hi = c
            else:
                lo = a
        return round(min(dist(0), dist(1), dist((lo + hi) / 2)), 7)

    def center(self):
        if self._wall:
            return self.against(*self._wall)
        l, t, r, b = self.room.bounds()
        return self.move_to((l + r) / 2, (t + b) / 2)

    def against(self, side, gap=0.15, fraction=0.5):
        (x, z), (a, b) = self.room.edge(side)
        length = math.hypot(a - x, b - z)
        if not length:
            raise ValueError("墙长必须大于 0")
        nx, nz = (z - b) / length, (a - x) / length
        u, v = self.extents()
        offset = abs(nx) * u + abs(nz) * v + _gap(gap)
        px, pz = self.room.on_wall(side, fraction)
        self.move_to(px + nx * offset, pz + nz * offset)
        self._wall = side, gap
        return self

    def corner(self, corner, gap=0.15):
        if "rect" not in self.room.data or corner not in (
            "northwest",
            "northeast",
            "southwest",
            "southeast",
        ):
            raise ValueError("矩形房间可用 northwest/northeast/southwest/southeast")
        u, v = self.extents()
        l, t, r, b = self.room.bounds()
        _gap(gap)
        return self.move_to(
            l + u + gap if corner.endswith("west") else r - u - gap,
            t + v + gap if corner.startswith("north") else b - v - gap,
        )

    def _relative(self, other, dx, dz, gap):
        if other.room is not self.room or other is self:
            raise ValueError("参照物须是同房间的另一件家具")
        u, v = self.extents()
        a, b = other.extents()
        length = (u + a) * abs(dx) + (v + b) * abs(dz) + _gap(gap)
        return self.move_to(other.x + dx * length, other.z + dz * length)

    def left_of(self, other, gap=0.1):
        return self._relative(other, -1, 0, gap)

    def right_of(self, other, gap=0.1):
        return self._relative(other, 1, 0, gap)

    def in_front_of(self, other, gap=0.1, *, facing=None):
        a = math.radians(other.angle if facing is None else _number(facing))
        return self._relative(other, math.sin(a), math.cos(a), gap)

    def align(self, other, edge="x"):
        if self.room is not other.room:
            raise ValueError("参照物须在同房间")
        if edge in ("x", "z"):
            return self.move_to(other.x, self.z) if edge == "x" else self.move_to(self.x, other.z)
        k = ("west", "north", "east", "south").index(edge)
        delta = other.bounds()[k] - self.bounds()[k]
        return (
            self.move_to(self.x + delta, self.z)
            if k % 2 == 0
            else self.move_to(self.x, self.z + delta)
        )

    def _params(self, near, angles, gap, windows):
        nx, nz = (self.x, self.z) if near is None else near
        turns = [self.angle] if angles is None else [_number(v) for v in angles]
        if not 1 <= len(turns) <= 16:
            raise ValueError("一次可试 1–16 个角度")
        return dict(
            size=self.size,
            near=[_number(nx), _number(nz)],
            angles=turns,
            gap=_gap(gap),
            avoidWindows=bool(windows),
            rug=self.model.id in _RUGS,
            skip=self.room.items.index(self) if self in self.room.items else -1,
        )

    def collisions(self, *, gap=0, avoid_windows=False):
        return self.room._query("check", **self._params(None, None, gap, avoid_windows))

    def avoid(self, **options):
        pos = self.room.find_space(self, **options)
        if pos is None:
            raise ValueError(f"{self.model.name} 未找到合适空位，未改变布置")
        return self.move_to(*pos)
