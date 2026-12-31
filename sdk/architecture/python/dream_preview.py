"""Standalone SVG review sheets for dream/1. Only validated numbers form SVG geometry."""

from __future__ import annotations

import argparse
from html import escape
import math
from pathlib import Path
import re

from dream import House, _run, _RUGS

INK = "#183e39"
TEAL = "#08796b"
AMBER = "#b7611a"
RED = "#b33b32"
FONT = "Microsoft YaHei, PingFang SC, Noto Sans CJK SC, Arial, sans-serif"


def clean(s):
    return escape(re.sub(r"[\x00-\x1f\ufffe\uffff]", " ", str(s)))


def number(n):
    return f"{n:.2f}".rstrip("0").rstrip(".")


def area(ps):
    return abs(sum(x * v - u * z for (x, z), (u, v) in zip(ps, ps[1:] + ps[:1]))) / 2


def inside(x, z, ps):
    hit = False
    for (a, b), (c, d) in zip(ps, ps[1:] + ps[:1]):
        if (b > z) != (d > z) and x < a + (z - b) * (c - a) / (d - b):
            hit = not hit
    return hit


def heading(item):
    # Front marker is independent of model rotation for models without a front.
    if item.facing is None:
        return None
    a = math.radians(item.facing)
    return math.sin(a), math.cos(a)


def near_wall(item):
    """Advisory only. Test the ray from the leading occupied edge, not a walking route."""
    if item.model.direction_role not in ("柜门或抽屉", "开放面", "座位朝向", "使用侧"):
        return False
    dx, dz = heading(item)
    u, v = item.extents()
    edge = min(u / max(abs(dx), 1e-12), v / max(abs(dz), 1e-12))
    x, z = item.x + dx * (edge + 0.4), item.z + dz * (edge + 0.4)
    return not inside(x, z, item.room.points)


def review(house, floor, report=None):
    if type(floor) is not int or not 1 <= floor <= len(house.floors):
        raise ValueError("楼层从 1 开始")
    level = house.floors[floor - 1]
    spec = _run("space.cjs", [], dict(op="diagram", plan=house.data, floor=floor - 1))
    risks = {}

    def flag(key, reason):
        if reason not in risks.setdefault(key, []):
            risks[key].append(reason)

    report = house.inspect() if report is None else report
    for issue in report.issues:
        for field in ["path", "related"]:
            m = re.match(r"levels\[(\d+)\]\.rooms\[(\d+)\]\.items\[(\d+)\]", issue.get(field, ""))
            if m and int(m[1]) == floor - 1:
                label = {
                    "BOUNDS": "越界",
                    "OVERLAP": "重叠",
                    "DOOR_SPACE": "挡门",
                    "LINK_ITEM": "占用楼梯或挑空",
                    "HEIGHT": "超高",
                    "VARIANT": "款式无效",
                }.get(issue["code"], "待检查")
                flag((int(m[2]), int(m[3])), label)
    for j, k in spec["warnings"]:
        flag((j, k), "遮窗")
    for r in level.rooms:
        for k, o in enumerate(r.items):
            if near_wall(o):
                flag((r.index, k), "朝墙")
    from dream_review import access, door_sides
    spec["entries"] = [door for door in spec["doors"] if floor == 1 and door_sides(level,door).count(None) == 1]
    spec["blocked"] = access(level, spec)
    for key, barriers in spec["blocked"].items():
        if barriers != ["房间边界"] or "朝墙" not in risks.get(key, []):
            flag(key, "操作受阻")
    return spec, risks


def sheet(house, floor, report):
    level = house.floors[floor - 1]
    spec, risks = review(house, floor, report)
    rooms = level.rooms
    entries = [(r.index, k, o) for r in rooms for k, o in enumerate(r.items)]
    n = len(entries)
    ids = {(j, k): i for i, (j, k, o) in enumerate(entries, 1)}
    pending = sum(len(r.pending) for r in rooms)
    total = sum(area(r.points) for r in rooms)
    pts = [p for r in rooms for p in r.points]
    ll, tt = map(min, zip(*pts))
    rr, bb = map(max, zip(*pts))
    lot = house.data.get('lot') if floor == 1 else None
    if lot:
        ll,tt,rr,bb=lot['x'],lot['z'],lot['x']+lot['size'],lot['z']+lot['size']
    w, d = rr - ll, bb - tt
    H = max(930, 235 + len(rooms) * 55 + n * 24)
    scale = min(965 / w, 675 / d)
    ox, oy = 550 - (ll + rr) * scale / 2, 477 - (tt + bb) * scale / 2

    def pt(x, z):
        return (round(ox + x * scale, 3), round(oy + z * scale, 3))

    def poly(ps):
        return " ".join(f"{a},{b}" for a, b in (pt(*p) for p in ps))

    def rect(b, style):
        l, t, r, u = b
        x, y = pt(l, t)
        out(f'<rect x="{x}" y="{y}" width="{(r-l)*scale:.3f}" height="{(u-t)*scale:.3f}" {style}/>')

    def line(a, b, col, width=1, attr=""):
        out(
            f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{col}" stroke-width="{width}" {attr}/>'
        )

    def txt(x, y, s, size=15, col=INK, bold=False, anchor="start", attrs=""):
        out(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{650 if bold else 400}" text-anchor="{anchor}" fill="{col}" {attrs}>{clean(s)}</text>'
        )

    buf = []
    out = buf.append
    title = str(house.data.get("name") or "住宅")[:23]
    out(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="{H}" viewBox="0 0 1500 {H}" font-family="{FONT}"><title>{clean(title)} · {floor}F</title>'
    )
    out(
        f'<rect width="1500" height="{H}" fill="#f6f5ef"/><rect x="1092" width="408" height="{H}" fill="#fffefa"/>'
    )
    out(
        '<defs><pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M0 8L8 0" stroke="#a4b8b2" stroke-width="1"/></pattern><clipPath id="plan"><rect x="18" y="114" width="1055" height="732"/></clipPath></defs>'
    )
    out('<rect x="38" y="32" width="73" height="53" rx="10" fill="#1b534a"/>')
    txt(74, 68, f"{floor}F", 26, "white", True, "middle")
    txt(130, 56, title, 26, INK, True)
    txt(
        131,
        83,
        f'{len(rooms)} 间   /   {number(total)} m²   /   {n} 件家具   /   净高 {number(level.data.get("height",2.85))} m',
        15,
        "#58746b",
    )
    if floor == 1:
        count = len(spec["entries"])
        txt(676, 79, f"一楼入口 {count} 处" if count else "未找到一楼外门或门洞",
            15, TEAL if count else AMBER, True, "middle")
    txt(986, 52, "筑梦工坊    /    V0.36", 15, INK, True, "end")
    txt(986, 78, "平面预览     ·     每格 1 m", 14, "#627b73", False, "end")
    out('<path d="M1030 78L1042 48L1054 78L1042 71Z" fill="#20594c"/>')
    txt(1042, 41, "北", 13, INK, True, "middle")
    line((38, 106), (1054, 106), "#d3dcd3")
    out('<g clip-path="url(#plan)">')
    if lot:
        colors=dict(grass="#afc6a1",gravel="#cbbda8",stone="#bfbeb4",sand="#e6d6b8",water="#80b9b1",wood="#a78b6b")
        rect((ll,tt,rr,bb), f'fill="{colors[lot.get("ground","grass")]}" stroke="#536b56" stroke-width="2"')
        for p in lot.get("patches", []):
            x,z,w1,d1=p["x"],p["z"],p["w"],p["d"]
            cx,cy=pt(x,z)
            # Three.js rotates around +Y. The SVG vertical axis follows world +Z.
            out(f'<g transform="rotate({-p.get("angle",0)} {cx} {cy})">')
            if p.get("shape")=="ellipse":
                out(f'<ellipse cx="{cx}" cy="{cy}" rx="{w1*scale/2}" ry="{d1*scale/2}" fill="{colors[p["material"]]}"/>')
            else:rect((x-w1/2,z-d1/2,x+w1/2,z+d1/2),f'fill="{colors[p["material"]]}"')
            out("</g>")
        for o in lot.get("objects",[]):
            x,z=pt(o["x"],o["z"]);out(f'<ellipse transform="rotate({-o.get("angle",0)} {x} {z})" cx="{x}" cy="{z}" rx="{o.get("w",1)*scale/2}" ry="{o.get("d",1)*scale/2}" fill="#486c51" opacity=".7"/>')
        for i,row in enumerate(lot.get("items",[])):
            x,y=pt(row[1],row[2]);txt(x,y,f"庭{i+1}",12,INK,True,"middle")
    for r in rooms:
        out(
            f'<polygon points="{poly(r.points)}" fill="{["#f5e8d6","#e1eee8","#e7ebf0","#f4e4e2"][r.index%4]}" stroke="none"/>'
        )
    for axis in [0, 1]:
        start, end = (ll, rr) if not axis else (tt, bb)
        for i in range(math.floor(start), math.ceil(end) + 1):
            a, b = (pt(i, tt), pt(i, bb)) if not axis else (pt(ll, i), pt(rr, i))
            line(a, b, "#62736c", 0.7, 'opacity=".15"')
    # Openings are drawn over the wall lines. Show clearance on both sides.
    for r in rooms:
        out(
            f'<polygon points="{poly(r.points)}" fill="none" stroke="#37554d" stroke-width="5" stroke-linejoin="round"/>'
        )
    for a, b, style in spec["rails"]:
        line(pt(*a), pt(*b), "#fffefa", 6)
        line(pt(*a), pt(*b), "#53776c", 4, 'stroke-dasharray="3 4"')
    for door in spec["doors"]:
        a, b = door["a"], door["b"]
        dx, dz = b[0] - a[0], b[1] - a[1]
        h = 0.55 / math.hypot(dx, dz)

        def p(q, s):
            return q[0] - s * dz * h, q[1] + s * dx * h

        ps = [p(a, 1), p(b, 1), p(b, -1), p(a, -1)]
        out(
            f'<polygon points="{poly(ps)}" stroke="#a67740" stroke-dasharray="4 3" fill="#f2ca83" fill-opacity=".18"/>'
        )
        line(pt(*a), pt(*b), "#fffefa", 7)
        line(pt(*a), pt(*b), TEAL if door in spec["entries"] else "#b3814c", 1.7, 'stroke-dasharray="5 4"')
    for win in spec["windows"]:
        a, b = pt(*win["a"]), pt(*win["b"])
        line(a, b, "#468ba9", 8)
        line(a, b, "#e7f7ff", 4)
    for link in spec["links"]:
        l, t, r, b = link["area"]
        rect(link["reserved"], 'fill="none" stroke="#477b70" stroke-dasharray="5 3"')
        rect(link["area"], 'fill="url(#hatch)" stroke="#467467" stroke-width="2"')
        if link["type"] == "stair":
            for i in range(1, 13):
                x, z = l + (r - l) * i / 13, t + (b - t) * i / 13
                a, c = (pt(x, t), pt(x, b)) if link["turn"] % 2 else (pt(l, z), pt(r, z))
                line(a, c, "#89a29c")
            x, y = pt(link["x"], link["z"])
            turn = (link["turn"] + (2 if link["upper"] else 0)) % 4
            txt(
                x,
                y + 5,
                ("下" if link["upper"] else "上") + "↑→↓←"[turn],
                14,
                INK,
                True,
                "middle",
                'paint-order="stroke" stroke="#fffefa" stroke-width="5"',
            )
        else:
            x, y = pt(link["x"], link["z"])
            txt(x, y + 5, "挑空", 14, INK, True, "middle")

    # Place room names only where they fit; avoid hiding items and doorways.
    exclusions = [o.bounds() for _, _, o in entries] + [q["reserved"] for q in spec["links"]]
    for door in spec["doors"]:
        (x, z), (u, v) = door["a"], door["b"]
        exclusions.append((min(x, u) - 0.55, min(z, v) - 0.55, max(x, u) + 0.55, max(z, v) + 0.55))
    for r in rooms:
        name = str(r.data.get("name") or "房间")[:9]
        left, top, right, bottom = r.bounds()
        ww = (len(name) * 7.4 + 10) / scale
        hh = 14 / scale
        if right - left < 2 * ww or bottom - top < 2 * hh:
            continue
        candidates = []
        for i in range(17):
            for j in range(17):
                x = left + ww + (right - left - 2 * ww) * i / 16
                z = top + hh + (bottom - top - 2 * hh) * j / 16
                if any(
                    not inside(x + a * ww, z + b * hh, r.points)
                    for a in (-1, 0, 1)
                    for b in (-1, 0, 1)
                ):
                    continue
                if any(
                    x + ww > l and x - ww < u and z + hh > t and z - hh < v
                    for l, t, u, v in exclusions
                ):
                    continue
                candidates.append(((i - 8) ** 2 + (j - 8) ** 2, x, z))
        if candidates:
            _, x, z = min(candidates)
            px, py = pt(x, z)
            txt(
                px,
                py + 5,
                name,
                14,
                "#4c625c",
                True,
                "middle",
                'paint-order="stroke" stroke="#fffefa" stroke-width="4" stroke-opacity=".86"',
            )

    def tone(j, k):
        issues = risks.get((j, k), [])
        if any(v not in ("遮窗", "朝墙", "操作受阻") for v in issues):
            return RED
        return AMBER if issues else TEAL

    rugs = []
    for j, k, o in sorted(entries, key=lambda e: e[2].model.id not in _RUGS):
        x, y = pt(o.x, o.z)
        color = tone(j, k)
        rug = o.model.id in _RUGS
        num = ids[j, k]
        u, _, v = o.size
        a, b = u * scale / 2, v * scale / 2
        out(f"<g><title>{num:02} {clean(o.model.name)} · {clean(o.model.direction_role)}</title>")
        # The dotted outer frame is the rotated model's collision envelope.
        if o.angle % 90 and not rug:
            rect(
                o.bounds(),
                f'fill="none" stroke="{color}" stroke-opacity=".65" stroke-dasharray="3 3"',
            )
        fill = (
            "#fbefed"
            if color == RED
            else "#ffedce" if color == AMBER else "#c7ddd1" if rug else "#fffefa"
        )
        out(
            f'<rect x="{x-a}" y="{y-b}" width="{2*a}" height="{2*b}" rx="{min(a,b,5)}" fill="{fill}" stroke="{color}" stroke-width="1.5" transform="rotate({-o.angle} {x} {y})"/>'
        )
        direction = heading(o)
        if direction:
            dx, dz = direction
            theta = math.radians(o.model.front)
            radius = min(a / max(abs(math.sin(theta)), 1e-6), b / max(abs(math.cos(theta)), 1e-6))
            cx, cy = x + dx * radius, y + dz * radius
            out(
                f'<path transform="translate({cx} {cy}) rotate({-o.facing})" d="M-5 -4L0 5L5 -4Z" stroke="#fffefa" stroke-width="1.2" fill="{color}"/>'
            )
        if rug:
            rugs.append((x, y, o, color, num))
        else:
            txt(
                x,
                y + 4,
                f"{num:02}",
                min(13, max(9, min(a, b) * 0.85)),
                color,
                True,
                "middle",
                'paint-order="stroke" stroke="#fffefa" stroke-width="2.5"',
            )
        out("</g>")
    for x, y, o, color, num in rugs:
        l, t, r, b = o.bounds()
        # Keep floor covering labels off coffee tables and other objects.
        for u, v in [
            (l + 0.22, t + 0.18),
            (r - 0.22, t + 0.18),
            (l + 0.22, b - 0.18),
            (r - 0.22, b - 0.18),
            (o.x, o.z),
        ]:

            def covers(other):
                ll, tt, rr, bb = other.bounds()
                return ll - 0.1 < u < rr + 0.1 and tt - 0.1 < v < bb + 0.1

            if not any(covers(a) for _, _, a in entries if a.model.id not in _RUGS):
                x, y = pt(u, v)
                txt(x, y + 4, f"{num:02}", 11, color, True, "middle")
                break
    out("</g>")
    x, y = pt(ll, tt)
    xx, yy = pt(rr, bb)
    line((x, y - 17), (xx, y - 17), "#8ca39a")
    line((x - 20, y), (x - 20, yy), "#8ca39a")
    for i in (x, xx):
        line((i, y - 21), (i, y - 13), "#748d83")
    for j in (y, yy):
        line((x - 24, j), (x - 16, j), "#748d83")
    halo = 'paint-order="stroke" stroke="#f6f5ef" stroke-width="9"'
    txt((x + xx) / 2, y - 12, number(w) + " m", 14, INK, True, "middle", halo)
    txt(
        x - 16,
        (y + yy) / 2,
        number(d) + " m",
        14,
        INK,
        True,
        "middle",
        f'transform="rotate(-90 {x-16} {(y+yy)/2})" ' + halo,
    )
    for n, (label, c) in enumerate(
        [
            ("门前净空", "#b3814c"),
            ("窗户", "#468ba9"),
            ("家具正面 ▸", TEAL),
            ("朝墙 / 遮窗 / 操作受阻", AMBER),
            ("需复查", RED),
        ]
    ):
        x = 42 + n * 201
        line((x, 858), (x + 22, 858), c, 4)
        txt(x + 32, 863, label, 15)
    txt(
        40,
        901,
        "虚线外框为旋转后占地。门前预留 0.55 m。方向与遮窗标记仅供复核，不代表完整通行判断。",
        14,
        "#60786f",
    )
    txt(1122, 51, "房间与家具", 22, INK, True)
    txt(1468, 50, f"{floor:02} / {len(house.floors):02}", 15, TEAL, True, "end")
    txt(
        1123,
        82,
        f"图中标记 {len(risks)} 件   ·   待定位 {pending} 件",
        14,
        AMBER if risks or pending else TEAL,
    )
    line((1122, 106), (1468, 106), "#d3dcd3")
    y = 141
    for r in rooms:
        l, t, u, v = r.bounds()
        name = str(r.data.get("name") or "房间")[:10]
        txt(1123, y, name, 17, INK, True)
        txt(
            1469,
            y,
            f"{number(u-l)} × {number(v-t)} m  ·  {number(area(r.points))} m²",
            13,
            "#4d6b62",
            False,
            "end",
        )
        y += 27
        for k, o in enumerate(r.items):
            c = tone(r.index, k)
            txt(1124, y, f"{ids[r.index,k]:02}", 13, c, True)
            txt(1160, y, o.model.name, 14, INK)
            tags = risks.get((r.index, k), [])
            if tags:
                txt(1468, y, " / ".join(tags[:2]), 13, c, True, "end")
            elif o.facing is not None:
                txt(1468, y, "↓↘→↗↑↖←↙"[round(o.facing / 45) % 8], 16, TEAL, True, "end")
            y += 24
        line((1123, y - 9), (1469, y - 9), "#e8ebe5")
        y += 28
    text = (
        "全屋验房  ·  "
        + str(report["errors"])
        + " 项错误  /  "
        + str(report["warnings"])
        + " 项提醒"
    )
    txt(1123, H - 29, text, 14, TEAL if report.ready else RED, True)
    out("</svg>")
    return "\n".join(buf)


def preview(house, path="preview.svg", *, floor=None, overwrite=False):
    target = Path(path)
    if target.suffix.lower() != ".svg":
        raise ValueError("预览请使用 .svg 后缀")
    if not house.floors:
        raise ValueError("请先建造房间")
    levels = list(range(1, len(house.floors) + 1)) if floor is None else [floor]
    outputs = [
        target.with_name(f"{target.stem}-{i}F.svg") if len(levels) > 1 else target for i in levels
    ]
    if not overwrite and any(p.exists() for p in outputs):
        raise FileExistsError("预览已存在，换文件名或明确指定 overwrite=True")
    report = house.inspect()
    sheets = [sheet(house, i, report) for i in levels]
    for name, svg in zip(outputs, sheets):
        with name.open("w" if overwrite else "x", encoding="utf8", newline="\n") as f:
            f.write(svg)
    return outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="逐层导出 SVG 平面图")
    parser.add_argument("plan")
    parser.add_argument("output", nargs="?", default="preview.svg")
    parser.add_argument("--floor", type=int)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    for path in preview(
        House.load(args.plan), args.output, floor=args.floor, overwrite=args.overwrite
    ):
        print(path)
