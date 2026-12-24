"""155 SR 13 tyre and slotted three-nut pressed steel disc."""

import numpy as np
from mesh import V, X, Y, Z, cyl, face, grid, hoop, node, rings
from panels import B, C, D, S, T, ax, both, loop_rounded
from math import cos, pi, sin
from cabin import disc


def wheel(s, h, low=False):
    p = V([s * 0.656, h * ax, 0.289])
    node("wheel_" + ("f" if h > 0 else "r") + ("l" if s < 0 else "r"), p)
    d = X * s
    n = 28 if low else 52
    tyre = [
        (-0.059, 0.168),
        (-0.068, 0.185),
        (-0.0775, 0.223),
        (-0.077, 0.246),
        (-0.071, 0.268),
        (-0.063, 0.28),
        (-0.052, 0.287),
        (-0.032, 0.289),
        (0.032, 0.289),
        (0.052, 0.287),
        (0.063, 0.28),
        (0.071, 0.268),
        (0.076, 0.25),
        (0.0775, 0.23),
        (0.0755, 0.21),
        (0.071, 0.192),
        (0.065, 0.18),
        (0.065, 0.171),
    ]
    if low:
        tyre = [tyre[i] for i in (0, 3, 7, 8, 12, 15, 17)]
    angles = np.linspace(0, 2 * pi, n + 1)
    dirs = np.outer(np.cos(angles), Y) + np.outer(np.sin(angles), s * Z)
    vcoord = np.r_[0, np.linalg.norm(np.diff(tyre, axis=0), axis=1).cumsum()]
    grid(
        "rubber",
        [[p + t * d + r * e for e in dirs] for t, r in tyre],
        uv=[[(i / n, v / vcoord[-1]) for i in range(n + 1)] for v in vcoord],
    )
    rings(D, p, d, [(-0.066, 0.166), (0.017, 0.166)], 18 if low else n, cap=True)
    rim = [
        (-0.06, 0.176),
        (0.048, 0.176),
        (0.065, 0.18),
        (0.068, 0.177),
        (0.067, 0.17),
        (0.057, 0.167),
        (0.046, 0.163),
        (0.037, 0.151),
        (0.032, 0.139),
        (0.036, 0.131),
        (0.045, 0.12),
        (0.054, 0.111),
        (0.055, 0.095),
        (0.045, 0.071),
    ]
    rings("steel", p, d, rim if not low else [rim[j] for j in [0, 2, 6, 8, 11, 13]], n)
    if not low:
        for t, r, dr in [(0.075, 0.211, 0.0015), (0.077, 0.241, 0.0013), (0.069, 0.19, 0.0014)]:
            hoop(T, p + d * t, d, r, dr, 48, 4)
        for i in range(12):
            a = 2 * pi * i / 12
            u = Y * cos(a) + Z * sin(a)
            v = np.cross(d, u)
            c = p + d * 0.035 + u * 0.144
            shape = loop_rounded(
                [(-0.022, -0.008), (0.022, -0.008), (0.022, 0.008), (-0.022, 0.008)], 0.006, 2
            )
            outline = V([c + u * z + v * x + d * (0.005 + z * 0.31) for x, z in shape])
            face(D, outline)
            grid("alloy", [outline, outline + 0.002 * d + 0.078 * (outline - c)], True)
    cap = [
        (0.05, 0.111),
        (0.06, 0.11),
        (0.064, 0.105),
        (0.064, 0.098),
        (0.06, 0.094),
        (0.066, 0.087),
        (0.077, 0.074),
        (0.087, 0.051),
        (0.091, 0.021),
        (0.0915, 0),
    ]
    rings(C, p, d, cap if not low else [cap[i] for i in (0, 2, 5, 7, 9)], 20 if low else 40)
    if low:
        for a in np.linspace(0, 2 * pi, 12, endpoint=False):
            u = Y * cos(a) + Z * sin(a)
            v = np.cross(d, u)
            c = p + d * 0.042 + u * 0.144
            face(
                D,
                [
                    c + (u + d * 0.25) * dr + v * dv
                    for dr, dv in [(-0.008, -0.020), (-0.008, 0.020), (0.008, 0.020), (0.008, -0.020)]
                ],
            )
        return
    # The tread wraps over the shoulder in short staggered blocks. Each
    # relief terminates just before the first sidewall rib.
    for i in range(64):
        a = 2 * pi * i / 64

        def tread(t, r, q):
            ang = a + q
            return p + t * d + r * (cos(ang) * Y + sin(ang) * s * Z)

        for j in both:
            profile = [
                (0.032, 0.289, 0.011),
                (0.05, 0.2879, 0.026),
                (0.062, 0.2818, 0.008),
                (0.071, 0.2689, 0.025),
                (0.0758, 0.2523, 0.025),
            ]
            grid(D, [[tread(t * j, r, q * j + k) for k in [0, 0.011]] for t, r, q in profile])
    for i in range(3):
        a = 2 * pi * i / 3 - 0.23
        c = p + d * 0.077 + 0.068 * (Y * cos(a) + s * Z * sin(a))
        rings("underbody", c, d, [(0, 0.016), (0.004, 0.014), (0.006, 0.011)], 12, cap=True)
        cyl(S, c + d * 0.006, c + d * 0.015, 0.0105, 6)
        disc(B, c + d * 0.0153, d, 0.004, 8)
    cyl(B, p + 0.091 * d, p + 0.094 * d, 0.011, 12)
    cyl(S, p + 0.094 * d, p + 0.097 * d, 0.007, 6)
    a = p + 0.051 * d - 0.157 * Y
    cyl(B, a, a + 0.023 * d, 0.005, 7)
