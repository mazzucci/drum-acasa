"""Coachwork lofts. Station values in the near-side development, before perspective."""

from math import cos, pi, sin

import numpy as np
from shapely import Polygon

from details import cab_interior, wheel
from dimensions import dims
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
from meshlib import Model, lerp


class Shell:
    def __init__(self, k):
        self.__dict__.update(vars(dims(k)))
        self.m = Model(k, self.wb, self.color)
        self.paths = {}
        self.marks = {}
        if self.log:
            self.A, self.B, self.C, self.D = 0.397, 1.044, 2.345, 2.973
            self.front, self.back = -0.441, 3.207
            self.sill, self.radius, self.raiseF, self.raiseB = 0.204, 0.371, 0.393, 0.335
            self.belt = curve(
                [
                    (-0.441, 0.807),
                    (-0.15, 0.85),
                    (0.398, 0.935),
                    (1.48, 0.952),
                    (2.39, 0.97),
                    (2.973, 1.073),
                    (3.214, 1.056),
                ]
            )
            self.hip, self.foot, self.corn, self.pitch = 0.839, 0.791, 0.635, 0.038
            self.archwidth = 0.153
            self.roofdrop = (0.096, 0.086)
            self.handles = [(1.344, 0.82), (2.31, 0.852)]
            self.tops = [0.791, 1.058]
            self.base = [0.246, 0.312]
            self.cut = [(0.45, 0.906), (1.526, 0.947), (2.474, 0.984)]
        if self.suv:
            self.A, self.B, self.C, self.D = 0.416, 1.027, 2.91, 3.208
            self.front, self.back = -0.495, 3.251
            self.sill, self.radius, self.raiseF, self.raiseB = 0.299, 0.421, 0.44, 0.43
            self.belt = curve(
                [
                    (-0.495, 0.974),
                    (-0.20, 1.016),
                    (0.416, 1.041),
                    (1.44, 1.061),
                    (2.38, 1.122),
                    (3.208, 1.218),
                    (3.251, 1.217),
                ]
            )
            self.hip, self.foot, self.corn, self.pitch = 0.843, 0.789, 0.688, 0.03
            self.archwidth = 0.222
            self.roofdrop = (0.068, 0.063)
            self.handles = [(1.334, 0.923), (2.253, 0.97)]
            self.tops = [0.934, 1.218]
            self.base = [0.367, 0.404]
            self.cut = [(0.434, 1.03), (1.524, 1.067), (2.44, 1.126)]
        if self.golf:
            self.A, self.B, self.C, self.D = 0.351, 1.005, 2.755, 3.018
            self.front, self.back = -0.403, 3.053
            self.sill, self.radius, self.raiseF, self.raiseB = 0.181, 0.352, 0.35, 0.346
            self.belt = curve(
                [
                    (-0.403, 0.758),
                    (-0.18, 0.801),
                    (0.351, 0.881),
                    (1.4, 0.884),
                    (2.42, 0.907),
                    (3.025, 0.957),
                    (3.088, 0.962),
                ]
            )
            self.hip, self.foot, self.corn, self.pitch = 0.848, 0.799, 0.658, 0.027
            self.archwidth = 0.121
            self.roofdrop = (0.102, 0.067)
            self.handles = [(1.303, 0.771), (2.23, 0.787)]
            self.tops = [0.694, 0.944]
            self.base = [0.193, 0.279]
            self.cut = [(0.405, 0.867), (1.48, 0.885), (2.5, 0.91)]
        for s in both:
            self.mark("hub", s, [s * (self.tr + self.tw) / 2, 0, self.r])
            self.mark("aft", s, [s * (self.tr + self.tw - 0.012) / 2, self.wb, self.r])
            self.mark("ground", s, [s * self.tr / 2, 0, 0])
            self.mark("backfoot", s, [s * (self.tr - 0.012) / 2, self.wb, 0])
            self.mark("arch", s, [s * self.w, 0, self.r + self.raiseF])
            self.mark("brow", s, [s * self.w, self.wb, self.r + self.raiseB])
        self.marks["crown"] = [0, (self.B + self.C) / 2, self.H]

    def mark(self, k, s, p):
        self.marks[k + ("L" if s > 0 else "R")] = list(p)

    def trace(self, k, s, q):
        self.paths[k + ("L" if s > 0 else "R")] = V(q).tolist()

    def heel(self, y):
        return (
            self.sill
            + (self.base[0] - self.sill) * smooth(0.05, self.front, y)
            + (self.base[1] - self.sill) * smooth(self.wb - 0.10, self.back, y)
        )

    def flare(self, y, z):
        axle = 0 if y < self.wb * 0.5 else self.wb
        r = self.raiseF if axle == 0 else self.raiseB
        dz = max(0, z - self.r) / r
        dy = (y - axle) / self.radius
        d = (
            (abs(dy) ** (2.55 if self.suv else 2.05) + dz ** (2.55 if self.suv else 2.05))
            ** (1 / (2.55 if self.suv else 2.05))
            - 1
        ) * self.radius
        if self.suv:
            return (1 - smooth(0.032, 0.229, d)) ** 1.45
        return (1 - smooth(0.012, self.archwidth, d)) ** 1.15

    def width(self, y, z):
        zt = self.belt(y)
        u = (z - self.sill) / (zt - self.sill)
        mid = self.hip - 0.009 * ((y - 1.24) / 1.68) ** 2
        end = smooth(0.18, self.front, y) + smooth(self.wb - 0.02, self.back, y)
        mid -= 0.009 * end
        # Pressed lower door, shallow rub-line, rolled shoulder.
        a = mid - 0.024 * (u - 0.65) ** 2 - 0.035 * (1 - smooth(-0.01, 0.16, u))
        a += 0.0045 * smooth(0.10, 0.18, u) - 0.0045 * smooth(0.18, 0.35, u)
        if self.suv:
            a -= 0.009 * (1 - smooth(0.39, 0.66, u)) + 0.009 * (1 - smooth(0.1, 0.29, u))
        if self.golf:
            a -= 0.009 * (1 - smooth(0.28, 0.62, u))
        a += 0.0022 * smooth(0.56, 0.69, u) - 0.0022 * smooth(0.69, 0.76, u)
        flare = self.flare(y, z)
        a = lerp(a, self.w - 0.006 - 0.007 * (1 - smooth(0.05, 0.25, u)), flare)
        target = self.foot - 0.014 * end - 0.009 * ((y - 1.32) / 1.6) ** 2
        a += (target - a) * max(0, (u - 0.7) / 0.30) ** (3.35 if not self.suv else 2.4)
        return float(a)

    def side(self, s, y, z, off=0):
        return V([s * (self.width(y, z) + off), y, z])

    def sides(self, s):
        m = self.m
        fn = lambda y, z: self.side(s, y, z)
        lower = [(self.front, self.heel(self.front))]
        for a, ht in [(0, self.raiseF), (self.wb, self.raiseB)]:
            rad = self.radius
            d = 2 / 2.55 if self.suv else 2 / 2.05
            arc = V(
                [
                    (a + rad * np.sign(cos(t)) * abs(cos(t)) ** d, self.r + ht * max(0, sin(t)) ** d)
                    for t in np.linspace(pi, 0, 25)
                ]
            )
            arc = V([(a - rad, self.heel(a - rad)), *arc, (a + rad, self.heel(a + rad))])
            for y in np.linspace(lower[-1][0], arc[0, 0], 6)[1:-1]:
                lower.append((y, self.heel(y)))
            lower.extend(arc)

            def lip(dx, dr=0):
                return V(
                    [
                        self.side(s, y + (y - a) * dr / rad, z + max(0, z - self.r) * dr / ht, dx)
                        for y, z in arc
                    ]
                )

            rim = lip(0)
            inner = lip(-0.028, -0.002)
            deep = inner.copy()
            deep[:, 0] = s * (self.w - 0.295)
            deep[:, 2] += 0.06 * np.sin(np.linspace(0, pi, len(deep)))
            m.grid([lip(0.0007, 0.015), lip(0.004, 0.005), rim, inner], "paint", s * X)
            m.grid([inner, deep], "liner", -Z)
            m.cap([V([deep[0, 0], a, self.r - 0.035]), *deep], "black", s * X)
            wheel(m, s, a, self.r, self.tw, self.tr - (0.012 if a else 0), self.style, 1)
        lower.append((self.back, self.heel(self.back)))
        ys = np.unique(
            np.round(
                np.r_[
                    self.front,
                    self.back,
                    self.A,
                    self.D,
                    np.linspace(self.front, self.back, 44),
                    [
                        y + q * self.radius
                        for y in (0, self.wb)
                        for q in (-1.35, -1.12, -1, -0.78, -0.5, 0.5, 0.78, 1, 1.12, 1.35)
                    ],
                ],
                6,
            )
        )
        ys = ys[(ys >= self.front) & (ys <= self.back)]
        top = [(y, self.belt(y)) for y in ys]
        self.sideY = ys
        # Developed coordinates relative to the upper edge put stations exactly on the shoulder.
        dev = lambda seq: [(y, z - self.belt(y)) for y, z in seq]
        surface = Polygon(dev(lower) + dev(top[::-1]))
        g = lambda y, t: fn(y, self.belt(y) + t)
        zs = [
            -1.1,
            -0.79,
            -0.716,
            -0.64,
            -0.57,
            -0.50,
            -0.438,
            -0.369,
            -0.318,
            -0.275,
            -0.241,
            -0.205,
            -0.17,
            -0.13,
            -0.088,
            -0.054,
            -0.028,
            -0.012,
            0,
        ]
        sheet(m, g, surface, ys, zs, "paint", s)
        for a, b in [
            (self.front, -self.radius),
            (self.radius, self.wb - self.radius),
            (self.wb + self.radius, self.back),
        ]:
            path = V([fn(y, self.heel(y)) for y in np.linspace(a, b, 12)])
            m.grid(
                [path, path - 0.023 * s * X - 0.013 * Z, path - 0.268 * s * X - 0.009 * Z],
                "trim" if self.suv else "paint",
                -Z,
            )
        # Bumper material continues to the wheel cut. Trim the infill against the
        # very same polygon so it cannot bridge the opening or the door gap.
        for h in both:
            if self.suv:
                skin = (
                    [(-0.495, 0.304), (-0.495, 0.489), (-0.30, 0.48), (-0.21, 0.322)]
                    if h < 0
                    else [(2.895, 0.294), (2.96, 0.684), (3.087, 0.655), (3.251, 0.651), (3.251, 0.29)]
                )
            elif self.log:
                skin = (
                    [(-0.441, 0.423), (-0.441, 0.60), (-0.169, 0.624), (-0.275, 0.418)]
                    if h < 0
                    else [(2.736, 0.5), (2.782, 0.624), (2.945, 0.68), (3.207, 0.697), (3.207, 0.503)]
                )
            else:
                skin = (
                    [(-0.403, 0.167), (-0.403, 0.251), (-0.329, 0.25), (-0.332, 0.167)]
                    if h < 0
                    else [(2.808, 0.17), (2.853, 0.322), (3.053, 0.32), (3.053, 0.166)]
                )
            area = surface.intersection(Polygon(dev(skin)))
            if self.log:
                a, b, d, e = area.bounds
                # Follow the flare closely at both bumper returns.
                sheet(
                    m,
                    lambda y, t: g(y, t) + 0.011 * s * X,
                    area,
                    np.linspace(a, d, 12),
                    np.linspace(b, e, 10),
                    "trim",
                    s,
                )
            else:
                sheet(m, g, area, ys, zs, "trim", s, 0.0085)
        if self.golf:
            # The outer wedge of the tail light runs forward along the quarter.
            q = loop(
                [(2.899, 0.678), (2.985, 0.779), (3.018, 0.901), (3.053, 0.904), (3.053, 0.68)],
                0.006,
                3,
                0.029,
            )
            # Use the same lenses and light switch as the rear face.
            from lamps import coords

            m.select("lights_brake")
            sheet(
                m,
                fn,
                Polygon(q),
                np.linspace(2.896, 3.054, 6),
                np.linspace(0.66, 0.91, 8),
                "optical",
                s,
                0.005,
                lambda y, z: coords(self.name, 1, 0.973, z),
            )
            m.select()
            edge(
                m,
                fn,
                dense(
                    [(3.053, 0.902), (3.018, 0.901), (2.985, 0.779), (2.899, 0.678), (3.053, 0.68)], 0.02
                ),
                s,
                0.0025,
                "dark",
                False,
                0.0065,
            )
        if self.log or self.golf:
            ys0 = np.linspace(self.radius + 0.012, self.wb - self.radius - 0.012, 23)
            m.grid(
                [
                    [self.side(s, y, self.sill + z, d) for y in ys0]
                    for z, d in [(0, 0.001), (0.015, 0.014), (0.046, 0.012), (0.063, 0.001)]
                ],
                "paint",
                s * X,
            )
        # A rolled edge keeps the arch highlight continuous in the grazing views.
        for ax, ht in [(0, self.raiseF), (self.wb, self.raiseB)]:
            d = 2 / (2.55 if self.suv else 2.05)

            def roll(delta, off):
                arc = []
                for t in np.linspace(pi, 0, 29):
                    y = ax + (self.radius + delta) * np.sign(cos(t)) * abs(cos(t)) ** d
                    z = self.r + (ht + delta) * max(0, sin(t)) ** d
                    lift = off
                    if self.log and (y < 0 or y > self.wb):
                        lift *= smooth(0.604, 0.655, z) if y < 0 else smooth(0.628, 0.669, z)
                    arc.append(self.side(s, y, z, lift))
                return arc

            m.grid(
                [roll(0.006, 0.0048), roll(0.019, 0.0057), roll(0.038, 0.0037), roll(0.054, 0.001)],
                "paint",
                s * X,
            )
        # Vertical joints follow their own stamping and turn into the wheel cut.
        y0, y1, y2 = [q[0] for q in self.cut]
        bt = self.sill + (0.092 if self.suv else 0.071)
        mid = self.belt(y1)
        cuts = [
            [
                (y0, self.belt(y0)),
                (y0 - 0.03, mid - 0.132),
                (y0 - 0.037, 0.588),
                (y0 + 0.027, bt + 0.022),
                (y0 + 0.056, bt),
            ],
            [(y1, mid), (y1 - 0.014, mid - 0.205), (y1 - 0.035, bt)],
            [(y0 + 0.056, bt), (y1 - 0.035, bt), (self.wb - self.radius - 0.108, bt + 0.01)],
        ]
        if self.golf:
            rear = [
                (2.488, 0.91),
                (2.476, 0.852),
                (2.455, 0.798),
                (2.431, 0.752),
                (2.317, 0.696),
                (2.24, 0.636),
                (2.157, 0.554),
                (2.097, 0.455),
                (2.069, 0.32),
                (2.043, bt + 0.03),
                (2.01, bt + 0.01),
            ]
        elif self.suv:
            rear = [
                (2.44, 1.126),
                (2.46, 1.06),
                (2.449, 0.961),
                (2.395, 0.874),
                (2.323, 0.772),
                (2.237, 0.631),
                (2.182, 0.452),
                (2.14, bt + 0.01),
            ]
        else:
            rear = [
                (2.474, 0.984),
                (2.49, 0.854),
                (2.471, 0.758),
                (2.421, 0.714),
                (2.338, 0.641),
                (2.258, 0.522),
                (2.191, 0.333),
                (2.15, bt + 0.01),
            ]
        cuts.append(rear)
        for cut in cuts:
            p = dense(cut, 0.035)
            edge(m, fn, p, s, 0.0031, "dark", False, 0.0049)
        for i, (y, z) in enumerate(self.handles):
            p = self.side(s, y, z, 0.002)
            self.mark(("handle", "pull")[i], s, p)
            m.oval(
                p, [0.009, 0.074, 0.043 if self.log else 0.035], "dark" if self.log else "paint", 12, 5
            )
            if self.log:
                m.oval(p + s * X * 0.009 + 0.007 * Z, [0.021, 0.073, 0.024], "trim", 12, 5)
            else:
                m.oval(p + s * X * 0.008, [0.012, 0.072, 0.033], "dark", 10, 4)
                m.oval(
                    p + s * X * 0.027,
                    [0.018, 0.105 if self.suv else 0.093, 0.019],
                    "trim" if self.suv else "paint",
                    12,
                    5,
                )
        if not self.suv:
            y0, y1 = (0.494, 2.226) if self.log else (0.421, 2.106)
            z0 = 0.589 if self.log else 0.51
            h = 0.019 if self.log else 0.022

            def molding(y, z, d):
                return self.side(s, y, z0 + 0.012 * (y - y0) + z, d)

            path = np.linspace(y0, y1, 21)
            m.grid(
                [
                    [molding(y, z, d) for y in path]
                    for z, d in [(-h, 0.002), (-h + 0.007, 0.014), (h - 0.006, 0.014), (h, 0.003)]
                ],
                "trim" if self.log else "paint",
                s * X,
            )
            for y in (y0, y1):
                m.cap(
                    [
                        molding(y, z, d)
                        for z, d in [(-h, 0), (-h + 0.007, 0.014), (h - 0.006, 0.014), (h, 0)]
                    ],
                    "trim" if self.log else "paint",
                )
        if self.suv:
            m.box([s * 0.811, 1.33, 0.318], [0.102, 1.78, 0.071], "trim", 0.022)
            m.box([s * 0.855, 1.33, 0.332], [0.033, 1.63, 0.046], "alloy", 0.012)
        p = self.side(s, 0.32, 0.853 if self.suv else 0.733 if self.log else 0.758, 0.005)
        m.oval(p, [0.009, 0.037, 0.017], "clear" if not self.golf else "amber", 10, 4)
        if s < 0:
            z = 0.995 if self.suv else 0.82 if self.log else 0.816
            if self.suv:
                loop1 = loop(
                    [(2.582, z - 0.089), (2.827, z - 0.089), (2.827, z + 0.09), (2.582, z + 0.09)],
                    0.051,
                    5,
                )
            else:
                loop1 = [
                    (self.wb + (0.122 if self.golf else 0.091) + 0.087 * cos(t), z + 0.09 * sin(t))
                    for t in np.arange(28) * pi / 14
                ]
            edge(m, fn, loop1, s, 0.0029, "dark", True, 0.0046)

    def rail(self, s, y, t):
        # t in [0,1] from the glass sill to the cantrail.
        q = (y - self.B) / (self.C - self.B)
        r = 2 * q - 1
        r = max(-1.09, min(1.09, r))
        crown = self.H - 0.047 - (self.roofdrop[int(r > 0)] - 0.047) * abs(r) ** 2.6
        edge = self.width(y, self.belt(y))
        w = lerp(edge, self.corn - 0.032 * r * r, t) + self.pitch * sin(pi * t)
        return V([s * w, y, lerp(self.belt(y), crown, t)])

    def pillar(self, h, t):
        return (lerp(self.A, self.B, t) if h < 0 else lerp(self.D, self.C, t)).item()

    def screen(self, h, u, t):
        p = self.rail(1, self.pillar(h, t), t)
        bow = (
            0.159 - 0.067 * t
            if h < 0
            else (0.087 if self.log else 0.128 if self.suv else 0.15)
            - (0.022 if self.suv else 0.044) * t
        )
        p[0] *= u
        p[1] += h * (bow * (1 - u * u) + 0.014 * sin(pi * t) * (1 - u**4))
        p[2] += (0.031 + 0.005 * t) * (1 - u * u) + 0.01 * sin(pi * t) * (1 - u * u)
        if self.suv and h > 0:
            p[2] -= 0.068 * (1 - t) ** 2 * (1 - u**6)
        return p

    def roof(self, u, t):
        k = self.rail(1, lerp(self.B, self.C, t).item(), 1)
        a = 1 - u * u
        k[0] *= u
        k[1] += a * lerp(-0.092, 0.043 if self.log else 0.106, t)
        k[2] += (
            0.036 * a
            + 0.011 * (1 - u**8) * max(0, sin(pi * t)) ** 0.47
            + 0.021 * (u * u - u**10) * sin(pi * t)
        )
        return k

    def window(self, fn, outer, holes, xs, ys, sign, screen=False):
        m = self.m
        body = Polygon(outer, holes)
        assert body.is_valid, (self.name, "window opening outside sheet")
        sheet(m, fn, body, xs, ys, "paint", sign)
        for q in holes:
            sheet(m, fn, Polygon(q), xs, ys, "glass", sign, -0.006)
            p = V([fn(*v) for v in q])
            n = V([norm_at(fn, *v, sign) for v in q])
            m.grid([p + 0.002 * n, p - 0.015 * n], "dark", wrap=True)
            ribbon(m, p, n, 0.014 if screen else 0.009, "black", True, 0.001)
            ribbon(m, p, n, 0.005, "trim", True, 0.0025)

    def cabin(self):
        m = self.m
        us = np.array([0, 0.18, 0.38, 0.56, 0.72, 0.84, 0.925, 0.979, 1])
        ruled(
            m,
            self.roof,
            np.r_[-us[:0:-1], us],
            [0, 0.02, 0.071, 0.15, 0.28, 0.44, 0.6, 0.76, 0.867, 0.947, 0.985, 1],
            "paint",
            Z,
        )
        for h in both:
            front = h < 0
            fs = lambda x, v: self.screen(h, x / 0.75, v / 0.55)
            a = (
                (0.713 if self.suv else 0.711 if self.log else 0.693)
                if front
                else (0.603 if self.suv else 0.675)
            )
            b = (
                (0.692 if self.log else 0.651 if self.suv else 0.668)
                if front
                else (0.655 if self.log else 0.565 if self.suv else 0.636)
            )
            low = (0.049 if self.suv else 0.042 if self.log else 0.041) if front else 0.022
            up = 0.524 if front or not self.suv else 0.496
            if self.suv and not front:
                win = loop(
                    [(-a, 0.114), (-0.456, 0.009), (0.456, 0.009), (a, 0.114), (b, 0.496), (-b, 0.496)],
                    [0.06, 0.046, 0.046, 0.06, 0.085, 0.085],
                    4,
                )
            else:
                win = loop([(-a, low), (a, low), (b, up), (-b, up)], [0.048, 0.048, 0.081, 0.081], 5)
            if front and self.suv:
                # Pull the mid-height reveal in from the rolled A post.
                win[:, 0] *= 1 - 0.031 * np.sin(np.clip((win[:, 1] - low) / (up - low), 0, 1) * pi)
            self.window(
                fs,
                [(-0.75, 0), (0.75, 0), (0.75, 0.55), (-0.75, 0.55)],
                [win],
                np.linspace(-0.75, 0.75, 15),
                np.linspace(0, 0.55, 6),
                -h,
                True,
            )
            key = "screen" if front else "rear"
            self.paths[key] = [fs(*v).tolist() for v in win]
            for s in both:
                self.mark(key, s, fs(s * (a - 0.025), low if front or not self.suv else 0.132))
                self.mark(key + "top", s, fs(s * (b - 0.033), up - 0.008))
        for s in both:
            fn = lambda y, v: self.rail(s, y, v / 0.5)
            if self.log:
                windows = [
                    (
                        [
                            (0.646, 0.014),
                            (1.44, 0.019),
                            (1.562, 0.452),
                            (1.201, 0.454),
                            (1.03, 0.416),
                            (0.826, 0.279),
                            (0.664, 0.148),
                        ],
                        [0.013, 0.009, 0.017, 0.082, 0.069, 0.038, 0.036],
                    ),
                    (
                        [
                            (1.625, 0.019),
                            (2.348, 0.02),
                            (2.386, 0.243),
                            (2.358, 0.318),
                            (2.094, 0.431),
                            (1.666, 0.46),
                        ],
                        [0.009, 0.024, 0.056, 0.035, 0.065, 0.034],
                    ),
                ]
                split = [(1.526, 1.622), (2.474, 2.181)]
            if self.suv:
                windows = [
                    (
                        [
                            (0.648, 0.008),
                            (1.441, 0.018),
                            (1.503, 0.46),
                            (1.262, 0.44),
                            (1.098, 0.414),
                            (0.877, 0.321),
                            (0.653, 0.122),
                        ],
                        [0.014, 0.016, 0.023, 0.081, 0.058, 0.068, 0.059],
                    ),
                    (
                        [(1.609, 0.018), (2.357, 0.02), (2.322, 0.177), (2.232, 0.461), (1.644, 0.461)],
                        [0.015, 0.046, 0.027, 0.055, 0.03],
                    ),
                    (
                        [
                            (2.483, 0.036),
                            (2.636, 0.039),
                            (2.901, 0.179),
                            (2.885, 0.278),
                            (2.78, 0.436),
                            (2.401, 0.453),
                        ],
                        [0.061, 0.057, 0.075, 0.053, 0.077, 0.047],
                    ),
                ]
                split = [(1.524, 1.595), (2.44, 2.306)]
            if self.golf:
                windows = [
                    (
                        [
                            (0.556, 0.009),
                            (1.412, 0.013),
                            (1.522, 0.451),
                            (1.138, 0.445),
                            (0.969, 0.397),
                            (0.756, 0.277),
                            (0.567, 0.126),
                        ],
                        [0.021, 0.009, 0.014, 0.112, 0.085, 0.096, 0.037],
                    ),
                    (
                        [
                            (1.548, 0.013),
                            (2.344, 0.018),
                            (2.431, 0.05),
                            (2.426, 0.166),
                            (2.325, 0.447),
                            (1.629, 0.451),
                        ],
                        [0.01, 0.056, 0.063, 0.078, 0.043, 0.017],
                    ),
                ]
                split = [(1.48, 1.575), (2.488, 2.396)]
            holes = [loop(a, r, 4) for a, r in windows]
            self.window(
                fn,
                [(self.A, 0), (self.D, 0), (self.C, 0.5), (self.B, 0.5)],
                holes,
                np.linspace(self.A, self.D, 21),
                np.linspace(0, 0.50, 6),
                s,
            )
            for i, q in enumerate(holes):
                self.trace("side" + str(i), s, [fn(*v) for v in q])
                a = windows[i][0]
                for key, j in zip(
                    [["A", "B", "H"], ["J", "K", "V"], ["Q", "T", "U"]][i], [0, 1, 2 if i == 0 else -1]
                ):
                    self.mark(key, s, fn(*a[j]))
            self.mark("Ct", s, fn(*windows[1][0][-2]))
            if self.suv:
                self.mark("Qt", s, fn(*windows[2][0][-2]))
            for j, (a, b) in enumerate(split):
                q = [(lerp(a, b, t), t * 0.5) for t in np.linspace(0, 1, 13)]
                edge(m, fn, q, s, 0.0032, "dark", False, 0.002)
            if self.golf:
                # Black B post and rear fixed quarter-light division
                m.grid(
                    [
                        [fn(y, v) + s * 0.002 * X for y in [a, b]]
                        for v, a, b in [
                            (v, 1.41 + 0.112 * v / 0.451, 1.55 + 0.079 * v / 0.451)
                            for v in np.linspace(0.013, 0.452, 7)
                        ]
                    ],
                    "dark",
                    s * X,
                )
                edge(
                    m, fn, dense([(2.127, 0.021), (2.171, 0.434)], 0.042), s, 0.012, "dark", False, 0.001
                )
            if self.suv:
                edge(m, fn, dense([(2.26, 0.025), (2.217, 0.407)], 0.04), s, 0.008, "dark", False, 0.002)
            roofjoint = [(y, 0.491) for y in np.linspace(self.B + 0.04, self.C - 0.055, 23)]
            edge(m, fn, roofjoint, s, 0.003, "dark", False, 0.002)
            # Sail panel, mirror foot, cap and glass
            h = self.belt(0.651)
            m.cap([fn(0.58, 0.017), fn(0.698, 0.016), fn(0.63, 0.131)], "dark", s * X)
            m.cyl([s * 0.769, 0.604, h + 0.034], [s * 0.912, 0.67, h + 0.053], 0.028, "trim", 8, 0.021)
            mid = V([s * (0.908 if self.suv else 0.91), 0.653, h + (0.076 if self.golf else 0.099)])
            self.mark("mirror", s, mid)
            m.oval(mid, [0.109, 0.059, 0.066], "trim" if self.log else "paint", 14, 7)
            m.oval(mid + Y * 0.038, [0.105, 0.034, 0.06], "dark", 14, 6)
            m.oval(mid + Y * 0.056, [0.097, 0.022, 0.052], "steel", 14, 5)
            m.box(
                [s * 0.715, (self.A + self.D) / 2, self.belt(1.35) - 0.142],
                [0.045, self.D - self.A - 0.084, 0.236],
                "dark",
                0.018,
            )
            # Inboard lip below the light opening and the roof ditch.
            inner = V([self.rail(s, y, 0) for y in np.linspace(self.A, self.D, 22)])
            m.grid([inner, inner - 0.054 * s * X - 0.024 * Z], "dark", Z)
            rail = V([self.roof(s * 0.937, t) for t in np.linspace(0.022, 0.975, 20)])
            ribbon(m, rail, Z, 0.006, "trim", False, 0.002)
        for u in [-0.785, 0.025]:

            def w(x, t):
                return self.screen(-1, x, t) + V([0, -0.012, 0.015])

            m.pipe([w(u, 0.052), w(u + 0.21, 0.098), w(u + 0.47, 0.139)], 0.006, "trim", 5)
            m.pipe(
                [w(x, 0.103 + 0.074 * (x - u)) for x in np.linspace(u + 0.089, u + 0.79, 10)],
                0.008,
                "dark",
                5,
            )
        if not self.log:
            m.pipe(
                [self.screen(1, u, 0.122) + 0.02 * Y for u in np.linspace(-0.65, 0.095, 10)],
                0.009,
                "dark",
                6,
            )
        if self.suv:
            for s in both:
                profile = [
                    (1.12, 1.566, 0.003),
                    (1.204, 1.634, 0.03),
                    (1.319, 1.666, 0.036),
                    (1.55, 1.674, 0.032),
                    (2.34, 1.675, 0.032),
                    (2.615, 1.666, 0.033),
                    (2.739, 1.643, 0.035),
                    (2.829, 1.583, 0.004),
                ]
                rows = []
                for y, z, r in profile:
                    rows.append(
                        [
                            [s * (0.543 + cos(t) * r * 1.18), y, z + sin(t) * r]
                            for t in np.arange(8) * pi / 4
                        ]
                    )
                m.grid(rows, "trim", wrap=True)
                for y in (1.337, 2.614):
                    m.box([s * 0.543, y, 1.613], [0.083, 0.278, 0.093], "trim", 0.033)
                m.box([s * 0.543, 1.987, 1.672], [0.082, 1.04, 0.058], "alloy", 0.017)
        cab_interior(m, self.A + 0.033, self.D - 0.047, self.foot - 0.022, self.H, self.belt(self.A), 2)
        # Lower cabin shadow and parcel shelf
        m.box([0, self.D - 0.27, self.belt(self.D) - 0.064], [1.414, 0.48, 0.062], "cloth", 0.016)
        m.box([0, self.wb / 2, self.sill + 0.034], [1.24, self.wb + 1.03, 0.101], "liner", 0.032)
