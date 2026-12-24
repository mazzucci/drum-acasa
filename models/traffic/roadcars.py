"""Shared panel construction and model-specific glazing, lighting, apertures and trim."""

import math
from math import cos, pi, sin, sqrt

import numpy as np

from details import cab_interior, panel, plate, reflector, rounded, wheel
from meshlib import Model, V, lerp, sample

# Wheelbase, length, width, height, front overhang, loaded radius, section, track,
# cowl, roof header, roof rear, rear glass foot, roof half width, lower belt.
spec = {
    "sedan": (
        2.630,
        4.247,
        1.742,
        1.525,
        0.774,
        0.305,
        0.185,
        1.478,
        0.327,
        1.039,
        2.188,
        2.915,
        0.636,
        0.947,
        "a9b3bc",
        "steel",
    ),
    "suv": (
        2.673,
        4.315,
        1.822,
        1.625,
        0.822,
        0.343,
        0.215,
        1.56,
        0.324,
        1.051,
        2.908,
        3.415,
        0.690,
        1.064,
        "576456",
        "alloy",
    ),
    "pickup": (
        2.675,
        4.674,
        1.636,
        1.550,
        0.887,
        0.318,
        0.175,
        1.334,
        0.416,
        0.945,
        1.482,
        1.521,
        0.650,
        0.965,
        "a33b32",
        "rust",
    ),
    "estate": (
        2.441,
        4.404,
        1.636,
        1.455,
        0.864,
        0.287,
        0.155,
        1.312,
        0.439,
        0.962,
        2.841,
        3.372,
        0.648,
        0.904,
        "cba94e",
        "steel",
    ),
    "hatch": (
        2.511,
        4.149,
        1.735,
        1.439,
        0.814,
        0.302,
        0.195,
        1.513,
        0.274,
        0.981,
        2.737,
        3.274,
        0.653,
        0.902,
        "244668",
        "star",
    ),
    "van": (
        4.325,
        6.945,
        1.993,
        2.720,
        1.004,
        0.356,
        0.235,
        1.71,
        0.013,
        0.917,
        5.756,
        5.811,
        0.85,
        1.244,
        "efede4",
        "steel",
    ),
}


def build(name):
    wb, L, W, H, fo, r, tw, tr, A, B, C, D, rw, Z, hue, style = spec[name]
    m = Model(name, wb, hue)
    F = -fo
    E = L - fo
    w = W / 2
    log = name == "sedan"
    golf = name == "hatch"
    suv = name == "suv"
    van = name == "van"
    pick = name == "pickup"
    est = name == "estate"
    old = pick or est
    rad = r + (0.086 if suv else 0.069 if van or log else 0.05)
    sill = 0.266 if suv else 0.245 if van or pick else 0.185 if old else 0.174
    zfront = 0.744 if log else 0.91 if suv else 0.738 if golf else 0.76 if old else 0.973
    zrear = 1.009 if log else 0.999 if golf else 1.135 if suv else Z + 0.015
    rearRise = 0.038 if log or suv or golf else 0

    def belt(y):
        t = np.clip((y - F) / (A - F), 0, 1)
        if y < A:
            return zfront + (Z - zfront) * t ** (0.59 if old else 0.79)
        if y > D:
            return Z + rearRise + (zrear - Z - rearRise) * ((y - D) / (E - D))
        return Z + rearRise * (y - A) / (D - A)

    corner = 0.09 if old else 0.213 if golf else 0.186 if suv else 0.167 if not van else 0.145

    def endcurve(x):
        return corner * (0.41 * (x / w) ** 2 + 0.59 * (x / w) ** 6)

    def ysurf(x, y):
        return y + endcurve(x) * (
            max(0, 1 - (y - F) / (0.47 + corner)) ** 2 - max(0, 1 - (E - y) / 0.54) ** 2
        )

    def wid(y):
        return (
            w
            - (0.014 if not old else 0.012) * min(1, (abs(y - wb * 0.5) / (wb * 0.5)) ** 2)
            - 0.032 * (max(0, 1 - (y - F) / 0.45) ** 2 + max(0, 1 - (E - y) / 0.42) ** 2)
        )

    def beltwidth(y):
        return wid(y) - (0.05 if old else 0.097 if suv else 0.058 if not van else 0.028)

    def bottom(y):
        base = sill + 0.067 * max(0, 1 - (y - F) / 0.48) + 0.093 * max(0, 1 - (E - y) / 0.78)
        d = min(abs(y), abs(y - wb))
        if d <= rad + 0.0001:
            return r + sqrt(max(0, rad**2 - d**2)) * (0.85 if old and y > 1 else 1)
        return base + 0.037 * max(0, 1 - (y - F) / 0.56)

    def side(y, z):
        wh = wid(y)
        b = belt(y)
        u = np.clip((z - sill) / (b - sill), 0, 1)
        d = math.hypot(min(abs(y), abs(y - wb)), max(z - r, 0))
        flare = np.clip(1 - (d - rad) / (0.219 if suv else 0.142 if not old else 0.043), 0, 1)
        if suv:
            flare = flare**0.79
        val = sample(
            [
                (0, -0.064),
                (0.07, -0.036),
                (0.12, -0.031),
                (0.22, -0.023),
                (0.60, -0.002),
                (0.73, 0),
                (0.77, -0.006),
                (0.91, -0.026),
                (1, beltwidth(y) - wh),
            ],
            u,
        )
        if old:
            val = sample(
                [(0, -0.067), (0.1, -0.033), (0.59, 0), (0.652, 0.001), (0.68, -0.003), (1, -0.048)], u
            )
        if van:
            val = sample([(0, -0.064), (0.14, -0.009), (0.5, 0), (0.88, -0.01), (1, -0.021)], u)
        return (
            wh
            + val
            + (w - wh - val) * flare * (0.97 if not old else 0.55)
            - (0.069 if suv else 0.013 if not old else 0) * (1 - flare) * min(1, (1 - u) * 4)
        )

    ys = [
        F,
        F + 0.025,
        F + 0.075,
        F + 0.162,
        F + 0.256,
        F + 0.335,
        A,
        D,
        E - 0.364,
        E - 0.241,
        E - 0.132,
        E - 0.055,
        E - 0.018,
        E,
    ]
    for y in (0, wb):
        ys.extend([y + q * rad for q in [-1.32, -1.14, -1.038, -1.003, 1.003, 1.038, 1.14, 1.32]])
        ys.extend(y + rad * np.cos(np.linspace(0, pi, 19)))
    ys = sorted(
        set(round(float(y), 6) for y in ys + list(np.arange(0.51, wb - 0.44, 0.185)) if y >= F and y <= E)
    )
    for s in [-1, 1]:
        rows = []
        for y in ys:
            h = bottom(y)
            b = belt(y)
            zz = [h, h + 0.016, h + 0.039] + [
                h + 0.042 + (b - h - 0.042) * t for t in [0.14, 0.32, 0.51, 0.635, 0.71, 0.86, 0.95, 1]
            ]
            rows.append([(s * side(y, z), ysurf(side(y, z), y), z) for z in zz])
        # On the access trim the moulded bumper wraps to the wheel opening.
        if log:
            for i in range(len(ys) - 1):
                if ys[i + 1] < -rad + 0.0001 or ys[i] > wb + rad - 0.0001:
                    m.grid([[p for p in line[:5]] for line in rows[i : i + 2]], "trim", (s, 0, 0))
                    m.grid([[p for p in line[4:]] for line in rows[i : i + 2]], "paint", (s, 0, 0))
                elif ys[i] < -rad + 0.0001 or ys[i + 1] > wb + rad - 0.0001:
                    m.grid(rows[i : i + 2], "paint", (s, 0, 0))
            m.grid(
                [r for yy, r in zip(ys, rows) if -rad + 0.0001 < yy < wb + rad - 0.0001], "paint", (s, 0, 0)
            )
        else:
            m.grid(rows, "paint", (s, 0, 0))
        for axle in [0, wb]:
            if old or van:
                continue
            # Broad, tangent outer eyebrow on the Duster, shallower stamped lip on Logan.
            arc = []
            for th in np.linspace(pi, 0, 27):
                strip = []
                for delta, dx in [(0, 0.003), (0.029, 0.013), (0.069, 0.015), (0.109, 0.009), (0.15, -0.003)]:
                    scale = 1 if suv else 0.71
                    y = axle + (rad + scale * delta) * cos(th)
                    z = r + (rad + scale * delta) * sin(th)
                    strip.append([s * (side(y, z) + dx * scale), ysurf(side(y, z), y), z])
                arc.append(strip)
            m.grid(arc, "paint", (s, 0, 0))
        for axle in [0, wb]:
            ring = []
            rub = []
            for t in np.linspace(pi, 0, 21):
                row = []
                for d, off in [(0, -0.046), (0, 0.004), (0.013, 0.008), (0.036, 0.001)]:
                    y = axle + (rad + d) * cos(t)
                    z = r + (rad + d) * sin(t) * (0.85 if old and axle else 1)
                    row.append([s * (side(y, z) + off), y, z])
                ring.append(row)
                rub.append([row[0], [s * (w - 0.27), row[0][1], row[0][2]]])
            m.grid(ring, "paint" if not van else "trim", (s, 0, 0))
            m.grid(rub, "liner", (0, 0, -1))
            m.cap(
                [p[1] for p in rub]
                + [[s * (w - 0.27), axle + rad, sill], [s * (w - 0.27), axle - rad, sill]],
                "black",
                (s, 0, 0),
            )
            wheel(m, s, axle, r, tw, tr if not axle else tr - (0.012 if not old else 0.015), style, 1)
        m.box(
            (s * (w - (0.088 if suv else 0.063)), wb / 2, sill + 0.023),
            (0.073, wb - 2 * rad - 0.067, 0.067),
            "trim" if suv or van else "paint",
            0.016,
        )
        if suv:
            m.grid(
                [
                    [(s * (side(y, z) + 0.01), y, z) for y in np.linspace(0.435, wb - 0.435, 15)]
                    for z in [0.269, 0.326, 0.353]
                ],
                "trim",
                (s, 0, 0),
            )
        if suv:
            m.cyl((s * 0.864, 0.44, 0.282), (s * 0.864, wb - 0.44, 0.282), 0.032, "alloy")
    m.box((0, wb / 2, sill + 0.054), (W - 0.48, L - 0.42, 0.162), "liner", 0.05)
    for y in [0, wb]:
        m.cyl((-w + 0.12, y, r), (w - 0.12, y, r), 0.074, "dark")

    # Front and back skins with a rolled-under chin and bumper return
    def face(sign, x, z, off=0):
        y = F if sign < 0 else E
        return (x, ysurf(x, y) + sign * (off - 0.056 * max(0, 1 - (z - bottom(y)) / 0.14)), z)

    for sign, y in [(-1, F), (1, E)]:
        h = bottom(y)
        b = belt(y)
        rows = []
        for z in [h, h + 0.03, h + 0.10, h + 0.16, (b + h) * 0.5, b - 0.12, b - 0.045, b]:
            rows.append([face(sign, t * side(y, z), z) for t in np.linspace(-1, 1, 25)])
        if log:
            m.grid(rows[:5], "trim", (0, sign, 0))
            m.grid(rows[4:], "paint", (0, sign, 0))
        else:
            m.grid(rows, "paint", (0, sign, 0))
        low, high = (
            (0.355, 0.551)
            if log
            else (0.309, 0.511)
            if suv
            else (0.384, 0.472)
            if old
            else (0.405, 0.493)
            if golf
            else (0.293, 0.697)
        )
        if sign > 0:
            if suv:
                low, high = 0.354, 0.694
            if log:
                low, high = 0.402, 0.605
            if pick:
                low, high = 0.309, 0.476
            if van:
                low, high = 0.344, 0.588
        if est:
            low, high = 0.37, 0.471
        if pick and sign < 0:
            low, high = 0.266, 0.552
        trim = "paint" if golf else "trim" if not est else "steel"

        def bumper(z, t, off):
            x = t * side(y, z)
            return face(sign, x, z, off)

        prof = [
            (low, -0.007),
            (low + 0.009, 0.016),
            (low + 0.037, 0.029),
            ((low + high) * 0.5, 0.033),
            (high - 0.032, 0.029),
            (high - 0.006, 0.017),
            (high, -0.004),
        ]
        m.grid([[bumper(z, t, off) for t in np.linspace(-1, 1, 25)] for z, off in prof], trim, (0, sign, 0))
        for s in [-1, 1]:

            def return_row(z, off):
                row = [bumper(z, s, off)]
                length = 0.414 if not old else 0.429
                for t in [0.046, 0.175, 0.394, 0.762, 0.958, 1]:
                    j = t * length
                    xx = side(y - sign * j, z)
                    dx = off * min(1, t * 7, 23 * (1.0 - t))
                    row.append((s * (xx + dx), ysurf(xx, y - sign * j) + sign * off * (1 - t) ** 3, z))
                return row

            m.grid([return_row(z, off) for z, off in prof], trim, (s, sign * 0.45, 0))
    # Structured top panels, side glazing and header. Curvature sweeps across car.
    fh = H - (0.409 if van else 0.076 if old else 0.084 if suv else 0.095)
    bow = 0.076 if van else 0.086 if not old else 0.047

    def roofz(y):
        return (
            fh
            - (0.012 if van else 0.057 if golf else 0.033 if suv else 0.043 if not old else 0.023)
            * ((y - (B + C) / 2) / ((C - B) / 2)) ** 2
        )

    def edge(y):
        return beltwidth(y)

    def front(t):
        return A + (B - A) * t - (0.078 if golf else 0.064 if not old else 0.022) * sin(pi * t)

    def back(t):
        return D + (C - D) * t + (0.027 if not old else 0.008) * sin(pi * t)

    def rail(y):
        return rw + (0.032 if not old else 0.013) * sin(pi * (y - B) / (C - B))

    def glasspoint(y, t, s, off=0):
        f = (y - front(t)) / (back(t) - front(t))
        yb = A + (D - A) * f
        yt = B + (C - B) * f
        return [
            s
            * (
                (1 - t) * edge(yb)
                + t * rail(yt)
                + sin(t * pi) * (0.019 if old else 0.041 if golf else 0.031)
                + off
            ),
            ysurf(edge(yb), yb) * (1 - t) + yt * t + y - (yb * (1 - t) + yt * t),
            belt(yb) * (1 - t) + roofz(yt) * t,
        ]

    def win(t, q, sgn, off=0):
        y = front(t) if sgn < 0 else back(t)
        x, Y, z = glasspoint(y, t, 1)
        return [x * q, Y + sgn * (bow * (1 - q * q) + off), z + 0.014 * (1 - q * q) * t + off * 0.45]

    for sg in [-1, 1]:
        # The van's rear doors replace the backlight.
        ts = [0, 0.045, 0.088, 0.28, 0.53, 0.76, 0.923, 0.966, 1]
        qs = [-1, -0.94, -0.89, -0.72, -0.48, -0.24, 0, 0.24, 0.48, 0.72, 0.89, 0.94, 1]
        for j, (ti, tj) in enumerate(zip(ts, ts[1:])):
            for lo, hi, kind in [
                (0, 1, "paint"),
                (1, 2, "black"),
                (2, 10, "glass"),
                (10, 11, "black"),
                (11, 12, "paint"),
            ]:
                if j in [0, 7] or (sg > 0 and van):
                    kind = "paint"
                elif j in [1, 6] and lo != 0 and hi != 12:
                    kind = "dark"
                if sg == 1 and pick and j < 2:
                    kind = "paint"
                m.grid([[win(t, q, sg) for q in qs[lo : hi + 1]] for t in (ti, tj)], kind, (0, sg, 0.25))
        if sg == -1:
            for i in [-0.46, 0.38]:
                m.pipe(
                    [
                        win(0.060, i + 0.26, -1, 0.01),
                        win(0.098, i, -1, 0.013),
                        win(0.134, i - 0.355, -1, 0.01),
                    ],
                    0.008,
                    "black",
                )
                m.pipe(
                    [
                        win(0.103, i + 0.20, -1, 0.017),
                        win(0.119, i, -1, 0.018),
                        win(0.143, i - 0.353, -1, 0.017),
                    ],
                    0.009,
                    "dark",
                )
        if sg == 1 and (suv or golf or est):
            m.pipe(
                [win(0.085, 0.08, 1, 0.014), win(0.13, -0.18, 1, 0.018), win(0.155, -0.65, 1, 0.018)],
                0.013,
                "black",
            )
        if sg == 1 and pick:
            continue
        if sg == 1 and van:
            m.grid(
                [
                    [win(0, t, 1) for t in np.linspace(-1, 1, 17)],
                    [face(1, t * beltwidth(E), belt(E)) for t in np.linspace(-1, 1, 17)],
                ],
                "paint",
                (0, 0, 1),
            )
            continue
        a, b = (F, A) if sg < 0 else (E, D)
        rows = []
        lines = [[], []]
        for u in np.linspace(0, 1, 10):
            y = a + (b - a) * u
            row = []
            for q in np.linspace(-1, 1, 19):
                x = q * edge(y)
                z = (
                    belt(y)
                    + (0.029 if old else 0.045) * (1 - q * q) * sin(pi * u) ** 0.62
                    + 0.013 * (1 - abs(q) ** 8) * (1 - u)
                )
                Y = ysurf(x, y) + sg * bow * (1 - q * q) * u**3
                row.append((x, Y, z))
            rows.append(row)
            for i, k in enumerate([2, -3]):
                lines[i].append(V(row[k]) + [0, 0, 0.0025])
        m.grid(rows, "paint", (0, 0, 1))
        if sg < 0 or log:
            for line in lines:
                m.pipe(line, 0.0036, "dark", 5)
    if van:
        for s in [-1, 1]:
            m.grid(
                [
                    [
                        (s * (rail(y) + dx), y + 0.24 * max(0, z - fh) ** 0.7 * max(0, 1 - (y - B) / 0.46), z)
                        for y in np.linspace(B, C, 15)
                    ]
                    for dx, z in [
                        (0, fh - 0.05),
                        (0.011, fh),
                        (0.007, fh + 0.035),
                        (-0.021, H - 0.095),
                        (-0.049, H - 0.047),
                        (-0.118, H - 0.016),
                    ]
                ],
                "paint",
                (s, 0, 0.3),
            )
        m.box((0, (B + C) / 2 + 0.053, H - 0.023), (rw * 2 - 0.20, C - B - 0.106, 0.046), "paint", 0.018)
        for y, sg in [(B, -1), (C, 1)]:
            m.grid(
                [
                    [
                        (
                            q * (rw + dx),
                            y + sg * bow * (1 - q * q) + (0.24 * max(0, z - fh) ** 0.7 if sg < 0 else 0),
                            z,
                        )
                        for q in np.linspace(-1, 1, 13)
                    ]
                    for dx, z in [(0, fh - 0.048), (0.017, fh), (-0.013, H - 0.095), (-0.118, H - 0.016)]
                ],
                "paint",
                (0, sg, 0),
            )
    else:
        rows = []
        for u in np.linspace(0, 1, 17):
            y = B + u * (C - B)
            row = []
            for q in [-1, -0.986, -0.95, -0.88, -0.75, -0.56, -0.3, 0, 0.3, 0.56, 0.75, 0.88, 0.95, 0.986, 1]:
                edgefac = (1 - abs(q) ** 9) ** 0.5
                row.append(
                    (
                        q * rail(y),
                        y + bow * (1 - q * q) * (u * 2 - 1) ** 3,
                        roofz(y)
                        + (H - fh)
                        * (0.52 * edgefac + 0.48 * (1 - q * q))
                        * (0.14 + 0.86 * sin(pi * u) ** 0.43)
                        + 0.012 * (1 - q * q) * (2 * u - 1) ** 8,
                    )
                )
            rows.append(row)
        m.grid(rows, "paint", (0, 0, 1))
        for k in [2, -3]:
            m.pipe([p[k] for p in rows], 0.006, "dark", 5)
    # Side light polygons have separate, shaped front and rear stiles.
    for s in [-1, 1]:
        bpost = 1.464 if log else 1.402 if golf else 1.573 if suv else 1.441 if est else 1.271
        windows = [("a", 1.245)] if pick else [("a", bpost - 0.053)]
        if est:
            windows.extend([(1.486, 2.289), (2.384, "d")])
        if suv:
            windows.extend([(1.63, 2.335), (2.439, "d")])
        if log or golf:
            windows.append((bpost + 0.067, "d"))

        def spans(t):
            l = front(t)
            rr = back(t)
            ends = [l]
            for j, (a, b) in enumerate(windows):
                if a == "a":
                    a = l + (0.063 if not old else 0.051) + 0.088 * (max(0, 1 - t * 4) ** 2 + t**10)
                else:
                    a = a + 0.042 * t
                if b == "d":
                    b = rr - (0.337 if golf else 0.186 if log else 0.229 if suv else 0.107)
                    if log:
                        b = min(2.432 + 0.061 * t, 2.554 - 0.423 * max(0, t - 0.388) / 0.612) - 0.093 * t**8
                    if golf:
                        b = 2.47 - 0.135 * t - 0.064 * t**7 - 0.129 * max(0, 1 - t * 3.15) ** 2
                    if est:
                        b -= 0.043 * t**9
                    if suv:
                        b -= 0.471 * max(0, 1 - t * 1.65) ** 1.7 + 0.036 * t**8
                else:
                    b = b + (0.031 if not est or not j else -0.15) * t - 0.033 * t**11
                if pick:
                    b = min(b, rr - 0.087)
                ends.extend([a, b])
            ends.append(rr)
            return ends

        tvals = [0, 0.054, 0.087, 0.127, 0.246, 0.48, 0.71, 0.857, 0.90, 0.926, 1]
        for i, (t0, t1) in enumerate(zip(tvals, tvals[1:])):
            e0 = spans(t0)
            e1 = spans(t1)
            for j in range(len(e0) - 1):
                kind = "paint"
                if j % 2 and i in range(1, 9):
                    kind = "dark" if i in [1, 8] else "glass"
                if j == 2 and golf and i in range(1, 9):
                    kind = "dark"

                def strip(t, e):
                    return [
                        glasspoint(y, t, s) for y in np.linspace(e[j], e[j + 1], 5 if j % 2 or van else 2)
                    ]

                m.grid([strip(t0, e0), strip(t1, e1)], kind, (s, 0, 0))
        for j in range(len(windows)):
            for k in [1, 2]:
                m.pipe(
                    [glasspoint(spans(t)[2 * j + k], t, s, 0.003) for t in tvals[1:-1]],
                    0.013 if not old else 0.01,
                    "black",
                    5,
                )

        def skin(y, z, off=0.004):
            return [s * (side(y, z) + off), ysurf(side(y, z), y), z]

        def seam(points):
            pp = [
                skin(*lerp(u, v, t), 0.0058)
                for u, v in zip(points, points[1:])
                for t in np.arange(0, 1, 0.25)
            ] + [skin(*points[-1], 0.0058)]
            m.pipe(pp, 0.00365, "dark", 4)

        pos = max(rad + 0.055, A + 0.05)
        first = [
            (pos, sill + 0.066),
            (pos - 0.01, 0.38),
            (pos - 0.034, 0.63),
            (pos - 0.03, Z - 0.111),
            (A + 0.009, Z),
        ]
        last = 1.298 if pick or van else bpost
        seam(first)
        seam(
            [
                (pos, sill + 0.066),
                (0.60, sill + 0.049),
                (last, sill + 0.049),
                (last + 0.019, 0.38),
                (last + 0.022, 0.61),
                (last, Z),
            ]
        )
        if not van and not pick:
            yend = 2.37 if not est else 2.191
            seam(
                [
                    (last, sill + 0.049),
                    (wb - rad - 0.164, sill + 0.049),
                    (wb - rad - 0.092, 0.287),
                    (wb - rad - 0.079, 0.41),
                    (yend - 0.038, 0.671),
                    (yend, Z + rearRise * 0.69),
                ]
            )
            m.pipe(
                [
                    glasspoint(
                        (yend + (0.088 if log else 0.03) * t)
                        if not golf
                        else 2.36 + 0.181 * min(t * 3.5, 1) - 0.19 * t,
                        t,
                        s,
                        0.005,
                    )
                    for t in tvals
                ],
                0.004,
                "dark",
                5,
            )
        if not van:
            m.pipe([glasspoint(last + 0.039 * t, t, s, 0.006) for t in tvals], 0.0037, "dark", 5)
        for yy in [last - 0.138] + ([] if pick or van else [yend - 0.118]):
            z = belt(yy) - (0.118 if not est else 0.072)
            x, y0, _ = skin(yy, z)
            m.oval((x, y0, z), (0.014, 0.092, 0.036), "dark", 12, 4)
            m.box(
                (x + s * 0.012, y0, z + 0.007),
                (0.029, 0.144, 0.031),
                "chrome" if est else "trim" if log or van or pick else "paint",
                0.011,
            )
        if not van and not pick and not suv:
            m.pipe(
                [
                    skin(y, 0.545 if not est else 0.352, 0.012)
                    for y in np.linspace(rad + 0.061, wb - rad - 0.064, 12)
                ],
                0.016 if not golf else 0.024,
                "paint" if golf else "trim",
                7,
            )
        if s == -1 and not van:
            x0 = wb + 0.162
            z0 = belt(x0) - 0.099
            m.pipe(
                [skin(x0 + 0.087 * cos(t), z0 + 0.077 * sin(t), 0.005) for t in np.arange(18) * pi / 9],
                0.0034,
                "dark",
                4,
                True,
            )
        m.oval(
            skin(0.215, belt(0.215) - 0.16, 0.008),
            (0.012, 0.051, 0.019),
            "amber" if old or golf else "clear",
            10,
            4,
        )
        pt = V(glasspoint(front(0.15) + 0.113, 0.15, s))
        if van:
            m.pipe([pt, pt + [s * 0.198, 0, 0], pt + [s * 0.222, 0.022, 0.32]], 0.027, "black")
            m.box(pt + [s * 0.239, 0.03, 0.192], (0.194, 0.133, 0.362), "dark", 0.053)
            m.box(pt + [s * 0.24, 0.099, 0.196], (0.17, 0.012, 0.296), "steel", 0.005)
        else:
            m.cyl(pt, pt + [s * 0.134, -0.015, 0.013], 0.031, "dark")
            if old:
                m.box(pt + [s * 0.126, 0, 0.062], (0.166, 0.086, 0.187 if pick else 0.121), "trim", 0.032)
                m.box(
                    pt + [s * 0.126, 0.044, 0.062], (0.145, 0.009, 0.156 if pick else 0.097), "steel", 0.004
                )
            else:
                m.oval(
                    pt + [s * 0.129, 0, 0.049],
                    (0.105, 0.071, 0.062 if not pick else 0.095),
                    "trim" if old or log else "paint",
                    14,
                    7,
                )
            if not old:
                m.oval(
                    pt + [s * 0.129, 0.049, 0.049],
                    (0.093, 0.029, 0.057 if not pick else 0.086),
                    "steel",
                    12,
                    5,
                )
        if suv:
            m.pipe(
                [
                    (s * 0.59, y, z)
                    for y, z in [
                        (1.13, 1.488),
                        (1.228, 1.603),
                        (1.43, 1.66),
                        (2.54, 1.66),
                        (2.733, 1.607),
                        (2.87, 1.471),
                    ]
                ],
                0.034,
                "trim",
                9,
            )
            m.box((s * 0.59, 1.982, 1.66), (0.073, 1.135, 0.061), "alloy", 0.021)
            for y in (1.241, 2.745):
                m.oval((s * 0.59, y, 1.548), (0.056, 0.124, 0.082), "trim", 9, 5)
    cab_interior(m, A, D, w, H if not van else fh, Z, 1 if pick or van else 2)

    if not old and not van:
        m.cyl(
            (0, B + 0.144 if log else C - 0.23, H - 0.074),
            (0, B - 0.119 if log else C + 0.078, H + 0.178),
            0.007,
            "dark",
            7,
            0.0035,
        )
    if pick:
        bed(m, D, E, w, Z)
    if van:
        panels(m, F, E, w, Z, B, C, H, glasspoint, side)
    fascia(m, name, F, E, w, Z, face, side, ysurf)
    # Blend the bumper corners into the sides, roll the hood edge and tuck the lower apron.
    for (node, kind), pieces in m.parts.items():
        if node.startswith("wheel"):
            continue
        for P, N, uv, col, I in pieces:
            x, y, z = P.T
            d = np.minimum(y - F, E - y)
            sg = np.sign(y - wb / 2)
            q = np.abs(x) / w
            curl = np.clip((0.305 - d) / 0.305, 0, 1) ** 2
            # Roll leading sheet metal into the nose. The van has a deeper swept corner lamp.
            front = np.clip((F + 0.48 - y) / 0.48, 0, 1)
            hood = np.clip((z - zfront + 0.148) / 0.166, 0, 1)
            y += (
                front**2
                * hood**2
                * (0.051 if old else 0.129 if golf else 0.078 if suv else 0.086 if not van else 0.119)
            )
            z -= front**2 * hood * (0.049 if golf else 0.027 if log else 0.032 if not van else 0.018)
            if golf:
                # Round the arch of the C-pillar into the hatch and taper the shoulder.
                x *= 1 - 0.026 * (np.clip((y - 2.02) / 1.15, 0, 1) ** 1.3) * np.clip((z - 0.47) / 0.51, 0, 1)
                y -= 0.056 * np.clip((y - 2.29) / 0.57, 0, 1) * np.clip((z - 0.975) / 0.42, 0, 1) ** 1.75
            if golf or suv:
                # A folded liftgate pressing brings the glass and lower shell together.
                t = np.clip((y - E + 0.38) / 0.38, 0, 1) ** 2
                y -= t * (
                    0.017
                    * np.exp(-(((z - (0.681 if golf else 0.792)) / 0.188) ** 4))
                    * np.clip(1.5 - (x / 0.402) ** 4, 0, 1)
                    + 0.025 * np.clip((z - 0.87) / 0.24, 0, 1)
                )

            y -= (
                sg
                * curl
                * (
                    np.maximum(0, q - 0.52) ** 2 * (0.48 if not old else 0.31)
                    + np.maximum(0, 0.39 - z) * 0.59
                )
            )
            x *= 1 - 0.045 * np.clip((0.36 - z) / 0.18, 0, 1) * np.clip((0.68 - d) / 0.4, 0, 1)
            if van:
                y += np.maximum(0, z - 2.3) ** 1.83 * 0.52 * np.clip((1.35 - y) / 0.5, 0, 1)
            if est or pick:
                # The Renault 12 pressing has a full, sharp shoulder crease below the waist.
                x += (
                    np.sign(x)
                    * 0.019
                    * np.clip((q - 0.79) / 0.16, 0, 1)
                    * np.clip(1 - np.abs(z - 0.662) / 0.163, 0, 1)
                )
            if not van and not old:
                z -= 0.038 * np.maximum(0, q - 0.66) ** 1.25 * np.clip((z - 0.52) / 0.28, 0, 1)
    m.fitted_length(F, E)
    # Recompute the shading field on deformed sheet metal after the corner roll.
    for (node, kind), pieces in m.parts.items():
        if node.startswith("wheel"):
            continue
        for P, N, uv, col, I in pieces:
            a, b, c = P[I].transpose(1, 0, 2)
            normal = np.cross(b - a, c - a)
            normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1.0e-12)
            updated = np.zeros_like(P)
            for i in range(3):
                np.add.at(updated, I[:, i], normal)
            length = np.linalg.norm(updated, axis=1)
            use = length > 0.001
            N[use] = updated[use] / length[use, None]
    m.save()


def bed(m, D, E, w, Z):
    m.box((0, (D + E) / 2, 0.682), (1.44, E - D - 0.09, 0.081), "paint")
    for s in [-1, 1]:
        m.box((s * 0.731, (D + E) / 2, Z - 0.086), (0.073, E - D, 0.207), "paint", 0.022)
        m.box((s * 0.737, (D + E) / 2, Z + 0.007), (0.103, E - D, 0.032), "steel", 0.013)
        for y in np.linspace(D + 0.11, E - 0.14, 8):
            m.cyl((s * 0.778, y, Z - 0.061), (s * 0.811, y, Z - 0.061), 0.018, "old", 7)
            m.pipe(
                [
                    (s * 0.797, y, Z - 0.052),
                    (s * 0.788, y - 0.007, Z + 0.044),
                    (s * 0.722, y - 0.008, Z + 0.071),
                ],
                0.007,
                "dark",
                5,
            )
        m.pipe(
            [
                (s * 0.602, D + 0.061, Z),
                (s * 0.602, D + 0.064, 1.515),
                (s * 0.545, D + 0.065, 1.572),
                (0, D + 0.065, 1.572),
            ],
            0.019,
            "dark",
        )
    for z in [1.108, 1.324]:
        m.cyl((-0.59, D + 0.064, z), (0.59, D + 0.064, z), 0.012, "dark")
    m.box((0, E - 0.062, Z - 0.122), (1.459, 0.09, 0.319), "paint", 0.018)
    m.box((0, (D + E) / 2 + 0.035, Z + 0.043), (1.547, E - D - 0.036, 0.061), "596063", 0.029)
    for i in range(18):
        y = D + 0.152 + i * 0.12
        m.pipe([(-0.764, y, Z + 0.068), (0, y + 0.033, Z + 0.079), (0.764, y, Z + 0.068)], 0.004, "64686a", 4)


def panels(m, F, E, w, Z, B, C, H, gp, side):
    for s in [-1, 1]:
        m.box((s * 0.987, 2.265, 0.592), (0.048, 3.559, 0.20), "trim", 0.02)
        m.box((s * 0.968, 5.258, 0.592), (0.068, 1.017, 0.206), "trim", 0.02)

        def line(pts, r=0.007, c="dark"):
            m.pipe([gp(y, t, s, 0.009) for y, t in pts], r, c, 5)

        for y in [1.28, 2.846, 5.613]:
            line([(y, 0), (y, 0.4), (y, 0.8), (y, 1)])
            m.pipe([(s * (side(y, z) + 0.003), y, z) for z in [0.32, 0.74, 1.0, Z]], 0.005, "dark", 4)
        for a, b in [(1.371, 2.788), (2.93, 5.554)]:
            for off, c in [(0.011, "a6a39c"), (0.023, "paint")]:
                m.pipe(
                    [
                        gp(y, t, s, off)
                        for y, t in rounded([(a, 0.082), (b, 0.082), (b, 0.839), (a, 0.839)], 0.084)
                    ],
                    0.014,
                    c,
                    5,
                    True,
                )
        line([(2.8, 0.061), (3.54, 0.06), (5.683, 0.06)], 0.026)
        m.box((s * 0.992, 1.469, 1.097), (0.044, 0.203, 0.048), "dark", 0.014)
        m.pipe([(s * 0.865, y, 2.258) for y in [B, C]], 0.009, "trim")
    m.pipe(
        [
            (0, E + 0.009, 0.52),
            (0, E + 0.011, 1.24),
            (0, E - 0.032, 1.279),
            (0, C + 0.102, 2.104),
            (0, C + 0.088, 2.604),
        ],
        0.007,
        "dark",
    )
    m.box((-0.12, E + 0.011, 1.035), (0.23, 0.051, 0.055), "trim", 0.014)
    for s in [-1, 1]:
        for z in [0.673, 1.82]:
            m.box((s * 0.82, E - (0.144 if z > 1 else 0.038), z), (0.176, 0.087, 0.079), "steel", 0.02)


def fascia(m, k, F, E, w, Z, face, side, ysurf):
    log, suv, pick, est, golf, van = [k == x for x in ["sedan", "suv", "pickup", "estate", "hatch", "van"]]

    def front(x, z, d=0):
        return face(-1, x, z, 0.012 + d)

    def rear(x, z, d=0):
        return face(1, x, z, 0.012 + d)

    def grille(a, b, l, h, n, chrome=False, depth=0.0):
        def row(t):
            r = a + (b - a) * t - 0.014 * abs(2 * t - 1) ** 8
            return [front(x, l + (h - l) * t, depth + 0.006) for x in np.linspace(-r, r, 15)]

        m.grid([row(t) for t in [0, 0.11, 0.35, 0.6, 0.89, 1]], "black", (0, -1, 0))
        for j in range(n):
            t = (j + 1) / (n + 1)
            x = a + (b - a) * t
            z = l + (h - l) * t
            m.pipe(
                [front(u, z, 0.015 + depth) for u in np.linspace(-x, x, 13)],
                0.011 if n < 5 else 0.007,
                "chrome" if chrome else "paint" if golf and h > 0.55 else "trim",
                6,
            )

    if log:
        grille(0.307, 0.504, 0.542, 0.718, 4)
        grille(0.309, 0.393, 0.253, 0.395, 2, False, 0.029)
        m.pipe([front(x, 0.731, 0.012) for x in np.linspace(-0.53, 0.53, 17)], 0.012, "chrome")
    elif est:
        grille(0.741, 0.749, 0.485, 0.752, 0)
        grille(0.367, 0.374, 0.504, 0.739, 5, False, 0.012)
    elif pick:
        grille(0.264, 0.381, 0.56, 0.714, 3)
        grille(0.356, 0.397, 0.312, 0.399, 1, False, 0.021)
    elif suv:
        grille(0.374, 0.451, 0.677, 0.89, 4)
        for h, dx in [(0.867, 0.436), (0.794, 0.416)]:
            m.pipe([front(x, h, 0.029) for x in np.linspace(-dx, dx, 12)], 0.021, "chrome", 6)
        grille(0.503, 0.401, 0.318, 0.47, 3, False, 0.031)
    elif golf:
        grille(0.347, 0.367, 0.551, 0.689, 2)
        grille(0.309, 0.322, 0.251, 0.368, 2)
    else:
        grille(0.39, 0.528, 0.708, 0.944, 3)
        grille(0.495, 0.667, 0.389, 0.577, 3, False, 0.022)
    plate(
        m,
        F - (0.063 if van or pick else 0.048),
        0.495 if log else 0.451 if golf else 0.401 if est else 0.567 if suv else 0.415 if van else 0.45,
    )
    plate(
        m,
        E + 0.023,
        0.357 if log else 0.812 if suv else 0.617 if van else 0.721 if golf else 0.671 if est else 0.55,
        1,
        -0.434 if van else 0,
    )
    for s in [-1, 1]:
        if est:
            panel(
                m,
                front,
                [
                    (s * x, z)
                    for x, z in [
                        (0.354, 0.493),
                        (0.736, 0.489),
                        (0.762, 0.691),
                        (0.725, 0.742),
                        (0.351, 0.742),
                    ]
                ],
                "dark",
                None,
                rounding=0.016,
                lift=0.021,
            )
            m.select("lights_head")
            for x in [0.481, 0.662]:
                reflector(m, front(s * x, 0.617, 0.045), 0.081, (s * 0.157, -1, 0), 20)
            m.select()
            m.box((s * 0.565, F - 0.007, 0.393), (0.225, 0.041, 0.065), "amber", 0.014)
            m.box((s * 0.376, F - 0.034, 0.427), (0.067, 0.119, 0.157), "trim", 0.018)
        else:
            if log:
                poly = [
                    (0.312, 0.548),
                    (0.509, 0.714),
                    (0.716, 0.748),
                    (0.788, 0.711),
                    (0.784, 0.582),
                    (0.65, 0.557),
                ]
                X = 0.586
                z = 0.636
                R = 0.081
            if suv:
                poly = [
                    (0.386, 0.679),
                    (0.458, 0.891),
                    (0.756, 0.915),
                    (0.849, 0.907),
                    (0.791, 0.716),
                    (0.728, 0.675),
                ]
                X = 0.676
                z = 0.797
                R = 0.083
            if pick:
                poly = [(0.374, 0.56), (0.44, 0.699), (0.663, 0.741), (0.754, 0.71), (0.77, 0.556)]
                X = 0.546
                z = 0.628
                R = 0.067
            if golf:
                poly = [
                    (0.327, 0.563),
                    (0.342, 0.675),
                    (0.417, 0.729),
                    (0.665, 0.741),
                    (0.742, 0.69),
                    (0.733, 0.582),
                    (0.688, 0.545),
                    (0.386, 0.541),
                ]
                X = 0.59
                z = 0.638
                R = 0.082
            if van:
                poly = [
                    (0.449, 0.719),
                    (0.577, 0.979),
                    (0.843, 1.12),
                    (0.887, 1.076),
                    (0.832, 0.904),
                    (0.762, 0.766),
                    (0.679, 0.731),
                ]
                X = 0.625
                z = 0.838
                R = 0.091
            poly = [(s * x, h) for x, h in poly]
            panel(m, front, poly, "steel" if not suv else "dark", "dark", 0.009, 0.047, 0.008)
            m.select("lights_head")
            reflector(m, front(s * X, z, 0.029), R, (s * 0.257, -1, 0.081))
            x2 = X + (-0.154 if golf or suv else 0.144 if not van else 0.129)
            reflector(
                m,
                front(s * x2, z + (0.093 if van else -0.046 if suv else 0.012), 0.027),
                R * 0.69,
                (s * 0.30, -1, 0.04),
                12,
            )
            m.oval(
                front(
                    s * (0.501 if golf else 0.523 if suv else 0.724 if not van else 0.783),
                    z + (0.023 if golf else 0.134 if van else 0.048 if suv else 0.038),
                    0.033,
                ),
                (0.025, 0.018, 0.024),
                "amber",
                9,
                4,
            )
            panel(m, front, poly, "lens", "chrome", 0.004, 0.054, 0.049)
            m.select()
            if suv:
                panel(
                    m,
                    front,
                    [(s * x, z) for x, z in [(0.471, 0.335), (0.672, 0.335), (0.762, 0.486), (0.439, 0.486)]],
                    "black",
                    None,
                    rounding=0.041,
                    lift=0.042,
                )
                reflector(m, front(s * 0.648, 0.409, 0.06), 0.047, (s * 0.25, -1, 0), 12)
            if log:
                panel(
                    m,
                    front,
                    [(s * x, z) for x, z in [(0.377, 0.279), (0.675, 0.303), (0.731, 0.416), (0.431, 0.397)]],
                    "black",
                    "trim",
                    0.008,
                    0.023,
                    0.036,
                )
                for h in [0.319, 0.355, 0.388]:
                    m.pipe([front(s * x, h, 0.047) for x in [0.436, 0.548, 0.687]], 0.007, "trim", 5)
            if golf:
                panel(
                    m,
                    front,
                    [(s * x, h) for x, h in [(0.36, 0.259), (0.632, 0.26), (0.696, 0.364), (0.375, 0.367)]],
                    "black",
                    "trim",
                    0.006,
                    0.022,
                )
        if suv:
            m.pipe(
                [
                    front(s * x, h, 0.031)
                    for x, h in [(0, 0.307), (0.51, 0.308), (0.61, 0.325), (0.729, 0.342)]
                ],
                0.026,
                "alloy",
            )
            m.pipe(
                [
                    front(s * x, h, 0.026)
                    for x, h in [(0.447, 0.884), (0.41, 0.795), (0.146, 0.797), (0, 0.797)]
                ],
                0.022,
                "chrome",
            )

        if log:
            pts = [(0.515, 0.603), (0.674, 0.995), (0.765, 0.988), (0.797, 0.639), (0.783, 0.593)]
            zz = 0.755
            xx = 0.699
        if suv:
            pts = [
                (0.657, 0.703),
                (0.674, 1.08),
                (0.718, 1.167),
                (0.822, 1.15),
                (0.861, 0.78),
                (0.826, 0.699),
            ]
            zz = 0.883
            xx = 0.76
        if golf:
            pts = [(0.468, 0.576), (0.529, 0.848), (0.783, 0.901), (0.814, 0.616), (0.705, 0.583)]
            zz = 0.73
            xx = 0.66
        if est:
            pts = [(0.639, 0.506), (0.666, 0.743), (0.753, 0.76), (0.771, 0.509)]
            zz = 0.693
            xx = 0.713
        if pick:
            pts = [(0.648, 0.491), (0.655, 0.906), (0.776, 0.922), (0.787, 0.485)]
            zz = 0.764
            xx = 0.716
        if van:
            pts = [(0.781, 0.554), (0.797, 1.283), (0.951, 1.316), (0.945, 0.547)]
            zz = 0.975
            xx = 0.866
        m.select("lights_brake")
        # Bezel, wraparound outer side and fluted lens. The portion at the corner
        # needs to stay visible from a neighbouring lane.
        loop = rounded([(s * x, h) for x, h in pts], 0.036)
        m.grid(
            [[rear(x, h, lift) for x, h in loop] for lift in [-0.042, 0.014]], "red", (s, 0.25, 0), wrap=True
        )
        panel(m, rear, [(s * x, h) for x, h in pts], "red", "dark", 0.008, 0.038, 0.014)
        if van:
            x1 = max(p[0] for p in pts) - 0.017
            z0, z1 = 0.566, 1.244
            m.grid(
                [
                    [rear(s * x1, z, 0.009), [s * (w - 0.059), E - 0.122, z], [s * (w - 0.019), E - 0.194, z]]
                    for z in [z0, z1]
                ],
                "red",
                (s, 0.25, 0),
            )
        if golf or suv:
            # Follow the shoulder pressing around the corner. Golf's outboard lens
            # tapers to the hatch seam, with the indicator continued down the return.
            def lens_row(z, reach, back):
                row = [rear(s * back, z, 0.025)]
                for frac in [0, 0.36, 0.7, 1]:
                    y = E - reach * frac
                    x = side(y, z) + 0.016 + 0.008 * (1 - frac) ** 2
                    row.append((s * x, ysurf(x - 0.015, y), z))
                return row

            profile = (
                [
                    (0.608, 0.249, 0.784),
                    (0.639, 0.228, 0.78),
                    (0.698, 0.193, 0.776),
                    (0.742, 0.168, 0.772),
                    (0.79, 0.137, 0.771),
                    (0.845, 0.096, 0.767),
                    (0.877, 0.042, 0.755),
                ]
                if golf
                else [
                    (0.722, 0.097, 0.801),
                    (0.768, 0.114, 0.807),
                    (0.858, 0.102, 0.806),
                    (1.076, 0.066, 0.797),
                    (1.126, 0.039, 0.786),
                ]
            )
            band = [lens_row(*a) for a in profile]
            for i in range(len(band) - 1):
                m.grid(band[i : i + 2], "amber" if golf and i == 3 else "red", (s, 0.58, 0))
        m.select()
        if suv:
            m.lathe(
                rear(s * xx, zz, 0.03),
                (s * 0.3, 1, 0),
                [(0, 0.069), (0.011, 0.066), (0.013, 0.057)],
                "chrome",
                12,
            )
            m.oval(rear(s * xx, zz, 0.035), (0.059, 0.015, 0.056), "clear", 12, 4)
        else:
            dx = 0.051 if old(k) else 0.075 if not golf else 0.125
            panel(
                m,
                rear,
                [
                    (s * (xx + u * dx), zz + v * (0.036 if not van else 0.067))
                    for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                ],
                "amber" if est else "clear",
                None,
                rounding=0.009,
                lift=0.034,
            )
        if pick or van:
            m.box(rear(s * xx, zz - 0.116, 0.033), (0.114, 0.039, 0.073), "amber", 0.01)
        if suv or golf:
            m.box(rear(s * 0.652, 0.402 if suv else 0.28, 0.023), (0.165, 0.041, 0.034), "red", 0.01)
        if est:
            m.box((s * 0.809, E - 0.335, 0.638), (0.023, 0.112, 0.057), "red", 0.008)
            m.box(rear(s * 0.391, 0.677, 0.018), (0.132, 0.035, 0.071), "dark", 0.012)
        if pick:
            m.box(rear(s * 0.486, 0.523, 0.029), (0.128, 0.037, 0.076), "paint", 0.011)
            m.cyl(rear(s * 0.411, 0.553, 0.047), rear(s * 0.554, 0.553, 0.047), 0.017, "steel")
            m.box(rear(s * 0.596, 0.922, 0.031), (0.083, 0.033, 0.052), "old", 0.011)
        if not van:
            m.pipe(
                [
                    rear(s * x, h, 0.006)
                    for x, h in [
                        (0, 0.613 if log else 0.512),
                        (0.48, 0.613 if log else 0.512),
                        (0.528 if log else 0.60, 0.651),
                        (0.641, 1.00 if log else Z),
                    ]
                ],
                0.004,
                "dark",
                5,
            )
    if pick:
        m.box((0, F + 0.598, 0.919), (0.389, 0.237, 0.038), "dark", 0.018)
        m.pipe([rear(x, 0.68, 0.007) for x in np.linspace(-0.61, 0.61, 17)], 0.009, "paint")
    if van:
        for s in [-1, 1]:
            # Scuttle air intakes and hinge hardware.
            for j in range(5):
                y = -0.334 + j * 0.024
                z = 1.198 + j * 0.0056
                m.pipe([(s * x, y, z - 0.018 * (x - 0.45)) for x in [0.318, 0.437, 0.576]], 0.008, "dark", 5)
        m.box((0, E - 0.099, 2.578), (0.36, 0.048, 0.056), "red", 0.017)
    if log:
        m.cyl((0, E + 0.001, 0.796), (0, E + 0.021, 0.796), 0.019, "trim")
        m.box((0, E - 0.583, 1.021), (0.247, 0.054, 0.032), "red", 0.01)
    if golf or suv:
        z = 0.814 if golf else 0.919
        # Raised handle flange, recess lip and a separate bottom hem.
        m.pipe(
            [rear(x, z - 0.004 - 0.037 * (abs(x) / 0.39) ** 5, 0.023) for x in np.linspace(-0.39, 0.39, 17)],
            0.016,
            "paint",
            6,
        )
        m.pipe(
            [rear(x, 0.541 if golf else 0.702, 0.018) for x in np.linspace(-0.537, 0.537, 17)],
            0.005,
            "dark",
            5,
        )
        if golf:
            for s in [-1, 1]:
                m.grid(
                    [[rear(s * x, z, 0.036) for x in [0.525, 0.639, 0.756]] for z in [0.744, 0.787]],
                    "amber",
                    (0, 1, 0),
                )
    if suv or golf or est:
        m.box((0, E + 0.019, 0.92 if suv else 0.824), (0.568 if suv else 0.288, 0.046, 0.063), "trim", 0.02)
    m.cyl((-0.467, E - 0.36, 0.236), (-0.467, E - 0.029, 0.188), 0.034, "steel")
    m.cyl((-0.467, E - 0.03, 0.188), (-0.467, E - 0.024, 0.187), 0.029, "black")


def old(k):
    return k in ["estate", "pickup"]


if __name__ == "__main__":
    import sys

    for name in sys.argv[1:] or spec:
        build(name)
