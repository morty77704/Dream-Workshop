"""Advisory design checks. No placement, validation or export policy changes."""

from __future__ import annotations

import math
import re
from dream import _RUGS


def _entry(floor, room, item, path, tags, code, message, hint="", severity="advice", **extra):
    return dict(
        floor=floor,
        room=room,
        item=item,
        path=path,
        tags=tags,
        code=code,
        message=message,
        hint=hint,
        severity=severity,
        **extra,
    )


def _location(path):
    m = re.match(r"levels\[(\d+)\](?:\.rooms\[(\d+)\])?", path)
    if not m:
        return None, None
    return int(m[1]) + 1, int(m[2]) if m[2] else None


def _diagnostic(house, issue):
    n, j = _location(issue["path"])
    room = ""
    if n and n <= len(house.floors) and j is not None and j < len(house.floors[n - 1].rooms):
        room = house.floors[n - 1].rooms[j].data.get("name", "")
    return _entry(
        n,
        room,
        "",
        issue["path"],
        ["需修正"],
        issue["code"],
        issue["message"],
        issue["hint"],
        issue["severity"],
        related=issue.get("related"),
    )


def door_sides(level, door):
    """Sample perpendicular to the compiled opening, including diagonal walls."""
    from dream_preview import inside

    (x, z), (u, v) = door["a"], door["b"]
    step = 0.001 / math.hypot(u - x, v - z)
    sides = []
    for sign in (-1, 1):
        px, pz = (x + u) / 2 + sign * (v - z) * step, (z + v) / 2 - sign * (u - x) * step
        sides.append(
            next(((level.index, r.index) for r in level.rooms if inside(px, pz, r.points)), None)
        )
    return sides


def _connections(house, specs):
    """Take a small step to either side of the compiled door, also on diagonal edges."""
    from dream_preview import inside

    graph = {(i, j): set() for i, level in enumerate(house.floors) for j in range(len(level.rooms))}
    entrances = set()
    vertical = set()

    def owner(i, x, z):
        return next(((i, r.index) for r in house.floors[i].rooms if inside(x, z, r.points)), None)

    def connect(a, b):
        graph[a].add(b)
        graph[b].add(a)

    for i, spec in enumerate(specs):
        for door in spec["doors"]:
            a, b = door_sides(house.floors[i], door)
            if a and b and a != b:
                connect(a, b)
            elif i == 0 and bool(a) != bool(b):
                entrances.add(a or b)
        for link in spec["links"]:
            if link["type"] != "stair" or not link["upper"] or i == 0:
                continue
            a, b = (owner(f, link["x"], link["z"]) for f in (i - 1, i))
            if a and b:
                connect(a, b)
                vertical.add(i)

    rows = []
    if not entrances:
        rows.append(
            _entry(
                1,
                "",
                "",
                "levels[0]",
                ["缺少入口"],
                "NO_ENTRANCE",
                "一楼没有连接室外的门或门洞。",
                "可在一楼外墙增加入口，共墙门只连接室内。",
            )
        )
    for i in range(1, len(specs)):
        if i not in vertical:
            rows.append(
                _entry(
                    i + 1,
                    "",
                    "",
                    f"levels[{i}].links",
                    ["楼层不通"],
                    "NO_STAIR",
                    f"{i}F 和 {i+1}F 之间没有可用楼梯。",
                    "在上层声明楼梯，挑空不能通行。",
                )
            )

    def reachable(start):
        seen = set(start)
        pending = list(start)
        while pending:
            for node in graph[pending.pop()] - seen:
                seen.add(node)
                pending.append(node)
        return seen

    # With no entrance, diagnose separated components without flagging every
    # room in a single connected interior as unreachable.
    connected = reachable(entrances)
    if not entrances and graph:
        left, groups = set(graph), []
        while left:
            group = reachable([min(left)])
            groups.append(group)
            left -= group
        connected = max(groups, key=len)
    for i, j in sorted(graph):
        if (i, j) in connected and (graph[i, j] or (i, j) in entrances or len(graph) == 1):
            continue
        isolated = not graph[i, j]
        code, tag = ("ISOLATED_ROOM", "孤立房间") if isolated else ("UNREACHABLE_ROOM", "房间不通")
        reason = (
            "没有门或楼梯与其他空间连接。"
            if isolated
            else ("无法从一楼入口到达。" if entrances else "与最大连通区域分离。")
        )
        r = house.floors[i].rooms[j]
        rows.append(
            _entry(
                i + 1,
                r.data.get("name", ""),
                "",
                f"levels[{i}].rooms[{j}]",
                [tag],
                code,
                reason,
                "检查共墙门、门洞和楼梯位置。",
            )
        )
    return rows


def _box(x, z, angle, w, d):
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    return [
        (x + u * c + v * s, z - u * s + v * c)
        for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))
    ]


def _intersects(a, b):
    # Separating axes of the two rectangles. Edge contact is allowed.
    for poly in (a, b):
        for (x, z), (u, v) in zip(poly[:2], poly[1:3]):

            def project(points):
                return [px * (v - z) - pz * (u - x) for px, pz in points]

            p, q = project(a), project(b)
            if min(max(p), max(q)) <= max(min(p), min(q)) + 1e-8:
                return False
    return True


def _footprint(item):
    w, _, d = item.size
    return _box(item.x, item.z, item.angle, w, d)


def _station(item):
    # A strip 60 cm deep, up to 60 cm wide, centered on the useful side.
    w, _, d = item.size
    if item.model.front % 180 == 90:
        w, d = d, w
    a = math.radians(item.facing)
    dist = d / 2 + 0.30
    return _box(
        item.x + math.sin(a) * dist,
        item.z + math.cos(a) * dist,
        item.facing,
        min(0.60, w) - 1e-6,
        0.60 - 1e-6,
    )


def _fits(poly, outline):
    from dream_preview import inside

    if not all(inside(x, z, outline) for x, z in poly):
        return False

    # Include concave notches crossing a strip even if all corners are inside.
    def cross(a, b, p):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])

    for a, b in zip(outline, outline[1:] + outline[:1]):
        if inside(*a, poly):
            return False
        for c, d in zip(poly, poly[1:] + poly[:1]):
            if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0:
                return False
    return True


def access(level, spec):
    blocked = {}
    for room in level.rooms:
        boxes = [(o, _footprint(o)) for o in room.items if o.model.id not in _RUGS]
        for k, item in enumerate(room.items):
            if item.model.direction_role != "柜门或抽屉" and item.model.id not in (24, 25, 29, 122):
                continue
            strip = _station(item)
            barriers = []
            if not _fits(strip, room.points):
                barriers.append("房间边界")
            for other, box in boxes:
                if other is not item and _intersects(strip, box):
                    barriers.append(other.model.name)
            for link in spec["links"]:
                x, z, u, v = link["reserved"]
                if _intersects(strip, _box((x + u) / 2, (z + v) / 2, 0, u - x, v - z)):
                    barriers.append("楼梯预留区" if link["type"] == "stair" else "挑空")
            if barriers:
                blocked[room.index, k] = barriers
    return blocked


def visual_checks(house, floor=None):
    from dream_preview import review

    if floor is not None and (type(floor) is not int or not 1 <= floor <= len(house.floors)):
        raise ValueError("楼层从 1 开始")
    try:
        report = house.inspect()
    except (ValueError, TypeError, OverflowError) as exc:
        return [_entry(None, "", "", "$", ["需修正"], "INVALID_DATA", str(exc), severity="error")]

    result, specs = [], []
    # Keep actionable inspection diagnostics, including malformed windows,
    # rather than propagating a secondary diagram compiler error.
    errors = [e for e in report.issues if e["severity"] == "error"]
    unsafe = set()
    for issue in errors:
        if issue["code"] not in {"BOUNDS", "HEIGHT", "LINK_ITEM", "PENDING", "VARIANT"}:
            unsafe.add(_location(issue["path"])[0])
    for i, level in enumerate(house.floors, 1):
        if i in unsafe or None in unsafe:
            continue
        try:
            spec, flags = review(house, i, report)
        except (ValueError, IndexError, KeyError, TypeError, OverflowError) as exc:
            result.append(
                _entry(
                    i,
                    "",
                    "",
                    f"levels[{i-1}]",
                    ["需修正"],
                    "GEOMETRY",
                    str(exc),
                    "修复这层几何后重试。",
                    "error",
                )
            )
            continue
        specs.append(spec)
        for (j, k), tags in sorted(flags.items()):
            room = level.rooms[j]
            path = f"levels[{i-1}].rooms[{j}].items[{k}]"
            obstacles = spec["blocked"].get((j, k), [])
            detail = "、".join(tags)
            hint = "结合实景复查摆放。"
            if obstacles:
                detail += "。正面 0.60 米操作区遇到" + "、".join(obstacles)
                hint = "尝试转向或移位，给正面留出操作空间。"
            result.append(
                _entry(
                    i,
                    room.data.get("name", ""),
                    room.items[k].model.name,
                    path,
                    tags,
                    "FRONT_SPACE" if obstacles else "ITEM_REVIEW",
                    detail,
                    hint,
                    blockers=obstacles,
                )
            )
    result.extend(_diagnostic(house, e) for e in errors)
    if specs and len(specs) == len(house.floors):
        result.extend(_connections(house, specs))
    return [row for row in result if floor is None or row["floor"] in (None, floor)]


if __name__ == "__main__":
    import argparse
    import json
    import sys
    from dream import House

    sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="住宅连通性与家具操作空间检查")
    parser.add_argument("plan")
    parser.add_argument("--floor", type=int)
    args = parser.parse_args()
    try:
        rows = visual_checks(House.load(args.plan), args.floor)
    except (ValueError, KeyError, TypeError, OSError, AttributeError, RuntimeError) as exc:
        parser.error(str(exc))
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    raise SystemExit(int(any(r["severity"] == "error" for r in rows)))
