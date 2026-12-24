"""Swept fascia, hood and lower trim. Each end shares the edge of the side skin."""

from math import cos, pi, sin

import numpy as np
from shapely import Polygon, box

import lamps
from geom import (
    V,
    X,
    Y,
    Z,
    both,
    curve,
    dense,
    edge,
    loop,
    norm_at,
    ribbon,
    ruled,
    sheet,
    smooth,
)
from meshlib import lerp


def nose(c, h):
    m = c.m
    front = h < 0
    k = 0 if front else 1
    base = c.base[k]
    top = c.tops[k]
    y0 = c.F if front else c.E
    y1 = c.front if front else c.back
    if c.log:
        prof = (
            [
                (0.246, 0.095),
                (0.276, 0.043),
                (0.386, 0.016),
                (0.423, 0.002),
                (0.524, 0),
                (0.589, 0.019),
                (0.601, 0.036),
                (0.74, 0.066),
                (0.792, 0.087),
            ]
            if front
            else [
                (0.30, 0.105),
                (0.35, 0.059),
                (0.475, 0.025),
                (0.51, 0.009),
                (0.62, 0),
                (0.684, 0.019),
                (0.70, 0.057),
                (0.94, 0.079),
                (1.06, 0.095),
            ]
        )
    elif c.suv:
        prof = (
            [
                (0.342, 0.141),
                (0.39, 0.074),
                (0.461, 0.023),
                (0.523, 0.007),
                (0.58, 0),
                (0.638, 0.015),
                (0.66, 0.034),
                (0.74, 0.035),
                (0.917, 0.071),
                (0.96, 0.085),
            ]
            if front
            else [
                (0.40, 0.121),
                (0.445, 0.069),
                (0.514, 0.008),
                (0.58, 0),
                (0.64, 0.017),
                (0.675, 0.06),
                (0.782, 0.065),
                (1.05, 0.108),
                (1.24, 0.169),
            ]
        )
    else:
        prof = (
            [
                (0.193, 0.094),
                (0.22, 0.049),
                (0.254, 0.039),
                (0.31, 0.022),
                (0.404, 0.005),
                (0.455, 0),
                (0.492, 0.011),
                (0.531, 0.052),
                (0.652, 0.078),
                (0.727, 0.113),
            ]
            if front
            else [
                (0.279, 0.107),
                (0.33, 0.049),
                (0.39, 0.026),
                (0.508, 0),
                (0.56, 0.003),
                (0.615, 0.022),
                (0.658, 0.059),
                (0.85, 0.071),
                (0.97, 0.102),
            ]
        )
    recess = curve(prof)

    def high(u):
        t = abs(u)
        z = top + ((0.036 if c.golf else 0.017) if front else 0.003) * smooth(0.27, 0.735, t)
        if c.suv and not front:
            z -= 0.061 * (1 - smooth(0.43, 0.60, t))
        return z + (c.belt(y1) - z) * smooth(0.78, 1, t)

    def face(u, z):
        # Measured along the reveal, around the radius to the tangent of the wing.
        t = abs(u)
        a = 0.565 if front else 0.59
        v = max(0, (t - a) / (1 - a))
        b = v * pi / 2
        width = c.width(y1, z)
        x = t if t < a else a + (width - a) * sin(b)
        inset = recess(z)
        sweep = (0.142 if front else 0.12) * min(t, 0.78) ** 2
        d = inset + sweep
        d += (abs(y1 - y0) - d) * (1 - cos(b))
        return V([np.sign(u) * x, y0 - h * d, z])

    # Clipped trim and sheet metal share the same end section.
    us = np.array(
        [
            0,
            0.156,
            0.285,
            0.385,
            0.485,
            0.565,
            0.614,
            0.665,
            0.72,
            0.764,
            0.806,
            0.851,
            0.89,
            0.924,
            0.955,
            0.981,
            1,
        ]
    )
    us = np.r_[-us[:0:-1], us]
    zs = np.unique(
        np.r_[
            [z for z, d in prof],
            base,
            top + 0.055,
            (0.426, 0.601)
            if c.log and front
            else (0.503, 0.697)
            if c.log
            else (0.497, 0.64)
            if c.suv
            else (0.256, 0.351),
        ]
    )
    outer = [(u, high(u)) for u in us] + [(1, base), (-1, base)]
    holes = [lamps.outline(c.name, h) * [s, 1] for s in both]
    body = Polygon(outer, holes)
    assert body.is_valid
    if c.log:
        bands = (
            [(base, 0.423, "paint"), (0.423, 0.60, "trim"), (0.60, 1.3, "paint")]
            if front
            else [(base, 0.503, "paint"), (0.503, 0.697, "trim"), (0.697, 1.3, "paint")]
        )
    elif c.suv:
        bands = [(base, 0.487 if front else 0.65, "trim"), (0.487 if front else 0.65, 1.3, "paint")]
    else:
        bands = [(base, 0.251 if front else 0.32, "trim"), (0.251 if front else 0.32, 1.3, "paint")]
    for a, b, mat in bands:
        sheet(m, face, body.intersection(box(-1, a, 1, b)), us, zs, mat, -h)
    for s in both:
        lamps.assemble(c, face, h, s)
    p = V([face(u, base) for u in us])
    m.grid([p, p - 0.02 * Z - 0.038 * h * Y, p * [0.76, 1, 1] - 0.023 * Z - 0.298 * h * Y], "liner", -Z)

    # Bonnet, rear deck or hatch shoulder. First section goes round the nose.
    def deck(u, t):
        a = face(u, high(u))
        b = c.screen(h, u, 0)
        y = lerp(y1, c.A if front else c.D, t).item()
        side = c.side(1, y, c.belt(y))
        p = lerp(a, b, t)
        edge = (side - lerp(face(1, high(1)), c.screen(h, 1, 0), t)) * [u, 1, 1]
        p += edge * abs(u) ** 4
        f = 1 - u * u
        if front:
            p[2] += (0.012 * (1 - abs(u) ** 12) + (0.038 if c.suv else 0.021) * f) * sin(pi * t) ** 0.72
            p[2] += 0.011 * (1 - smooth(0.553, 0.623, abs(u))) * sin(pi * t)
        elif c.log:
            p[2] += 0.008 * f * sin(pi * t)
        else:
            p[2] -= 0.007 * f * sin(pi * t)
        return p

    ts = (
        [0, 0.024, 0.077, 0.155, 0.27, 0.415, 0.59, 0.76, 0.88, 0.941, 1]
        if front or c.log
        else [0, 0.23, 0.62, 1]
    )
    ruled(m, deck, us, ts, "paint", Z)
    # Folded edges at the wing / hood joint. Close small facet-to-curve gaps.
    for s in both:
        edgepts = V([deck(s, t) for t in ts])
        m.grid([edgepts, edgepts - 0.011 * Z - 0.002 * s * X], "paint", s * X)
        for a, b, mat in bands:
            sections = np.linspace(a, min(b, c.belt(y1)), 9)
            band = V([face(s, z) for z in sections])
            shift = 0.006 * s * X if mat == "trim" else -0.003 * s * X
            m.grid([band + 0.006 * h * Y - s * 0.003 * X, band - 0.009 * h * Y + shift], mat, s * X)
    join = V([deck(u, 0) for u in us])
    m.grid([join, join - [0, 0.008 * h, 0.014]], "paint", h * Y)
    line = V([deck(u, 0) for u in us if abs(u) < (0.806 if front else 0.69)])
    ribbon(m, line, h * Y + 0.85 * Z, 0.003, "dark", False, 0.0016)
    if front or c.log:
        for s in both:
            path = V([deck(s * ((0.761 + 0.175 * t) if front else 0.674 + 0.23 * t), t) for t in ts])
            ribbon(m, path, Z, 0.0029, "dark", False, 0.0021)
        ribbon(m, [deck(u, 0.945) for u in us], Z, 0.0034, "dark", False, 0.002)
    c.marks["snout" if front else "boot"] = face(0, 0.522 if front else 0.569).tolist()
    c.marks["hood" if front else "deck"] = deck(0, 0).tolist()

    # End decoration uses the same wrap as the pressing, including the corners.
    def patch(q, mat, off=0.004, rim=None, r=0.004, nx=12, ny=4):
        p = Polygon(q)
        a, b, d, e = p.bounds
        sheet(m, face, p, np.linspace(a, d, nx), np.linspace(b, e, ny), mat, -h, off)
        if rim:
            edge(m, face, q, -h, r, rim, True, off + 0.001)

    def bar(x0, x1, z, r, material, d, n=17):
        vals = np.linspace(x0, x1, n)
        rows = [
            [face(x, z + v) + h * Y * e for x in vals]
            for v, e in [(-r, d - 0.008), (-r * 0.61, d), (r * 0.54, d + 0.001), (r, d - 0.006)]
        ]
        m.grid(rows, material, h * Y)

    if front:
        if c.log:
            grille = loop(
                [
                    (-0.48, 0.776),
                    (0.48, 0.776),
                    (0.173, 0.59),
                    (0.099, 0.572),
                    (-0.099, 0.572),
                    (-0.173, 0.59),
                ],
                [0.012, 0.012, 0.064, 0.046, 0.046, 0.064],
                4,
                0.044,
            )
            patch(grille, "black", 0.006, "trim", 0.016)
            for z, r in [(0.606, 0.15), (0.648, 0.218), (0.691, 0.295), (0.735, 0.371)]:
                bar(-r, r, z, 0.011, "trim", 0.019, 11)
            bar(-0.462, 0.462, 0.767, 0.012, "alloy", 0.018)
            for s in both:
                path = V(
                    [
                        face(x * s, z)
                        for x, z in dense(
                            [(0.45, 0.761), (0.265, 0.651), (0.143, 0.594), (0.09, 0.584), (0, 0.582)],
                            0.037,
                        )
                    ]
                )
                ribbon(m, path, -Y, 0.012, "alloy", False, 0.018)
        if c.suv:
            grille = loop(
                [
                    (-0.488, 0.916),
                    (0.488, 0.916),
                    (0.45, 0.79),
                    (0.472, 0.668),
                    (0, 0.651),
                    (-0.472, 0.668),
                    (-0.45, 0.79),
                ],
                0.009,
                3,
                0.052,
            )
            patch(grille, "black", 0.004, "dark", 0.008)
            for z in [0.685, 0.715, 0.745, 0.775]:
                bar(-0.453, 0.453, z, 0.005, "trim", 0.015, 12)
            for z, r in [(0.802, 0.453), (0.9, 0.476)]:
                bar(-r, r, z, 0.016, "polished", 0.023)
            for s in both:
                for x in [0.09, 0.45]:
                    m.pipe(
                        [face(s * (x - 0.024), 0.80) - 0.017 * Y, face(s * x, 0.90) - 0.017 * Y],
                        0.015,
                        "polished",
                        6,
                    )
        if c.golf:
            grille = loop(
                [
                    (-0.392, 0.683),
                    (0.392, 0.683),
                    (0.362, 0.614),
                    (0.384, 0.548),
                    (-0.384, 0.548),
                    (-0.362, 0.614),
                ],
                0.018,
                3,
                0.041,
            )
            patch(grille, "black", 0.004, "dark", 0.003)
            for z in (0.586, 0.634):
                bar(-0.375, 0.375, z, 0.0095, "paint", 0.017)
        # Cut between painted bumper and metal front wing.
        for s in both:
            if c.golf:
                q = [(0.773, 0.574), (0.815, 0.57), (0.925, 0.56), (1, 0.552)]
            elif c.suv:
                q = [(0.792, 0.735), (0.867, 0.739), (0.95, 0.74), (1, 0.743)]
            else:
                q = [(0.866, 0.634), (0.931, 0.622), (1, 0.6)]
            edge(m, face, dense([(s * x, z) for x, z in q], 0.02), -h, 0.0027, "dark", False, 0.0025)
        # Lower intake and bumper returns
        if c.suv:
            patch(
                loop([(-0.584, 0.523), (0.584, 0.523), (0.668, 0.358), (-0.668, 0.358)], 0.046, 4, 0.05),
                "trim",
                0.008,
                "anodised",
                0.01,
            )
            lower = loop(
                [(-0.476, 0.48), (0.476, 0.48), (0.517, 0.377), (-0.517, 0.377)], 0.026, 4, 0.047
            )
            patch(lower, "black", 0.016, "dark")
            bar(-0.57, 0.57, 0.369, 0.022, "alloy", 0.041)
            for z in [0.393, 0.424, 0.452]:
                bar(-0.48, 0.48, z, 0.005, "trim", 0.027)
        elif c.golf:
            patch(
                loop([(-0.341, 0.347), (0.341, 0.347), (0.31, 0.257), (-0.31, 0.257)], 0.011),
                "black",
                0.006,
                "dark",
            )
            for z in [0.277, 0.306, 0.333]:
                bar(-0.317, 0.317, z, 0.005, "trim", 0.014, 10)
            for s in both:
                patch(
                    loop(
                        [(0.384, 0.346), (0.731, 0.346), (0.697, 0.259), (0.351, 0.26)], 0.018, 4, 0.038
                    )
                    * [s, 1],
                    "black",
                    0.006,
                    "dark",
                    nx=7,
                    ny=3,
                )
                for z in [0.279, 0.314]:
                    bar(0.379 * s, 0.697 * s, z, 0.005, "trim", 0.016, 8)
        else:
            patch(
                loop([(-0.506, 0.39), (0.506, 0.39), (0.445, 0.285), (-0.445, 0.285)], 0.035, 4, 0.054),
                "black",
                0.008,
                "trim",
                0.006,
            )
            for z in [0.307, 0.341, 0.369]:
                bar(-0.459, 0.459, z, 0.005, "trim", 0.017)
        if not c.golf:
            for s in both:
                u, z = (0.744, 0.443) if c.suv else (0.668, 0.333)
                n = norm_at(face, u * s, z, 1)
                q = face(u * s, z) + n * 0.005
                m.lathe(
                    q,
                    n,
                    [(-0.008, 0.077), (0.006, 0.077), (0.011, 0.061), (0.005, 0.047)],
                    "trim",
                    18,
                    True,
                )
                m.lathe(
                    q,
                    n,
                    [(0.006, 0.045), (0.012, 0.041), (0.012, 0.034), (0.009, 0.028)],
                    "polished",
                    16,
                    True,
                )
    else:
        # Cut line around the high deck, liftgate pull, recessed unlettered plate well
        if c.log:
            gate = [(0.65, 1.045), (0.548, 0.698), (0.517, 0.645), (0.477, 0.63), (0, 0.626)]
            m.cyl([0, c.E - 0.09, 0.789], [0, c.E - 0.056, 0.789], 0.019, "trim", 10)
        elif c.suv:
            gate = [
                (0.618, 1.217),
                (0.59, 0.793),
                (0.573, 0.674),
                (0.558, 0.624),
                (0.51, 0.601),
                (0, 0.59),
            ]
            patch(
                loop([(-0.358, 0.984), (0.358, 0.984), (0.356, 0.885), (-0.356, 0.885)], 0.032, 4, 0.04),
                "trim",
                0.018,
                "dark",
                0.006,
            )
            bar(-0.32, 0.32, 0.9, 0.008, "black", 0.027)
            for s in both:
                patch(
                    loop([(0.492, 0.524), (0.693, 0.52), (0.676, 0.49), (0.49, 0.491)], 0.01) * [s, 1],
                    "red",
                    0.005,
                    None,
                    nx=5,
                    ny=2,
                )
        else:
            gate = [(0.607, 0.948), (0.565, 0.701), (0.558, 0.661), (0.526, 0.628), (0, 0.625)]
            patch(
                loop([(-0.091, 0.897), (0.091, 0.897), (0.08, 0.849), (-0.08, 0.849)], 0.012),
                "trim",
                0.006,
                None,
                nx=4,
                ny=2,
            )
        for s in both:
            edge(m, face, dense([(x * s, z) for x, z in gate], 0.023), -h, 0.0038, "dark", False, 0.0036)
        p = V([-0.466, c.E - 0.2, base + 0.008])
        m.lathe(p, Y, [(-0.11, 0.028), (0.072, 0.034), (0.078, 0.03), (0.035, 0.027)], "steel", 12)
    if c.golf:
        z = 0.442 if front else 0.535
        strip = loop(
            [(-0.98, z - 0.038), (0.98, z - 0.038), (0.973, z + 0.038), (-0.973, z + 0.038)],
            0.02,
            3,
            0.052,
        )
        patch(strip, "trim", 0.01, "dark", 0.002, 27, 3)
    z = (
        (0.472 if c.log else 0.545 if c.suv else 0.413)
        if front
        else (0.408 if c.log else 0.81 if c.suv else 0.749)
    )
    # Empty mounting recess only. No registration plate or marks.
    well = loop(
        [(-0.278, z - 0.068), (0.278, z - 0.068), (0.278, z + 0.068), (-0.278, z + 0.068)],
        0.014,
        3,
        0.05,
    )
    patch(well, "trim", 0.008, "dark", 0.005, 8, 3)
    for s in both:
        mount = face(s * 0.181, z) + 0.009 * h * Y
        m.cyl(mount, mount + 0.004 * h * Y, 0.006, "black", 6)
