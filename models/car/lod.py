"""Second sampling of the same lofts. Retain the silhouettes and useful pivots."""

import mesh as M
import numpy as np
from mesh import V, X, Y, Z, box, cyl, face, grid, hoop, node, tube, unit
from panels import (
    A,
    Af,
    B,
    C,
    D,
    F,
    K,
    Kr,
    P,
    R,
    S,
    W,
    arch,
    both,
    deck,
    doorcuts,
    endpoints,
    flank,
    front,
    place,
    rail,
    rocker,
    roof,
    screen,
    skinx,
    waist,
)
from math import pi
import wheels, fittings as f


def side(s):
    node("body")
    line = [(R, rocker(R)), (-2.07, rocker(-2.07)), (-1.9, rocker(-1.9)), (-1.73, rocker(-1.73))]
    for fr in (False, True):
        arc, _ = arch(fr)
        arc = arc[::2]
        line.extend(arc)
        lips = V([place(s * skinx(y, z), y, z) for y, z in arc])
        inner = lips.copy()
        inner[:, 0] = s * 0.49
        inner[:, 2] += np.sin(np.linspace(0, pi, len(arc))) * (0.13 if not fr else 0.035)
        grid(D, [lips, inner])
        face(D, inner)
        if fr:
            line.extend([(y, rocker(y)) for y in [1.71, 1.84, 1.92, F]])
        else:
            line.extend([(y, rocker(y)) for y in [-0.75, -0.52, -0.218, 0.12, 0.4, 0.62, A]])
    vs = [0, 0.24, 0.52, 0.78, 0.986, 1, 1.027, 1.3, 1.58, 1.82, 2]
    rows = V(
        [
            [flank(y, (z - waist(y)) * (1 - v) if v <= 1 else 0.2 * (v - 1), s) for y, z in line]
            for v in vs
        ]
    )
    grid(P, rows, flip=s < 0)
    for fr in (False, True):
        arc, n = arch(fr)

        def rim(t):
            return [place(s * (skinx(y, z) + 0.006), y, z) for y, z in (arc + n * t)[::2]]

        grid(P, [rim(0), rim(0.027)], flip=s > 0)
        lip = V(rim(0))
        grid(P, [lip, lip - 0.024 * s * X])
    for pts in doorcuts()[:3]:
        ps = V([flank(y, v, s) for y, v in pts[::4] + [pts[-1]]])
        grid(B, [ps + s * 0.002 * X, ps + s * 0.002 * X + 0.006 * Y])
    node("chrome")
    for y in [-0.978, -0.084]:
        box(C, flank(y, 0.115, s) + s * 0.016 * X, (0.043, 0.151, 0.022))
    box(C, (s * 0.781, 0, 0.282), (0.021, 1.57, 0.018))
    box("amber", flank(0.972, 0.042, s), (0.027, 0.102, 0.036))
    if s < 0:
        a = flank(0.624, 0.175, s)
        c = V([-0.875, 0.577, 1.009])
        tube(C, [a, c], 0.012, 5)
        cyl(C, c, c + Y * 0.027, 0.055, 12)


def cabin_side(s):
    node("glass")

    def win(y, v, d=0):
        return rail(y, v, s) + s * X * d

    def line(v):
        return [win(y, v) for y in np.linspace(endpoints(-1, v), endpoints(1, v), 8)]

    grid(W, [line(t) for t in [0, 0.25, 0.48, 0.72, 1]], flip=s < 0)
    node("body")
    for u, v in [(0, 0.055), (0.935, 1)]:
        grid(P, [V(line(u)) + s * X * 0.006, V(line(v)) + s * X * 0.006], flip=s < 0)
    for a, b, c, d in [
        (K, -1.086, Kr, -0.858),
        (-0.26, -0.175, -0.267, -0.185),
        (0.680, A, 0.222, Af),
    ]:
        grid(
            P,
            [
                [win(a * (1 - v) + c * v, v, 0.007), win(b * (1 - v) + d * v, v, 0.007)]
                for v in [0, 0.48, 1]
            ],
            flip=s < 0,
        )
    for a, b, c, d in [(-1.086, -0.26, -0.858, -0.267), (-0.175, 0.68, -0.185, 0.222)]:
        ps = [
            win(a, 0.05, 0.012),
            win(b, 0.05, 0.012),
            win(d, 0.872, 0.012),
            win(d - 0.07, 0.933, 0.012),
            win(c + 0.035, 0.933, 0.012),
            win(c, 0.906, 0.012),
        ]
        tube(B, ps, 0.012, 4, True)
    tube(B, [win(-0.967, 0.045, 0.01), win(-0.966, 0.567, 0.01)], 0.01, 4)
    tube(B, [win(-1.205, 0.132, 0.013), win(-0.97, 0.85, 0.013)], 0.016, 4)
    tube(C, [win(y, 1, 0.006) for y in np.linspace(Kr, Af, 8)], 0.008, 4)
    node("glass")
    us = np.linspace(-1, 1, 11)

    def row(v):
        return V([screen(s, u, v) for u in us])

    grid(W, [row(v) for v in [0, 0.35, 0.7, 1]], flip=s > 0)
    node("body")
    for a, b in [(0, 0.102 if s > 0 else 0.045), (0.942, 1)]:
        grid(P, [row(a) + s * 0.006 * Y, row(b) + s * 0.006 * Y], flip=s > 0)
    for j in both:
        grid(P, [[screen(s, j * u, v) + s * 0.007 * Y for u in [0.947, 1]] for v in [0, 0.5, 1]])
        # Close the corner where the bowed screen meets the equator of each pillar.
        grid(
            P,
            [
                [win(endpoints(s, v), v, 0.007) * V([s * j, 1, 1]), screen(s, j, v) + s * 0.007 * Y]
                for v in [0, 0.48, 1]
            ],
        )
    t = 0.11 if s > 0 else 0.046
    path = [screen(s, u, t) for u in np.linspace(-0.944, 0.944, 9)] + [
        screen(s, u, 0.935) for u in np.linspace(0.944, -0.944, 9)
    ]
    tube(B, V(path) + s * 0.007 * Y, 0.016, 4, True)


def end(h):
    node("body")
    y = F if h == 1 else R
    us = np.array(
        [
            -1,
            -0.976,
            -0.941,
            -0.911,
            -0.816,
            -0.7,
            -0.53,
            -0.36,
            -0.16,
            -0.12,
            0,
            0.12,
            0.16,
            0.36,
            0.53,
            0.7,
            0.816,
            0.911,
            0.941,
            0.976,
            1,
        ]
    )
    grid(
        P,
        [[deck(h, u, t) for u in us] for t in [0, 0.1, 0.18, 0.29, 0.53, 0.71, 0.83, 0.95, 1]],
        flip=h < 0,
    )
    for j in both:
        pts = [
            deck(h, j * ((0.92 + 0.052 * t) if h > 0 else 0.981), t)
            for t in np.linspace(0.175 if h > 0 else 0, 1, 10)
        ]
        tube(B, pts, 0.0035, 4)
    rows = []
    for z in [0.276, 0.371, 0.46, waist(y)]:
        rows.append([place(skinx(y, z) * u, y, z) - h * Y * max(0, 0.385 - z) for u in us])
    for v in [0.106, 0.167]:
        w, _, z = flank(y, v)
        rows.append([place(w * u, y, z) for u in us])
    rows.append([deck(h, u, 1) for u in us])
    grid(P, rows, flip=h > 0)
    z = 0.445 if h > 0 else 0.422
    yc = 2.012 if h > 0 else 2.174
    k = 0.17 if h > 0 else 0.066
    plan = V(
        [
            [x, h * (yc - k * x**2 - o), z]
            for x, o in [
                (-0.78, 0.157),
                (-0.778, 0.06),
                (-0.75, 0.014),
                (-0.686, 0),
                (-0.35, 0),
                (0, 0),
                (0.35, 0),
                (0.686, 0),
                (0.75, 0.014),
                (0.778, 0.06),
                (0.78, 0.157),
            ]
        ]
    )
    node("chrome")
    dirs = V([h * unit(np.cross(Z, t)) for t in np.gradient(plan, axis=0)])
    grid(
        C,
        [
            plan + dirs * x + Z * b
            for x, b in [
                (-0.05, -0.032),
                (0.036, -0.03),
                (0.045, -0.019),
                (0.045, 0.016),
                (0.034, 0.031),
                (-0.05, 0.031),
            ]
        ],
        flip=h > 0,
    )
    for s in both:
        box(
            B,
            (s * (0.356 if h > 0 else 0.406), h * (2.03 if h > 0 else 2.19), z),
            (0.076, 0.12, 0.164 if h > 0 else 0.203),
        )
    f.plate(h)
    if h < 0:
        path = V([place(x, R, 0.673) for x in np.linspace(-0.681, 0.681, 14)])
        tube(C, path - 0.006 * Y, 0.006, 5)
        tube(D, path - 0.004 * Y + 0.007 * Z, 0.004, 4)
        cyl(S, (-0.5, -2.205, 0.248), (-0.5, -1.73, 0.248), 0.026, 8)
    if h > 0:
        for x in [-0.49, 0.30]:
            tube(B, [screen(1, u, 0.172) + Y * 0.011 for u in np.linspace(x, x + 0.61, 6)], 0.009, 4)
    for s in both:
        p = rows[0][0 if s < 0 else -1]
        face(
            P,
            [
                p,
                rows[1][0 if s < 0 else -1],
                flank(y, rocker(y) - waist(y), s),
                flank(y - h * 0.27, rocker(y - h * 0.27) - waist(y - h * 0.27), s),
            ],
        )


def trim():
    node("chrome")
    grid(
        D,
        [
            [place(x, F, z) + 0.014 * Y for x in np.linspace(-w, w, 15)]
            for w, z in [(0.661, 0.55), (0.712, 0.578), (0.72, 0.665), (0.711, 0.742), (0.661, 0.766)]
        ],
        flip=True,
    )
    for z in np.linspace(0.578, 0.751, 6):
        grid(
            "grille",
            [
                [place(x, F, z + dz) + 0.025 * Y for x in np.linspace(-0.43, 0.43, 7)]
                for dz in [-0.004, 0.004]
            ],
            flip=True,
        )
    for z in [0.493, 0.516, 0.539]:
        box(D, (0, front(0, z) + 0.001, z), (0.452, 0.004, 0.012))
    for s in both:
        node("chrome")
        x = s * 0.55

        def region(mat, x, w, z, h, y, d):
            us = np.linspace(x - w / 2, x + w / 2, 5)
            grid(mat, [[place(u, y, z + v) + Y * d for u in us] for v in [-h / 2, h / 2]], flip=y > 0)

        region(C, x, 0.26, 0.666, 0.159, F, 0.024)
        node("lights_head")
        region("reflector", x, 0.239, 0.666, 0.136, F, 0.029)
        node("chrome")
        region("amber", x, 0.156, 0.514, 0.066, F, 0.019)
        region(B, x, 0.306, 0.594, 0.12, R, -0.021)
        region("amber", x + s * 0.12, 0.093, 0.594, 0.095, R, -0.028)
        node("lights_brake")
        region("ruby", x - s * 0.022, 0.174, 0.594, 0.095, R, -0.027)


def contents():
    node("body")
    box(D, (0, 0, 0.255), (1.09, 3.34, 0.142))
    box(D, (0, 0, 0.259), (1.49, 1.686, 0.083))
    box(D, (0, 1.22, 0.218), (0.62, 0.48, 0.156))
    # Close off the inner cards at each arch. Keep the rear flap silhouette
    # through the distance switch without modelling the fixing hardware.
    for s in both:
        for h in both:
            box(D, (s * 0.632, h * 0.856, 0.432), (0.211, 0.042, 0.372))
        box(D, (s * 0.624, -1.087, 0.607), (0.194, 0.457, 0.141))
        grid(
            B,
            [
                [[s * 0.661 + dx, -1.668 + 0.255 * z, 0.289 + z] for dx in (-width, width)]
                for z, width in [(-0.149, 0.092), (-0.122, 0.109), (0.025, 0.088)]
            ],
        )
    node("interior")
    box(B, (0, 0.682, 0.736), (1.365, 0.328, 0.278))
    box("saddle", (0, -1.2, 0.86), (1.303, 0.48, 0.069))
    box("vinyl", (0, -0.967, 0.761), (1.18, 0.158, 0.465), 0.053, A=M.rot(0, 0.24))
    for s in both:
        box("vinyl", (s * 0.362, -0.36, 0.771), (0.547, 0.136, 0.526), 0.064, A=M.rot(0, 0.206))
        box("saddle", (s * 0.686, -0.037, 0.651), (0.052, 1.585, 0.43))
    c = V([-0.36, 0.242, 0.833])
    d = unit(V([0, -0.87, 0.493]))
    node("steering_wheel", c)
    M.spin_axis(d)
    hoop(B, c, d, 0.19, 0.012, 16, 4)
    box(B, c, (0.363, 0.025, 0.033))
    node("rack")
    for s in both:
        y = -0.225 + s * 0.478
        for t in both:
            cyl(C, (t * 0.632, y, 1.363), (t * 0.556, y, 1.493), 0.02, 5)
        box(S, (0, y, 1.473), (1.21, 0.043, 0.035))
    for x in np.linspace(-0.522, 0.522, 8):
        box("honey", (x, -0.225, 1.507), (0.107, 1.15, 0.027))
    for x in [-0.596, 0.596]:
        for y in [-0.758, -0.227, 0.313]:
            box(S, (x, y, 1.56), (0.016, 0.018, 0.13))
    for z in [1.511, 1.626]:
        tube(
            C,
            [
                (x, y, z)
                for x, y in [(0.591, -0.806), (0.591, 0.36), (-0.591, 0.36), (-0.591, -0.806)]
            ],
            0.016,
            4,
            True,
        )
    box("saddle", (-0.207, -0.459, 1.641), (0.716, 0.49, 0.244), 0.05)
    for x in [-0.405, -0.021]:
        box("strap", (x, -0.459, 1.641), (0.037, 0.502, 0.255))
    box("cloth", (-0.225, 0.063, 1.615), (0.594, 0.398, 0.193), 0.046)
    for i in range(3):
        for u in both:
            box("honey", (0.374 + u * 0.171, -0.291, 1.567 + i * 0.095), (0.018, 0.604, 0.075))
            box("honey", (0.374, -0.291 + u * 0.293, 1.567 + i * 0.095), (0.358, 0.017, 0.075))
    for x in [0.31, 0.435]:
        for y in [-0.48, -0.354, -0.228, -0.102]:
            cyl("bottle", (x, y, 1.781), (x, y, 1.836), 0.021, 6)


def distance_model():
    import build

    build.palette(False)
    for s in both:
        side(s)
        cabin_side(s)
        end(s)
        for h in both:
            wheels.wheel(s, h, True)
    node("body")
    grid(
        P,
        [
            [roof(u, t) for u in np.linspace(-1, 1, 13)]
            for t in [0, 0.04, 0.14, 0.32, 0.5, 0.68, 0.86, 0.96, 1]
        ],
    )
    trim()
    contents()
    build.ride_height()
    M.save("car_lod")


if __name__ == "__main__":
    distance_model()
