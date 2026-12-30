"""Closed surfaces sampled as elliptical cross sections. Lengths are metres."""

import math


def cross(a, b):
    x, y, z = a
    i, j, k = b
    return (y * k - z * j, z * i - x * k, x * j - y * i)


def unit(v):
    length = math.hypot(*v)
    if length < 1e-9:
        raise ValueError("路径折返或宽度方向与切线平行，请调整控制点或 axis")
    return tuple(x / length for x in v)


def scale(v, s):
    return tuple(x * s for x in v)


def mix(a, b, t):
    return tuple(x * (1 - t) + y * t for x, y in zip(a, b))


def bezier(points, t):
    while len(points) > 1:
        points = [mix(a, b, t) for a, b in zip(points, points[1:])]
    return points[0]


def blade(points, width, thickness, axis, cup, twist, steps, petal):
    """Evaluate the centreline and its derivative in the same local frame."""
    derivative = [tuple(y - x for x, y in zip(a, b)) for a, b in zip(points, points[1:])]
    rings = []
    for i in range(1, steps):
        t = (1 - math.cos(i * math.pi / steps)) / 2
        tangent = unit(bezier(derivative, t))
        normal = unit(cross(tangent, axis))
        side = cross(normal, tangent)
        angle = math.radians(t * twist)
        w = tuple(a * math.cos(angle) + b * math.sin(angle) for a, b in zip(side, normal))
        n = cross(tangent, w)
        # A petal has a narrow throat and its broadest section near the lip.
        factor = (
            (t / 0.68) ** 0.68 * ((1 - t) / 0.32) ** 0.32
            if petal
            else math.sin(math.pi * t) ** 0.62
        )
        rings.append(
            [
                bezier(points, t),
                scale(w, width * factor / 2),
                scale(n, thickness * factor**0.5 / 2),
                cup * factor,
            ]
        )
    return dict(start=points[0], end=points[-1], rings=rings, sides=16)


def cushion(left, right, depth):
    centers = [mix(a, b, 0.5) for a, b in zip(left, right)]
    widths = [tuple((y - x) / 2 for x, y in zip(a, b)) for a, b in zip(left, right)]
    peak = max(math.hypot(*v) for v in widths)
    if peak < 1e-7:
        raise ValueError("枕芯宽度为零")
    rings = []
    direction = None
    for i, (x, y) in enumerate(centers[1:-1], 1):
        u, v = widths[i]
        a, b = centers[i - 1]
        c, d = centers[i + 1]
        det = (c - a) * v - (d - b) * u
        if abs(det) < 1e-12 or (direction is not None and direction * det < 0):
            raise ValueError("枕芯两边发生交叉或折返，请按同方向成对取点")
        direction = det
        height = math.copysign(depth * 0.5 * (math.hypot(u, v) / peak) ** 0.65, det)
        rings.append([(x, y, 0), (u, v, 0), (0, 0, height), 0])
    return dict(start=(*left[0], 0), end=(*left[-1], 0), rings=rings, sides=40)


def vertices(part):
    yield part["start"]
    for center, w, n, cup in part["rings"]:
        lift = cup / math.hypot(*n)
        for j in range(part["sides"]):
            angle = math.tau * j / part["sides"]
            x = math.cos(angle)
            y = math.sin(angle) + lift * x * x
            yield tuple(a + b * x + c * y for a, b, c in zip(center, w, n))
    yield part["end"]
