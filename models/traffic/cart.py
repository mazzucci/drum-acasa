"""Single-horse farm wagon with timber rails, a tied hay load and articulated legs."""

from math import cos, pi, sin

import numpy as np

from details import wheel
from meshlib import Model, V


# Anatomical cross-sections are (fore/aft, centre height, transverse and vertical radii).
def build():
    m = Model("cart", 1.647, "47604e")
    R = m.rng

    def body(sec, c, N=18):
        m.grid(
            [[(x * cos(t), y, z + h * sin(t)) for t in np.arange(N) * 2 * pi / N] for y, z, x, h in sec],
            c,
            wrap=True,
            flip=True,
        )

    def upright(sec, c, N=14):
        m.grid(
            [
                [(x + a * cos(t), y + b * sin(t), z) for t in np.arange(N) * 2 * pi / N]
                for x, y, z, a, b in sec
            ],
            c,
            wrap=True,
            flip=True,
        )

    leather = "37221b"
    bay = "764023"
    dark = "291d18"
    hair = "231914"
    m.select("horse", (0, -1.921, 1.153))
    body(
        [
            (-2.82, 1.18, 0.012, 0.045),
            (-2.764, 1.164, 0.16, 0.166),
            (-2.653, 1.2, 0.231, 0.269),
            (-2.477, 1.196, 0.281, 0.332),
            (-2.292, 1.18, 0.299, 0.321),
            (-2.048, 1.119, 0.333, 0.322),
            (-1.87, 1.11, 0.339, 0.329),
            (-1.681, 1.164, 0.291, 0.289),
            (-1.514, 1.194, 0.293, 0.297),
            (-1.319, 1.191, 0.317, 0.321),
            (-1.192, 1.204, 0.269, 0.268),
            (-1.09, 1.196, 0.155, 0.179),
            (-1.064, 1.19, 0.005, 0.019),
        ],
        bay,
        26,
    )
    upright(
        [
            (0, y, z, x, d)
            for y, z, x, d in [
                (-2.449, 0.985, 0.175, 0.181),
                (-2.494, 1.153, 0.234, 0.302),
                (-2.534, 1.334, 0.217, 0.342),
                (-2.604, 1.487, 0.178, 0.295),
                (-2.726, 1.617, 0.138, 0.233),
                (-2.818, 1.727, 0.114, 0.174),
                (-2.912, 1.788, 0.092, 0.105),
                (-2.983, 1.797, 0.072, 0.048),
            ]
        ][::-1],
        bay,
        22,
    )
    # poll, forehead, cheek, muzzle
    body(
        [
            (-3.452, 1.251, 0.012, 0.02),
            (-3.42, 1.263, 0.081, 0.057),
            (-3.374, 1.293, 0.096, 0.084),
            (-3.319, 1.335, 0.096, 0.093),
            (-3.226, 1.427, 0.092, 0.106),
            (-3.141, 1.528, 0.108, 0.136),
            (-3.066, 1.595, 0.136, 0.169),
            (-2.982, 1.645, 0.145, 0.174),
            (-2.898, 1.628, 0.094, 0.117),
            (-2.838, 1.637, 0.018, 0.021),
        ],
        bay,
        20,
    )
    m.oval((0, -3.375, 1.278), (0.102, 0.092, 0.083), "51382e", 18, 9)
    m.pipe([(-0.086, -3.369, 1.243), (0, -3.453, 1.237), (0.085, -3.369, 1.243)], 0.006, "black")
    for s in [-1, 1]:
        m.oval((s * 0.083, -3.407, 1.315), (0.021, 0.033, 0.018), "black")
        m.oval((s * 0.122, -3.087, 1.631), (0.026, 0.036, 0.024), "4e281a")
        m.oval((s * 0.139, -3.094, 1.634), (0.014, 0.02, 0.016), "black")
        m.oval((s * 0.151, -3.102, 1.643), (0.004, 0.006, 0.005), "clear", 6, 4)
        upright(
            [
                (s * 0.128, -3.004, 1.976, 0.002, 0.005),
                (s * 0.115, -2.992, 1.927, 0.023, 0.03),
                (s * 0.092, -2.975, 1.852, 0.037, 0.044),
                (s * 0.076, -2.982, 1.791, 0.039, 0.044),
            ],
            dark,
            10,
        )
        m.cap([(s * 0.13, -3.009, 1.963), (s * 0.06, -3.017, 1.834), (s * 0.114, -3.019, 1.865)], "724735")
        # bridle, cheek piece, bit and traces
        m.pipe(
            [
                (s * 0.066, -2.94, 1.809),
                (s * 0.15, -2.991, 1.648),
                (s * 0.131, -3.102, 1.522),
                (s * 0.103, -3.327, 1.271),
            ],
            0.012,
            leather,
        )
        m.pipe(
            [(0, -3.312, 1.45), (s * 0.095, -3.283, 1.391), (s * 0.108, -3.248, 1.341), (0, -3.192, 1.283)],
            0.014,
            leather,
        )
        m.lathe(
            (s * 0.11, -3.317, 1.277),
            (s, 0, 0),
            [(-0.006, 0.027), (0, 0.036), (0.006, 0.027), (0, 0.024), (-0.006, 0.027)],
            "steel",
            12,
        )
        m.pipe(
            [
                (s * 0.112, -3.32, 1.277),
                (s * 0.226, -2.79, 1.347),
                (s * 0.33, -2.31, 1.329),
                (s * 0.389, -1.391, 1.279),
                (s * 0.396, -0.613, 1.043),
                (s * 0.224, 0.107, 1.077),
            ],
            0.009,
            leather,
        )
        m.pipe(
            [
                (s * 0.034, -2.278, 1.524),
                (s * 0.247, -2.441, 1.329),
                (s * 0.284, -2.612, 1.13),
                (s * 0.191, -2.727, 1.011),
                (0, -2.749, 1.027),
            ],
            0.048,
            "493329",
            8,
        )
        m.pipe(
            [
                (0, -2, 1.464),
                (s * 0.225, -2, 1.378),
                (s * 0.345, -2, 1.147),
                (s * 0.28, -2, 0.923),
                (0, -2, 0.781),
            ],
            0.026,
            "dark",
            7,
        )
        m.pipe(
            [
                (s * 0.291, -2.566, 1.062),
                (s * 0.385, -2.018, 0.927),
                (s * 0.408, -1.187, 0.807),
                (s * 0.418, -0.156, 0.461),
            ],
            0.016,
            leather,
        )
        m.oval((s * 0.293, -2.552, 1.111), (0.021, 0.048, 0.05), "steel", 8, 4)
    # Strands gathered at crest and dock
    for i in range(44):
        t = i / 43
        z = 1.839 - 0.296 * t**1.55
        y = -2.965 + t * 0.703
        m.pipe(
            [
                (0, y, z - 0.06),
                (0.012, y, z + 0.015),
                (0.093, y + 0.043, z - 0.041),
                (0.13 + t * 0.083, y + 0.088 + R.uniform(-0.024, 0.034), z - R.uniform(0.115, 0.23)),
            ],
            0.010,
            hair if i % 4 else "39271f",
            5,
        )
    m.grid(
        [
            [
                (x * t, -2.965 + t * 0.703 + dy, 1.834 - 0.296 * t**1.55 + dz)
                for x, dy, dz in [(0, 0, 0), (0.146, 0.071, -0.047), (0.211, 0.112, -0.162)]
            ]
            for t in np.linspace(0, 1, 18)
        ],
        hair,
    )
    for i in range(15):
        x = R.uniform(-0.083, 0.083)
        y = R.uniform(-0.04, 0.072)
        m.pipe(
            [
                (x, -1.25, 1.388),
                (x, -1.064, 1.348),
                (x * 1.13, -0.983 + y, 1.185),
                (x * 1.21, -0.918 + y, 0.836),
                (x * 1.5 - 0.051, -0.804 + y, 0.524 + R.uniform(-0.086, 0.075)),
            ],
            0.028,
            hair,
            5,
        )
    for fore in [True, False]:
        for s in [-1, 1]:
            # Alternate support and swing, separate pivots at shoulder or hip and carpus/hock.
            x = s * 0.163
            step = s * (1 if fore else -1)
            y = -2.48 if fore else -1.363
            label = ("front_" if fore else "hind_") + ("L" if s == 1 else "R")
            node = "leg_" + label
            m.select(node, (x, y, 1.225), "horse")
            k = y + (-0.063 - 0.088 * step if fore else 0.206 - 0.125 * step)
            kh = 0.53 if fore else 0.555
            if fore:
                sec = [
                    (y + 0.033, 1.364, 0.028, 0.08),
                    (y - 0.02, 1.25, 0.117, 0.204),
                    (y - 0.014, 1.093, 0.121, 0.22),
                    (y + 0.028, 0.941, 0.105, 0.142),
                    (y + 0.031, 0.86, 0.085, 0.095),
                    (k + 0.036, 0.696, 0.059, 0.079),
                    (k, kh + 0.037, 0.043, 0.057),
                    (k, kh, 0.047, 0.06),
                ]
            else:
                sec = [
                    (y + 0.002, 1.378, 0.05, 0.097),
                    (y + 0.01, 1.322, 0.14, 0.222),
                    (y, 1.135, 0.164, 0.238),
                    (y - 0.05, 0.931, 0.138, 0.185),
                    (y - 0.068, 0.823, 0.095, 0.116),
                    (k - 0.101, 0.718, 0.074, 0.107),
                    (k, 0.61, 0.054, 0.082),
                    (k, kh, 0.053, 0.071),
                ]
            upright([(x, j, z, a, b) for j, z, a, b in sec], bay)
            m.select("cannon_" + label, (x, k, kh), node)
            lift = 0.072 if fore and step < 0 else 0.008 if not fore and step > 0 else 0
            ankle = y + (-0.064 - 0.23 * step if fore else 0.119 - 0.207 * step)
            foot = ankle - 0.084
            h = 0.17 + lift
            upright(
                [
                    (x, j, z, a, b)
                    for j, z, a, b in [
                        (k, kh + 0.059, 0.037, 0.045),
                        (k, kh, 0.052, 0.068),
                        (k, kh - 0.062, 0.042, 0.047),
                        (ankle, h + 0.061, 0.035, 0.04),
                        (ankle, h, 0.048, 0.061),
                        (ankle - 0.043, h - 0.075, 0.039, 0.044),
                        (foot + 0.014, lift + 0.063, 0.052, 0.061),
                    ]
                ],
                dark,
            )
            upright(
                [
                    (x, foot + 0.01, lift + 0.101, 0.049, 0.053),
                    (x, foot, lift + 0.067, 0.061, 0.075),
                    (x, foot - 0.021, lift + 0.014, 0.071, 0.093),
                    (x, foot - 0.019, lift, 0.069, 0.091),
                ],
                "473d35",
                12,
            )
            m.oval((x, foot - 0.019, lift + 0.012), (0.067, 0.091, 0.012), "dark", 10, 4)
    m.select()
    for y in [0, 1.647]:
        m.cyl((-0.77, y, 0.334), (0.77, y, 0.334), 0.052, "steel")
        for s in [-1, 1]:
            wheel(m, s, y, 0.334, 0.181, 1.496, "cart", 1)
            m.pipe(
                [(s * 0.469, y - 0.331, 0.491), (s * 0.469, y, 0.379), (s * 0.469, y + 0.319, 0.486)],
                0.039,
                "old",
            )
    for s in [-1, 1]:
        m.box((s * 0.431, 0.811, 0.518), (0.107, 2.416, 0.115), "old")
        m.pipe(
            [
                (s * 0.515, 0.357, 0.491),
                (s * 0.507, -0.399, 0.599),
                (s * 0.428, -1.21, 0.758),
                (s * 0.409, -2.052, 0.933),
                (s * 0.378, -2.491, 1.014),
            ],
            0.039,
            "wood",
            8,
        )
        m.pipe([(s * 0.345, -2.0, 1.262), (s * 0.423, -2.0, 0.949), (s * 0.385, -2.0, 0.861)], 0.014, leather)
        for i in range(4):
            m.box(
                (s * (0.546 + i * 0.053), 0.826, 0.685 + 0.123 * i),
                (0.046, 2.39 + i * 0.049, 0.119),
                "paint" if i in (0, 3) else "86603f",
                0.011,
            )
        for y in [-0.339, 0.352, 1.269, 1.99]:
            m.cyl((s * 0.544, y, 0.551), (s * 0.752, y, 1.181), 0.042, "wood", 6)
            m.cyl((s * 0.733, y, 1.073), (s * 0.753, y, 1.135), 0.047, "steel", 6)
        m.pipe(
            [(s * 0.572, -0.262, 0.659), (s * 0.735, 0.712, 1.082), (s * 0.577, 1.486, 0.676)], 0.021, "old"
        )
        m.select("lights_brake")
        m.oval((s * 0.499, 2.069, 0.854), (0.055, 0.016, 0.055), "red", 10, 5)
        m.select("lights_head")
        m.oval((s * 0.507, -0.411, 0.861), (0.044, 0.017, 0.044), "clear", 10, 4)
        m.select()
    for y in [-0.357, 2.01]:
        for j in range(4):
            m.box((0, y, 0.666 + 0.121 * j), (1.061 + 0.079 * j, 0.063, 0.116), "906d47", 0.009)
    for i in range(8):
        m.box(((i - 3.5) * 0.134, 0.836, 0.602), (0.129, 2.391, 0.065), "wood")
    m.box((0, -0.217, 1.071), (1.434, 0.34, 0.065), "old", 0.02)

    # Loose hay shell, visibly irregular ridge and projecting straw.
    def straw(t, u):
        h = sin(pi * u) ** 0.31
        return V(
            [0.938 * cos(t) * h, 0.054 + 2.292 * u, 1.491 + 0.836 * sin(t) * h + 0.063 * cos(4 * t + 8 * u)]
        )

    rows = []
    for u in np.linspace(0.001, 0.999, 23):
        rows.append(
            [
                straw(t, u) + [R.uniform(-0.058, 0.058), R.uniform(-0.056, 0.056), R.uniform(-0.076, 0.076)]
                for t in np.arange(38) * pi / 19
            ]
        )
    m.grid(rows, "hay", wrap=True, flip=True)
    m.cap(rows[0], "hay")
    m.cap(rows[-1], "hay")
    for i in range(3330):
        t = R.uniform(-pi, pi)
        u = R.uniform(0.003, 0.997)
        a = straw(t, u)
        v = V([cos(t), R.uniform(-0.7, 0.7), sin(t)])
        q = a + v * R.uniform(0.051, 0.152) + [0, 0, R.uniform(-0.224, 0.011)]
        m.cap(
            [a - v * 0.083, a + [0.004, 0.006, 0.002], q],
            R.choice(["b89a50", "bfa05a", "8c733a", "dbbc71", "9c793d"]),
        )
    for u in [0.23, 0.758]:
        m.pipe(
            [straw(t, u) + V([0.034 * cos(t), 0, 0.041 * sin(t)]) for t in np.linspace(-0.56, pi + 0.56, 26)],
            0.017,
            "685035",
            5,
        )
    # Stretch the body of the hay load down over the side slats.
    for (node, kind), pieces in m.parts.items():
        if node == "body":
            for P, N, uv, col, I in pieces:
                if P[:, 2].mean() > 1.20:
                    P[:, 0] *= 1.07
                    P[:, 2] += 0.076 * np.clip((P[:, 2] - 1.3) / 0.8, 0, 1)
    # Patchy summer coat and a dark dorsal line. Use the dust part of the atlas
    # on the coat and hide the transition to the mane under a narrow forelock.
    m.select("horse")
    for i in range(14):
        x = R.uniform(-0.065, 0.065)
        m.pipe(
            [(x, -2.949, 1.811), (x, -3.031, 1.8), (x * 0.64, -3.126, 1.691 + R.uniform(-0.033, 0.025))],
            0.009,
            hair,
            4,
        )
    for (node, kind), arr in m.parts.items():
        if node == "horse" or node.startswith("leg"):
            for p, n, uv, col, I in arr:
                if col[:, 0].mean() > 0.063 and col[:, 1].mean() < 0.1:
                    col *= np.clip(
                        0.81 + 0.18 * n[:, 2:] + 0.071 * np.sin(14 * p[:, 1:2] + 7 * p[:, 2:]), 0.64, 1.08
                    )
                    uv[:, 1] = 0.27 + 0.14 * np.sin(p[:, 2] * 2.97)
    m.save()


if __name__ == "__main__":
    build()
