"""A hydrangea with a radial spray of florets and a fluted ceramic pot."""

from math import pi, cos, sin
from pathlib import Path
from furniture import Furniture, snapshots, gallery
from surfaces import bezier


def garden():
    m = Furniture("雨后蓝", "绣球盆栽")
    for key, colour, finish in [
        ("陶", "#b6cec4", "ceramic"),
        ("釉", "#e4ecdb", "ceramic"),
        ("铜", "#c29a5a", "metal"),
        ("泥", "#634035", "matte"),
        ("叶", "#32644a", "matte"),
        ("青", "#578654", "matte"),
        ("脉", "#91ae66", "matte"),
        ("天青", "#91bde9", "matte"),
        ("雾蓝", "#7288d7", "matte"),
        ("藤紫", "#aaa0de", "matte"),
        ("月白", "#c0d8f6", "matte"),
        ("芯", "#fae3a0", "matte"),
    ]:
        m.material(key, colour, finish)
    m.lathe(
        "陶",
        [
            (0, 0),
            (0.064, 0),
            (0.068, 0.007),
            (0.069, 0.018),
            (0.077, 0.021),
            (0.091, 0.057),
            (0.098, 0.112),
            (0.097, 0.14),
            (0.105, 0.147),
            (0.105, 0.155),
            (0.099, 0.159),
            (0.092, 0.156),
            (0.09, 0.123),
            (0, 0.11),
        ],
    )
    m.lathe(
        "釉",
        [
            (0.097, 0.138),
            (0.106, 0.145),
            (0.107, 0.154),
            (0.104, 0.158),
            (0.098, 0.16),
            (0.093, 0.158),
        ],
    )
    for r, y in [(0.07, 0.017), (0.106, 0.145)]:
        m.lathe(
            "铜", [(r - 0.002, y - 0.003), (r + 0.001, y), (r, y + 0.002), (r - 0.003, y + 0.003)]
        )
    m.lathe("泥", [(0, 0.121), (0.093, 0.126), (0.093, 0.139), (0.073, 0.145), (0, 0.147)])
    for i in range(24):
        m.tube(
            "釉",
            [(0.076, 0.022, 0), (0.091, 0.057, 0), (0.098, 0.112, 0), (0.097, 0.14, 0)],
            0.0019,
            rotate=(0, i * 15, 0),
            name="瓷棱",
        )
    m.tube(
        "叶",
        [(0, 0.14, 0), (-0.013, 0.24, 0), (0.002, 0.32, 0.004), (0, 0.4, 0)],
        0.006,
        name="主枝",
    )
    for i in range(8):
        u = i % 4
        angle = 45 + 90 * u + 23 * (i // 4)
        L = 0.203 - 0.055 * (i // 4) + 0.012 * sin(i * 9)
        y = 0.205 + 0.067 * (i // 4)
        p = [(0, 0, 0), (0.054, 0.09, 0), (L * 0.76, 0.094, 0), (L, 0.004 + (i % 3) * 0.014, 0)]
        c = (-0.011 if i < 4 else -0.009, y, 0.001)
        opts = dict(center=c, rotate=(0, angle, 0))
        m.leaf(
            ["叶", "青"][i % 2],
            p,
            0.092,
            0.004,
            axis=(0, 0, -1),
            cup=0.015,
            twist=12 * cos(i),
            **opts
        )
        m.tube(
            "脉",
            [(x, v + 0.0019, z) for x, v, z in (bezier(p, j / 12) for j in range(12))],
            0.0011,
            **opts
        )
    m.flower_cluster(
        ["天青", "藤紫", "雾蓝", "月白", "天青"],
        (0, 0.4, 0),
        0.125,
        stem="叶",
        core="芯",
        count=48,
        spread=100,
        direction=(0.07, 1, 0.095),
        flower_size=0.076,
    )
    m.palette(
        "晚霞",
        {
            "天青": "#efabb8",
            "藤紫": "#ec999d",
            "雾蓝": "#c5667e",
            "月白": "#fbe5d3",
            "陶": "#f2d2bf",
        },
    )
    return m


def exhibit(folder, render=False):
    path = Path(folder)
    plant = garden()
    print(plant.inspect())
    plant.export(path / "examples/hydrangea.json")
    gallery([plant], path / "garden.html")
    if render:
        snapshots(
            [plant],
            path / "renders",
            [("hydrangea", 0, 26, 15, "原色"), ("sunset", 0, -26, 22, "晚霞")],
            1000,
            1040,
        )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("-o", default="garden-showroom")
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()
    exhibit(args.o, args.render)
