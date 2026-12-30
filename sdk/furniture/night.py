"""晚安小院 · 用软包、叶片、花瓣与组合结构做三件作品。"""

from math import sin, cos, pi, radians, degrees, sqrt
from pathlib import Path
from surfaces import bezier
from furniture import Furniture, snapshots, gallery


def new(name, cat, materials):
    obj = Furniture(name, cat)
    for row in materials:
        obj.material(*row)
    return obj


def arc(x, y, r, a, b, n):
    return [
        (x + r * cos(a + (b - a) * k / n), y + r * sin(a + (b - a) * k / n)) for k in range(n + 1)
    ]


def star(m, key, p, r, h, tilt=0, pts=5):
    # Round the tips and reentrant corners with three samples per vertex.
    points = [
        (
            r * sin(i * pi / pts) * (1 if not i % 2 else 0.52),
            r * cos(i * pi / pts) * (1 if not i % 2 else 0.52),
        )
        for i in range(pts * 2)
    ]
    outline = []
    for i, (x, y) in enumerate(points):
        a, b = points[i - 1], points[(i + 1) % len(points)]
        s = 0.25 if not i % 2 else 0.12
        for q in (0, 0.5, 1):
            u, v = s * (1 - q) ** 2, s * q * q
            outline.append(
                (x * (1 - u - v) + a[0] * u + b[0] * v, y * (1 - u - v) + a[1] * u + b[1] * v)
            )
    m.extrude(key, outline, h, p, bevel=min(h * 0.4, r * 0.046), rotate=(0, 0, tilt), name="星绣")


def moon():
    m = new(
        "枕星眠",
        "月亮抱枕",
        [
            ("蜜糖", "#efb154", "cloth"),
            ("奶绒", "#fff1c9", "cloth"),
            ("绒线", "#bb662f", "cloth"),
            ("可可", "#4e3029", "cloth"),
            ("胭脂", "#ee8270", "cloth"),
            ("铃铛", "#d59a42", "metal"),
        ],
    )
    # 一对同向边线从下端走到上端。端点密排，让月牙两端圆润收口。
    outside, inside = [], []
    for k in range(81):
        u = -cos(pi * k / 80)
        a = 2.06 * u
        w = 0.115 * max(0, cos(pi * u / 2)) ** 0.63 if 0 < k < 80 else 0
        x, y = 0.045 - 0.235 * cos(a), 0.194 * sin(a)
        outside.append((x - w * cos(a), y + w * sin(a)))
        inside.append((x + w * cos(a), y - w * sin(a)))
    mid = max(y for x, y in outside)
    m.puff("蜜糖", outside, inside, 0.18, center=(0, mid, 0), name="月牙枕芯")
    m.tube(
        "奶绒",
        [(x, y + mid, 0) for x, y in outside + inside[-2:0:-1]][::2],
        0.0033,
        True,
        name="滚边",
    )

    # 沿着每个截面的弧线落针。相邻两圈线性插值，避免刺绣埋入曲面。
    rings = m.data["parts"][-2]["rings"]

    def stitch(i, u, back=False):
        k = int(i)

        def pt(j):
            c, w, n, _ = rings[j]
            return (
                c[0] + w[0] * u,
                c[1] + mid + w[1] * u,
                (-1 if back else 1) * abs(n[2]) * sqrt(1 - u * u),
            )

        return tuple(x + (y - x) * (i - k) for x, y in zip(pt(k), pt(k + 1)))

    for s in (-1, 1):
        u = 0.368 * s
        m.tube(
            "可可",
            [stitch(39.02 + 1.17 * v * v, u + 0.143 * v) for v in [-1, -0.5, 0, 0.5, 1]],
            0.0032,
            name="睡眼",
        )
        for v in (0.55, 0.9):
            m.rod(
                "可可",
                stitch(39.02 + 1.17 * v * v, u + s * 0.143 * v),
                stitch(38.65 + 0.8 * v * v, u + s * (0.143 * v + 0.044)),
                0.0016,
            )
        m.ellipsoid("胭脂", (0.034, 0.017, 0.007), stitch(37.35, s * 0.435), rotate=(6, s * 19, 0))
    m.tube("可可", [stitch(38 + 0.38 * v * v, 0.084 * v) for v in [-1, -0.5, 0, 0.5, 1]], 0.0024)
    # 小星星也沿截面刺绣，背面留一组星座。
    for i, u, r, back in [
        (46, -0.20, 1, False),
        (51, 0.13, 0.69, False),
        (31, -0.18, 0.86, False),
        (28, 0.10, 0.55, False),
        (35, 0.04, 0.78, True),
        (39, -0.19, 0.65, True),
        (44, 0.16, 1, True),
    ]:
        points = []
        for k in range(8):
            a = k * pi / 4 + 0.24
            q = r * (0.45 if k % 2 else 1)
            points.append(stitch(i + q * 1.22 * cos(a), u + q * 0.157 * sin(a), back))
        m.tube("奶绒", points, 0.0021, closed=True, name="星绣")
    for sign in (-1, 1):
        for i, u in [(44, -0.39), (48, 0.23), (49, -0.28), (52, -0.37), (45, 0.16)]:
            m.ellipsoid("奶绒", (0.007, 0.007, 0.006), stitch(39 + sign * (i - 39), u))
        for i in range(12, 68, 2):
            m.rod(
                "奶绒",
                stitch(i, -0.937, sign < 0),
                stitch(i + 0.54, -0.937, sign < 0),
                0.00125,
                name="针脚",
            )
    m.rod("绒线", (0.082, mid + 0.182, 0), (0.082, mid - 0.012, 0), 0.002)
    m.ellipsoid("铃铛", (0.017, 0.016, 0.017), (0.082, mid + 0.067, 0))
    star(m, "奶绒", (0.082, mid - 0.014, 0), 0.079, 0.046, 0)
    for x in [-0.013, 0.013]:
        m.ellipsoid("可可", (0.006, 0.008, 0.003), (0.082 + x, mid - 0.013, 0.023))
    m.tube(
        "胭脂",
        [(0.076, mid - 0.021, 0.023), (0.082, mid - 0.024, 0.023), (0.088, mid - 0.021, 0.023)],
        0.00145,
    )
    m.palette("月白", {"蜜糖": "#f6e4be", "奶绒": "#d59550", "绒线": "#bd824f"})
    m.palette("暮蓝", {"蜜糖": "#597da0", "奶绒": "#ffdf99", "绒线": "#bd8647", "可可": "#242b3e"})
    return m


def orchid():

    m = new(
        "栖露",
        "蝴蝶兰盆栽",
        [
            ("釉色", "#86aca2", "ceramic"),
            ("瓷棱", "#9ebcb0", "ceramic"),
            ("白瓷", "#faeed9", "ceramic"),
            ("金边", "#bf9051", "metal"),
            ("松皮", "#503023", "matte"),
            ("树皮", "#815338", "wood"),
            ("须根", "#a7a780", "matte"),
            ("叶背", "#154837", "matte"),
            ("叶面", "#306c41", "matte"),
            ("叶脉", "#65904d", "matte"),
            ("梗", "#506435", "matte"),
            ("芽", "#a4b95c", "matte"),
            ("花萼", "#df919f", "matte"),
            ("花瓣", "#f7bec6", "matte"),
            ("瓣心", "#fff2dc", "matte"),
            ("唇瓣", "#ad2453", "matte"),
            ("蕊", "#f1ae43", "matte"),
        ],
    )

    def turn(key, profile):
        m.lathe(key, profile)

    turn(
        "釉色",
        [
            (0, 0),
            (0.073, 0),
            (0.077, 0.005),
            (0.077, 0.013),
            (0.097, 0.016),
            (0.104, 0.021),
            (0.105, 0.029),
            (0.103, 0.032),
            (0.094, 0.024),
            (0, 0.024),
        ],
    )
    turn("金边", [(0.1045, 0.026), (0.105, 0.028), (0.105, 0.0295)])
    turn(
        "釉色",
        [
            (0, 0.024),
            (0.063, 0.024),
            (0.068, 0.03),
            (0.071, 0.04),
            (0.083, 0.064),
            (0.091, 0.102),
            (0.093, 0.133),
            (0.091, 0.154),
            (0.087, 0.166),
            (0.091, 0.17),
            (0.09, 0.174),
            (0.082, 0.175),
            (0.08, 0.17),
            (0.082, 0.14),
            (0, 0.135),
        ],
    )
    for i in range(18):
        a = i * pi / 9
        m.tube(
            "瓷棱",
            [
                ((r + 0.0013) * cos(a), y, (r + 0.0013) * sin(a))
                for r, y in [
                    (0.07, 0.04),
                    (0.083, 0.064),
                    (0.091, 0.102),
                    (0.093, 0.133),
                    (0.09, 0.155),
                ]
            ],
            0.0024,
        )
    turn("金边", [(0.091, 0.169), (0.0915, 0.171), (0.09, 0.174), (0.084, 0.175)])
    turn("松皮", [(0, 0.149), (0.081, 0.149), (0.083, 0.16), (0.061, 0.166), (0, 0.17)])
    for i in range(15):
        a = i * 2.4
        r = 0.025 + 0.044 * (i % 7) / 6
        m.ellipsoid(
            "树皮" if i % 3 else "松皮",
            (0.021, 0.013, 0.013),
            (r * cos(a), 0.167 - r * 0.09, r * sin(a)),
            rotate=(0, 35 * i, 6),
        )
    for i in range(3):
        a = i * 2.1 + 0.9
        m.tube(
            "须根",
            [
                (r * cos(a + d), y, r * sin(a + d))
                for r, y, d in [
                    (0.011, 0.164, 0),
                    (0.042, 0.173, 0.28),
                    (0.066, 0.18, 0.17),
                    (0.092, 0.179, 0.09),
                    (0.104, 0.14, 0),
                    (0.10, 0.13, -0.12),
                ]
            ],
            0.0031,
        )
    # Orchid leaves bow away from the rosette. Blade silhouette measured in its own vertical plane.
    for i, (ang, L, H, fall, depth) in enumerate(
        [
            (25, 0.209, 0.059, -0.071, 0.059),
            (150, 0.18, 0.066, -0.045, 0.052),
            (-30, 0.18, 0.082, -0.02, 0.06),
            (207, 0.193, 0.065, -0.043, 0.067),
            (-85, 0.168, 0.046, -0.047, 0.046),
            (85, 0.148, 0.079, 0.034, 0.048),
            (175, 0.132, 0.084, 0.045, 0.055),
        ]
    ):
        # 沿 X 向外长，宽度沿 -Z，横向微卷。叶脉沿同一条贝塞尔曲线。
        path = [
            (0, 0, 0),
            (0.26 * L, H * 1.4, 0),
            (0.77 * L, H * 1.23 + fall * 0.63, 0),
            (L, fall + 0.28 * H, 0),
        ]
        opts = dict(center=(0, 0.183, 0), rotate=(0, ang, 0))
        m.leaf(
            "叶面" if i % 3 else "叶背",
            path,
            depth * 1.13,
            0.0036,
            axis=(0, 0, -1),
            cup=0.009,
            twist=(-1) ** i * 19,
            steps=28,
            name="叶片",
            **opts
        )
        vein = [(x, y + 0.00165, z) for x, y, z in (bezier(path, j / 16) for j in range(16))]
        m.tube("叶脉", vein, 0.00085, **opts)

    def blossom(cx, cy, cz, pan, scale):
        # Fan of three sepals, two broad petals, column and lip.
        a = radians(pan)

        def petal(key, x, y, z, w, h, d, tilt=0):
            m.ellipsoid(
                key,
                (scale * w, scale * h, scale * d),
                (
                    cx + scale * (x * cos(a) + z * sin(a)),
                    cy + scale * y,
                    cz + scale * (z * cos(a) - x * sin(a)),
                ),
                rotate=(0, pan, tilt),
            )

        # 两片大花瓣朝前卷，萼片位于后方，正面留出唇瓣。
        def fan(key, length, width, angle, base, reach, curl):
            path = [
                (0, y * length * scale, z * scale)
                for y, z in [(0, base), (0.4, base - 0.003), (0.82, reach - 0.009), (1, reach)]
            ]
            m.petal(
                key,
                path,
                width * scale,
                0.002 * scale,
                center=(cx, cy, cz),
                rotate=(0, pan, angle),
                cup=-curl * scale,
                twist=angle * 0.055,
                steps=16,
            )

        fan("花萼", 0.052, 0.034, 0, 0, 0.005, 0.005)
        for s in (-1, 1):
            fan("花萼", 0.049, 0.027, -135 * s, 0, 0.009, 0.003)
            fan("花瓣", 0.056, 0.054, -63 * s, 0.005, 0.017, 0.009)
            fan("瓣心", 0.028, 0.022, -71 * s, 0.01, 0.016, 0.002)
            petal("唇瓣", 0.006 * s, -0.009, 0.018, 0.013, 0.02, 0.009, -28 * s)
        petal("唇瓣", 0, -0.016, 0.021, 0.019, 0.017, 0.009)
        petal("花萼", 0, 0, 0.010, 0.014, 0.018, 0.024)
        petal("蕊", 0, -0.004, 0.024, 0.011, 0.011, 0.006)
        petal("瓣心", 0, 0.005, 0.021, 0.012, 0.014, 0.009)

    for sign, tops in [
        (
            1,
            [
                (-0.012, 0.496, -0.045),
                (0.047, 0.558, -0.05),
                (0.131, 0.559, -0.032),
                (0.197, 0.502, 0.002),
                (0.218, 0.448, 0.024),
                (0.216, 0.408, 0.052),
            ],
        ),
        (
            -1,
            [
                (-0.053, 0.396, 0.061),
                (-0.123, 0.439, 0.024),
                (-0.198, 0.40, -0.021),
                (-0.224, 0.350, -0.023),
                (-0.232, 0.307, -0.01),
            ],
        ),
    ]:
        path = [
            (0.012 * sign, 0.17, 0),
            (0.022 * sign, 0.28, -0.029 * sign),
            (0.013 * sign, 0.35, -0.047 * sign),
        ] + tops
        m.tube(
            "梗",
            path[:-1] + [(tops[-1][0] + sign * 0.01, tops[-1][1] + 0.005, tops[-1][2] + 0.043)],
            0.0033,
        )
        for i, (x, y, z) in enumerate(tops):
            dx = sign * 0.01
            if i < len(tops) - 1:
                m.rod("梗", (x, y, z), (x + dx, y + 0.01, z + 0.04), 0.0028)
            if i < len(tops) - 2:
                blossom(x + dx, y + 0.01, z + 0.041, (i - 1) * 21 * sign, 1.08 - 0.09 * i)
            else:
                m.ellipsoid(
                    "花萼" if i == len(tops) - 2 else "芽",
                    (0.023, 0.031, 0.021),
                    (x + dx, y + 0.005, z + 0.043),
                    rotate=(0, 0, sign * 25),
                )
    m.palette(
        "月白",
        {
            "花瓣": "#fff7e6",
            "花萼": "#e5d7c4",
            "唇瓣": "#d78838",
            "釉色": "#83a19d",
            "瓷棱": "#93b3ae",
        },
    )
    m.palette(
        "暮蓝",
        {
            "花瓣": "#bf9ade",
            "花萼": "#8363ac",
            "唇瓣": "#682254",
            "釉色": "#566684",
            "瓷棱": "#7489a7",
        },
    )
    return m


def tower():
    m = new(
        "云朵旅店",
        "猫爬架",
        [
            ("枫木", "#ce9467", "wood"),
            ("白蜡木", "#e9b984", "wood"),
            ("深木", "#875438", "wood"),
            ("麻绳", "#e5bd81", "cloth"),
            ("绳芯", "#b88754", "cloth"),
            ("奶油", "#fff0d6", "cloth"),
            ("蜜桃", "#dc8882", "cloth"),
            ("玫瑰", "#b05856", "cloth"),
            ("雾蓝", "#548385", "cloth"),
            ("蛋黄", "#efac40", "cloth"),
            ("铃铛", "#cc903a", "metal"),
        ],
    )

    def base(w, d, r, h, x, y, z, mat):
        outline = []
        for a, (i, j) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
            outline += arc(i * (w / 2 - r), j * (d / 2 - r), r, a * pi / 2, (a + 1) * pi / 2, 7)
        m.extrude(mat, outline, h, (x, y, z), rotate=(-90, 0, 0), bevel=h * 0.22)

    def post(x, z, bottom, top):
        m.rod("绳芯", (x, bottom, z), (x, top, z), 0.045)
        for h in [bottom + 0.028, top - 0.028]:
            m.rod("枫木", (x, h - 0.029, z), (x, h + 0.029, z), 0.058)
            m.rod("深木", (x, h - 0.004, z), (x, h + 0.004, z), 0.0584)
        # Repeated tapered ribs around a continuous scratching post.
        a, b = bottom + 0.056, top - 0.056
        n = round((b - a) / 0.012)
        points = [(0.045, 0)]
        for k in range(n):
            y = (b - a) * k / n
            points += [(0.052, y + 0.002), (0.053, y + 0.007), (0.048, y + 0.011)]
        points += [(0.046, b - a)]
        for k in range(0, len(points) - 1, 120):
            m.lathe("麻绳", points[k : k + 121], (x, a, z))

    def cloud(x, y, z, w, d):
        # A continuous wooden deck, a cloud-like scalloped cushion and a padded bolster.
        base(w, d, 0.113, 0.042, x, y, z, "枫木")
        base(
            w + 0.012,
            d + 0.015,
            0.12,
            0.071,
            x,
            y + 0.04,
            z,
            "雾蓝" if y > 0.7 and y < 1 else "蜜桃",
        )
        base(w - 0.038, d - 0.022, 0.116, 0.037, x, y + 0.083, z, "奶油")
        for j in range(5):
            m.ellipsoid(
                "奶油",
                (w * 0.298, 0.086 - 0.011 * abs(j - 2), 0.18),
                (x + w * (j - 2) * 0.182, y + 0.070, z + d * 0.38),
            )
        for j in range(17):
            u = (j - 8) * (w - 0.19) / 17
            m.rod(
                "奶油",
                (x + u - 0.006, y + 0.023, z + d * 0.5 + 0.0075),
                (x + u + 0.006, y + 0.023, z + d * 0.5 + 0.0075),
                0.002,
            )

    base(0.91, 0.601, 0.098, 0.064, 0, 0.032, 0, "枫木")
    base(0.883, 0.582, 0.088, 0.023, 0, 0.066, 0, "蜜桃")
    # Cubby shell and mattress
    x = -0.157
    base(0.485, 0.435, 0.052, 0.044, x, 0.099, 0.003, "白蜡木")
    base(0.44, 0.39, 0.05, 0.067, x, 0.153, 0.002, "雾蓝")
    for i in (-1, 1):
        m.box("白蜡木", (0.027, 0.397, 0.407), (x + 0.222 * i, 0.296, 0), 0.009)
    m.box("枫木", (0.44, 0.39, 0.021), (x, 0.30, -0.201), 0.006)
    # Continuous arch cut into the front panel.
    profile = (
        [(-0.234, 0), (-0.134, 0)]
        + arc(0, 0.148, 0.134, pi, 0, 28)
        + [(0.134, 0), (0.234, 0), (0.234, 0.38), (-0.234, 0.38)]
    )
    m.extrude("白蜡木", profile, 0.032, (x, 0.112, 0.206), bevel=0.007)
    line = [(-0.14, 0.007)] + arc(0, 0.148, 0.14, pi, 0, 24) + [(0.14, 0.007)]
    m.tube("蜜桃", [(x + u, 0.112 + y, 0.225) for u, y in line], 0.014)
    for u in [-0.18, 0.18]:
        star(m, "奶油", (x + u, 0.352, 0.222), 0.033, 0.012, 5)
    m.ellipsoid("蜜桃", (0.267, 0.176, 0.072), (x, 0.239, -0.141), rotate=(-12, 0, 0))
    cloud(x, 0.498, 0, 0.54, 0.481)
    post(0.275, -0.048, 0.077, 0.793)
    cloud(0.255, 0.805, -0.005, 0.452, 0.427)
    post(-0.214, -0.09, 0.598, 1.145)
    cloud(-0.16, 1.155, -0.052, 0.594, 0.48)
    # Cloud headboard
    for off, r in [(-0.156, 0.117), (0.156, 0.117), (0, 0.178)]:
        m.ellipsoid(
            "奶油", (2 * r, 1.23 * r, 0.134), (-0.16 + off, 1.337 if off == 0 else 1.3, -0.212)
        )
    m.tube("绳芯", [(-0.052, 1.135, 0.118), (-0.053, 1.041, 0.12), (-0.053, 0.945, 0.125)], 0.003)
    m.ellipsoid("铃铛", (0.021, 0.025, 0.021), (-0.053, 0.982, 0.125))
    star(m, "蛋黄", (-0.053, 0.927, 0.125), 0.072, 0.05, -11)
    m.tube("绳芯", [(0.367, 0.785, 0.119), (0.36, 0.68, 0.126), (0.358, 0.56, 0.145)], 0.004)
    m.ellipsoid("蜜桃", (0.103, 0.103, 0.103), (0.358, 0.534, 0.145))
    m.ellipsoid("奶油", (0.04, 0.04, 0.04), (0.362, 0.577, 0.144))
    # Embroidery on the cloud, toy, and a sisal side panel
    for s in (-1, 1):
        xx = -0.16 + s * 0.065
        m.tube(
            "深木",
            [(xx + u, 1.344 + v, -0.15) for u, v in [(-0.019, 0.012), (0, 0.001), (0.019, 0.012)]],
            0.004,
        )
        m.ellipsoid("蜜桃", (0.037, 0.018, 0.011), (xx + s * 0.019, 1.316, -0.156))
    m.tube(
        "深木", [(-0.172, 1.333, -0.145), (-0.16, 1.327, -0.145), (-0.148, 1.333, -0.145)], 0.003
    )
    m.box("枫木", (0.025, 0.294, 0.29), (0.087, 0.296, 0), 0.012)
    for j in range(17):
        h = 0.175 + j * 0.015
        m.rod("麻绳", (0.1, h, -0.119), (0.1, h, 0.119), 0.007)
    for z in [-0.125, 0.125]:
        m.rod("深木", (0.102, 0.168, z), (0.102, 0.424, z), 0.008)
    # Paw medallion
    m.rod("蜜桃", (0.102, 0.3, 0), (0.12, 0.3, 0), 0.081)
    m.ellipsoid("奶油", (0.016, 0.052, 0.074), (0.12, 0.28, 0))
    for a in [-1.02, -0.34, 0.34, 1.02]:
        m.ellipsoid(
            "奶油",
            (0.015, 0.032, 0.021),
            (0.121, 0.297 + 0.045 * cos(a), 0.05 * sin(a)),
            rotate=(degrees(a), 0, 0),
        )
    for s in (-1, 1):
        m.tube(
            "玫瑰",
            [
                (0.358 + 0.051 * cos(a), 0.534 + 0.051 * sin(a) * s, 0.145)
                for a in (0, pi / 4, pi / 2, pi * 0.75, pi)
            ],
            0.0024,
        )
    m.ellipsoid("蛋黄", (0.069, 0.065, 0.065), (0.222, 0.11, 0.164))
    m.ellipsoid("奶油", (0.051, 0.061, 0.051), (0.27, 0.108, 0.198))
    m.palette("月白", {"雾蓝": "#73916c", "蜜桃": "#97baa9", "玫瑰": "#668a82", "蛋黄": "#db9550"})
    m.palette(
        "暮蓝",
        {
            "雾蓝": "#776588",
            "蜜桃": "#587397",
            "玫瑰": "#f1ba73",
            "奶油": "#eee6dd",
            "枫木": "#96694e",
            "白蜡木": "#c58855",
        },
    )
    return m


def exhibit(path, render=False, overwrite=False):
    path = Path(path)
    models = [moon(), orchid(), tower()]
    keys = ["moon-pillow", "orchid", "cat-tower"]
    final = []
    for model, key in zip(models, keys):
        print(model.data["name"], model.inspect())
        f = model.export(path / "examples" / (key + ".json"), overwrite=overwrite)
        result = Furniture.load(f)
        assert result.inspect() == model.inspect()
        final.append(result)
    placement = [(-0.54, 0.18, 26), (0.58, 0.42, -12), (0.1, -0.243, -9)]
    gallery(
        final,
        path / "night.html",
        placement,
        title="晚安小院",
        subtitle="抱枕 · 蝴蝶兰 · 猫爬架",
        overwrite=overwrite,
    )
    if render:
        shots = [
            ("moon-pillow", 0, 26, 10, "原色"),
            ("orchid", 1, 20, 12, "原色"),
            ("cat-tower", 2, 27, 12, "原色"),
            ("group", -1, 9, 14, "原色"),
            ("dusk", -1, 9, 14, "暮蓝"),
            ("cream", -1, 9, 14, "月白"),
        ]
        snapshots(final, path / "renders", shots, 1250, 1210, overwrite, placement)


if __name__ == "__main__":

    import argparse

    parser = argparse.ArgumentParser(description="生成晚安小院展厅")
    parser.add_argument("-o", "--output", default="night-showroom")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    exhibit(args.output, args.render, args.overwrite)
