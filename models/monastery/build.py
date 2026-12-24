"""Cheia Monastery, a metric exterior model and its distance mesh.

Positions in plan are east and north. Facades in local coordinates face -Y.
The geometry module rotates into the glTF basis at export.
"""

import random
from math import atan2, ceil, cos, hypot, pi, sin, sqrt, tau
from geometry import (
    archtrim,
    at,
    beam,
    box,
    export,
    face,
    floor,
    hip,
    lathe,
    part,
    plane,
    rect,
    ring,
    spandrel,
    start,
    strip,
)

# Reused material handles for trim and structural members.
U = "Limewash"
Z = "Standing seam"
D = "Bronze"
G = "Grey shingles"
B = "Rubble"
S = "Fieldstone"
A = "Flagstone"
R = "Oxide red"
T = "Walnut"
V = "Boarded rail"
H = "Sandstone"
Y = 72.68


def cross(x, y, z, h=1.6):
    for a in [0, pi / 2]:
        with at(x, y, a):
            plane("Filigree", 0, 0, z, h * 0.92, h)
    beam(D, (x, y, z), (x, y, z + h * 0.92), 0.031 if not far else 0.051)
    beam(D, (x, y - h * 0.31, z + h * 0.634), (x, y + h * 0.31, z + h * 0.634), 0.027 if not far else 0.049)
    if not far:
        for d in [-1, 1]:
            beam(D, (x, y + d * h * 0.19, z + h * 0.462), (x, y + d * h * 0.19, z + h * 0.807), 0.017)
            if h > 1.55:
                beam(D, (x, y + d * h * 0.242, z + h * 0.76), (x, y + d * h * 0.534, z - h * 1.24), 0.012)


def tower(x, y, z, r, h, kind="twin"):
    main = kind == "altar"
    little = kind == "turret"
    chap = kind == "chapel"
    n = (8 if far else 32) if not little and not chap else 8
    top = z + h
    if not little:
        lathe(U, x, y, [(z, r), (top, r)], n, smooth=not chap, phase=pi / n, cap=False)
        for j in range(4):
            with at(x, y, j * pi / 2):
                w = 0.59 if main else (0.36 if chap else 0.49)
                if not far:
                    plane(U, 0, -r - 0.01, z + h * 0.231 - 0.08, w + 0.12, h * 0.51 + 0.16, 0.68)
                plane("Lancet", 0, -r - 0.027, z + h * 0.231, w, h * 0.51, 0.8)
        if not far:
            lathe(
                U,
                x,
                y,
                [(top - 0.18, r), (top - 0.07, r + 0.08), (top, r + 0.09)],
                n,
                smooth=True,
                cap=False,
            )
    if main:
        prof = [
            (0, 1.19),
            (0.10, 1.19),
            (0.22, 1.06),
            (0.55, 0.89),
            (1.48, 0.71),
            (1.55, 0.8),
            (1.66, 0.80),
            (1.75, 0.7),
            (2.68, 0.24),
        ]
    elif chap:
        prof = [
            (0, 1.13),
            (0.14, 1.12),
            (0.53, 0.98),
            (1.25, 0.95),
            (1.62, 0.81),
            (1.96, 0.36),
            (2.35, 0.11),
        ]
    elif little:
        prof = [(0, 1.16), (0.10, 1.16), (0.25, 0.98), (1.72, 0.23)]
    else:
        prof = [(0, 1.23), (0.14, 1.23), (0.28, 1.05), (0.52, 0.87), (1.66, 0.38), (1.84, 0.23)]
    if far:
        prof = [prof[0], prof[len(prof) // 2], prof[-1]]
    roof = [(top + u * (1.27 if main else 1.08), b * r) for u, b in prof]
    tip = roof[-1][0]
    lathe(
        D if not chap else Z,
        x,
        y,
        roof,
        8 if far or not main else 16,
        0.62 if not chap else 0.94,
        phase=pi / 8,
        cap=True,
    )
    if far:
        htip = (0.19 if little else 0.29) * 2.15
        lathe(D, x, y, [(tip, 0.18), (tip + htip, 0.043)], 5, cap=False)
        tip += htip
    if not far:
        for j in range(8):
            a = (j + 0.5) * pi / 4
            for (zz, rr), (zh, rh) in zip(roof, roof[1:]):
                if zh - zz > 0.19:
                    beam(
                        D,
                        (x + rr * cos(a), y + rr * sin(a), zz),
                        (x + rh * cos(a), y + rh * sin(a), zh),
                        0.035,
                        1,
                    )
        s = 0.19 if little else 0.29
        lathe(
            D,
            x,
            y,
            [
                (tip - 0.06, s * 0.64),
                (tip + s * 0.76, s),
                (tip + s * 1.38, s * 0.88),
                (tip + s * 2.3, 0.045),
            ],
            8,
            0.66,
            cap=False,
        )
        tip += s * 2.15
    cross(x, y, tip, 2.05 if main else (1.24 if little else 1.66))


def windows(x, y, z, w, h, kind="Sash"):
    if not far:
        plane(H, x, y - 0.01, z - 0.18, w + 0.36, h + 0.37, 0.92)
        box(U, x, y - 0.09, z - 0.2, w + 0.49, 0.2, 0.085, 0.86)
    plane(kind, x, y - 0.032, z, w, h)


def porch(bays, O_side=0):
    for i in range(bays + 1):
        x = (i - bays / 2) * 2.83
        if bays == 2 and ((i == 0 and O_side < 0) or (i == 2 and O_side > 0)):
            continue
        if far:
            plane(U, x, 0, 0, 0.91, 5.68)
            continue
        box(U, x, 0, 1.3, 1.06, 1.06, 1.05)
        lathe(
            U,
            x,
            0,
            [
                (2.35, 0.485),
                (2.44, 0.485),
                (2.5, 0.43),
                (2.55, 0.46),
                (2.61, 0.425),
                (5.04, 0.425),
                (5.12, 0.49),
                (5.19, 0.5),
            ],
            16,
            smooth=True,
            cap=False,
        )
        box(U, x, 0, 5.19, 1.04, 1.04, 0.39, base=True)
    for end in [-1, 1]:
        box(U, end * (bays * 2.83 / 2 + 0.241), 0, 5.575, 0.49, 0.985, 1.342, cap=False)
    for i in range(bays):
        x = (i + 0.5 - bays / 2) * 2.83
        if far:
            spandrel(U, x, 0, 5.58, 0.95, 0.85, 0.05, 6.91, 2.831, 5)
        if not far:
            spandrel(U, x, -0.49, 5.58, 0.95, 0.85, 0.98, 6.91, 2.83)
            archtrim(U, x, -0.498, 5.58, 0.949, 0.847, 0.13, t=0.84)
            archtrim(U, x, -0.507, 5.58, 0.965, 0.864, 0.085)
            beam(T, (x - 1.4, 0, 5.66), (x + 1.4, 0, 5.66), 0.122)
        if bays == 5 and i == 2:
            continue
        if not far:
            box(B, x, 0, 0, 2.831, 0.94, 1.22)
            box(U, x, 0, 1.22, 2.83, 1.11, 0.14)
            box(U, x, 0, 1.36, 2.83, 0.95, 0.44)
        else:
            plane(B, x, 0, 0, 2.83, 1.52)
    length = bays * 2.83 + 1.03
    box(U, 0, 0, 6.91, length, 1, 1.78, base=not far)
    if not far:
        for z, w, h in [
            (6.86, 1.15, 0.11),
            (6.97, 1.08, 0.065),
            (8.28, 1.11, 0.13),
            (8.41, 1.28, 0.102),
            (8.51, 1.46, 0.21),
        ]:
            box(U, 0, 0, z, length + w - 1, w, h, base=True)
    for j in range(bays):
        x = (j + 0.5 - bays / 2) * 2.83
        if not far:
            plane(T, x, -0.519, 7.04, 1.41, 1.16, 0.7)
        plane("scene" + str((j + 2) % 4), x, -0.535, 7.09, 1.29, 1.053, 1 if far else 0.88)
    if bays == 5 and not far:
        for x in [-4.31, 4.31]:
            beam(D, (x, -0.639, 0.19), (x, -0.639, 8.33), 0.099)
            beam(D, (x, -0.639, 8.33), (x, -1.75, 8.76), 0.105)
            beam(D, (x, -0.639, 0.19), (x, -0.97, 0.13), 0.1)


def apse(x, y, a, r, height=8.66):
    with at(x, y, a):
        n = 6 if far else 14
        for j in range(n):
            b = (j + 0.5) * pi / n - pi / 2
            with at(0, 0, b):
                d = r * cos(pi / (2 * n))
                w = r * 2 * sin(pi / (2 * n))
                plane(U, 0, -d, 0, w, height)
                if not far:
                    plane(B, 0, -d - 0.012, 0, w + 0.022, 0.55)
                    for z, e, h, m in [
                        (0.53, 0.06, 0.19, U),
                        (5.29, 0.06, 0.13, R),
                        (8.26, 0.08, 0.16, U),
                        (8.42, 0.19, 0.25, U),
                    ]:
                        plane(m, 0, -d - e, z, w * (1 + e / d) + 0.012, h)
                    if j % 2 == 0:
                        plane(U, -w / 2, -d - 0.018, 0.61, 0.09, 4.68, 0.82)
                    if j % 2 == 1:
                        plane("saint" + str(j % 3), 0, -d - 0.031, 5.45, w * 0.92, 2.49)
        if not far:
            windows(0, -r, 1.51, 1.03, 2.46)
        else:
            plane("Sash", 0, -r, 1.51, 1.03, 2.46)
        # Semicircular roof and deep fascia
        for j in range(n):
            q = -pi + j * pi / n
            k = q + pi / n
            e = r + 1.31
            p = (e * cos(q), e * sin(q), 8.81)
            b = (e * cos(k), e * sin(k), 8.81)
            face(Z, [p, b, (0, 0, 11.94)], [(0, 0), (0.42, 0), (0.21, 1)])
            if not far:
                face(T, [(*p[:2], 8.67), (*b[:2], 8.67), b, p])
                face(T, [(*b[:2], 8.67), (*p[:2], 8.67), (0, 0, 8.65)])
                beam(D, p, (0, 0, 11.95), 0.047)


def church():
    """Triconch shell, open west arcade, sanctuary and roof lanterns."""
    part("church")
    with at(0, Y):
        box(U, 34.31, 0, 0.02, 22.96, 11.4, 8.7, cap=False)
        for a in [0, pi]:
            with at(34.31, 0, a):
                for i in range(5):
                    x = (i - 2) * 4.59
                    plane(B, x, -5.72, 0, 4.595, 0.59)
                    if not far:
                        for j in range(2):
                            u = x + (j - 0.5) * 2.295
                            plane("saint" + str((2 * i + j) % 3), u, -5.75, 5.46, 1.27, 2.48)
                            plane(U, u - 1.13, -5.73, 0.69, 0.092, 4.59, 0.8)
                if not far:
                    for z, h, d, m in [
                        (0.54, 0.18, 0.15, U),
                        (5.27, 0.15, 0.16, R),
                        (8.31, 0.17, 0.25, U),
                        (8.48, 0.19, 0.5, U),
                    ]:
                        box(m, 0, -5.72, z, 22.96, d, h)
                    for x in [-9.65, -5.52, 9.65]:
                        windows(x, -5.75, 1.64, 0.8, 1.57)
                    for x in [-10.4, -1.22, 8.61]:
                        beam(D, (x, -5.91, 0.22), (x, -5.91, 8.26), 0.093)
                        beam(D, (x, -5.91, 8.26), (x, -7.16, 8.78), 0.093)
        for x, y, a, r in [(37.95, -4.57, 0, 4.33), (37.95, 4.57, pi, 4.33), (45.68, 0, pi / 2, 5.71)]:
            apse(x, y, a, r)
        # Cylindrical north and south projections join a plain longitudinal nave.
        # The ridge ends at the crown of the apse. Match both roof pitches there.
        for sg in (-1, 1):
            strip(
                Z,
                (23.1, sg * 7.02, 8.81),
                (45.68, sg * 7.02, 8.81),
                (45.68, 0, 11.94),
                (23.1, 0, 11.94),
                1 if far else 5,
            )
            if not far:
                box(T, 34.39, sg * 6.37, 8.65, 22.58, 1.32, 0.16, base=True)
                for i in range(36):
                    u = 23.1 + i * 0.63
                    beam(D, (u, sg * 7.02, 8.843), (u, 0, 11.966), 0.033, 0.66)
        for y in (-1, 1):
            with at(37.95, 4.57 * y, pi / 2):
                for sg in (-1, 1):
                    strip(
                        Z,
                        (-y * 4, sg * 5.64, 8.81),
                        (0, sg * 5.64, 8.81),
                        (0, 0, 11.94),
                        (-y * 4, 0, 11.94),
                    )
        with at(17.21, 0, -pi / 2):
            porch(5)
        for s in [-1, 1]:
            with at(20.04, s * 7.075, pi if s == 1 else 0):
                porch(2, -1 if s < 0 else 1)
            box(U, 23.13, s * 6.37, 6.88, 0.73, 2.35, 1.78, cap=False)
        box(A, 20.0, 0, 0, 6.5, 14.29, 0.48)
        for j in range(3):
            box(H, 15.9 + j * 0.32, 0, 0.16 * j, 2.1 - 0.55 * j, 3.34 - j * 0.1, 0.16)
        if not far:
            floor(U, 20.14, 0, 8.47, 5.66, 13.86)
            for j in range(8):
                for k in range(4):
                    y = (j - 3.5) * 1.41
                    if abs(y) < 1.41 and k < 2:
                        continue
                    with at(22.789, y, -pi / 2):
                        plane(
                            "scene" + str((j * 3 + k + k // 2) % 4),
                            0,
                            0,
                            1.11 + 1.57 * k,
                            1.412,
                            1.58,
                            0.97,
                        )
            with at(22.74, 0, -pi / 2):
                plane(H, 0, 0, 0.49, 2.82, 3.75, 0.68)
                plane(D, 0, -0.012, 0.49, 1.99, 2.68, 0.22)
                plane("Oak relief", -0.53, -0.036, 0.5, 0.82, 2.59, 0.94)
                plane("Oak relief", 0.68, -0.036, 0.5, 0.55, 2.59, 0.94)
        else:
            for y in [-3.62, -1.96, 1.96, 3.62]:
                for z in [1.3, 3.31, 5.32]:
                    plane_west(22.74, y, z, 1.69, 2.02, "scene1")
            plane_west(22.7, 0, 0.4, 2.2, 3, D)
        # Two hips meeting in the V-shaped valley over the porch.
        for sign in (-1, 1):
            with at(0, 0):
                l, r = sorted([0, 9.22 * sign])
                a, b = sorted([0, 4.19 * sign])
                p = (15.27, l, 8.81)
                q = (15.27, r, 8.81)
                c = (20.59, b, 12.36)
                d = (20.59, a, 12.36)
                strip(Z, q, p, d, c, 1 if far else 2)
                yy = 9.22 * sign
                v = 4.19 * sign
                face(
                    Z, [(15.27, yy, 8.81), (25.24, yy, 8.81), (20.59, v, 12.36)], [(0, 0), (1, 0), (0.5, 1)]
                )
                strip(Z, (25.24, l, 8.81), (25.24, r, 8.81), c, d, 1 if far else 2)
                if not far:
                    for j in range(1, 12):
                        f = j / 12
                        beam(D, (15.27, yy * f, 8.827), (20.59, v * f, 12.372), 0.029, 0.52)
                    beam(D, (15.27, 0, 8.84), (20.59, v, 12.41), 0.093)
                    beam(D, (15.27, yy, 8.84), (20.59, v, 12.41), 0.076)
        if not far:
            box(T, 20.255, 0, 8.65, 9.97, 18.44, 0.16, base=True)
        for x, w, h, z in [(26.58, 4.94, 7.14, 12.96), (38.0, 6.15, 6.26, 13.11)]:
            box(U, x, 0, 9.95, w, h, z - 9.95, cap=False)
            hip(Z, x, 0, z, w + 0.86, h + 0.9, 0.97)
        for s in [-1, 1]:
            tower(26.58, s * 1.97, 13.17, 1.365, 4.79)
            for x in (20.59,):
                tower(x, s * 4.19, 12.31, 0.73, 0, "turret")
        tower(38, 0, 13.28, 2.55, 7.05, "altar")
        for s in [-1, 1]:
            cross(38, s * 4.57, 11.93, 1.28)
        cross(45.66, 0, 11.94, 1.41)
        # Two rear roof finials at the return of the western roof
        for s in [-1, 1]:
            tower(23.91, s * 4.04, 10.92, 0.54, 0, "turret")
        if not far:
            box(U, 23.65, -10.2, 0, 2.81, 2.66, 2.4)
            hip(Z, 23.65, -10.2, 2.4, 3.92, 3.82, 1.44)
            for y in [-11.02, -10.2, -9.38]:
                plane_west(22.23, y, 0.86, 0.71, 1.35, T)


def plane_west(x, y, z, w, h, m):
    with at(x, y, -pi / 2):
        plane(m, 0, 0, z, w, h)


def bell():
    part("belltower")
    with at(-8.25, Y, -pi / 2):
        for s in (-1, 1):
            box(U, s * 2.56, 0, 0, 1.78, 6.16, 2.15)
            if not far:
                box(B, s * 2.56, 0, 0, 1.82, 6.21, 0.46)
        spandrel(U, 0, -3.08, 2.15, 1.67, 1.39, 6.16, 4.86, 6.9, 6 if far else 24)
        if far:
            plane("saint3", 0, -3.11, 3.58, 1, 1.18)
            for x in [-1.2, 0.4, 1.2]:
                plane("Oak relief", x, -2.82, 0, 0.8, 2.14)
        else:
            # Threshold, wrought corner fittings and the lantern in the passage.
            box(H, 0, -3.07, 0, 3.45, 0.78, 0.095)
            for s in [-1, 1]:
                for z in [0.24, 1.84]:
                    box(D, s * 1.55, -2.916, z, 0.41, 0.038, 0.058)
                    box(D, s * 1.66, -2.922, z - 0.059, 0.068, 0.08, 0.174)
            beam(D, (0, -1.67, 3.52), (0, -1.67, 3.12), 0.034)
            lathe(D, 0, -1.67, [(2.93, 0.04), (3.01, 0.11), (3.17, 0.14), (3.23, 0.041)], 6)
            for i in range(2):
                y = -2.55 + i * 4.84
                archtrim(U, 0, y, 2.15, 1.565, 1.3, 0.115, 22, 0.91)
                for j in range(22):
                    a = j * pi / 22
                    b = (j + 1) * pi / 22
                    face(
                        U,
                        [
                            (1.57 * cos(a), y, 2.15 + 1.303 * sin(a)),
                            (1.57 * cos(a), y + 0.21, 2.15 + 1.303 * sin(a)),
                            (1.57 * cos(b), y + 0.21, 2.15 + 1.303 * sin(b)),
                            (1.57 * cos(b), y, 2.15 + 1.303 * sin(b)),
                        ],
                    )
            for j in range(3):
                box(R, -4.84, -3.56, 0.46 + j * 0.15, 2.09, 0.118, 0.109)
            box(R, -4.84, -3.76, 0.39, 2.11, 0.46, 0.104)
            for s in (-1, 1):
                for v in [-3.53, -3.92]:
                    box(D, -4.84 + s * 0.85, v, 0, 0.057, 0.06, 0.44)
                box(D, -4.84 + s * 0.85, -3.496, 0.43, 0.052, 0.054, 0.47)
        if not far:
            for s in [-1, 1]:
                box(U, s * 2.0, 0, 2.07, 0.83, 6.39, 0.083)
                box(U, s * 1.9, 0, 2.0, 0.6, 6.27, 0.07)
            for a in [0, pi]:
                with at(0, 0, a):
                    plane(H, 0, -3.096, 3.55, 1.08, 1.25)
                    if a == 0:
                        plane("saint3", 0, -3.107, 3.58, 1.0, 1.18)
                    else:
                        plane(H, 0, -3.11, 3.91, 1.16, 0.51, 0.68)
            # Quarter leaves. One pedestrian leaf is swung inside.
            for j in range(4):
                x = (j - 1.5) * 0.812
                with at(x if j != 1 else -0.81, -2.83, 0 if j != 1 else pi / 2):
                    u = 0.404 if j == 1 else 0
                    for k in [-1, 1]:
                        box("Oak", u + 0.364 * k, 0, 0.04, 0.082, 0.093, 1.99)
                    for z in [0.09, 0.78, 2.01]:
                        box("Oak", u, 0, z, 0.81, 0.114, 0.083)
                    if j in (0, 3):
                        box(T, u, 0, 0.13, 0.69, 0.061, 1.89)
                        plane("Oak relief", u, -0.041, 0.14, 0.68, 1.86)
                    else:
                        plane("Oak relief", u, -0.04, 0.145, 0.69, 0.65)
                        for i in range(5):
                            box("Oak", u + (i - 2) * 0.135, 0, 0.81, 0.05, 0.07, 1.21, cap=False)
                        for i in range(7):
                            box("Oak", u, -0.006, 0.88 + i * 0.168, 0.705, 0.065, 0.05)
            for s in [-1, 1]:
                for i in range(10):

                    def fan(j):
                        return (s * 1.64 * j / 10, -2.84, 2.08 + 0.69 * (0.5 + 0.5 * cos(j * pi / 10)))

                    beam("Oak", fan(i), fan(i + 1), 0.102)
                    x, y, z = fan(i)
                    if i or s > 0:  # Both halves share the central spindle.
                        beam("Oak", (x * 0.73, y, 2.02), (x, y, z + 0.09), 0.037)
            beam("Oak", (0, -2.89, 0.05), (0, -2.89, 3.13), 0.087)
            beam("Oak", (-0.14, -2.89, 2.99), (0.14, -2.89, 2.99), 0.06)
            box(R, 2.84, 3.099, 0.07, 0.82, 0.06, 1.88)
        hip(Z, 0, 0, 4.94, 7.36, 6.65, 0.53, 1.94)
        box(U, 0, 0, 5.03, 5.72, 5.43, 1.35)
        box(U, 0, 0, 6.3, 4.61, 4.45, 4.92)
        if not far:
            for z, w, h in [
                (4.78, 7.04, 0.11),
                (4.89, 7.26, 0.074),
                (6.21, 5.92, 0.128),
                (10.96, 4.81, 0.12),
                (11.08, 4.97, 0.12),
            ]:
                box(U, 0, 0, z, w, w - (0.65 if z < 5 else 0.18), h, base=True)
            box(D, 0, 0, 6.34, 6.04, 5.89, 0.064, base=True)
        for j in range(4):
            with at(0, 0, j * pi / 2):
                y = -2.23 if j % 2 == 0 else -2.31
                plane(D, 0, y - 0.008, 7.29, 1.05, 2.44, 0.24)
                if far:
                    continue
                for s in [-1, 1]:
                    box(U, 1.919 * s, y, 6.43, 0.444, 0.31, 3.87)
                    box(U, 1.919 * s, y - 0.045, 10.26, 0.59, 0.36, 0.14, base=True)
                    archtrim(U, 1.919 * s, y - 0.17, 10.41, 0.01, 0.01, 0.223)
                for i in range(3):
                    r = 0.53 + i * 0.085
                    archtrim(
                        U,
                        0,
                        y - 0.083 + i * 0.018,
                        9.73,
                        r,
                        0.55 + i * 0.085,
                        0.094,
                        t=[0.61, 0.82, 0.63][i],
                    )
                    for s in [-1, 1]:
                        box(
                            U,
                            s * (r + 0.045),
                            y - 0.037 + i * 0.01,
                            7.18,
                            0.087,
                            0.083,
                            2.56,
                            [0.64, 0.96, 0.73][i],
                        )
                box(U, 0, y - 0.056, 7.075, 1.58, 0.14, 0.145)
                archtrim(T, 0, y - 0.02, 9.73, 0.001, 0.001, 0.54, t=0.48)
                for i in range(21):
                    z = 8.28 + i * 0.09
                    w = 1.064 if z <= 9.73 else 2 * sqrt(max(0.001, 0.53**2 - (z - 9.73) ** 2))
                    plane(T, 0, y - 0.046, z, w, 0.071, 0.64)
                a = -2.723 if j % 2 == 0 else -2.87
                for x in [-1.59, 0, 1.59]:
                    plane(U, x, a, 5.4, 0.97, 0.68, 0.8)
                with at(0, a - 0.01, 0, 5.6):
                    archtrim(D, 0, 0, 0, 0.001, 0.001, 0.189, t=0.35)
                    for i in range(10):
                        face(
                            D,
                            [
                                (0, 0, 0),
                                (0.19 * cos(i * pi / 10), 0, -0.19 * sin(i * pi / 10)),
                                (0.19 * cos((i + 1) * pi / 10), 0, -0.19 * sin((i + 1) * pi / 10)),
                            ],
                            t=0.24,
                        )
        profile = [
            (11.22, 2.69),
            (11.37, 2.29),
            (11.63, 1.99),
            (12.13, 1.77),
            (12.31, 1.59),
            (12.4, 0.88),
            (12.52, 0.71),
            (12.78, 0.55),
            (12.86, 0.26),
            (13.05, 0.16),
        ]
        if far:
            profile = profile[::3]
        profile = [(11.22 + (z - 11.22) * 1.16, w) for z, w in profile]
        for (z, w), (q, h) in zip(profile, profile[1:]):
            p = rect(0, 0, w * 2, w * 2, z)
            r = rect(0, 0, h * 2, h * 2, q)
            for i in range(4):
                face(Z, [p[i - 1], p[i], r[i], r[i - 1]], t=0.86)
                if not far:
                    for k in range(8):
                        u = k / 8

                        def interp(v):
                            return tuple(a * (1 - u) + b * u for a, b in zip(v[i - 1], v[i]))

                        beam(D, interp(p), interp(r), 0.044, 0.62)
        if not far:
            box(T, 0, 0, 11.19, 5.36, 5.36, 0.091, base=True)
        cross(0, 0, 13.27, 1.45)


def gable(x, y, z, w, depth, glazed=False):
    with at(x, y):
        a = w / 2
        h = a * 0.99
        face(U, [(-a, 0, z), (a, 0, z), (0, 0, z + h)], [(0, 0), (1, 0), (0.5, 1)])
        for s in [-1, 1]:
            face(
                G,
                [
                    (s * (a + 0.21), -0.25, z - 0.08),
                    (s * (a + 0.21), depth, z - 0.08),
                    (0, depth, z + h + 0.17),
                    (0, -0.25, z + h + 0.17),
                ],
            )
            beam(R, (s * (a + 0.19), -0.26, z - 0.11), (0, -0.26, z + h + 0.16), 0.145)
            plane("Sash", s * 0.356, -0.02, z + 0.28, 0.491, 0.96)
            for i in range(14):
                t = (i + 0.4) / 14
                u = s * t * (a + 0.16)
                k = z + (1 - t) * (h + 0.18)
                face(
                    R,
                    [(u - 0.095, -0.254, k - 0.04), (u + 0.095, -0.254, k - 0.04), (u, -0.254, k - 0.227)],
                )


def cloister(x, y, angle, L, w, b, mode):
    """A range of cells, including the inward-facing veranda in the mapped depth."""
    with at(x, y, angle):
        e = b + 3.04
        f = -w / 2
        front = f + 2.12
        box(U, 0, 1.04, b, L, w - 2.08, 3.063, cap=False)
        if far:
            for j in range(ceil(L / 5.5)):
                count = ceil(L / 5.5)
                u = (j + 0.5) * L / count - L / 2
                for sign in [-1, 1]:
                    plane(B, u, sign * w / 2, 0, L / count, b)
            for sg in [-1, 1]:
                with at(sg * L / 2, 0, sg * pi / 2):
                    plane(B, 0, 0, 0, w, b)
            plane(V, 0, f, b, L, 0.91)
            plane(T, 0, f + 0.22, b + 0.91, L, 2.14, 0.5)
            for i in range(round(L / 3)):
                u = (i + 0.5) * L / round(L / 3) - L / 2
                plane(R, u, f, b, 0.14, 3.02)
                plane("Sash", u, -f + 0.063, b + 0.85, 1.18, 1.39)
                if i % 6 == 1:
                    with at(u, f - 0.79):
                        face(U, [(-2, 0, e), (2, 0, e), (0, 0, e + 2)])
                        for s in [-1, 1]:
                            face(G, [(s * 2, 0, e), (s * 2, 3.7, e), (0, 3.7, e + 2), (0, 0, e + 2)])
            hip(G, 0, 0, e, L + 1.44, w + 1.45, w * 0.413, min(w * 0.47, L * 0.43))
            return
        count = max(1, round(L / 3.04))
        bay = L / count
        for i in range(count):
            u = (i + 0.5) * bay - L / 2
            plane(B, u, f, 0, bay, b, 1.14)
            plane(B, u, -f + 0.01, 0, bay, b, 1.12)
            floor(T, u, f + 1.05, b, bay, 2.2)
            if i % 3 == 1:
                plane(T, u, front - 0.054, b, 1.14, 2.28)
            else:
                plane("Sash", u, front - 0.054, b + 0.89, 1.26, 1.29)
            if i % 3 != 1 or mode == "south":
                with at(u, -f + 0.06, pi):
                    plane(H, 0, 0, b + 0.78, 1.36, 1.54, 0.93)
                    plane("Sash", 0, -0.01, b + 0.87, 1.15, 1.33)
                    box(U, 0, 0, b + 0.74, 1.48, 0.255, 0.092)
            if not (i % 2):
                beam(T, (u, f, e - 0.12), (u, front, e - 0.12), 0.128)
        for s in [-1, 1]:
            with at(s * L / 2, 0, s * pi / 2):
                plane(B, 0, 0, 0, w, b)
                plane(V, -s * (w / 2 - 1.07), -0.02, b, 2.15, 0.9)
                for u in [-1.16, 1.16]:
                    windows(u, -0.024, b + 0.79, 1.09, 1.34)
        hip(G, 0, 0, e + 0.1, L + 1.34, w + 1.49, w * 0.423, min(w * 0.5, L * 0.42))
        box(U, 0, f + 0.71, e - 0.21, L + 0.69, 2.67, 0.26, base=True)
        box(U, 0, -f - 0.23, e - 0.21, L + 0.62, 1.56, 0.26, base=True)
        box(U, 0, -f - 0.036, b - 0.047, L + 0.12, 0.17, 0.121)
        for sg in [-1, 1]:
            box(U, sg * (L / 2 - 0.17), -f - 0.045, b, 0.28, 0.19, 2.93)
        box(R, 0, f - 0.652, e + 0.018, L + 1.38, 0.12, 0.104)
        doors = [int(count * 0.28), int(count * 0.72)] if L > 48 else [count // 2]
        for i in range(count + 1):
            u = i * bay - L / 2
            box(R, u, f, b, 0.15, 0.15, 2.94)
            for zz, ww in [(b + 0.87, 0.216), (b + 2.65, 0.222)]:
                box(R, u, f, zz, ww, ww, 0.157)
            if i == count:
                break
            if i in doors:
                c = u + bay / 2
                wide = 4.03
                if mode == "south":
                    # The projecting glazed oriel has a small hipped eyebrow, unlike the northern gables.
                    hip(G, c, f + 0.08, e + 0.11, 4.87, 3.76, 1.32, 1.88)
                    box(T, c, f - 1.431, e - 0.111, 4.2, 0.141, 0.215)
                else:
                    gable(c, f - 1.44, e, wide, 4.62)
                for s in [-1, 1]:
                    for k in [1.42, 1.88]:
                        box(R, c + s * k, f - 1.33, b, 0.157, 0.158, 3.11)
                    plane(V, c + s * 1.31, f - 1.4, b, 1.33, 0.9)
                    with at(c + s * 1.948, f - 0.7, s * pi / 2):
                        plane(V, 0, 0, b, 1.41, 0.91)
                box(B, c, f - 0.66, 0, wide, 1.48, b)
                if mode == "south":
                    # Refectory oriel, glazed side returns over a ventilated stone cellar.
                    for k in range(4):
                        plane("Sash", c + (k - 1.5) * 0.94, f - 1.46, b + 0.89, 0.919, 2.11)
                    for a in [-1, 1]:
                        with at(c + a * 1.949, f - 0.7, a * pi / 2):
                            plane("Sash", 0, -0.017, b + 0.89, 1.44, 2.11)
                    plane(V, c, f - 1.48, b, 3.85, 0.9)
                    plane(T, c, f - 1.421, 0.04, 2.61, b - 0.12, 0.21)
                    for k in range(16):
                        box(T, c + (k - 7.5) * 0.162, f - 1.45, 0.04, 0.057, 0.074, b - 0.11)
                    for k in range(9):
                        box(T, c, f - 1.46, k * 0.18 + 0.06, 2.57, 0.064, 0.047)
                n = ceil(b / 0.18)
                for k in range(n):
                    if mode == "south":
                        box(B, c - 2.15 - (n - k) * 0.286, f - 0.91, 0, 0.32, 1.33, b * (k + 1) / n)
                    else:
                        box(B, c, f - 1.54 - (n - k) * 0.29, 0, 1.73, 0.31, b * (k + 1) / n)
                if mode == "south":
                    beam(R, (c - 2.16 - n * 0.286, f - 1.59, 0.92), (c - 2.15, f - 1.59, b + 0.97), 0.104)
                    for k in range(n + 1):
                        box(R, c - 2.15 - (n - k) * 0.286, f - 1.59, b * k / n, 0.092, 0.1, 0.933)
                    beam(R, (c - 2.16 - n * 0.286, f - 1.59, 0.1), (c - 2.15, f - 1.59, b + 0.1), 0.104)
            else:
                c = u + bay / 2
                plane(V, c, f - 0.04, b, bay, 0.913)
                box(R, c, f, b + 0.87, bay, 0.232, 0.09)
                box(R, c, f, b + 0.038, bay, 0.135, 0.091)
                for j in range(1, 8):
                    box(R, u + j * bay / 8, f - 0.052, b + 0.065, 0.037, 0.055, 0.82, 0.76, cap=False)
                for k in [-0.86, 0.51]:
                    if mode != "small" and random.random() < 0.25:
                        continue
                    lathe("Oak", c + k, f, [(b + 0.96, 0.09), (b + 1.19, 0.154)], 6, cap=False)
                    plane("flower0", c + k, f - 0.034, b + 1.13, 0.52, 0.435)
        for i in range(round(L / 7) if L > w + 6 else 0):
            u = ((i + 0.5) / round(L / 7) - 0.5) * (L - w - 1)
            y = -w * 0.166
            z = e + 0.1 + w * 0.423 * (1 - abs(y) / (w * 0.5 + 0.745))
            archtrim(D, u, y - 0.098, z - 0.06, 0.001, 0.001, 0.336, 10, 0.31)
            for j in range(8):
                a = j * pi / 8
                k = a + pi / 8
                face(
                    G,
                    [
                        (u + 0.387 * cos(a), y - 0.12, z - 0.051 + 0.37 * sin(a)),
                        (u + 0.387 * cos(k), y - 0.12, z - 0.051 + 0.37 * sin(k)),
                        (u, y + 0.9, z + 0.54),
                    ],
                )
        for i in range(max(1, round(L / 15))):
            u = ((i + 0.5) / max(1, round(L / 15)) - 0.5) * L * 0.88
            box(S, u, 0.3, e + w * 0.351, 0.56, 0.56, 1.23)
            box(T, u, 0.3, e + w * 0.351 + 1.22, 0.73, 0.73, 0.122)


def chapel():
    with at(57.25, 105.94, 0.14):
        box(U, 0, 0, 0, 12.55, 8.12, 4.87)
        box(S, 0, 0, 0, 12.68, 8.22, 0.45)
        for sign in [-1, 1]:
            strip(
                Z,
                (-6.83, sign * 4.515, 4.89),
                (6.83, sign * 4.515, 4.89),
                (6.83, 0, 7.73),
                (-6.83, 0, 7.73),
                1 if far else 3,
            )
            face(U, [(sign * 6.28, -4.06, 4.86), (sign * 6.28, 4.06, 4.86), (sign * 6.28, 0, 7.73)])
            if not far:
                beam(D, (-6.83, sign * 4.51, 4.89), (6.83, sign * 4.51, 4.89), 0.13)
        lathe(U, 4.64, 0, [(0.04, 3.79), (4.94, 3.79)], 10)
        lathe(Z, 4.64, 0, [(4.94, 4.34), (7.12, 1.41)], 10)
        lathe(U, 4.69, 0, [(5.17, 2.13), (7.57, 2.13)], 8, phase=pi / 8)
        lathe(Z, 4.69, 0, [(7.57, 2.34), (7.88, 1.94)], 8, phase=pi / 8)
        tower(4.69, 0, 7.86, 1.79, 2.76, "chapel")
        cross(-5.97, 0, 7.66, 1.1)
        if not far:
            for x in [-3.78, 1.25, 5.05]:
                door = x < 0
                z = 0.46 if door else 1.91
                w = 1.1 if door else 0.62
                plane(R if door else "Lancet", x, -4.09, z, w, 3.08 - z)
                for sg in [-1, 1]:
                    box(U, x + sg * (w * 0.5 + 0.066), -4.089, z, 0.13, 0.127, 3.08 - z)
                archtrim(U, x, -4.16, 3.08, w * 0.5, w * 0.5, 0.139)
                if door:
                    plane("Oak relief", x, -4.105, 0.63, 0.94, 2.32, 0.55)
                    for k in range(3):
                        box(H, x, -4.49 + k * 0.15, 0, 1.77 - k * 0.145, 1.18 - k * 0.22, 0.153 * (k + 1))
                archtrim(T, x, -4.1, 3.08, 0.001, 0.001, w / 2)
            box(U, 0, -4.06, 4.47, 12.65, 0.3, 0.19)


def annexes():
    part("cells_south")
    cloister(31.24, 38.46, pi - 0.1075, 66.4, 10.26, 1.68, "south")
    part("cells_north")
    cloister(21.95, 101.22, 0.14, 59.91, 10.15, 0.83, "north")
    chapel()
    part("wing_east")
    cloister(73.89, 56.95, -pi / 2 - 0.132, 37.52, 13.1, 1.14, "east")
    cloister(75.45, 85.96, -pi / 2 - 0.132, 21.63, 8.11, 1.14, "east")
    part("small_buildings")
    cloister(-8.8, 85.9, -pi / 2 + 0.16, 10.86, 8.69, 0.68, "small")
    for x, y, w, h, a in [(-6.7, 59.05, 4.99, 6.54, 0.034), (120.5, 59.3, 20, 8.39, -0.055)]:
        with at(x, y, a):
            box(U, 0, 0, 0, w, h, 3.13)
            box(V, 0, 0, 0, w + 0.09, h + 0.08, 0.87)
            hip(G, 0, 0, 3.13, w + 1.28, h + 1.28, 2.22)
            if not far:
                for i in range(round(w / 2.38)):
                    plane("Sash", (i + 0.5) * w / round(w / 2.38) - w / 2, -h / 2 - 0.02, 1.07, 1.27, 1.47)
                for j in [-1, 1]:
                    for a1 in [0, pi]:
                        plane_west(j * (w / 2 + 0.05), 1.36 * cos(a1), 1.04, 1.51, 1.46, "Sash")
    if not far:
        x, y = 56.76, 55.32
        lathe(B, x, y, [(0, 3.12), (0.48, 3.12)], 8)
        for u, v, _ in ring(x, y, 2.72, 0.5, 8):
            box(T, u, v, 0.48, 0.185, 0.185, 2.52)
        lathe(G, x, y, [(2.97, 3.6), (4.24, 0.79), (4.88, 0.14)], 8)
        cross(x, y, 4.85, 0.76)


def wall():
    part("wall")
    for path in [
        [(-11.3, 69.23), (-10.18, 36.74), (-2.1, 37.3)],
        [(-11.38, 76.13), (-11.79, 80.72)],
        [(-7.9, 93), (-9.9, 91.24)],
        [(63.1, 108.56), (78.9, 105.2), (79.3, 95.8)],
        [(63.32, 30.52), (76.72, 31.27), (77.98, 38.9)],
    ]:
        for (x, y), (u, v) in zip(path, path[1:]):
            l = hypot(u - x, v - y)
            with at((x + u) / 2, (y + v) / 2, atan2(v - y, u - x)):
                n = ceil(l / (6.5 if far else 3.29))
                for i in range(n):
                    a = (i + 0.5) * l / n - l / 2
                    for s in [-1, 1]:
                        with at(a, 0, pi if s == 1 else 0):
                            plane(S, 0, -0.313, 0, l / n, 2.01, 0.91)
                            if not far:
                                face(
                                    G,
                                    [
                                        (-l / n / 2, -0.49, 2.01),
                                        (l / n / 2, -0.49, 2.01),
                                        (l / n / 2, 0, 2.31),
                                        (-l / n / 2, 0, 2.31),
                                    ],
                                    [(0, 0), (1, 0), (1, 0.12), (0, 0.12)],
                                )
                    if not far and i % 2 == 0 and not (y > 76 and l < 5):
                        u0 = rect(a, 0, 0.61, 2.02, 0)
                        u1 = rect(a, 0, 0.49, 0.84, 2)
                        for j in range(4):
                            face(S, [u0[j - 1], u0[j], u1[j], u1[j - 1]], t=0.8)
                if far:
                    floor(G, 0, 0, 2.02, l, 0.87)


def walk(p, q, w=1.35, bed=False, z=0.036):
    x, y = p
    u, v = q
    l = hypot(u - x, v - y)
    with at((x + u) / 2, (y + v) / 2, atan2(v - y, u - x)):
        n = max(1, round(l / (6 if far else 3.54)))
        for j in range(n):
            floor("Earth" if bed else A, (j + 0.5) * l / n - l / 2, 0, z, l / n, w)
        if bed and not far:
            for s in [-1, 1]:
                box(H, 0, s * w / 2, z, 0.999 * l, 0.1, 0.115)
            for i in range(int(l * 4.12)):
                a = random.uniform(-l / 2, l / 2)
                b = random.uniform(-w * 0.41, w * 0.41)
                h = random.uniform(0.22, 0.64)
                m = "flower" + str(random.choice([0, 0, 0, 1, 1, 2, 3]))
                for j in [0, 1]:
                    with at(a, b, random.uniform(-0.3, 0.3) + pi / 2 * j):
                        plane(m, 0, 0, z, h * 1.16, h, random.uniform(0.76, 1))


def thuja(x, y, h):
    r = h * random.uniform(0.13, 0.171)
    if far:
        for j in [0, 1]:
            with at(x, y, j * pi / 2):
                face("Thuja", [(-r, 0, 0.17), (r, 0, 0.17), (r * 0.24, 0, h), (-r * 0.24, 0, h)], t=0.69)
        return
    with at(x, y, random.random() * pi):
        floor("Root shade", 0, 0, 0.017, 4.39 * r, 4.39 * r)
        lathe(T, 0, 0, [(0, 0.065), (0.61, 0.048)], 5, cap=False)
        steps = [
            (0.059, 0.29),
            (0.124, 0.68),
            (0.26, 0.89),
            (0.49, 0.934),
            (0.69, 0.77),
            (0.83, 0.55),
            (0.95, 0.244),
            (1, 0.04),
        ]
        prev = None
        for k, (z, radius) in enumerate(steps):
            row = []
            ns = []
            for j in range(9):
                a = j * tau / 9
                w = radius * r * random.uniform(0.88, 1.09)
                row.append((w * cos(a), w * sin(a), h * (z + random.uniform(-0.015, 0.015))))
                ns.append((cos(a), sin(a), 0))
            if prev:
                for j in range(9):
                    face(
                        "Dense cypress",
                        [prev[j - 1], prev[j], row[j], row[j - 1]],
                        t=[0.61, 0.58, 0.86, 0.83],
                        norm=[ns[j - 1], ns[j], ns[j], ns[j - 1]],
                    )
                    if k < 7:
                        p, q = prev[j], row[j]
                        a = j * tau / 9
                        w = r * random.uniform(0.18, 0.45)
                        f = h * random.uniform(0.044, 0.127)
                        face(
                            "Thuja",
                            [
                                (p[0] + w * sin(a), p[1] - w * cos(a), p[2]),
                                (p[0] - w * sin(a), p[1] + w * cos(a), p[2]),
                                (
                                    q[0] * 1.14 - w * 0.38 * sin(a),
                                    q[1] * 1.14 + w * 0.38 * cos(a),
                                    q[2] + f,
                                ),
                                (
                                    q[0] * 1.17 + w * 0.31 * sin(a),
                                    q[1] * 1.17 - w * 0.31 * cos(a),
                                    q[2] + f * 0.92,
                                ),
                            ],
                            t=[0.47, 0.5, 0.98, 1],
                        )
            prev = row


def spruce(x, y, h):
    if far:
        return
    floor("Root shade", x, y, 0.019, h * 0.93, h * 0.93)
    lathe(T, x, y, [(0, 0.056), (h, 0.009)], 5, cap=False)
    for j in range(11):
        k = j / 11
        r = h * (0.284 - k * 0.25)
        z = h * (0.14 + k * 0.885)
        for i in range(7):
            with at(x, y, tau * i / 7 + j * 0.48):
                a = r * random.uniform(0.67, 1.16)
                face(
                    "Spruce",
                    [
                        (-a * 0.29, 0, z + 0.012),
                        (a * 0.29, 0, z + 0.012),
                        (a * 0.44, -a, z + h * 0.084),
                        (-a * 0.44, -a, z + h * 0.084),
                    ],
                    t=[0.96, 1, 0.6, 0.58],
                )
                face(
                    "Spruce",
                    [
                        (-a * 0.48, -a * 0.94, z - 0.06),
                        (a * 0.48, -a * 0.97, z - 0.06),
                        (a * 0.3, -a * 0.61, z + h * 0.12),
                        (-a * 0.3, -a * 0.61, z + h * 0.17),
                    ],
                )


def garden():
    part("garden")
    # A ruled lawn clipped between the inner wings.
    for a, b in [(-9, 2), (2, 65), (65, 77.5)]:
        n = ceil((b - a) / (13 if far else 7.5))
        for i in range(n):
            u = a + (b - a) * i / n
            v = u + (b - a) / n

            def yr(x, j):
                return (38 - 0.1 * x) * (1 - j) + (99 + 0.134 * x) * j

            k = 6 if far else 10
            for j in range(k):
                face(
                    "July lawn",
                    [
                        (u, yr(u, j / k), 0.006),
                        (v, yr(v, j / k), 0.006),
                        (v, yr(v, (j + 1) / k), 0.006),
                        (u, yr(u, (j + 1) / k), 0.006),
                    ],
                    t=0.9,
                )
    walk((-14.1, Y), (17, Y), 3.12, z=0.033)
    box(H, 1.45, Y, -0.054, 31.1, 3.115, 0.085, 0.86, False)
    walk((-3.42, 48.99), (-3.42, 90.9), 1.58, z=0.038)
    if not far:
        for s in [-1, 1]:
            walk((-4.49, Y + s * 2.12), (15.2, Y + s * 2.12), 1.1, True)
            walk((-0.55, Y + s * 7.54), (14.43, Y + s * 7.54), 0.67, True)
            for x, y, h in [
                (1, 6.38, 1.88),
                (7, 5.97, 1.71),
                (12.42, 6.38, 2.73),
                (9.1, 11.01, 3.14),
                (29, 16.03, 2.38),
            ]:
                spruce(x, Y + y * s, h)
            walk((15.27, Y + 1.55 * s), (15.27, Y + 9.25 * s), z=0.049)
            walk((15.27, Y + 9.25 * s), (33.15, Y + 9.44 * s), z=0.044)
            walk((33.15, Y + 9.44 * s), (43, Y + 9.44 * s))
            walk((42.68, Y + 9.44 * s), (52.25, Y + 5.19 * s), z=0.042)
        walk((52.12, 66.79), (52.12, 78.52))
        walk((-3.42, 49), (67, 41.32), 1.47)
        walk((-3.42, 90.2), (63, 99.76), 1.53)
        walk((63.11, 99.97), (67.23, 92.7))
        walk((66.94, 92.7), (60.61, 41.65))
        walk((15.3, 63.39), (15.6, 47.04), z=0.041)
        walk((15.3, 81.4), (14.6, 93.38), z=0.04)
        walk((1, 51.7), (14.34, 50.32), 1, True)
        walk((16.57, 50.12), (44, 47.26), 1, True)
        walk((18.5, 88.24), (58, 93.63), 0.93, True)
    for i in range(19):
        x = 1.6 + 3.15 * i
        if i in (4, 14):
            continue
        if i not in (0, 1, 2, 3, 5, 6):
            thuja(x, 50.8 - x * 0.105, random.uniform(2.65, 4.09))
        if i not in (16, 17, 18):
            thuja(x, 89.47 + x * 0.14, random.uniform(2.96, 4.3))
    for i in range(9):
        thuja(60.92 + i * 0.57, 52 + i * 4.84, random.uniform(2.14, 3.62))
    for i in range(5):
        thuja(-1.09, 80.41 + i * 2.19, 2.81)
        thuja(-1.17, 65.41 - i * 2.36, 2.66)
    if not far:
        for x, y, h in [
            (8, 57, 2.68),
            (3.48, 56.46, 2.13),
            (11, 86, 3.52),
            (55, 81, 3.98),
            (24, 53, 2.56),
            (42, 51, 2.2),
        ]:
            spruce(x, y, h)
        for x, y in [(10, 83.02), (6.5, 60.64), (30.6, 57), (41, 86.88), (55, 85.7)]:
            lathe("Earth", x, y, [(0.014, 1.74), (0.074, 1.68)], 16)
            for i in range(32):
                a = random.random() * tau
                r = random.random() * 1.61
                with at(x + cos(a) * r, y + sin(a) * r, a):
                    plane("flower" + str(i % 4), 0, 0, 0.06, 0.71, 0.46)


def build(lod):
    global far
    far = lod
    start(far)
    church()
    bell()
    annexes()
    wall()
    garden()
    export("monastery_far.glb" if far else "monastery.glb")


if __name__ == "__main__":
    build(False)
    build(True)
