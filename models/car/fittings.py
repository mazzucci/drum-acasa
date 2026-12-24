"""Pressed aprons, grilles, light units, bumpers and exterior hardware."""

import numpy as np
from mesh import V, X, Y, Z, box, cyl, face, grid, hoop, node, rings, tube, unit
from panels import (
    B,
    C,
    D,
    F,
    P,
    R,
    S,
    T,
    ax,
    belt,
    both,
    deck,
    flank,
    loop_rounded,
    place,
    rocker,
    step,
    waist,
)
from math import sqrt
from cabin import panel, disc


def valance(h):
    node("body")
    y = F if h > 0 else R
    # Return at nose follows the wing and continues across the front panel.
    us = np.r_[
        np.linspace(-1, -0.85, 10)[:-1], np.linspace(-0.85, 0.85, 35), np.linspace(0.85, 1, 10)[1:]
    ]

    def recess(x, z):
        return (
            0.022 * step(0.382, 0.349, abs(x)) * step(0.68, 0.651, z) * step(0.451, 0.477, z)
            if h < 0
            else 0
        )

    def row(p):
        w, yy, z = p
        return [place(w * u, y, z) + Y * recess(w * u, z) for u in us]

    rows = []
    zs = [0.274, 0.283, 0.317, 0.356, 0.379] if h > 0 else [0.244, 0.255, 0.307, 0.343, 0.372]
    for z, m in zip(zs, [0.72, 0.84, 0.932, 0.986, 1.02]):
        rows.append(
            [
                place(u * 0.70 * m, y, z + 0.022 * (1 - m) * u * u)
                + Y * (-h) * (0.124 * (1.02 - m) / 0.30 + 0.135 * u**8 * max(0, 1 - m))
                for u in us
            ]
        )
    zs = np.unique(
        np.r_[
            np.linspace(rocker(y), waist(y), 9),
            [0.448, 0.457, 0.47, 0.48, 0.572, 0.587, 0.602] if h < 0 else [],
        ]
    )
    rows.extend(row(flank(y, z - waist(y))) for z in zs)
    for v in [0.008, 0.021, 0.05, 0.085, 0.119, 0.15, 0.179, 0.191, 0.2]:
        rows.append(row(flank(y, v)))
    # blend the last few millimetres into the hood crown
    for j, v in enumerate([0.119, 0.15, 0.179, 0.191, 0.2]):
        top = V([deck(h, u, 1) for u in us])
        a = V(rows[j - 5])
        a[:, 2] += (top[:, 2] - belt(y)) * (v / 0.2) ** 3
        rows[j - 5] = a
    rows[-1] = top
    grid(P, rows, flip=h > 0)
    for s in both:
        p = V([r[0 if s < 0 else -1] for r in rows[:6]])
        # Close the compound corner down to the bumper flange.
        sidewall = []
        for t in np.linspace(0, 1, len(p)):
            a = y - h * (0.29 if h == 1 else 0.267) * (1 - t)
            sidewall.append(flank(a, rocker(a) - waist(a), s))
        mid = V(sidewall) * 0.48 + p * 0.52 + 0.009 * s * X
        grid(P, [p, mid, sidewall], flip=h * s < 0)
        face("underbody", [p[0], mid[0], sidewall[0], V([s * 0.53, y - h * 0.302, 0.251])])
    grid("underbody", [rows[0], [V([u * 0.531, y - h * 0.362, 0.241]) for u in us]])
    if h < 0:
        for s in both:
            tube(
                D, [place(s * 0.657, R, z) - Y * 0.002 for z in [0.676, 0.7, 0.735, 0.751]], 0.0028, 5
            )

        def lid(t):
            return place(t, R, 0.675 + 0.007 * (1 - (t / 0.665) ** 2))

        ps = V([lid(t) for t in np.linspace(-0.677, 0.677, 26)])
        tube(D, ps - 0.001 * Y, 0.004, 6)
        node("chrome")
        tube(C, ps - 0.006 * Y - 0.008 * Z, 0.005, 6)
        p = place(0, R, 0.72)
        rings(
            C, p, -Y, [(-0.003, 0.019), (0.005, 0.019), (0.01, 0.014), (0.015, 0.013)], 16, cap=True
        )
        disc(D, p - Y * 0.0153, -Y, 0.008, 12)


def plate(h):
    node("body")
    c = V([0, 2.061, 0.338]) if h > 0 else V([-0.065, -2.145, 0.547])
    box(B, c, (0.527, 0.014, 0.12), 0.006)
    panel("enamel", c + h * Y * 0.0075, -h * X * 0.258, Z * 0.0565)
    if h > 0:
        for s in both:
            box(B, c + V([s * 0.17, -0.014, 0.03]), (0.022, 0.018, 0.12))
    else:
        p = V([0.287, -2.139, 0.554])
        # circular cap inside the oval pressed well beside the number
        for a in [-0.018, 0.018]:
            cyl(D, p + 0.011 * Y + a * Z, p - 0.009 * Y + a * Z, 0.059, 24)
        rings(S, p, -Y, [(0.01, 0.046), (0.013, 0.046), (0.018, 0.042), (0.021, 0.04)], 24, cap=True)
        cyl(C, p - 0.021 * Y, p - 0.025 * Y, 0.033, 24)
        box(B, p - 0.027 * Y, (0.026, 0.003, 0.005))
        rings(
            C,
            (0, -2.182, 0.464),
            Z,
            [(-0.016, 0.047), (0.004, 0.045), (0.016, 0.034), (0.025, 0.02), (0.027, 0)],
            16,
        )


def bumper(h):
    node("chrome")
    z = 0.445 if h > 0 else 0.422
    end = 2.09 if h > 0 else 2.25
    y0 = end - (0.081 if h > 0 else 0.076)
    # planform of the pressed blade, curled around both quarter panels
    k = 0.17 if h > 0 else 0.066
    path = []
    for s in both:
        pts = [[s * x, h * (y0 - k * x * x), z] for x in np.linspace(0, 0.686, 14)]
        y = y0 - k * 0.686**2
        pts += [
            [s * x, h * (y + dy), z]
            for x, dy in [
                (0.715, -0.009),
                (0.743, -0.024),
                (0.763, -0.047),
                (0.775, -0.078),
                (0.776, -0.117),
                (0.774, -0.154),
            ]
        ]
        if h == 1:
            pts += [[s * 0.779, h * (y - 0.194), z]]
        path += pts[:0:-1] if s < 0 else pts
    path = V(path)
    tang = np.gradient(path, axis=0)
    norms = V([unit(np.cross(Z, v)) * h for v in tang])
    profile = [
        (-0.048, -0.026),
        (0.017, -0.035),
        (0.037, -0.034),
        (0.045, -0.03),
        (0.048, -0.024),
        (0.048, -0.017),
        (0.045, -0.012),
        (0.04, -0.008),
        (0.04, 0.002),
        (0.047, 0.01),
        (0.048, 0.016),
        (0.046, 0.021),
        (0.038, 0.026),
        (0.014, 0.028),
        (-0.04, 0.031),
        (-0.051, 0.029),
        (-0.054, 0.022),
        (-0.054, -0.021),
        (-0.048, -0.026),
    ]

    def row(d, v):
        return path + d * norms + v * Z

    grid(C, [row(d, v) for d, v in profile], flip=h > 0)
    for i in [0, -1]:
        face(C, [row(d, v)[i] for d, v in profile[:-1]])
        a = path[i] + norms[i] * 0.047
        cyl(B, a, a + norms[i] * 0.003, 0.009, 8)
    for s in both:
        x = s * (0.356 if h > 0 else 0.406)
        # moulded rubber cheeks with a thin seam at the blade
        depth = 0.164 if h > 0 else 0.203
        c = V([x, h * (end - 0.06), z - 0.007])
        shape = [
            (-0.070, -depth * 0.46),
            (0.040, -depth * 0.5),
            (0.057, -depth * 0.44),
            (0.06, -depth * 0.25),
            (0.06, depth * 0.30),
            (0.052, depth * 0.46),
            (0.032, depth * 0.52),
            (-0.067, depth * 0.48),
            (-0.074, depth * 0.34),
            (-0.063, -depth * 0.46),
        ]
        rows = []
        for e, r in [
            (-0.041, 0.87),
            (-0.038, 0.976),
            (-0.033, 1),
            (0.033, 1),
            (0.038, 0.976),
            (0.041, 0.87),
        ]:
            rows.append([c + V([e, h * y * r, d * r]) for y, d in shape])
        grid(B, rows, True)
        for i in [0, -1]:
            face(B, rows[i])
        box(D, (x, h * (y0 - 0.097), z - 0.018), (0.036, 0.201, 0.037))


def bezel(h, x, z, w, b, r, prof, m, slant=0, detail=5):
    # loft an oblong section over the raked, bowed nose or tail
    shape = loop_rounded(
        [(-w / 2, -b / 2), (w / 2, -b / 2), (w / 2, b / 2), (-w / 2, b / 2)], r, detail
    )

    def co(u, v, d):
        xx = x + u + v * slant
        zz = z + v
        return place(xx, F if h > 0 else R, zz) + Y * h * d

    def row(o, d):
        return [co(u * (1 - o * 2 / w), v * (1 - o * 2 / b), d) for u, v in shape]

    if prof:
        grid(m, [row(o, d) for o, d in prof], True, flip=h > 0)

    def fill(m, o, d, bulge=0):
        rows = V([row(o, d), row(o + 0.11 * b, d + 0.54 * bulge), row(o + 0.36 * b, d + bulge)])
        uvw = rows[:, :, [0, 2]] - [x, z]
        uvw = (uvw / [(-w if x > 0 else w), -b]) + 0.5
        grid(m, rows, True, flip=h > 0, uv=uvw)
        face(m, rows[-1], uvw[-1], flip=h > 0)

    return fill


def front_lights():
    node("chrome")

    # Full-width satin black surround and chrome lip
    def mask(u, v, d):
        z = 0.661 + v
        x = u * (1 + 0.11 * v)
        return place(x, F, z) + Y * d

    vs = np.array(
        [
            -0.106,
            -0.104,
            -0.099,
            -0.092,
            -0.082,
            -0.065,
            -0.043,
            -0.019,
            0,
            0.02,
            0.045,
            0.066,
            0.083,
            0.094,
            0.102,
            0.106,
            0.108,
        ]
    )

    def mw(v):
        return 0.631 + sqrt(max(0, 0.090**2 - max(0, abs(v - 0.001) - 0.017) ** 2))

    rows = [[mask(u * mw(v), v, 0.009) for u in np.linspace(-1, 1, 32)] for v in vs]
    grid(D, rows, flip=True)
    ps = rows[0][:-1] + [r[-1] for r in rows[:-1]] + rows[-1][:0:-1] + [r[0] for r in rows[:0:-1]]
    tube(B, ps, 0.011, 7, True)
    tube(C, V(ps) + Y * 0.009, 0.0069, 6, True)
    # laminated horizontal vanes, fine vertical supports
    for v in np.linspace(-0.088, 0.09, 7):
        line = V([mask(u, v, 0.016) for u in np.linspace(-0.43, 0.43, 19)])
        grid(
            "grille",
            [
                line - 0.005 * Z - 0.008 * Y,
                line - 0.004 * Z + 0.007 * Y,
                line + 0.003 * Z + 0.007 * Y,
                line + 0.005 * Z - 0.008 * Y,
            ],
            flip=True,
        )
    for x in np.linspace(-0.406, 0.406, 13):
        p = V([mask(x, v, 0.012) for v in [-0.105, 0.102]])
        grid(
            "grille",
            [p - 0.004 * X, p + 0.004 * Y - 0.003 * X, p + 0.004 * Y + 0.003 * X, p + 0.004 * X],
        )
    for s in both:
        for v in [-0.091, 0.094]:
            a = mask(s * 0.355, v, 0.023)
            cyl(S, a, a + 0.003 * Y, 0.0042, 8)
    # lower air slots
    for x in [-0.155, 0, 0.155]:
        for z in [0.49, 0.516, 0.542]:
            fill = bezel(1, x, z, 0.147, 0.014, 0.006, [], B, detail=3)
            fill(D, 0, 0.002)
    for s in both:
        x = s * 0.553
        z = 0.666
        fill = bezel(
            1,
            x,
            z,
            0.258,
            0.166,
            0.051,
            [(0, 0.007), (0.002, 0.016), (0.006, 0.024), (0.011, 0.024), (0.016, 0.016)],
            C,
            s * 0.088,
        )
        node("lights_head")
        fill("reflector", 0.012, 0.021, 0.011)
        node("chrome")
        for dz in [0.048, -0.048]:
            p = place(s * 0.695, F, z + dz) + 0.012 * Y
            cyl(S, p, p + 0.004 * Y, 0.004, 7)
        x = s * 0.559
        bezel(1, x, 0.51, 0.184, 0.082, 0.016, [(0, -0.002), (0.001, 0.009), (0.007, 0.012)], B)
        bezel(1, x, 0.51, 0.176, 0.076, 0.014, [(0, 0.007), (0.002, 0.016), (0.005, 0.017)], C)
        for m, dx, w in [("amber", 0.036, 0.092), ("clear", -0.046, 0.067)]:
            fill = bezel(1, x + s * dx, 0.51, w, 0.063, 0.009, [(0, 0.012), (0.002, 0.02)], m)
            fill(m, 0.001, 0.021, 0.004)
        # wing repeater
        p = flank(0.972, 0.042, s)
        box(C, p, (0.018, 0.108, 0.038), 0.007, 2)
        box("amber", p + s * 0.009 * X, (0.015, 0.097, 0.03), 0.006, 2)


def tail_lights():
    for s in both:
        node("chrome")
        x = s * 0.59
        z = 0.595
        bezel(
            -1,
            x,
            z,
            0.301,
            0.121,
            0.018,
            [(0, -0.02), (0.001, 0.01), (0.004, 0.014), (0.01, 0.014)],
            B,
            s * 0.055,
        )
        bezel(
            -1,
            x,
            z,
            0.294,
            0.115,
            0.014,
            [(0, 0.01), (0.002, 0.018), (0.006, 0.019), (0.009, 0.016)],
            C,
            s * 0.055,
        )
        for m, dx, w in [("ruby", -0.104, 0.066), ("garnet", -0.018, 0.101), ("amber", 0.086, 0.102)]:
            node("lights_brake" if m == "ruby" else "chrome")
            fill = bezel(
                -1,
                x + s * dx,
                z,
                w,
                0.097,
                0.01,
                [(0, 0.012), (0.002, 0.022), (0.004, 0.025)],
                m,
                s * 0.055,
                3,
            )
            fill(m, 0.003, 0.024, 0.006)
        node("chrome")
        for a in [-0.121, 0.12]:
            p = place(x + a, R, z) - Y * 0.03
            cyl(S, p, p - Y * 0.002, 0.0035, 8)


def hardware():
    for s in both:
        node("chrome")
        for y in [-0.978, -0.084]:
            p = flank(y, 0.116, s)
            for j in both:
                a = p + j * 0.062 * Y
                cyl(B, a - s * 0.009 * X, a + s * 0.011 * X, 0.015, 10)
                cyl(C, a + s * 0.01 * X, a + s * 0.032 * X, 0.0125, 10, 0.009)
            tube(
                C,
                [
                    p + s * u * X + v * Y
                    for u, v in [
                        (0.023, -0.07),
                        (0.031, -0.067),
                        (0.036, -0.047),
                        (0.036, 0.046),
                        (0.031, 0.068),
                        (0.022, 0.072),
                    ]
                ],
                0.010,
                9,
            )
            a = p - 0.068 * Y - 0.021 * Z
            if y > -0.5:
                cyl(C, a, a + s * 0.019 * X, 0.011, 10)
                disc(B, a + s * 0.0195 * X, s * X, 0.005, 8)
    node("chrome")
    p = flank(0.624, 0.175, -1)
    box(C, p, (0.04, 0.102, 0.023), 0.011, 2)
    c = V([-0.875, 0.577, 1.009])
    tube(C, [p - 0.01 * X, p - 0.054 * X + 0.012 * Z, c + 0.023 * Y + 0.012 * X], 0.009, 9)
    d = unit(V([0.336, -1, 0.057]))
    rings(
        C,
        c,
        d,
        [
            (-0.041, 0.008),
            (-0.035, 0.032),
            (-0.024, 0.049),
            (-0.013, 0.056),
            (-0.002, 0.057),
            (0.002, 0.055),
            (0.003, 0.052),
        ],
        28,
    )
    disc(C, c - 0.0409 * d, -d, 0.009, 12)
    rings(B, c, d, [(0.002, 0.053), (0.003, 0.051), (0.003, 0.049)], 28)
    disc("mirror", c + 0.003 * d, d, 0.049, 28)
    # Quarter glass latch and round cylinder on the front door.
    for s in both:
        a = flank(-0.013, 0.117, s)
        cyl(C, a, a + s * 0.007 * X, 0.009, 10)
        disc(D, a + s * 0.0075 * X, s * X, 0.0045, 8)
    # underfloor, dark wells, suspension / mudflaps
    node("body")
    box(D, (0, -0.05, 0.266), (1.106, 3.25, 0.122), 0.05, 2)
    box(D, (0, 0, 0.258), (1.47, 1.67, 0.08), 0.032)
    for y in (ax, -ax):
        cyl("underbody", (-0.663, y, 0.241), (0.663, y, 0.241), 0.041, 12)
        box("underbody", (0, y, 0.205), (0.649, 0.45, 0.13), 0.052, 2)
    for s in both:
        a = V([s * 0.661, -1.668, 0.289])
        grid(
            T,
            [
                [a + t * X + v * Z + 0.255 * v * Y for t in [-r, r]]
                for v, r in [
                    (-0.149, 0.092),
                    (-0.142, 0.103),
                    (-0.112, 0.109),
                    (-0.026, 0.109),
                    (0.025, 0.088),
                ]
            ],
        )
        for t in [-0.051, 0.051]:
            b = a + t * X - 0.012 * Z
            cyl(S, b, b - 0.009 * Y, 0.0055, 7)
        # Front and rear bulkheads separate the upholstery from the wheel wells.
        for h in both:
            box(D, (s * 0.632, h * 0.856, 0.432), (0.211, 0.042, 0.372), 0.016)
        box(D, (s * 0.624, -1.087, 0.607), (0.194, 0.457, 0.141), 0.041)
    p = V([-0.49, -2.205, 0.256])
    rings("underbody", p, Y, [(0, 0.024), (0.39, 0.024)], 18)
    tube(
        "underbody",
        [
            p + 0.375 * Y,
            p + 0.441 * Y + 0.042 * Z,
            p + 0.552 * Y + 0.068 * Z,
            p + 0.704 * Y + 0.051 * Z,
        ],
        0.023,
        10,
    )
    rings(
        "underbody",
        p + 0.066 * Z,
        Y,
        [(0.478, 0.035), (0.528, 0.073), (0.808, 0.073), (0.847, 0.034)],
        14,
    )
    hoop(S, p, Y, 0.023, 0.002, 18, 4)
    disc(D, p + 0.002 * Y, -Y, 0.0225, 18)
