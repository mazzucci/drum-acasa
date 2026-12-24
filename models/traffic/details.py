"""Revolved wheel sections, reflector bowls, cabin furniture and small hardware."""

from math import cos, pi, sin

import numpy as np

from meshlib import V, lerp, unit


def wheel(m, s, y, r, w, track, style="steel", detail=1, dual=False):
    a = V([s, 0, 0])
    o = V([s * track / 2, y, r])
    m.select("wheel_" + ("L" if s > 0 else "R") + str(round(y * 1000)), o)

    def spin(p, c, N=None, cap=False, shade=1):
        m.lathe(o, a, [(x * w * 0.5, t * r) for x, t in p], c, N or num, cap, shade)

    num = [16, 24, 32][detail]
    truck = style == "truck"
    capr = 0.59 if truck else (0.63 if style in ["alloy", "star"] else 0.58)
    pts = [
        (-0.81, capr),
        (-0.97, 0.75),
        (-0.94, 0.92),
        (-0.70, 1),
        (0.70, 1),
        (0.94, 0.92),
        (1, 0.79),
        (0.96, capr),
        (0.77, capr - 0.02),
    ]
    if detail > 0 and style not in ("cart", "truck"):
        pts[4:4] = [(-0.13, 1), (0, 0.972), (0.13, 1)]
    spin(pts, "rubber")
    spin([(-0.85, capr), (0.78, capr)], "dark", cap=True)
    if dual:
        spin(
            [(-3.02, 0.5), (-3.03, 0.91), (-2.79, 1), (-1.38, 1), (-1.14, 0.92), (-1.13, 0.5)],
            "rubber",
            16,
            True,
        )
    if detail == 2:
        for f in [0.68, 0.89]:
            spin([(0.969, f - 0.011), (1.011 if f < 0.8 else 0.972, f), (0.97, f + 0.011)], "343331")
    color = "alloy" if style not in ("rust", "cart") else ("776e61" if style == "rust" else "584b41")
    spin(
        [(0.75, capr - 0.055), (1, capr - 0.025), (1.014, capr), (0.955, capr + 0.022), (0.92, capr + 0.019)],
        color,
    )
    if style in ("star", "alloy"):
        spin([(0.79, 0.41), (0.8, 0.44)], "steel", 16, True)
        spin([(0.82, 0.15), (1.03, 0.19), (1.06, 0.17)], "alloy", 16, True)
        for t in np.arange(5) * 2 * pi / 5:

            def pt(x, d, u):
                return o + a * w * 0.5 * x + r * V([0, d * cos(t) - u * sin(t), d * sin(t) + u * cos(t)])

            for side in [-1, 1] if style == "star" else [1]:
                e = side * 0.15 if style == "star" else 0.05
                pp = [
                    pt(x, d, q + u)
                    for x in (0.82, 1.025)
                    for d, q, j in [(0.115, 0, 0.092), (0.37, e * 0.45, 0.064), (0.601, e, 0.076)]
                    for u in [-j, j]
                ]
                m.add(
                    pp,
                    [
                        (a, b, c)
                        for i, j, k, l in [
                            (6, 7, 9, 8),
                            (8, 9, 11, 10),
                            (0, 6, 8, 2),
                            (2, 8, 10, 4),
                            (7, 1, 3, 9),
                            (9, 3, 5, 11),
                        ]
                        for a, b, c in [(i, j, k), (i, k, l)]
                    ],
                    color,
                    a,
                    False,
                )
    else:
        deep = dual or style == "cart"
        spin(
            [
                (0.8, 0.53),
                (0.72 if deep else 0.88, 0.46),
                (0.90 if deep else 1.04, 0.315),
                (0.85 if deep else 1.08, 0.22),
            ],
            color,
            cap=False,
        )
        if not deep:
            spin([(0.81, 0.49), (0.9, 0.45)], "steel", cap=True)
        hole = 10 if truck else (8 if detail == 0 else 12)
        for t in np.arange(hole) * 2 * pi / hole:
            mid = o + r * 0.444 * V([0, cos(t), sin(t)]) + a * w * (0.399 if deep else 0.46)
            m.cap([mid + r * 0.054 * V([0, cos(v), sin(v)]) for v in np.arange(7) * 2 * pi / 7], "black", a)
        spin(
            [(0.72 if deep else 1, 0.207), (1.12, 0.193), (1.155, 0.16)], "steel" if deep else color, 12, True
        )
    if detail > 0:
        for t in np.arange(8 if truck else 4) * 2 * pi / (8 if truck else 4):
            q = (
                o
                + r * (0.252 if truck else 0.136) * V([0, cos(t), sin(t)])
                + a * w * (0.48 if dual else 0.556)
            )
            m.cyl(q, q + a * 0.009, r * 0.034, "dark", 6, cap=True)
    if detail > 1:
        spin([(1.12, 0.102), (1.18, 0.098), (1.2, 0.078)], color, 16, True)
    m.select()


def plate(m, y, z, sign=-1, x=0):
    m.box((x, y, z), (0.545, 0.023, 0.133), "dark", 0.007)
    m.box((x, y + sign * 0.014, z), (0.518, 0.008, 0.109), "plate", 0.003)
    m.box((x + sign * 0.234, y + sign * 0.019, z), (0.043, 0.003, 0.105), "blue")


def reflector(m, o, r, axis=(0, -1, 0), size=16):
    a = unit(V(axis))
    o = V(o)
    for c, p in [
        ("dark", [(-0.3, 1.08), (0.05, 1.09), (0.08, 1)]),
        ("chrome", [(0.08, 1), (0.12, 0.94), (0.05, 0.85), (-0.13, 0.56), (-0.16, 0.17)]),
        ("clear", [(-0.16, 0.21), (0.09, 0.22), (0.135, 0.13)]),
    ]:
        m.lathe(o, a, [(x * r, y * r) for x, y in p], c, size, c == "clear")
    for i in range(8):
        t = i * pi / 4
        d = unit(np.cross(a, [0, 0, 1]))
        e = np.cross(a, d)
        v = d * cos(t) + e * sin(t)
        m.cap(
            [
                o + r * (v * 0.2 - a * 0.09),
                o + r * (v * 0.806 + a * 0.059 + d * 0.061),
                o + r * (v * 0.751 + 0.07 * a - e * 0.095),
            ],
            "clear",
            a,
        )


def rounded(pts, a=0.08, n=3):
    p = V(pts, float)
    res = []
    for u, v, w in zip(np.roll(p, 1, axis=0), p, np.roll(p, -1, axis=0)):
        x = lerp(v, u, min(0.44, a / np.linalg.norm(u - v)))
        y = lerp(v, w, min(0.44, a / np.linalg.norm(v - w)))
        res.extend([lerp(lerp(x, v, t), lerp(v, y, t), t) for t in np.linspace(0, 1, n)])
    return V(res)


def panel(m, fn, pts, c, rim="dark", r=0.006, rounding=0.024, lift=0.0):
    # Radial tessellation keeps inset glazing, apertures and optics on the host surface.
    pts = rounded(pts, rounding) if rounding else V(pts)
    mid = pts.mean(axis=0)
    outer = V([fn(*p, lift) for p in pts])
    inside = V([fn(*p, lift + 0.002) for p in lerp(pts, mid, 0.49)])
    m.grid([outer, inside], c, wrap=True)
    m.cap(inside, c)
    if rim:
        m.pipe(outer, r, rim, 5, True)


def cab_interior(m, a, b, w, h, z, rows=2):
    m.box((0, a + 0.22, z - 0.07), (w * 1.84, 0.45, 0.157), "dark", 0.049)
    m.box((0, (a + b) / 2, z - 0.27), (w * 1.82, b - a, 0.17), "black")
    for y in [a + 0.78] + ([b - 0.45] if rows == 2 else []):
        for s in [-1, 1]:
            x = s * w * 0.49
            m.box((x, y, z - 0.036), (0.482, 0.14, 0.54), "cloth", 0.06)
            m.box((x, y + 0.008, z + 0.254), (0.243, 0.141, 0.184), "trim", 0.055)
    m.pipe(
        [
            (w * 0.51 + 0.175 * cos(t), a + 0.412 + 0.065 * sin(t), z + 0.155 * sin(t))
            for t in np.arange(20) * pi / 10
        ],
        0.016,
        "black",
        6,
        True,
    )
    m.cyl((w * 0.51, a + 0.2, z - 0.069), (w * 0.51, a + 0.445, z), 0.044, "trim")
    m.box((0, a + 0.49, h - 0.181), (0.235, 0.044, 0.076), "dark", 0.015)
