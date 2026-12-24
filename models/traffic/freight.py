"""Two cab-over lorries with distinct cabs, running gear and loads."""

from math import cos, pi, sin

import numpy as np

from details import panel, plate, reflector, rounded, wheel
from meshlib import Model, V, lerp


def build(name):
    daf = name == "truck"
    wb = 3.8 if daf else 5.175
    F = -1.42 if daf else -1.39
    E = F + 16.5 if daf else 7.97
    m = Model(name, wb, "8b2d26" if daf else "b76521")
    H = 3.78 if daf else 3.018
    W = 1.226
    C = 1.024 if daf else 0.767

    # Rounded plan sections of the pressed cab, windshield setting and gutter.
    def ring(w, f, b, r, z):
        return [[x, y, z] for x, y in rounded([(-w, f), (w, f), (w, b), (-w, b)], r, 5)]

    def cab(prof, c):
        p = [ring(w, f, C, r, z) for z, w, f, r in prof]
        m.grid(p, c, wrap=True)
        m.cap(p[0][::-1], c)
        m.cap(p[-1], c)

    a = 1.955 if daf else 1.878
    b = 2.907 if daf else 2.741
    cab(
        [
            (1.156, W - 0.062, F + 0.087, 0.182),
            (1.192, W - 0.012, F + 0.044, 0.158),
            (1.35, W, F + 0.053, 0.142),
            (a - 0.075, W, F + 0.053, 0.16),
            (a, W - 0.014, F + 0.072, 0.157),
        ],
        "paint",
    )
    cab(
        [
            (b, 1.189, F + 0.211, 0.188),
            (b + 0.049, 1.206, F + 0.193, 0.167),
            (b + 0.118, 1.20, F + 0.237, 0.181),
            (H - 0.103, 1.177, F + (0.405 if daf else 0.263), 0.223),
            (H - 0.026, 1.134, F + (0.498 if daf else 0.319), 0.256),
            (H, 1.062, F + (0.613 if daf else 0.364), 0.31),
        ],
        "paint",
    )
    m.box((0, C - 0.368, (a + b) * 0.5), (2.37, 0.747, b - a + 0.015), "paint", 0.055)
    m.box((0, F + 0.432, a - 0.012), (2.19, 0.721, 0.139), "dark", 0.043)
    m.box((0, -0.153, a - 0.108), (2.25, 1.917, 0.184), "black")

    def ws(u, t, d=0):
        return (
            u * (1.147 - 0.043 * t),
            F + 0.077 + 0.136 * t + 0.089 * u * u - 0.037 * sin(t * pi) - d,
            a + t * (b - a),
        )

    for t, v, c in [(0, 0.066, "black"), (0.066, 0.94, "glass"), (0.94, 1, "dark")]:
        m.grid([[ws(u, i) for u in np.linspace(-1, 1, 17)] for i in np.linspace(t, v, 5)], c, (0, -1, 0.2))
    for x in [-0.61, 0.018, 0.642]:
        m.pipe(
            [ws(x + 0.217, 0.045, 0.019), ws(x - 0.073, 0.108, 0.022), ws(x - 0.292, 0.148, 0.021)],
            0.014,
            "black",
        )
        m.pipe([ws(x + 0.215, 0.098, 0.024), ws(x - 0.297, 0.152, 0.026)], 0.015, "trim")
    if daf:
        m.box((0, F + 0.143, b + 0.067), (2.391, 0.279, 0.244), "dark", 0.06)
        m.box((0, F + 0.126, b + 0.122), (2.395, 0.266, 0.159), "paint", 0.048)
        for s in [-1, 1]:
            m.oval((s * 0.834, F + 0.382, H - 0.191), (0.16, 0.045, 0.072), "clear")
    for s in [-1, 1]:
        m.box((s * 0.577, -0.164, a + 0.061), (0.557, 0.186, 0.622), "trim", 0.046)
        m.box((s * 0.577, -0.139, a + 0.369), (0.294, 0.161, 0.212), "cloth", 0.048)
        m.pipe([ws(s, t) for t in np.linspace(0, 1, 7)], 0.067, "paint", 9)

        def side(y, z, d=0):
            return (s * (1.206 - 0.024 * (z - a) + d), y, z)

        # quarter light and drop window with lower front visibility cut
        m.grid(
            [[side(y, z) for y in [F + 0.16 + 0.132 * t, 0.369]] for t, z in [(0, a), (0.21, a + 0.195)]],
            "paint",
            (s, 0, 0),
        )
        m.box((s * 1.18, 0.242, (a + b) * 0.5), (0.055, 0.232, b - a), "paint")
        m.pipe([side(y, a + 0.19, 0.004) for y in [-0.699, 0.121]], 0.018, "dark", 5)
        points = [
            (F + 0.2, a + 0.022),
            (F + 0.32, b - 0.035),
            (0.13, b - 0.035),
            (0.13, a + 0.211),
            (-0.71, a + 0.211),
            (-0.818, a + 0.035),
        ]
        panel(m, side, points, "glass", "black", 0.03, 0.074, 0.014)
        m.pipe([side(-0.828, a + 0.048, 0.023), side(-0.777, b - 0.033, 0.023)], 0.019, "dark")
        m.pipe(
            [
                (s * 1.229, y, z)
                for y, z in [
                    (0.227, b),
                    (0.227, 1.27),
                    (-0.506, 1.27),
                    (-0.756, 1.211),
                    (F + 0.22, 1.209),
                    (F + 0.22, a),
                ]
            ],
            0.008,
            "dark",
        )
        m.box((s * 1.237, 0.026, a - 0.087), (0.043, 0.189, 0.063), "dark", 0.015)
        m.box((s * 1.235, F + 0.366, 1.43), (0.033, 0.135, 0.058), "amber", 0.013)
        if daf:
            m.box((s * 1.192, 0.614, 2.379), (0.024, 0.474, 0.612), "trim", 0.011)
            m.box((s * 1.211, 0.616, 2.375), (0.022, 0.432, 0.563), "paint", 0.01)
            m.box((s * 1.19, 0.926, 2.436), (0.074, 0.237, 2.61), "paint", 0.032)
        m.pipe(
            [
                (s * 1.185, -1.04, b - 0.014),
                (s * 1.428, -1.086, b - 0.057),
                (s * 1.464, -1.10, a + 0.086),
                (s * 1.233, -1.063, a - 0.033),
            ],
            0.024,
            "dark",
            7,
        )
        for z, hh in [(b - 0.307, 0.478), (b - 0.672, 0.202)]:
            m.box((s * 1.412, -1.075, z), (0.244, 0.147, hh), "trim", 0.048)
            m.box((s * 1.411, -0.994, z), (0.201, 0.018, hh - 0.042), "steel", 0.007)
        m.box((s * 0.957, F + 0.483, 0.773), (0.46, 0.72, 0.869), "dark", 0.052)
        for k in range(3):
            z = 0.37 + 0.281 * k
            m.box((s * 1.069, F + 0.54, z), (0.343, 0.518, 0.061), "steel")
        for y in [0, wb, 10.094, 11.404, 12.714] if daf else [0, 4.50, 5.85]:
            trailer = y > 8
            rad = 0.507 if not trailer else 0.487
            wheel(
                m,
                s,
                y,
                rad,
                0.315 if not trailer else 0.375,
                2.062 if not trailer else 2.035,
                "truck",
                0 if daf and y else 1,
                not trailer and y != 0,
            )
            if s == 1:
                m.cyl((-1.01, y, rad), (1.01, y, rad), 0.102, "dark", 10)
                m.oval((0, y, rad), (0.265, 0.233, 0.218), "trim", 10, 5)
            # rolled mud wings, flap
            rr = 0.593 if not trailer else 0.532
            m.grid(
                [
                    [
                        (s * x, y + (rr + d) * cos(t), rad + (rr + d) * sin(t))
                        for x, d in [
                            (0.732, 0),
                            (1.221, 0),
                            (1.246, -0.012),
                            (1.246, -0.055),
                            (1.214, -0.055),
                        ]
                    ]
                    for t in np.linspace(0, pi, 15)
                ],
                "trim" if y or not daf else "paint",
                (0, 0, 1),
            )
            m.box((s * 0.987, y + rr - 0.007, 0.366), (0.48, 0.032, 0.379), "rubber")
        m.box((s * 0.475, wb * 0.48, 0.826), (0.187, wb + 2, 0.34), "dark")
        m.box((s * 0.864, 1.91, 0.704), (0.633, 1.763, 0.64), "steel", 0.114, 1)
        for y in [1.32, 2.493]:
            m.box((s * 0.864, y, 0.698), (0.651, 0.074, 0.662), "trim", 0.036, 1)
        m.box((s * 0.927, 2.991, 0.669), (0.558, 0.354, 0.537), "dark", 0.041)
        if not daf:
            m.box((s * 0.95, 3.566, 0.779), (0.552, 0.61, 0.651), "trim", 0.065)
    # Front valance and model-specific grilles
    m.box((0, F + 0.253, 0.734), (2.412, 0.487, 0.872), "paint" if daf else "trim", 0.088)

    def face(x, z, d=0):
        return (x, F + 0.047 + 0.039 * (x / 1.2) ** 4 - d, z)

    for l, h, u, v, n in (
        [(1.219, 1.799, 1.011, 1.056, 3), (0.47, 1.131, 0.438, 0.646, 6)]
        if daf
        else [(1.254, 1.767, 0.71, 0.734, 11), (0.379, 0.707, 0.57, 0.612, 4)]
    ):
        dep = 0.051 if l < 1 else 0.013
        panel(
            m,
            face,
            [(-u, l), (u, l), (v, h), (-v, h)],
            "black",
            "trim" if daf else "steel",
            0.019,
            0.072,
            dep,
        )
        for j in range(n):
            t = (j + 1) / (n + 1)
            x = u * (1 - t) + v * t
            z = l + (h - l) * t
            m.box(
                (0, F + 0.038 - dep, z),
                (x * 2, 0.052, 0.061 if daf and l > 1 else 0.029 if daf else 0.016),
                "paint" if daf and l > 1 else "trim",
            )
    for s in [-1, 1]:
        z = 0.807 if daf else 0.844
        m.box((s * 0.888, F + 0.027, z), (0.49, 0.089, 0.214), "dark", 0.031)
        m.select("lights_head")
        for x in [0.772, 0.936]:
            reflector(m, (s * x, F - 0.019, z), 0.074, size=12)
        m.select()
        m.box((s * 1.049, F - 0.018, z), (0.069, 0.026, 0.147), "amber", 0.012)
        m.box((s * 0.871, F - 0.045, z), (0.428, 0.02, 0.167), "lens", 0.008)
        if daf:
            reflector(m, (s * 0.904, F + 0.006, 0.491), 0.059, size=12)
        m.box((s * 1.055, F + 0.088, 1.135), (0.268, 0.223, 0.034), "dark")
    plate(m, F - 0.027, 0.377 if daf else 0.903)
    # Dusty two-piece skirts under the cab and corner indicators.
    for s in [-1, 1]:
        for z in [0.475, 0.779]:
            m.box((s * 1.189, F + 0.523, z), (0.069, 0.557, 0.161), "paint" if daf else "trim", 0.021)
        m.box((s * 1.185, F + 0.188, 1.036), (0.051, 0.104, 0.055), "amber", 0.01)
        if not daf:
            m.box((s * 1.206, F + 0.407, 1.805), (0.052, 0.221, 0.026), "trim")
            m.box((s * 1.219, F + 0.338, 1.461), (0.054, 0.181, 0.063), "amber")
            m.box((s * 1.175, 0.776, 2.161), (0.073, 0.064, 1.625), "trim")
            m.cyl((s * 1.098, 0.952, 1.15), (s * 1.098, 0.952, 3.153), 0.074, "steel", 12)
            m.cyl((s * 1.098, 0.952, 3.144), (s * 1.098, 0.952, 3.165), 0.065, "black", 12)
            for z in [0.639, 1.162]:
                m.box((s * 1.176, 3.623, z), (0.042, 0.409, 0.044), "steel")
    if daf:
        curtain(m, E)
    else:
        timber(m, E)
    m.box((0, E - 0.145, 0.441), (2.35, 0.109, 0.13), "steel")
    for s in [-1, 1]:
        m.box((s * 0.814, E - 0.17, 0.676), (0.109, 0.12, 0.5), "dark")
        m.box((s * 0.872, E - 0.071, 0.782), (0.634, 0.111, 0.209), "dark", 0.018)
        m.select("lights_brake")
        m.box((s * 0.864, E - 0.012, 0.783), (0.372, 0.03, 0.157), "red", 0.012)
        m.select()
        m.box((s * 1.118, E - 0.008, 0.783), (0.097, 0.029, 0.157), "amber")
        m.box((s * 0.617, E - 0.008, 0.783), (0.08, 0.027, 0.158), "clear")
    plate(m, E - 0.014, 0.789, 1)
    for (node, kind), pieces in m.parts.items():
        for P, N, uv, col, I in pieces:
            # Keep total length inclusive of fittings.
            P[:, 1] += (
                np.clip((-P[:, 1] - 0.75) / 0.66, 0, 1) * 0.055
                - np.clip((P[:, 1] - E + 0.25) / 0.25, 0, 1) * 0.024
            )
    m.fitted_length(F, E)
    m.save()


def curtain(m, E):
    A = 1.384
    mid = (E + A) * 0.5
    L = E - A
    m.box((0, mid, 1.169), (2.536, L, 0.182), "steel")
    m.box((0, mid, 3.941), (2.55, L, 0.105), "white")
    m.box((0, A + 0.057, 2.606), (2.537, 0.113, 2.667), "canvas")
    for s in [-1, 1]:
        m.box((s * 0.512, 9.793, 0.853), (0.123, 10.31, 0.47), "dark")
        m.box((s * 0.627, E - 0.068, 2.591), (1.224, 0.072, 2.62), "white")
        for x in [0.183, 1.073]:
            m.cyl((s * x, E - 0.019, 1.311), (s * x, E - 0.019, 3.866), 0.021, "steel", 8)
            m.box((s * x, E - 0.014, 1.515), (0.074, 0.053, 0.232), "trim")
            m.box((s * (x + 0.113), E - 0.002, 1.482), (0.225, 0.034, 0.056), "steel")
        for z in [1.41, 1.994, 2.685, 3.358, 3.744]:
            m.box((s * 1.16, E - 0.011, z), (0.188, 0.033, 0.09), "steel")
        m.box((s * 0.643, E - 0.021, 1.35), (1.196, 0.02, 0.041), "red")
        m.box((s * 1.21, E - 0.025, 2.61), (0.037, 0.02, 2.52), "red")
        for y in [A + 0.064, E - 0.069]:
            m.box((s * 1.236, y, 2.525), (0.087, 0.118, 2.822), "alloy")
        m.box((s * 1.267, mid, 1.255), (0.024, L, 0.083), "trim")
        m.box((s * 1.267, mid, 3.862), (0.029, L, 0.078), "steel")
        # Stretched white curtains, puckered at the buckles
        p = []
        uv = []
        for i in range(161):
            t = i / 160
            y = A + 0.098 + (L - 0.196) * t
            row = []
            tex = []
            for v in [0, 0.06, 0.15, 0.41, 0.72, 0.95, 1]:
                f = (
                    0.012 * sin(135 * t + v * 3)
                    + 0.007 * cos(294 * t - v * 4)
                    - 0.039 * cos(2 * pi * 24 * t) * (1 - v) ** 10
                )
                row.append(
                    (s * (1.246 + f), y, 1.307 + 2.539 * v + 0.028 * (1 - v) ** 9 * cos(2 * pi * 24 * t))
                )
                tex.append((t * 4, 0.988 - 0.47 * v))
            p.append(row)
            uv.append(tex)
        m.grid(p, "canvas", (s, 0, 0), uv=uv)
        for y in np.linspace(A + 0.103, E - 0.106, 25):
            m.box((s * 1.273, y, 1.39), (0.031, 0.062, 0.429), "trim")
            m.box((s * 1.296, y, 1.338), (0.026, 0.079, 0.128), "steel")
            m.box((s * 1.312, y, 1.34), (0.011, 0.044, 0.063), "dark")
        for z in [0.532, 0.826]:
            m.box((s * 1.119, 7.219, z), (0.083, 4.074, 0.118), "alloy")
        for y in [5.394, 7.147, 9.105]:
            m.box((s * 1.067, y, 0.791), (0.101, 0.113, 0.713), "dark")
        for y in np.linspace(1.653, E - 0.317, 7):
            m.box((s * 1.276, y, 1.161), (0.034, 0.154, 0.052), "amber")
        m.box((s * 0.883, 5.573, 0.742), (0.169, 0.184, 0.844), "trim")
        m.box((s * 0.883, 5.573, 0.323), (0.267, 0.29, 0.063), "steel")


def timber(m, E):
    R = m.rng
    for s in [-1, 1]:
        for y in [1.476, 3.328, 5.672, 7.497]:
            for z in [1.344, 1.474]:
                m.box((s * 1.174, y, z), (0.157, 0.195, 0.078), "old", 0.016)
        m.box((s * 0.917, 7.638, 0.573), (0.412, 0.189, 0.193), "rubber", 0.021)
        for y in [2.574, 6.581]:
            m.box((s * 1.118, y, 1.269), (0.109, 0.102, 0.157), "steel", 0.014)
    m.box((0, 4.498, 1.097), (2.227, E - 1, 0.206), "old")
    m.box((0, 1.113, 2.288), (2.361, 0.123, 2.414), "trim", 0.047)
    for j in range(14):
        m.box(((j - 6.5) * 0.16, 1.012, 2.329), (0.064, 0.113, 2.221), "steel")
    for y in [1.476, 3.328, 5.672, 7.497]:
        m.box((0, y, 1.23), (2.49, 0.17, 0.182), "steel")
        for s in [-1, 1]:
            m.cyl((s * 1.156, y, 1.2), (s * 1.173, y, 3.699), 0.081, "paint", 7, 0.056)
            m.cyl((s * 1.173, y, 3.4), (s * 1.173, y, 3.513), 0.069, "white", 7)
            m.box((s * 1.243, y, 1.182), (0.033, 0.119, 0.073), "amber")
    for j in range(7):
        for i in range(6 - j % 2):
            if j == 6 and i in (0, 5):
                continue
            z = 1.494 + j * 0.316 + R.uniform(-0.02, 0.02)
            x = (i - 2.5 + 0.5 * (j % 2)) * 0.358 + R.uniform(-0.009, 0.009)
            r = R.uniform(0.155, 0.195)
            y0 = R.uniform(1.195, 1.362)
            y1 = E - R.uniform(0.01, 0.352)
            rings = []
            uv = []
            rr = [r * R.uniform(0.94, 1.07) for _ in range(11)]
            for t in [0, 0.27, 0.64, 1]:
                ring = []
                tex = []
                for k in range(11):
                    ang = k * 2 * pi / 11
                    rad = rr[k] * (1.06 - 0.123 * t)
                    ring.append(
                        (
                            x + rad * cos(ang) + 0.017 * sin(t * 5 + j),
                            y0 + (y1 - y0) * t,
                            z + rad * sin(ang) + 0.018 * sin(11 * t + i),
                        )
                    )
                    tex.append((3 * t, 0.51 + k * 0.046))
                uv.append(tex)
                rings.append(ring)
            m.grid(rings, "bark", wrap=True, uv=uv, flip=True, shade=R.uniform(0.59, 1.04))
            m.cap(rings[0], "old", (0, -1, 0))
            p = V(rings[-1])
            q = p.mean(0)
            for scale, c in [
                (1, "704324"),
                (0.90, R.choice(["c2905b", "b48554", "d8ad77", "ba945d"])),
                (0.62, "b98751"),
                (0.548, "ce9f65"),
                (0.22, "af7842"),
            ]:
                m.cap(lerp(q, p, scale) + [0, (1 - scale) * 0.019, 0], c, (0, 1, 0))
    for y in [2.574, 6.581]:
        m.pipe(
            [
                (x, y, z)
                for x, z in [
                    (-1.102, 1.182),
                    (-1.071, 3.055),
                    (-0.78, 3.405),
                    (-0.561, 3.583),
                    (0.552, 3.583),
                    (0.793, 3.405),
                    (1.079, 3.064),
                    (1.105, 1.19),
                ]
            ],
            0.032,
            "b95924",
            6,
        )


if __name__ == "__main__":
    build("truck")
    build("logs")
