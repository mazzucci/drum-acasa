"""DN1A building kit. Dimensions are in metres. See NOTES.md to rebuild."""

import random
from math import ceil, cos, hypot, pi, sin

import numpy as np

from mesh import (
    A,
    beam,
    box,
    face,
    local,
    mat,
    mul,
    pipe,
    prism,
    save,
    start,
    tint,
    unit,
)

rng = random.Random(971)
snow = mat("trim", "light", "fffdf5")
con = mat("stone", "light", "aba89e")
base = mat("stone", "rock", "c5c6c3")
oak = mat("wood", "grain", "a48270")
dark = mat("wood", "grain", "694f49")
pine = mat("wood", "board")
metal = mat("metal", "light", "787772")
iron = mat("metal", "light", "484548")
copper = mat("metal", "light", "724a38")
red = mat("roof", "tile")
tile = mat("roof", "old")
tin = mat("roof", "zinc")
rust = mat("roof", "rust")
clay = mat("trim", "light", "a54c36")


def lime(c):
    return mat("wall", "lime", c)


def pane(key):
    return mat("window" if key != "panel" else "wood", key)


def rect(x, s, z, w, h, m, ao=1):
    a = x - w / 2
    b = x + w / 2
    face([(a, s, z), (b, s, z), (b, s, z + h), (a, s, z + h)], m, [0, 1, 0], ao=ao)


def opening(x, z, w, h, key="white"):
    return x, z, w, h, key


def win(x, f, w=1.52, key="white", sill=0.88, h=1.42):
    return opening(x, f + sill, w, h, key)


def door(x, f, w=1.1, key="door"):
    return opening(x, f, w, 2.24, key)


def wall(w, z, t, m, holes=(), border=None, depth=0.15, sills=True, scale=6, vert=False):
    # Wall is cut into piers, lintels and aprons. No glass painted over solid faces.
    def patch(l, r, b, h):
        if r - l < 0.0001 or h - b < 0.0001:
            return
        points = [(l, 0, b), (r, 0, b), (r, 0, h), (l, 0, h)]
        if m[1] == "rock":
            uv = [((x + w / 2) / scale, (t - y) / 3.03) for x, s, y in points]
        elif m[1] in ("board", "paint"):
            uv = [
                ((x + w / 2) / 4, (t - y) / 1.665) if not vert else ((t - y) / 4, (x + w / 2) / 1.665)
                for x, s, y in points
            ]
        else:
            uv = [((x + w / 2) / scale, (t - y) / (t - z)) for x, s, y in points]
        shade = lambda y: 0.78 if y == z and z < 0.7 else (0.83 if y == t else 1.0)
        face(points, m, [0, 1, 0], uv, [shade(b)] * 2 + [shade(h)] * 2, True)

    l = -w / 2
    for x, b, W, H, k in sorted(holes):
        a = x - W / 2
        r = x + W / 2
        c = b + H
        assert a >= l - 0.001 and r <= w / 2 + 0.001 and c <= t + 0.001 and b >= z - 0.001, (
            x,
            b,
            W,
            H,
            z,
            t,
            w,
            l,
        )
        patch(l, a, z, t)
        patch(a, r, z, b)
        patch(a, r, c, t)
        l = r
        q = [(a, 0, b), (r, 0, b), (r, 0, c), (a, 0, c)]
        for i in range(4):
            u = A(q[i])
            v = A(q[(i + 1) % 4])
            e = A([0, -depth, 0])
            face(
                [u, v, v + e, u + e],
                border or m,
                [x, 0, b + H / 2] - (u + v) / 2,
                [[0, 0.2], [0.65, 0.2], [0.65, 0.14], [0, 0.14]],
                [0.94, 0.94, 0.54, 0.54],
            )
        rect(x, -depth, b, W, H, tint(pane(k), rng.uniform(0.81, 1)), [0.94, 0.94, 0.82, 0.82])
        if sills == "fold" and b > z + 0.12:
            for l1, r1, n in [
                ((-0.014, b), (0.18, b - 0.035), (0, 0, 1)),
                ((0.18, b - 0.035), (0.18, b - 0.089), (0, 1, 0)),
            ]:
                face(
                    [(a - 0.054, *l1), (r + 0.054, *l1), (r + 0.054, *r1), (a - 0.054, *r1)], tint(con, 1.13), n
                )
        elif sills and b > z + 0.12:
            box(x, 0.036, b - 0.035, W + 0.14, 0.22, 0.07, border or con)
        if border:
            for xp in (a - 0.041, r + 0.041):
                box(xp, 0.023, b + H / 2, 0.082, 0.062, H, border)
            box(x, 0.026, c + 0.052, W + 0.22, 0.083, 0.105, border)
    patch(l, w / 2, z, t)


def level(w, d, z, t, m, plans=(), border=None, **kw):
    for i, L in enumerate([w, d, w, d]):
        with local(r=i * pi / 2), local(s=(d if i % 2 == 0 else w) / 2):
            wall(L, z, t, m, plans[i] if i < len(plans) else [], border, **kw)


def plinth(w, d, h, m=base, cap=True):
    level(w + 0.055, d + 0.055, 0, h, m, scale=3.55)
    if cap:
        box(0, 0, h - 0.039, w + 0.125, d + 0.125, 0.078, con)


def steps(x, s, h, w=1.65):
    n = ceil(h / 0.176)
    for i in range(n):
        b = h * (n - i) / n
        box(x, s + 0.16 + i * 0.31, b / 2, w, 0.32, b, con)
        box(x, s + 0.16 + i * 0.31, b - 0.025, w + 0.055, 0.355, 0.055, tint(con, 1.12))


def chimney(x, s, z, top, w=0.56):
    body = mat("stone", "lime", "c09982")
    box(x, s, (top + z) / 2, w, 0.55, top - z, body)
    box(x, s, top - 0.15, w + 0.06, 0.61, 0.095, tint(body, 0.77))
    box(x, s, top, w + 0.17, 0.72, 0.115, iron)
    for t in [-0.39, -0.54, -0.69]:
        box(x, s, top + t, w + 0.022, 0.571, 0.027, tint(body, 0.61))
    for dx in [-0.14, 0.14]:
        pipe((x + dx, s, top + 0.04), (x + dx, s, top + 0.28), 0.099, copper, 8)
        box(x + dx, s, top + 0.3, 0.23, 0.23, 0.04, metal)


def down(x, s, z, reach=0.55, m=metal):
    a = [
        (x, s, z),
        (x, s, z - 0.2),
        (x, s - reach + 0.08, z - 0.54),
        (x, s - reach + 0.08, 0.24),
        (x, s - reach + 0.24, 0.105),
    ]
    for u, v in zip(a, a[1:]):
        pipe(u, v, 0.052, m)
    for t in [0.52, z - 0.76]:
        box(x, s - reach + 0.068, t, 0.125, 0.146, 0.047, iron)


def gutter(w, s, z, m=metal):
    # folded trough with a deep, dark inner channel
    for k, (a, b) in enumerate(
        zip(
            [(-0.08, 0.05), (-0.055, -0.063), (0.05, -0.063), (0.084, 0.05)],
            [(-0.055, -0.063), (0.05, -0.063), (0.084, 0.05), (-0.08, 0.05)],
        )
    ):
        face(
            [
                (-w / 2, s + a[0], z + a[1]),
                (w / 2, s + a[0], z + a[1]),
                (w / 2, s + b[0], z + b[1]),
                (-w / 2, s + b[0], z + b[1]),
            ],
            m if k != 3 else iron,
            [0, a[0] + b[0], a[1] + b[1]],
            [[0, 0.12], [1, 0.12], [1, 0.08], [0, 0.08]],
        )


def roof(w, d, z, rise, m, e=0.58, hip=0, gable=None, fascia=dark, drains=True, th=0.14):
    # z is underside at the outside eave. End hips can be partial.
    W = w / 2 + e
    D = d / 2 + e
    R = W - hip
    cap = clay if m[1] == "tile" else (tint(clay, 0.79) if m[1] == "old" else metal)
    for i in range(4):
        with local(r=i * pi / 2):
            end = i % 2
            if not end:
                pts = [(-W, D, z), (W, D, z), (R, 0, z + rise), (-R, 0, z + rise)]
                size = hypot(D, rise)
            elif hip:
                pts = [(-D, W, z), (D, W, z), (0, R, z + rise)]
                size = hypot(hip, rise)
            else:
                if gable:
                    with local(s=w / 2):
                        p = [
                            (-d / 2, 0, z),
                            (d / 2, 0, z),
                            (d / 2, 0, z + e * rise / D),
                            (0, 0, z + rise),
                            (-d / 2, 0, z + e * rise / D),
                        ]
                        face(
                            p,
                            gable,
                            [0, 1, 0],
                            [
                                (
                                    (x + d / 2) / 4,
                                    (z + rise - y) / (1.665 if gable[1] in ("paint", "board") else 3.2),
                                )
                                for x, s, y in p
                            ],
                            repeat=True,
                        )
                for sign in [-1, 1]:
                    beam((sign * D, W, z + 0.035), (0, W, z + rise + 0.035), 0.14, 0.215, fascia)
                continue
            L = D if end else W
            basepos = W if end else D
            span = {"tile": (5.9, 5.8), "old": (5.4, 5.65), "zinc": (5.45, 9), "rust": (5.45, 8)}[m[1]]
            uv = [((x + L) / span[0], 1 - (y - z) / rise * size / span[1]) for x, s, y in pts]
            face([(x, s, y + th) for x, s, y in pts], m, [0, 0, 1], uv, repeat=True)
            face(pts, tint(oak, 0.68), [0, 0, -1], [(x / (2 * L) + 0.5, (y - z) / rise) for x, s, y in pts])
            box(0, basepos, z + 0.032, L * 2, 0.11, 0.205, fascia)
            gutter(L * 2 + 0.06, basepos + 0.095, z + 0.065, copper if m[1] == "tile" else metal)
            if not end and drains:
                down(
                    (-1 if i == 0 else 1) * (w / 2 - 0.19),
                    D + 0.095,
                    z + 0.05,
                    e + 0.095,
                    copper if m[1] == "tile" else metal,
                )
            if hip and not end:
                for sign in [-1, 1]:
                    beam((sign * W, D, z + th), (sign * R, 0, z + rise + th), 0.19, 0.105, cap)
    beam((-R, 0, z + rise + th), (R, 0, z + rise + th), 0.21, 0.12, cap)


def shedroof(w, d, z, rise, m, fascia=dark):
    # high edge at s=0
    for dz, side, tex in [(0, -1, oak), (0.11, 1, m)]:
        p = [(-w / 2, d, z + dz), (w / 2, d, z + dz), (w / 2, 0, z + rise + dz), (-w / 2, 0, z + rise + dz)]
        face(p, tex, [0, 0, side], [((x + w / 2) / 5.2, 1 - (d - s) / 5.0) for x, s, h in p], repeat=True)
    box(0, d, z, w, 0.1, 0.19, fascia)
    for x in (-w / 2, w / 2):
        beam((x, d, z), (x, 0, z + rise), 0.12, 0.19, fascia)
    gutter(w, d + 0.07, z + 0.05)


def balcony(x, s, z, w, depth=1.19, m=dark, bars=4, slab=con):
    with local(x, s, z):
        box(0, depth / 2, -0.104, w + 0.15, depth + 0.11, 0.204, slab)
        for a in np.linspace(-w / 2, w / 2, ceil(w / 1.65) + 1):
            box(a, depth, 0.475, 0.089, 0.09, 1.03, m)
        for i in range(bars):
            h = 0.94 - i * 0.78 / (bars - 1)
            box(0, depth + 0.064, h, w + 0.12, 0.058, 0.127 if bars >= 4 else 0.046, m)
            for sign in [-1, 1]:
                box(sign * w / 2, depth / 2, h, 0.059, depth, 0.123 if bars >= 4 else 0.046, m)
        box(0, depth, 0.999, w + 0.16, 0.175, 0.055, m)


def porchpost(x, s, z, h, m=oak):
    box(x, s, z + h / 2, 0.146, 0.146, h, m)
    for y, w in [(0.085, 0.24), (0.23, 0.185), (h - 0.13, 0.213), (h - 0.265, 0.18)]:
        box(x, s, z + y, w, w, 0.112, m)
    for k in [-1, 1]:
        beam((x, s, z + h - 0.48), (x + k * 0.45, s, z + h - 0.065), 0.09, 0.107, m)


def dormer(x, D, z, rise, w, m, front, wallmat, slope=None, hh=1.45):
    # The dormer returns disappear inside the pitch, well below the main ridge.
    slope = slope or rise / D
    b = z + (D - front) * slope + 0.028
    t = b + hh
    dep = (hh + 1.02) / slope
    with local(x, front):
        wall(w, b, t, wallmat, [win(0, b, w * 0.62, "white", 0.15, hh - 0.3)], dark, 0.097)
        for sign in [-1, 1]:
            v = sign * w / 2
            face([(v, 0, b), (v, 0, t), (v, -dep, t), (v, -dep, b)], wallmat, [sign, 0, 0])
        face([(-w / 2, 0, t), (w / 2, 0, t), (0, 0, t + 0.88)], wallmat, [0, 1, 0], [[0, 1], [1, 1], [0.5, 0]])
        for sign in [-1, 1]:
            a = sign * (w / 2 + 0.19)
            prism([a, 0.25, t - 0.1], [0, -dep - 0.25, 0], [-a, 0, 1], [0, 0, 0.095], m)
            beam((a, 0.26, t - 0.088), (0, 0.26, t + 0.92), 0.123, 0.16, dark)
        box(0, (-dep + 0.25) / 2, t + 0.998, 0.155, dep + 0.3, 0.085, clay if m[1] == "tile" else metal)


def windows(xs, f, w=1.49, k="white", sill=0.88, h=1.4):
    return [win(x, f, w, k, sill, h) for x in xs]


def foundation_roof(w, d, z, rise, m, wm, e=0.58, hip=0, **kw):
    # Close the gap between soffit and full-height wall.
    if hip:
        level(w, d, z, z + rise * e / (d / 2 + e), wm)
        # Fill the triangular spaces beneath asymmetric hips.
        if hip < d / 2 + e - 0.01:
            for a in [-pi / 2, pi / 2]:
                with local(r=a), local(s=w / 2):
                    u = rise * e / (d / 2 + e)
                    v = rise * e / hip
                    L = d / 2 + e - (d / 2 + e) * e / hip
                    face([(-d / 2, 0, z + u), (d / 2, 0, z + u), (L, 0, z + v), (-L, 0, z + v)], wm, [0, 1, 0])
    else:
        for angle in (0, pi):
            with local(r=angle), local(s=d / 2):
                wall(w, z, z + rise * e / (d / 2 + e), wm)
    roof(w, d, z, rise, m, e, hip, wm, **kw)


def utility(x, s, z=1.63):
    # service line and an outdoor meter under a little rain hood
    m = mat("metal", "light", "b5b0a5")
    box(x, s + 0.096, z, 0.396, 0.205, 0.536, m)
    box(x, s + 0.201, z, 0.329, 0.035, 0.452, tint(m, 1.12))
    box(x, s + 0.229, z + 0.076, 0.193, 0.017, 0.107, iron)
    box(x, s + 0.111, z + 0.279, 0.441, 0.267, 0.049, metal)
    pipe((x - 0.092, s + 0.096, 0.155), (x - 0.092, s + 0.096, z - 0.258), 0.026, copper)
    pipe((x + 0.077, s + 0.09, z + 0.27), (x + 0.077, s + 0.09, z + 1.246), 0.023, iron)


def aircon(x, s, z):
    box(x, s + 0.201, z, 0.886, 0.42, 0.564, snow)
    box(x, s + 0.415, z, 0.794, 0.016, 0.462, con)
    for k in range(9):
        box(x - 0.076, s + 0.437, z + k * 0.045 - 0.177, 0.568, 0.031, 0.023, snow)
    for k in [-0.29, 0.29]:
        box(x + k, s + 0.205, z - 0.319, 0.048, 0.475, 0.061, metal)
    pipe((x + 0.37, s + 0.139, z - 0.26), (x + 0.37, s + 0.139, z - 0.66), 0.028, metal)


def planter(x, s, z, w):
    pot = mat("trim", "grain", "c66f52")
    box(x, s + 0.125, z - 0.014, w, 0.254, 0.21, pot)
    box(x, s + 0.125, z + 0.091, w + 0.04, 0.272, 0.058, tint(pot, 1.17))
    box(x, s + 0.131, z + 0.124, w - 0.06, 0.212, 0.023, iron)
    # Angular leaves and small clusters of red geraniums.
    plant = random.Random(round(x * 173))
    for j in range(11):
        u = x + w * (j - 5) / 12
        v = s + 0.13 + plant.uniform(-0.04, 0.04)
        for k in range(4):
            a = plant.uniform(0, 2 * pi)
            c = tint(mat("trim", "light", "506325"), plant.uniform(0.71, 1.4))
            P = A([u, v, z + 0.12])
            Q = P + [0.135 * cos(a), 0.125 * sin(a), plant.uniform(0.055, 0.195)]
            mid = (P + Q) / 2 + [0, 0, 0.047]
            d = A([-0.058 * sin(a), 0.058 * cos(a), 0])
            for sign in [1, -1]:
                face([P, mid - d, Q], c, [0, 0, sign])
                face([P, Q, mid + d], c, [0, 0, sign])
        if j % 2:
            with local(u, v, z + 0.305 + plant.uniform(-0.035, 0.035)):
                drum(-0.047, 0.027, 0.048, 0.076, mat("trim", "light", "942316"), 5)
                drum(0, 0.076, 0.055, 0.041, mat("trim", "light", "cd3a32"), 5, True)
    for k in [-0.31, 0.31]:
        box(x + w * k, s + 0.127, z - 0.136, 0.037, 0.294, 0.042, iron)


def oldhouse(B):
    start("house_old_" + ("b" if B else "a"), 9, 7)
    h = 0.5 if B else 0.61
    z = 3.28 if B else 3.21
    wm = lime("f2d9ac" if B else "e3ebe6")
    paint = mat("trim", "light", "53746a" if B else "876247")
    plinth(9, 7, h)
    a = -0.78 if B else 0
    with local(s=-0.69):
        level(
            9,
            5.62,
            h,
            z,
            wm,
            [
                windows([-3, 2.72], h, 1.31, "casement", 0.79, 1.43) + [door(a, h)],
                windows([-0.96, 1.06], h, 1.05, "lace"),
                windows([-2.96, 0.55, 2.87], h, 1.08, "lace"),
                windows([-0.63], h, 1.3, "casement"),
            ],
            paint,
        )
    # raised deck under the main hip
    box(0, 2.82, h, 9, 1.4, 0.095, con)
    box(0, 3.15, z - 0.095, 9.1, 0.2, 0.2, paint)
    if B:
        with local(s=3.33):
            wall(
                8.92,
                h,
                z - 0.12,
                paint,
                [door(a, h, 1.14)] + windows([-3.53, -2.13, 0.62, 2.04, 3.52], h, 1.26, "casement", 0.59, 1.83),
                None,
                0.083,
            )
        for x in [-4.43, 4.43]:
            with local(x, 2.68, r=pi / 2 if x > 0 else -pi / 2):
                wall(1.33, h, z, paint, windows([0], h, 1.14, "lace", 0.6, 1.81))
        for height in [h + 0.54, z - 0.15]:
            box(0, 3.38, height, 9, 0.13, 0.105, snow)
        for x in [-4.37, -1.46, -0.1, 4.37]:
            box(x, 3.36, (z + h) / 2, 0.126, 0.13, z - h, paint)
        with local(s=3.34, x=a):
            shedroof(2.05, 1.13, 2.77, 0.41, rust)
    else:
        for x in [-4.14, -2.5, -0.85, 0.85, 2.5, 4.14]:
            porchpost(x, 3.19, h, z - h, paint)
        for k in [-1, 1]:
            for zz in [0.14, 0.82]:
                box(k * 2.53, 3.22, h + zz, 3.47, 0.118, 0.097, paint)
            for x in np.linspace(0.99, 4.0, 15):
                box(k * x, 3.22, h + 0.48, 0.123, 0.052, 0.66, oak)
                box(k * x, 3.219, h + 0.35, 0.165, 0.061, 0.29, paint)
            for zz in [0.14, 0.44, 0.82]:
                box(k * 4.14, 2.67, h + zz, 0.112, 1.09, 0.091, paint)
    # Carry the soffit out to the hipped eave, including the porch returns.
    for x in [-4.39, 4.39]:
        box(x, 2.77, z - 0.041, 0.215, 1.484, 0.177, paint)
    box(0, 3.452, z - 0.054, 8.98, 0.125, 0.15, paint)
    for y in [0.64, 2.29]:
        box(-4.31, 3.384, y, 0.103, 0.435, 0.067, metal)
    steps(a, 3.52, h, 1.53)
    with local(r=pi / 2):
        utility(-2.06, 4.5)
    if not B:
        for x in [-4.14, 4.14]:
            box(x, 3.197, 1.352, 0.19, 0.198, 0.267, paint)
        for x in [-2.74, 2.94]:
            planter(x, 3.31, h + 0.84, 1.05)
    else:
        with local(r=-pi / 2):
            for x in [-1.59, 0.32]:
                box(x, 4.56, h + 1.57, 0.548, 0.092, 1.52, paint)
                for q in [0.97, 2.17]:
                    box(x, 4.626, h + q, 0.553, 0.05, 0.083, tint(paint, 0.79))
    foundation_roof(9, 7, z, 2.51 if B else 2.65, rust if B else tile, wm, 0.55, 4.05)
    chimney(2.22, -0.49, 4.28, 6.27 if B else 6.64)


def eighties(B):
    start("house_80s_" + ("b" if B else "a"), 10, 9)
    wallmat = lime("ead2a7" if B else "f3e7ce")
    h = 0.53
    f = 3.42
    z = 6.19
    plinth(10, 9, h)
    for i, b in enumerate([h, f]):
        k = "casement" if B else ("net" if i else "white")
        a = 1.34 if B else -1.07
        front = windows([-3.03, 3.24], b, 1.98, k) + [door(a, b, 1.23)]
        back = windows([-3.22, -0.36, 2.92], b, 1.55, "sash" if i else k)
        side = windows([-2.59, 1.9], b, 1.66, k)
        side2 = windows([1.63], b, 1.91, k) + windows([-1.98], b, 0.84, "white", 1.32, 0.86)
        level(10, 9, b, z if i else f, wallmat, [front, side, back, side2], None if B else snow)
    box(0, 0, f - 0.12, 10.14, 9.14, 0.135, snow)
    utility(4.45 if not B else -4.14, 4.5)
    steps(a, 4.5, h, 1.8)
    if B:
        balcony(2.15, 4.51, f, 4.99, 1.35, iron, 3)
        for x in np.linspace(-0.19, 4.49, 23):
            box(x, 5.865, f + 0.52, 0.031, 0.04, 0.85, iron)
        for x in [0.01, 4.49]:
            box(x, 5.67, f / 2, 0.235, 0.245, f, wallmat)
            box(x, 5.67, 0.365, 0.36, 0.353, 0.73, base)
        with local(2.17, 4.51, 0):
            shedroof(5.67, 1.67, 5.69, 0.83, red)
            for x in [-2.24, 2.24]:
                box(x, 1.24, 4.53, 0.093, 0.097, 2.67, iron)
                beam((x, 1.24, 5.21), (x, 0.61, 6.12), 0.072, 0.072, iron)
    else:
        balcony(-2.18, 4.5, f, 5.06, 1.3, copper, 3)
        for x in [-4.5, 0.13]:
            box(x, 5.63, f / 2, 0.28, 0.28, f, snow)
            box(x, 5.63, 0.47, 0.41, 0.41, 0.94, base)
        for x in [-3.79, -2.17, -0.54]:
            box(x, 5.82, f + 0.405, 1.55, 0.108, 0.76, wallmat)
        for x in [-4.72, 0.36]:
            box(x, 5.13, f + 0.4, 0.115, 1.29, 0.72, wallmat)
        for x in [-4.77, 4.77]:
            box(x, 4.528, 3.39, 0.197, 0.094, 5.67, snow)
    foundation_roof(10, 9, z, 3.13 if B else 3.44, red, wallmat, 0.64, 0 if B else 5.14)
    chimney(-2.37, -0.88, 7.15, 9.98)
    if B:
        for sign in [-1, 1]:
            with local(sign * 5.02, 0, r=sign * pi / 2):
                rect(0, 0.006, 6.84, 1.02, 1.28, pane("lace"))


def mansard(z, wm):
    # steep lower apron, shallow upper pair of planes and true gable walls
    D = 5.82
    K = 4.03
    H = 2.85
    R = 2.16
    for side in [0, pi]:
        with local(r=side):
            with local(s=5):
                wall(12, z, z + 0.82 * H / (D - K), wm)
            for d, b, j, h in [(D, z, K, z + H), (K, z + H, 0, z + H + R)]:
                L = hypot(d - j, h - b)
                for dz, s, m in [(0, -1, oak), (0.14, 1, red)]:
                    face(
                        [(-6.82, d, b + dz), (6.82, d, b + dz), (6.82, j, h + dz), (-6.82, j, h + dz)],
                        m,
                        [0, 0, s],
                        [(0, 1), (2.4, 1), (2.4, 1 - L / 5.8), (0, 1 - L / 5.8)],
                        repeat=True,
                    )
                for k in [-6.82, 6.82]:
                    beam((k, d, b), (k, j, h), 0.145, 0.238, dark)
                box(0, d, b + 0.04, 13.69, 0.14, 0.19, dark if d == D else clay)
            gutter(13.68, 5.91, z + 0.07, copper)
            down(-5.7, 5.91, z + 0.04, 0.91, copper)
        with local(r=side + pi / 2), local(s=6):
            p = [
                (-5, 0, z),
                (5, 0, z),
                (5, 0, z + 1.305),
                (K, 0, z + H),
                (0, 0, z + H + R),
                (-K, 0, z + H),
                (-5, 0, z + 1.305),
            ]
            face(p, wm, [0, 1, 0], [((x + 5) / 5, (z + H + R - y) / 5.1) for x, s, y in p], repeat=True)
            for x in [-1.59, 1.59]:
                rect(x, 0.018, z + 1.65, 1.33, 1.65, pane("white"))
                box(x, 0.095, z + 1.62, 1.53, 0.23, 0.09, oak)
    box(0, 0, z + H + R + 0.145, 13.76, 0.25, 0.125, clay)
    for x in [-3.92, 0, 3.92]:
        dormer(x, D, z + 0.14, H, 2.32, red, 5.32, wm, H / (D - K), 1.83)


def villa(B):
    start("house_new_" + ("b" if B else "a"), 12, 10)
    h = 0.44
    f = 3.42
    z = 9.06 if B else 6.25
    wm = lime("ffdc8b" if B else "fff6e3")
    plinth(12, 10, h)
    for i, b in enumerate([h, f, 6.24] if B else [h, f]):
        front = windows([-4.38, 4.38], b, 1.79) + [door(-0.74, b, 1.19), win(1.03, b, 1.5, "white", 0.66, 1.58)]
        side = windows([-3.25, 2.8], b, 1.48) + ([door(-0.32, b)] if i else windows([-0.32], b, 1.22))
        back = windows([-4.1, -0.63, 3.54], b, 1.67, "sash")
        level(
            12,
            10,
            b,
            (6.24 if B and i == 1 else z) if i else f,
            wm,
            [front, side, back, windows([-2.81, 0.12, 3.2], b, 1.3, "net")],
        )
    with local(r=pi / 2):
        aircon(-1.93, 6, 2.41)
        for t in [f, 6.24] if B else [f]:
            for x in [-1.91, 1.91]:
                beam((x, 6.04, t - 0.73), (x, 6.92, t - 0.115), 0.091, 0.144, dark)
            for x in [-0.32, -3.25, 2.8]:
                box(x, 6.03, t + 2.335, 1.76, 0.147, 0.115, snow)
                for side in [-1, 1]:
                    if x != -0.32:
                        box(x + side * 0.793, 6.03, t + 1.576, 0.114, 0.117, 1.42, snow)
    steps(-0.74, 5, h, 1.95)
    balcony(0, 5, f, 9.62 if B else 5.91, 1.34, oak if B else dark, 5, oak)
    for x in [-4.71, -2.14, 2.14, 4.71] if B else [-2.77, 2.77]:
        box(x, 6.18, 1.75, 0.195, 0.195, 3.28, dark)
        box(x, 6.18, 0.45, 0.364, 0.364, 0.9, base)
        beam((x, 6.18, 2.61), (x, 5.53, 3.28), 0.14, 0.16, oak)
    with local(r=pi / 2):
        balcony(0, 6, f, 4.86, 1.04, oak, 4, oak)
    if B:
        mansard(z, wm)
        chimney(2.27, -1.31, 11.63, 15.11)
        balcony(0, 5, 6.24, 9.62, 1.34, oak, 5, oak)
        with local(r=pi / 2):
            balcony(0, 6, 6.24, 4.86, 1.04, oak, 4, oak)
        for x in [-4.71, 4.71]:
            box(x, 6.18, 4.74, 0.15, 0.15, 2.86, dark)
    else:
        foundation_roof(12, 10, z, 5.21, red, pine, 0.87, 0)
        for x in [-3.86, 3.86]:
            dormer(x, 5.87, z + 0.14, 5.21, 2.35, red, 4.97, wm)
        with local(0, 6.51):
            # street-facing intersecting gable over the gallery
            for x in [-2.76, 2.76]:
                box(x, -0.32, 4.84, 0.17, 0.17, 2.89, dark)
            box(0, -0.33, 6.12, 5.85, 0.18, 0.23, dark)
            face(
                [(-2.9, -0.31, 6.19), (2.9, -0.31, 6.19), (0, -0.31, 8.94)],
                pine,
                [0, 1, 0],
                [[0, 1], [1, 1], [0.5, 0.18]],
            )
            for a in [-1, 1]:
                prism([a * 3.11, 0.15, 6.08], [0, -4.3, 0], [-a * 3.11, 0, 2.98], [0, 0, 0.14], red)
                beam((a * 3.11, 0.15, 6.08), (0, 0.15, 9.07), 0.16, 0.2, dark)
            rect(0, -0.28, 6.59, 1.1, 1.35, pane("lace"))
        chimney(-2.9, -1.1, 9.33, 11.87)
        with local(r=pi / 2):
            rect(0, 6.015, 7.19, 1.44, 1.88, pane("white"))


def chalet(B):
    start("chalet_" + ("b" if B else "a"), 9, 8)
    h = 0.34
    f = 3.17
    z = 5.78
    m = mat("wood", "paint") if B else mul(pine, "ffdfb2")
    plinth(9, 8, h, con)
    level(
        9,
        8,
        h,
        f,
        base,
        [
            windows([-2.78, 2.74], h, 1.67, "lace") + [door(0.24, h)],
            windows([-2.07, 1.56], h, 1.51, "casement"),
            windows([-2.83, 2.53], h, 1.19, "lace"),
            windows([0.67], h, 1.76, "casement"),
        ],
        dark,
        scale=3.81,
    )
    steps(0.24, 4, h)
    level(
        9,
        8,
        f,
        z,
        m,
        [
            windows([-2.67, 2.67], f, 1.38, "white" if B else "lace") + [door(0, f)],
            windows([-2.21, 2.21], f, 1.2, "lace") + [door(0, f)],
            windows([-2.41, 0.33, 2.48], f, 1.27, "casement"),
            windows([-1.29, 1.19], f, 1.34, "lace"),
        ],
        dark,
        vert=not B,
    )
    box(0, 0, f - 0.073, 9.24, 8.24, 0.197, dark)
    if B:
        balcony(0, 4, f, 8.71, 1.36, dark, 5, oak)
        for x in [-4.2, -1.59, 1.59, 4.2]:
            beam((x, 4.04, 2.11), (x, 5.19, 3.08), 0.158, 0.177, dark)
            box(x, 5.21, 4.54, 0.141, 0.144, 2.8, dark)
    else:
        balcony(0, 4, f, 3.63, 0.96, oak, 4, oak)
        with local(s=4):
            shedroof(4.32, 1.37, 5.41, 0.58, tile)
    with local(r=pi / 2):
        balcony(0, 4.5, f, 6.24 if B else 3.31, 1.16, oak, 4, dark)
    e = 1.39 if B else 1.07
    foundation_roof(9, 8, z, 3.69 if B else 4.08, mul(tin, "927b71") if B else mul(tile, "b9c3c6"), m, e, 0)
    if not B:
        dormer(1.66, 5.07, z + 0.14, 4.08, 1.93, tile, 3.98, m)
    for sign in [-1, 1]:
        with local(r=sign * pi / 2):
            rect(0, 4.528, 6.52, 1.18, 1.48, pane("casement"))
            for x in [-0.638, 0.638]:
                box(x, 4.559, 7.26, 0.1, 0.14, 1.63, dark)
            for t in [6.492, 8.041]:
                box(0, 4.554, t, 1.445, 0.18, 0.093, oak)
            for x in [-3.76, -2.31, -0.89, 0.89, 2.31, 3.76]:
                k = (4 + e - abs(x)) * (3.69 if B else 4.08) / (4 + e)
                box(x, 4.5 + e * 0.48, z + k - 0.135, 0.17, e * 0.96, 0.22, dark)
    for x in [-2.96, 2.96, -1.14, 1.14] if B else [-1.5, 1.5]:
        with local(r=pi / 2):
            beam((x, 4.54, 2.15), (x, 5.5, 3.06), 0.125, 0.147, dark)
            box(x, 5.535, 3, 0.138, 0.35, 0.236, dark)
    chimney(-2.61, 0.85, 7.34, 10.14, 0.74)


def houses():
    for f in [oldhouse, eighties, villa, chalet]:
        for b in [False, True]:
            f(b)


def block():
    start("block_a", 24, 11)
    h = 0.56
    f = 2.81
    z = h + 4 * f
    plinth(24, 11, h, con)
    colors = ["ccd4d1", "c4c5b5", "e9d7b1", "dad0b6"]
    for j in range(4):
        b = h + f * j
        wm = lime(colors[j])

        def randomwin(x, width):
            return win(x, b, width, rng.choice(["sash", "net", "white", "casement"]), 0.86, 1.39)

        with local(s=5.5):
            for idx, (x, w) in enumerate([(-8, 8), (-2.75, 2.5), (1.25, 5.5), (8, 8)]):
                with local(x):
                    holes = (
                        [randomwin(-2.61, 1.86), randomwin(0.02, 1.67), randomwin(2.58, 1.43)]
                        if idx in (0, 3)
                        else [door(0, b, 1.52)]
                        if idx == 1 and j == 0
                        else [win(0, b, 1.37, "casement", 0.65, 1.77)]
                        if idx == 1
                        else [randomwin(-1.21, 1.39), door(1.18, b, 1.42) if j else randomwin(1.18, 1.42)]
                    )
                    wall(
                        w,
                        b,
                        b + f,
                        lime(["e5e6d9", "cba786", "bdc1bb", colors[j]][idx]),
                        holes,
                        None,
                        0.173,
                        "fold",
                    )
        with local(r=pi), local(s=5.5):
            wall(24, b, b + f, wm, [randomwin(x, 1.91) for x in np.linspace(-10.52, 10.52, 8)], sills=False)
        for a in [pi / 2, -pi / 2]:
            with local(r=a), local(s=12):
                wall(11, b, b + f, wm, [randomwin(-3.1, 1.44), randomwin(3.1, 1.44)])
        box(0, 0, b + f - 0.085, 24.105, 11.11, 0.134, tint(con, 1.24))
        if j:
            with local(2.31, 5.5, b):
                box(0, 0.58, -0.094, 3.39, 1.24, 0.19, con)
                for x in [-1.58, 1.58]:
                    box(x, 0.57, 1.32, 0.133, 1.15, 2.8, con)
                box(0, 1.15, 0.49, 3.2, 0.127, 0.98, mat("trim", "board", "ab7367"))
                box(0, 1.15, 0.975, 3.36, 0.19, 0.075, iron)
                if j != 3:
                    rect(0, 1.17, 1.01, 3.07, 1.585, pane("casement" if j == 1 else "sash"))
                else:
                    for x in [-1.09, 0, 1.09]:
                        box(x, 1.15, 1.83, 0.05, 0.05, 1.74, iron)
    for x in [-4, -1.5, 4, 9.27]:
        box(x, 5.527, h + f * 2, 0.105, 0.104, f * 4, con)
    steps(-2.75, 5.57, h, 2.31)
    for x, k in [(-9.86, 1), (6.74, 2), (10.52, 0)]:
        aircon(x, 5.5, h + f * k + 0.45)
    utility(-4.13, 5.57)
    for x in [-6.58, 9.31]:
        down(x, 6.065, z + 0.04, 0.565)
    for x in [-10.58, -7.96, 5.41, 10.57]:
        for t in np.linspace(x - 0.78, x + 0.78, 8):
            box(t, 5.535, 2.1, 0.026, 0.04, 1.4, iron)
        for y in [1.64, 2.56]:
            box(x, 5.543, y, 1.83, 0.035, 0.038, iron)
    box(-2.75, 6.11, 3.01, 2.67, 1.51, 0.142, con)
    foundation_roof(24, 11, z, 2.32, mul(tile, "c6b9b4"), lime("c9b59c"), 0.47, 5.97)
    for x in [-8.4, -1.67, 7.1]:
        box(x, -0.57, z + 2.0, 1.36, 0.77, 1.92, con)
        box(x, -0.57, z + 2.97, 1.59, 0.95, 0.139, iron)


def shed(B):
    start("shed_" + ("b" if B else "a"), 5.5 if B else 8, 4 if B else 6)
    w, d, z = (5.5, 4, 2.56) if B else (8, 6, 3.69)
    p = mul(pine, "afa69f" if B else "ae917d")
    h = 0.18
    plinth(w, d, h)
    level(
        w,
        d,
        h,
        z,
        p,
        [
            windows([1.75 if B else 2.91], h, 1.05, "lace", 1.09, 0.81),
            windows([-0.5], h, 1.12, "casement", 1, 0.91),
            [],
            [],
        ],
        dark,
        vert=True,
    )
    with local(s=d / 2):
        gate = 2.38 if B else 3.61
        top = 2.18 if B else 3.04
        for i in [-1, 1]:
            x = i * gate / 4 - 0.39
            box(x, 0.072, top / 2 + 0.075, gate / 2 - 0.025, 0.127, top - 0.15, iron)
            for j in range(8):
                u = x + (j - 3.5) * gate / 16
                box(
                    u,
                    0.152,
                    top / 2 + 0.095,
                    gate / 16 - 0.009,
                    0.061,
                    top - 0.21,
                    tint(oak, rng.uniform(0.73, 1.27)),
                )
            for y in [0.32, top - 0.15]:
                box(x, 0.205, y, gate / 2 - 0.07, 0.067, 0.127, dark)
            beam(
                (x - i * gate * 0.214, 0.208, top - 0.235),
                (x + i * gate * 0.218, 0.208, 0.38),
                0.072,
                0.129,
                oak,
            )
            for y in [0.49, top - 0.37]:
                box(x + i * gate * 0.185, 0.22, y, 0.37, 0.06, 0.069, iron)
            box(-0.39 + i * 0.095, 0.247, 1.17, 0.044, 0.105, 0.226, iron)
        box(-0.39, 0.134, top + 0.079, gate + 0.45, 0.29, 0.16, dark)
        for i in [-1, 1]:
            box(-0.39 + i * (gate / 2 + 0.061), 0.12, top / 2, 0.127, 0.24, top, dark)
    if not B:
        with local(s=3.42):
            wall(1.72, 4.01, 5.37, p, [opening(0, 4.14, 1.13, 1.06, "panel")], dark, 0.085)
            face(
                [(-0.86, 0, 5.37), (0.86, 0, 5.37), (0, 0, 6.04)],
                p,
                [0, 1, 0],
                [[0, 0.4], [0.48, 0.4], [0.24, 0]],
            )
            for x in [-0.86, 0.86]:
                face([(x, 0, 4.01), (x, 0, 5.37), (x, -2.39, 5.37), (x, -2.39, 4.01)], p, [x, 0, 0])
                u = x * 1.27
                prism([u, 0.28, 5.23], [0, -3.79, 0], [-u, 0, 0.815], [0, 0, 0.085], mul(tin, "adb5bd"))
                beam((u, 0.28, 5.24), (0, 0.28, 6.055), 0.111, 0.136, dark)
            for x in [-0.45, -0.225, 0, 0.225, 0.45]:
                box(x, 0.041, 4.697, 0.043, 0.069, 1.041, oak)
    for i in range(4):
        with local(r=i * pi / 2):
            D = (d if i % 2 == 0 else w) / 2
            W = w if i % 2 == 0 else d
            for x in [-W * 0.484, W * 0.484] if i == 0 else np.linspace(-W * 0.48, W * 0.48, 4):
                box(x, D + 0.036, (z + h) / 2, 0.144, 0.115, z - h, dark)
            box(0, D + 0.035, z - 0.105, W, 0.126, 0.167, oak)
    foundation_roof(w, d, z, 0.94 if B else 2.28, rust if B else mul(tin, "adb5bd"), p, 0.39 if B else 0.71)


def shop():
    start("shop_a", 8.6, 6)
    wm = lime("f9efd6")
    h = 0.27
    z = 3.13
    plinth(8.6, 6, h)
    level(
        8.6,
        6,
        h,
        z,
        wm,
        [
            [door(0.35, h, 1.25)] + windows([-2.12, 2.63], h, 2.18, "shop", 0.47, 1.83),
            windows([-0.72], h, 1.51, "net"),
            [door(-2.46, h), win(1, h, 1.8, "net")],
            windows([1.43], h, 1.53, "shop"),
        ],
        dark,
    )
    steps(0.35, 3, h, 2.36)
    foundation_roof(8.6, 6, z, 1.93, mul(tin, "b25748"), pine, 0.54, 0)
    with local(s=3):
        shedroof(8.81, 1.61, 2.52, 0.74, mul(tin, "a74a3c"))
        for x in [-4.08, 4.08]:
            box(x, 1.41, 1.27, 0.122, 0.13, 2.54, dark)
            beam((x, 1.41, 1.92), (x, 0.77, 2.8), 0.1, 0.107, oak)
        for x in [-2.12, 2.63]:
            for u in np.linspace(-0.93, 0.93, 9):
                box(x + u, 0.033, 1.65, 0.027, 0.05, 1.77, iron)
            for t in [1.17, 2.2]:
                box(x, 0.031, t, 2.2, 0.045, 0.034, iron)
        for x in [-1.4, 1.55]:
            box(x, 0.119, 2.69, 0.28, 0.29, 0.117, snow)
        # rough bench beside the door
        box(-2.09, 0.56, 0.48, 2.06, 0.45, 0.09, oak)
        for x in [-2.82, -1.36]:
            box(x, 0.56, 0.226, 0.135, 0.38, 0.452, dark)
    with local(r=-pi / 2):
        utility(-1.28, 4.3)
    chimney(2.85, -0.49, 4.21, 5.71)


def station():
    start("gas_station", 14, 14)
    teal = mat("trim", "light", "226160")
    umber = mat("trim", "light", "d27d36")
    with local(s=-4.95):
        plinth(10.16, 4.1, 0.19, con)
        level(
            10.1,
            4.05,
            0.19,
            3.29,
            lime("ebeadf"),
            [
                windows([-3.47, -1.19, 3.21], 0.19, 2.06, "shop", 0.51, 1.99) + [door(0.93, 0.19, 1.28)],
                windows([0.51], 0.19, 1.61),
                [door(-3.16, 0.19)],
                [],
            ],
            iron,
        )
        box(0, 0, 3.24, 10.53, 4.53, 0.4, teal)
        box(0, 0, 3.47, 10.64, 4.62, 0.109, metal)
        box(0, 0, 3.555, 10.34, 4.32, 0.078, con)
        for x in [-4.85, 4.85]:
            down(x, 2.28, 3.3, 0.25)
        for x in [-3.43, -1.19, 3.21]:
            box(x, 2.068, 0.425, 2.25, 0.12, 0.438, teal)
        steps(0.92, 2.09, 0.19, 1.84)
    with local(s=2.53):
        box(0, 0, 4.85, 14, 8.94, 0.48, snow)
        box(0, 0, 5.12, 14.04, 8.97, 0.182, teal)
        box(0, 0, 4.71, 14.035, 8.964, 0.077, umber)
        box(0, 0, 5.218, 13.85, 8.77, 0.04, metal)
        for sign in [-1, 1]:
            box(0, sign * 4.418, 5.245, 14, 0.107, 0.128, metal)
            box(sign * 6.945, 0, 5.245, 0.11, 8.76, 0.128, metal)
        for x in np.linspace(-6.48, 6.48, 17):
            box(x, 0, 5.245, 0.032, 8.75, 0.033, tint(metal, 0.81))
        for x in [-5.22, 0, 5.22]:
            for s in [-2.74, 2.74]:
                box(x, s, 4.596, 1.27, 0.54, 0.079, iron)
                box(x, s, 4.556, 1.12, 0.42, 0.055, snow)
        for x in [-3.32, 3.32]:
            with local(x):
                box(0, -0.26, 0.105, 1.36, 5.95, 0.21, con)
                for s in [-2.82, 2.34]:
                    for a in [-0.41, 0.41]:
                        pipe((a, s, 0.21), (a, s, 0.95), 0.071, umber, 8)
                        box(a, s, 0.95, 0.139, 0.14, 0.036, iron)
                box(0, -1.31, 2.41, 0.445, 0.62, 4.45, snow)
                pipe((0.21, -1.674, 0.21), (0.21, -1.674, 4.6), 0.072, metal)
                for t in [0.39, 1.65, 3.71]:
                    box(0.21, -1.659, t, 0.165, 0.175, 0.052, iron)
                box(0, -1.31, 0.81, 0.508, 0.667, 1.28, teal)
                box(0, -1.31, 4.37, 0.66, 1.29, 0.49, teal)
                with local(s=0.61):
                    box(0, 0, 0.291, 1.04, 0.74, 0.16, iron)
                    box(0, 0, 0.789, 0.94, 0.684, 0.904, teal)
                    box(0, 0, 1.565, 1.16, 0.61, 0.74, snow)
                    box(0, 0, 1.967, 1.26, 0.73, 0.092, umber)
                    for a in [0, pi]:
                        with local(r=a):
                            box(0, 0.319, 1.61, 0.879, 0.053, 0.419, iron)
                            box(-0.097, 0.351, 1.665, 0.515, 0.018, 0.169, mat("metal", "light", "91ada3"))
                            box(0.292, 0.351, 1.56, 0.112, 0.032, 0.185, metal)
                            for dx in [-0.239, -0.094, 0.05]:
                                box(dx, 0.351, 1.484, 0.085, 0.025, 0.049, snow)
                            # bowed hoses, stowed at the two ends
                            hose = [
                                (0.54, 0, 1.89),
                                (0.763, 0, 1.793),
                                (0.843, 0, 1.36),
                                (0.852, 0.08, 0.59),
                                (0.79, 0.164, 0.35),
                                (0.634, 0.269, 0.31),
                                (0.556, 0.339, 0.49),
                                (0.513, 0.39, 1.19),
                            ]
                            for u, v in zip(hose, hose[1:]):
                                pipe(u, v, 0.027, iron, 5)
                            beam((0.509, 0.387, 1.16), (0.481, 0.368, 1.49), 0.084, 0.071, teal)


def drum(z, r, h, R, m, n=12, close=False):
    for i in range(n):
        a = pi * 2 / n
        with local(r=a * i):
            l = r * sin(a / 2)
            d = r * cos(a / 2)
            L = R * sin(a / 2)
            D = R * cos(a / 2)
            p = [(-l, d, z), (l, d, z), (L, D, z + h), (-L, D, z + h)]
            face(p, m, [0, 1, 0], [[0, 1], [0.42, 1], [0.42, 0], [0, 0]])
            if close:
                face([(-L, D, z + h), (L, D, z + h), (0, 0, z + h)], m, [0, 0, 1])


def arch(x, s, b, w, h, m, frame, doorway=False, N=8):
    # radial masonry voussoirs with an inset semicircular head
    r = w / 2
    z = b + h - r
    with local(x, s):
        pts = [(-r, 0, b), (r, 0, b)] + [
            (r * cos(k * pi / N), 0, z + r * sin(k * pi / N)) for k in range(N + 1)
        ]
        face(pts, m, [0, 1, 0], [((a + r) / w, 1 - (c - b) / h) for a, d, c in pts])
        for i in range(1, len(pts)):
            p = A(pts[i])
            q = A(pts[(i + 1) % len(pts)])
            v = A([0, 0.155, 0])

            def outer(p):
                return p + unit(p - [0, 0, z]) * 0.135 if p[2] >= z else p + [np.sign(p[0]) * 0.135, 0, 0]

            a = outer(p)
            c = outer(q)
            ctr = A([0, 0, max(z, b)]) - (p + q) * 0.5
            face([p, q, q + v, p + v], tint(frame, 0.73), ctr)
            face([p + v, q + v, c + v, a + v], frame, [0, 1, 0])
            face([a, c, c + v, a + v], frame, -ctr)
        if not doorway:
            box(0, 0.065, b - 0.071, w + 0.445, 0.318, 0.15, frame)


def cross(x, s, z, size):
    brass = mat("metal", "light", "c3974c")
    box(x, s, z + size / 2, 0.081, 0.081, size, brass)
    box(x, s, z + size * 0.662, 0.68 * size, 0.084, 0.081, brass)
    box(x, s, z + size * 0.805, 0.32 * size, 0.081, 0.061, brass)
    for a in [-1, 1]:
        box(x + a * 0.324 * size, s, z + size * 0.662, 0.078, 0.085, 0.21, brass)


def church():
    start("church_a", 9, 20)
    white = lime("fffcf5")
    chalk = mat("trim", "light", "e9e2d3")
    zinc = mul(tin, "829199")
    # Nave, apsidal end and narthex
    with local(s=0.5):
        plinth(9, 15, 0.83)
        level(9, 15, 0.83, 7.17, white)
        for z, t, w in [(1, 0.16, 0.135), (5.89, 0.13, 0.176), (6.71, 0.27, 0.28), (7.08, 0.19, 0.5)]:
            box(0, 0, z, 9 + w, 15 + w, t, chalk)
        for sign in [-1, 1]:
            with local(r=sign * pi / 2), local(s=4.5):
                for x in [-5.56, -1.86, 1.86, 5.56]:
                    arch(x, 0.018, 1.87, 1.02, 3.52, pane("arch"), chalk)
                for x in [-7.25, -3.72, 0, 3.72, 7.25]:
                    box(x, 0.074, 3.83, 0.326, 0.211, 5.79, snow)
                    box(x, 0.104, 5.66, 0.52, 0.279, 0.23, chalk)
        # transverse ridge with broad hips over the long nave
        foundation_roof(9, 15, 7.17, 3.24, zinc, white, 0.48, 3.71, fascia=iron)
    with local(s=-6.34):
        drum(0, 3.66, 0.85, 3.66, base, 12)
        drum(0.85, 3.58, 5.08, 3.58, white)
        drum(5.9, 3.67, 0.3, 3.78, chalk)
        drum(6.2, 4.05, 1.49, 0.21, zinc, 12, True)
        for j in [-1, 0, 1]:
            with local(r=pi + j * pi / 6):
                arch(0, 3.48, 1.84, 0.85, 3.05, pane("arch"), chalk)
    with local(s=8.88):
        plinth(5.26, 2.24, 0.83)
        level(5.26, 2.24, 0.83, 5.54, white)
        arch(0, 1.134, 0.83, 2.22, 3.76, pane("panel"), chalk, True)
        for x in [-2.19, 2.19]:
            box(x, 1.148, 3.05, 0.403, 0.42, 4.48, snow)
            box(x, 1.152, 1.05, 0.59, 0.583, 0.52, chalk)
            box(x, 1.152, 5.05, 0.59, 0.583, 0.32, chalk)
        box(0, 0, 5.39, 5.73, 2.67, 0.31, chalk)
        foundation_roof(5.26, 2.24, 5.54, 1.86, zinc, white, 0.39, 1.51, fascia=iron, drains=False)
        steps(0, 1.14, 0.83, 3.75)
    with local(s=2.61):
        drum(8.05, 2.72, 2.94, 2.72, white, 8)
        drum(10.92, 2.87, 0.23, 2.89, chalk, 8)
        drum(11.15, 3.06, 0.91, 2.06, zinc, 8)
        drum(12.06, 2.06, 4.69, 2.06, white, 8)
        for i in range(8):
            with local(r=i * pi / 4):
                arch(0, 1.914, 12.59, 0.897, 3.16, pane("arch"), chalk, False, 6)
                box(0.735, 1.897, 14.35, 0.145, 0.149, 4.46, snow)
        for z, r, h, R, m in [
            (12.1, 2.17, 0.19, 2.17, chalk),
            (16.24, 2.17, 0.24, 2.17, chalk),
            (16.48, 2.23, 0.28, 2.46, snow),
            (16.76, 2.64, 0.31, 2.27, zinc),
            (17.07, 2.27, 0.55, 1.96, zinc),
            (17.62, 1.96, 0.68, 1.87, zinc),
            (18.3, 1.87, 0.57, 1.63, zinc),
            (18.87, 1.63, 0.53, 1.19, zinc),
            (19.4, 1.19, 0.53, 0.51, zinc),
            (19.93, 0.51, 0.44, 0.13, zinc),
            (20.37, 0.13, 0.2, 0.226, clay),
            (20.57, 0.226, 0.13, 0.05, clay),
        ]:
            drum(z, r, h, R, m, 16 if z >= 16.76 else 8)
        cross(0, 0, 20.65, 1.35)


if __name__ == "__main__":
    houses()
    block()
    shed(False)
    shed(True)
    shop()
    station()
    church()
    save()
