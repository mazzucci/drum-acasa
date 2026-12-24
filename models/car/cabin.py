"""Retained upholstery, accessories and holiday cargo, fitted to the new shell."""

from math import cos, pi, sin

import numpy as np

from mesh import (
    V,
    X,
    Y,
    Z,
    axes,
    box,
    cyl,
    face,
    grid,
    hoop,
    node,
    quad,
    rings,
    rot,
    spin_axis,
    tube,
    unit,
)

P = "paint"
B = "seal"
C = "brightwork"
T = "tyre"
D = "cavity"
S = "alloy"
W = "window"
H = "reflector"
signs = (-1, 1)


def steps(a, b, n):
    return np.linspace(a, b, n + 1)


def panel(m, c, u, v):
    c = V(c)
    u = V(u)
    v = V(v)
    quad(m, c - u - v, c + u - v, c + u + v, c - u + v)


def disc(m, c, axis, r, k=32):
    u, v, d = axes(axis)
    pts = []
    uv = []
    for a in np.arange(k) * 2 * pi / k:
        pts.append(c + r * (cos(a) * u + sin(a) * v))
        uv.append((0.5 + 0.5 * cos(a), 0.5 - 0.5 * sin(a)))
    face(m, pts, uv)


def interior():
    node("interior")
    from panels import rail, endpoints, screen

    for s in signs:
        # Weatherstrip on the inside return, the kick panel and the threshold.
        for h in signs:
            line = [
                rail(endpoints(h, v), v, s) - s * 0.011 * X - h * 0.009 * Y for v in steps(0, 1, 15)
            ]
            tube(B, line, 0.014, 7)
        box(B, (s * 0.675, -0.032, 0.386), (0.105, 1.621, 0.094), 0.018)
    grid(B, [[screen(1, u, t) - 0.009 * Y - 0.007 * Z for u in steps(-1, 1, 25)] for t in [0, 0.097]])
    box("dash", (0, 0.793, 0.851), (1.33, 0.105, 0.057), 0.019)

    box("dash", (0, 0, 0.311), (1.33, 1.65, 0.109))
    box("dash", (0, 0.69, 0.473), (1.357, 0.035, 0.403), 0.014)
    box("dash", (0, -0.832, 0.49), (1.278, 0.087, 0.34), 0.031)
    box("saddle", (0, -1.136, 0.866), (1.349, 0.611, 0.076), 0.032)
    for s in signs:
        box("dash", (s * 0.684, -0.174, 0.846), (0.061, 1.74, 0.084), 0.022)
        box("saddle", (s * 0.703, -0.037, 0.625), (0.067, 1.585, 0.486), 0.031)
        box("vinyl", (s * 0.665, -0.034, 0.627), (0.025, 1.55, 0.317), 0.012)
        for y in [-0.586, 0.332]:
            box("dash", (s * 0.633, y, 0.603), (0.096, 0.296, 0.054), 0.021)
            box(C, (s * 0.657, y + 0.116, 0.741), (0.031, 0.098, 0.022), 0.009)
            pivot = V([s * 0.653, y + 0.229, 0.622])
            cyl(B, pivot, pivot - s * 0.027 * X, 0.017)
            tip = pivot - 0.029 * s * X - 0.031 * Y - 0.069 * Z
            tube(S, [pivot - 0.022 * s * X, tip], 0.007, 6)
            cyl(B, tip, tip - 0.024 * s * X, 0.014, 10)
        box("vinyl", (s * 0.362, -0.116, 0.475), (0.56, 0.521, 0.158), 0.074, 3)
        A = rot(0, 0.206)

        def back(m, c, size, r):
            box(m, V([s * 0.362, -0.359, 0.767]) + A @ c, size, r, 2, A)

        back("vinyl", [0, 0, 0], (0.548, 0.153, 0.551), 0.071)
        for h in signs:
            back("saddle", [h * 0.219, 0.041, 0.01], (0.095, 0.145, 0.511), 0.045)
        for x in np.linspace(-0.156, 0.156, 7):
            back("vinyl", [x, 0.077, 0.008], (0.049, 0.023, 0.445), 0.011)
    box("vinyl", (0, -0.725, 0.483), (1.054, 0.498, 0.141), 0.053, 2)
    box("vinyl", (0, -0.963, 0.753), (1.21, 0.174, 0.493), 0.082, 2, rot(0, 0.24))
    for x in np.linspace(-0.555, 0.555, 20):
        box("saddle", (x, -0.878, 0.741), (0.004, 0.012, 0.367), 0, A=rot(0, 0.24))
    box("dash", (0, 0.76, 0.732), (1.33, 0.394, 0.279), 0.05, 2)
    box("walnut", (0, 0.563, 0.752), (1.36, 0.021, 0.129), 0.009)
    box(B, (0, 0.688, 0.853), (1.353, 0.331, 0.069), 0.034, 2)
    for x in [-0.624, 0.151, 0.576]:
        box(B, (x, 0.541, 0.761), (0.123, 0.024, 0.086), 0.01)
        for z in steps(0.731, 0.791, 5):
            box(S, (x, 0.525, z), (0.108, 0.009, 0.004))
    box(B, (0.367, 0.548, 0.758), (0.252, 0.009, 0.092))
    box("walnut", (0.367, 0.541, 0.758), (0.245, 0.009, 0.085))
    box(C, (0.367, 0.53, 0.771), (0.073, 0.017, 0.011))
    # Broad horizontal speed scale within the padded binnacle.
    box(B, (-0.354, 0.557, 0.798), (0.486, 0.137, 0.183), 0.037, 3)
    box("walnut", (-0.354, 0.486, 0.796), (0.454, 0.018, 0.134), 0.009, 2)
    box(C, (-0.365, 0.474, 0.796), (0.270, 0.014, 0.082), 0.006, 2)
    panel("speed", (-0.365, 0.465, 0.796), 0.132 * X, 0.0388 * Z)
    for a in [-0.55, -0.177]:
        c = V([a, 0.473, 0.796])
        cyl(S, c, c - 0.009 * Y, 0.042, 28)
        disc("tach", c - 0.010 * Y, -Y, 0.038, 28)
        hoop(B, c - 0.009 * Y, Y, 0.038, 0.002, 24)
    for x in [-0.366, 0.359]:
        for i in range(5):
            box(B, (x, 0.745 + i * 0.011, 0.887), (0.312, 0.004, 0.004))
    for i in range(4):
        x = -0.115 + i * 0.049
        box(B, (x, 0.538, 0.765), (0.036, 0.036, 0.071), 0.007)
        box("amber" if i == 0 else "porcelain", (x, 0.518, 0.778), (0.013, 0.004, 0.006))
    box("dash", (0, 0.494, 0.562), (0.306, 0.239, 0.188), 0.025)
    box(S, (0, 0.367, 0.606), (0.261, 0.026, 0.081), 0.011)
    box(B, (0, 0.351, 0.606), (0.249, 0.009, 0.069))
    box("strap", (0, 0.345, 0.616), (0.155, 0.008, 0.028))
    for x in steps(-0.065, 0.065, 18):
        box(B, (x, 0.34, 0.619), (0.002, 0.002, 0.017))
    box("ruby", (0.019, 0.337, 0.616), (0.004, 0.004, 0.027))
    for s in signs:
        cyl(C, (s * 0.101, 0.344, 0.606), (s * 0.101, 0.317, 0.606), 0.022)
    for i in range(5):
        box("dash", ((i - 2) * 0.032, 0.335, 0.584), (0.026, 0.037, 0.015), 0.004)
    box(B, (0, 0.039, 0.413), (0.211, 0.606, 0.121), 0.031)
    cyl(B, (0, 0.078, 0.461), (0, 0.078, 0.52), 0.065, 12, 0.025)
    cyl(C, (0, 0.078, 0.502), (0, 0.014, 0.69), 0.011)
    cyl("walnut", (0, 0.014, 0.666), (0, 0.014, 0.707), 0.031, 16)
    for s in signs:
        box("vinyl", (s * 0.333, 0.201, 1.313), (0.476, 0.145, 0.025), 0.012, 1, rot(0, -0.16))
    cyl(B, (0, 0.317, 1.334), (0, 0.298, 1.242), 0.013)
    box(B, (0, 0.286, 1.225), (0.227, 0.049, 0.084), 0.02, 2)
    panel("mirror", (0, 0.26, 1.225), X * 0.099, Z * 0.031)
    c = V([-0.36, 0.242, 0.833])
    d = unit(V([0, -0.87, 0.493]))
    up = np.cross(d, X)
    cyl(B, c - 0.36 * d, c, 0.041, 18)
    for s in signs:
        cyl(B, c - 0.115 * d, c - 0.093 * d + s * 0.234 * X + 0.044 * up, 0.008)
        cyl(
            B,
            c - 0.093 * d + s * 0.191 * X + 0.037 * up,
            c - 0.093 * d + s * 0.243 * X + 0.046 * up,
            0.015,
        )
    node("steering_wheel", c)
    spin_axis(d)
    hoop(B, c, d, 0.19, 0.0105, 60, 10)
    hoop("dash", c + d * 0.009, d, 0.19, 0.002, 48, 5)
    for s in signs:
        a = c + s * 0.037 * X - 0.027 * d
        b = c + 0.172 * s * X - 0.073 * up
        u = 0.021 * up
        for f in signs:
            quad(
                B,
                a + u + f * d * 0.009,
                b + u * 0.68 + f * d * 0.01,
                b - u * 0.68 + f * d * 0.01,
                a - u + f * d * 0.01,
            )
        for f in signs:
            quad(
                B,
                a + f * u - d * 0.01,
                b + f * u * 0.68 - d * 0.01,
                b + f * u * 0.68 + d * 0.01,
                a + f * u + d * 0.01,
            )
    rings(B, c, d, [(-0.06, 0.047), (0.007, 0.059), (0.024, 0.055)], 28, cap=True)
    hoop(C, c + d * 0.025, d, 0.047, 0.0025, 28)
    rings("dash", c, d, [(0.025, 0.044), (0.032, 0.041), (0.036, 0.032)], 32, cap=True)
    for s in signs:
        # Face of the tapered spoke. Align the insert with its slope.
        def spoke(f):
            return c + s * (0.037 + 0.135 * f) * X - 0.073 * f * up + (-0.027 + 0.027 * f + 0.011) * d

        quad(
            "walnut",
            spoke(0.145) - up * 0.018,
            spoke(0.98) - up * 0.013,
            spoke(0.98) + up * 0.013,
            spoke(0.145) + up * 0.018,
        )
        for j in signs:
            tube(C, [spoke(f) + j * (0.019 - 0.005 * f) * up for f in [0.145, 0.98]], 0.0019, 5)


def luggage():
    node("rack")
    for s in signs:
        for h in signs:
            y = -0.225 + h * 0.478
            box(B, (s * 0.632, y, 1.374), (0.056, 0.11, 0.046), 0.014)
            cyl(C, (s * 0.632, y, 1.375), (s * 0.565, y, 1.493), 0.016)
        box(S, (0, -0.225 + s * 0.478, 1.475), (1.207, 0.043, 0.035), 0.013)
    for x in steps(-0.522, 0.522, 7):
        box("honey", (x, -0.225, 1.505), (0.105, 1.15, 0.026), 0.009)
    for z in [1.511, 1.626]:
        tube(
            C,
            [
                (0.559, -0.816, z),
                (0.6, -0.777, z),
                (0.6, 0.324, z),
                (0.56, 0.364, z),
                (-0.56, 0.364, z),
                (-0.6, 0.324, z),
                (-0.6, -0.777, z),
                (-0.56, -0.816, z),
            ],
            0.012,
            8,
            True,
        )
    for s in signs:
        for y in [-0.748, -0.237, 0.304]:
            cyl(C, (s * 0.599, y, 1.512), (s * 0.599, y, 1.626), 0.009)
    # Hard leatherette case, clasps and webbing, pressed steel corner guards
    box("saddle", (-0.207, -0.459, 1.641), (0.711, 0.489, 0.244), 0.052, 3)
    box("walnut", (-0.207, -0.459, 1.695), (0.716, 0.491, 0.017), 0.008)
    for x in [-0.476, 0.062]:
        box("strap", (x, -0.705, 1.684), (0.055, 0.018, 0.063), 0.008)
        box(S, (x, -0.717, 1.69), (0.038, 0.013, 0.028), 0.005)
    tube(
        "dash",
        [
            (-0.309, -0.695, 1.637),
            (-0.292, -0.756, 1.637),
            (-0.128, -0.756, 1.637),
            (-0.109, -0.695, 1.637),
        ],
        0.014,
        8,
    )
    for x in [-0.533, 0.119]:
        for y in [-0.673, -0.246]:
            for z in [1.552, 1.73]:
                box("strap", (x, y, z), (0.065, 0.068, 0.068), 0.024, 2)
    for x in [-0.405, -0.021]:
        box("walnut", (x, -0.724, 1.677), (0.051, 0.019, 0.064), 0.007)
        for z in [1.653, 1.701]:
            box(C, (x, -0.737, z), (0.052, 0.008, 0.007))
        for h in signs:
            box(C, (x + h * 0.023, -0.737, 1.677), (0.007, 0.008, 0.05))
        for j in range(3):
            disc("saddle", V([x, -0.293 - j * 0.063, 1.768]), Z, 0.004, 7)
        pts = [
            (x, y, z)
            for y, z in [
                (-0.759, 1.501),
                (-0.704, 1.738),
                (-0.683, 1.766),
                (-0.235, 1.766),
                (-0.21, 1.738),
                (-0.179, 1.516),
            ]
        ]
        grid("strap", [[V(p) - X * 0.019, V(p) + X * 0.019] for p in pts])
    # Folded wool. The same plaid wraps the exposed folds.
    for i in range(3):
        c = V([-0.237 + 0.009 * i, 0.063, 1.551 + i * 0.061])
        box("cloth", c, (0.59, 0.396, 0.068), 0.032, 3)
        for s in signs:
            panel("cloth", c + s * 0.199 * Y, 0.255 * X, 0.021 * Z)
        panel("cloth", c + 0.0344 * Z, X * 0.258, Y * 0.165)
    for x in [-0.404, -0.053]:
        grid(
            "saddle",
            [
                [[x - 0.012, y, z], [x + 0.012, y, z]]
                for y, z in [
                    (-0.164, 1.513),
                    (-0.133, 1.685),
                    (-0.114, 1.71),
                    (0.245, 1.71),
                    (0.268, 1.686),
                    (0.303, 1.51),
                ]
            ],
        )
    # Slatted returnable bottle crate
    for x in [0.229, 0.519]:
        for y in [-0.563, -0.019]:
            box("honey", (x, y, 1.663), (0.038, 0.038, 0.293), 0.005)
    for i in range(3):
        z = 1.567 + 0.095 * i
        for s in signs:
            box("honey", (0.374 + s * 0.171, -0.291, z), (0.017, 0.606, 0.072), 0.005)
            box("honey", (0.374, -0.291 + s * 0.292, z), (0.337, 0.017, 0.072), 0.005)
            for x in [0.231, 0.517]:
                disc("dash", V([x, -0.291 + s * 0.301, z]), s * Y, 0.005, 7)
    for i in range(2):
        for j in range(4):
            c = V([0.31 + i * 0.125, -0.481 + j * 0.126, 1.522])
            rings("bottle", c, Z, [(0, 0.047), (0.18, 0.047), (0.235, 0.024), (0.304, 0.016)], 10)
            cyl("strap", c + 0.303 * Z, c + 0.314 * Z, 0.019, 10)
    for y in [-0.549, -0.043]:
        grid(
            "saddle",
            [
                [[x, y - 0.015, z], [x, y + 0.015, z]]
                for x, z in [(0.177, 1.505), (0.2, 1.817), (0.546, 1.817), (0.58, 1.502)]
            ],
        )
