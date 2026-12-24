"""Individual optical masks in developed sheet coordinates. No image inputs.
The fluted inserts, facets and specular breaks are drawn in the bottom of the atlas.
"""

from math import cos, pi, sin

import numpy as np
from shapely import LineString, Polygon

import meshlib
from geom import V, both, dense, edge, loop, norm_at, ribbon, sheet

meshlib.palette.update(optical="ffffff", polished="e1e6ec", anodised="67686a")
meshlib.types.update(optical="optic", polished="bright", anodised="metal")
# Inner point of glass first, then follow the top edge round the indicator and back.
HEAD = {
    "sedan": [
        (0.404, 0.617),
        (0.512, 0.756),
        (0.563, 0.769),
        (0.746, 0.789),
        (0.815, 0.783),
        (0.877, 0.761),
        (0.864, 0.634),
        (0.688, 0.621),
    ],
    "suv": [
        (0.452, 0.812),
        (0.486, 0.914),
        (0.727, 0.924),
        (0.839, 0.928),
        (0.871, 0.906),
        (0.799, 0.755),
        (0.729, 0.726),
        (0.591, 0.694),
        (0.473, 0.685),
    ],
    "hatch": [
        (0.395, 0.61),
        (0.406, 0.648),
        (0.445, 0.682),
        (0.574, 0.705),
        (0.677, 0.719),
        (0.733, 0.707),
        (0.779, 0.663),
        (0.78, 0.602),
        (0.75, 0.565),
        (0.69, 0.553),
        (0.492, 0.551),
        (0.428, 0.56),
        (0.404, 0.581),
    ],
}
TAIL = {
    "sedan": [
        (0.552, 0.698),
        (0.644, 1.018),
        (0.681, 1.048),
        (0.764, 1.041),
        (0.816, 0.996),
        (0.865, 0.701),
    ],
    "suv": [
        (0.592, 0.86),
        (0.61, 1.166),
        (0.654, 1.193),
        (0.794, 1.192),
        (0.883, 1.136),
        (0.883, 0.901),
        (0.808, 0.86),
    ],
    "hatch": [
        (0.569, 0.695),
        (0.586, 0.869),
        (0.605, 0.906),
        (0.677, 0.913),
        (0.999, 0.903),
        (0.999, 0.826),
        (0.999, 0.68),
        (0.877, 0.665),
        (0.668, 0.685),
    ],
}
BOWLS = {
    "sedan": [(0.622, 0.7, 0.102, 0.072)],
    "suv": [(0.539, 0.766, 0.065, 0.061), (0.694, 0.803, 0.083, 0.08)],
    "hatch": [(0.483, 0.619, 0.063, 0.059), (0.68, 0.634, 0.081, 0.07)],
}


def outline(k, h):
    t = (HEAD if h < 0 else TAIL)[k]
    r = (
        dict(
            sedan=[0.008, 0.039, 0.023, 0.047, 0.039, 0.032, 0.009, 0.023],
            suv=[0.007, 0.006, 0.045, 0.031, 0.022, 0.039, 0.032, 0.047, 0.007],
            hatch=[
                0.026,
                0.025,
                0.033,
                0.05,
                0.048,
                0.035,
                0.038,
                0.038,
                0.038,
                0.052,
                0.048,
                0.034,
                0.022,
            ],
        )
        if h < 0
        else dict(
            sedan=[0.008, 0.028, 0.034, 0.042, 0.034, 0.009],
            suv=[0.01, 0.019, 0.032, 0.057, 0.043, 0.04, 0.029],
            hatch=[0.009, 0.018, 0.019, 0.028, 0.009, 0.013, 0.009, 0.019, 0.026],
        )
    )[k]
    return loop(t, r, 4, 0.056)


def coords(k, h, u, z):
    q = V((HEAD if h < 0 else TAIL)[k])
    lo = q.min(0) - 0.009
    hi = q.max(0) + 0.009
    return (
        (u - lo[0]) / (hi[0] - lo[0]) * 0.466 + (0.018 if h < 0 else 0.515),
        0.982 - 0.459 * (z - lo[1]) / (hi[1] - lo[1]),
    )


def lens_image(k, h, x, y):
    q = V((HEAD if h < 0 else TAIL)[k])
    lo = q.min(0) - 0.009
    hi = q.max(0) + 0.009
    u = lo[0] + (hi[0] - lo[0]) * (x - (0.018 if h < 0 else 0.515)) / 0.466
    z = lo[1] + (hi[1] - lo[1]) * (0.982 - y) / 0.459
    rng = np.random.default_rng(348)
    flutes = 0.045 * np.sin(1280 * u) + 0.026 * np.sin(3180 * z) + 0.025 * rng.normal(size=x.shape)
    if h < 0:
        a = (
            0.30
            + 0.16 * np.cos(z * 89)
            + 0.098 * np.cos(220 * u)
            + 0.065 * np.cos(848 * u)
            + 0.12 * np.sin(75 * (z - u * 0.18))
        )
        if k == "suv":
            a *= 0.41
        if k == "sedan":
            a += 0.088
        for cx, cz, rx, rz in BOWLS[k]:
            dx = (u - cx) / rx
            dy = (z - cz) / rz
            r = np.hypot(dx, dy)
            t = np.arctan2(dy, dx)
            ring = 0.56 + 0.24 * np.sin(t * 2.2 + 0.97) + 0.145 * np.cos(8 * t + 2 * r)
            facets = (
                0.073 * np.sin(35 * t + 4 * r)
                + 0.10 * np.cos((r * 2 + 1) * 14 * t)
                + 0.092 * np.sin(56 * dx)
            )
            inner = np.where(r > 0.85, 0.72 + 0.18 * np.cos(r * 76), ring + facets)
            inner = np.where(r < 0.185, 0.8 + 0.18 * np.sin(32 * dy), inner)
            a = np.where(r < 1.03, inner, a)
        if k == "sedan":
            a = np.where(
                u > 0.702 - (z - 0.69) * 0.16,
                0.77 + 0.125 * np.sin(u * 735) + 0.07 * np.cos(z * 1103),
                a,
            )
        if k == "suv":
            a = np.where(
                z > 0.82 + (u - 0.48) * 0.164, 0.72 + 0.16 * np.sin(499 * u) + 0.07 * np.cos(823 * z), a
            )
        rgb = (a + flutes)[..., None] * [0.96, 0.995, 1.045]
        if k == "suv":
            rgb += np.exp(-((u - 0.529) ** 2 + (z - 0.878) ** 2) / 0.0005)[..., None] * [
                0.21,
                -0.068,
                -0.21,
            ]
    else:
        if k == "sedan":
            white = (z > 0.796) & (z < 0.909) & (u < 0.695 - 0.14 * (z - 0.8))
        if k == "suv":
            white = np.hypot((u - 0.69) / 0.078, (z - 1.013) / 0.063) < 1
        if k == "hatch":
            white = (z > 0.727) & (z < 0.778) & (u < 0.648)
        # pressed Fresnel relief, small cells, and the chrome return band
        a = 0.6 + 0.15 * np.sin(68 * z) + 0.048 * np.sin(u * 442) + 0.068 * np.cos(865 * z) + flutes
        r = np.hypot((u - 0.696) * 0.71, z - (0.745 if k != "suv" else 1.043))
        a += 0.115 * np.sin(r * 410) * np.exp(-r * r / 0.003)
        rgb = a[..., None] * [1.1, 0.047, 0.123]
        if k == "hatch":
            rgb = np.where(
                ((z > 0.742) & (z < 0.839))[..., None],
                rgb * [0.55, 0.85, 1.09] + [0.026, 0.027, 0.035],
                rgb,
            )
        rgb = np.where(
            white[..., None],
            (0.74 + flutes + 0.112 * np.sin(u * 629) + 0.07 * np.cos(z * 428))[..., None]
            * [0.96, 0.996, 1.008],
            rgb,
        )
    return np.clip(rgb, 0, 1)


def atlas(name, col):
    y, x = np.mgrid[512:1024, 0:512] / 1024
    for i, h in enumerate(both):
        col[512:, i * 512 : (i + 1) * 512] = lens_image(name, h, x + i * 0.5, y)


def assemble(c, face, h, s):
    k = c.name
    m = c.m
    q = outline(k, h)
    key = "head" if h < 0 else "tail"
    fn = lambda a, b: face(s * a, b)
    sign = -h * s
    n = V([norm_at(fn, *v, sign) for v in q])
    p = V([fn(*v) for v in q])
    c.trace(key, s, p)
    if h > 0 and c.golf:
        # Include the side return in the optical outline.
        arc = p[q[:, 0] < 0.988]
        j = np.argmax(np.linalg.norm(np.roll(arc, -1, axis=0) - arc, axis=1)) + 1
        arc = np.roll(arc, -j, axis=0)
        c.trace(
            key,
            s,
            [
                *arc,
                *[
                    c.side(s, y, z, 0.005)
                    for y, z in [
                        (3.053, 0.902),
                        (3.018, 0.901),
                        (2.985, 0.779),
                        (2.899, 0.678),
                        (3.053, 0.68),
                    ]
                ],
            ],
        )
    upper = (HEAD if h < 0 else TAIL)[k]
    for name, j in [
        ("in", 0),
        (
            "out",
            6
            if c.log and h < 0
            else 5
            if c.suv and h > 0
            else 6
            if c.golf and h > 0
            else np.argmax(V(upper)[:, 0]),
        ),
        ("high", 2 if c.suv and h < 0 else np.argmax(V(upper)[:, 1])),
    ]:
        c.mark(key + name, s, fn(*upper[j]))
    if h > 0 and c.golf:
        c.mark("tailout", s, c.side(s, 2.899, 0.678, 0.005))
        n1 = q[:, 0] > 0.993
        p[n1] -= n[n1] * 0.009
    m.grid([p - 0.032 * n, p + 0.004 * n], "dark", wrap=True)
    ribbon(m, p, n, 0.008, "black", True, 0.003)
    ribbon(m, p, n, 0.0035, "anodised", True, 0.004)
    m.select("lights_head" if h < 0 else "lights_brake")
    lo = q.min(0)
    hi = q.max(0)
    inner = lambda u, z: fn(u, z)
    sheet(
        m,
        inner,
        Polygon(q),
        np.linspace(lo[0], hi[0], 10),
        np.linspace(lo[1], hi[1], 6),
        "optical",
        sign,
        -0.012 if h < 0 else 0.001,
        lambda u, z: coords(k, h, u, z),
    )
    # Recessed, contoured reflector cups. Rim, radial facets, aperture and bulb cap.
    if h < 0:
        for i, (cx, cz, rx, rz) in enumerate(BOWLS[k]):

            def ring(r, d):
                row = []
                for t in np.arange(20) * pi / 10:
                    a, b = cx + r * rx * cos(t), cz + r * rz * sin(t)
                    row.append(fn(a, b) + norm_at(fn, a, b, sign) * d)
                return V(row)

            direction = norm_at(fn, cx, cz, sign)
            m.grid(
                [ring(1, -0.011), ring(0.986, 0.0005), ring(0.92, 0.0015), ring(0.86, -0.003)],
                "polished",
                direction,
                wrap=True,
            )
            # A separate family of alternating silvered facets around the bulb.
            # The optical response survives an environment with a uniform sky.
            a, b, d = ring(0.86, -0.003), ring(0.63, -0.006), ring(0.238, -0.0095)
            for j in range(20):
                j2 = (j + 1) % 20
                f = 0.45 + 0.34 * cos(j * pi / 5 + 0.7) + 0.17 * sin(j * 2.22)
                m.grid(
                    [[a[j], a[j2]], [b[j], b[j2]], [d[j], d[j2]]],
                    "polished" if j % 3 else "steel",
                    direction,
                    smooth=False,
                    shade=max(0.09, f),
                )
            m.grid([ring(0.32, -0.008), ring(0.24, -0.007)], "dark", direction, wrap=True)
            m.grid(
                [ring(0.24, -0.008), ring(0.18, 0.001), ring(0.122, 0.003)],
                "anodised",
                direction,
                wrap=True,
            )
            m.cap(ring(0.122, 0.003), "clear", direction)
        if c.log or c.suv:
            line = (
                [(0.715, 0.608), (0.692, 0.774)]
                if c.log
                else [(0.469, 0.82), (0.694, 0.846), (0.85, 0.881)]
            )
            edge(m, fn, dense(line, 0.028), sign, 0.0043, "polished", False, 0.0025)
        if c.golf:
            for z, r in [(0.652, 0.026), (0.581, 0.028)]:
                a = fn(0.571, z)
                n0 = norm_at(fn, 0.571, z, sign)
                m.lathe(
                    a,
                    n0,
                    [(-0.009, r), (0.002, r), (0.002, r * 0.78), (-0.006, r * 0.6)],
                    "polished",
                    12,
                    True,
                )
        # Clear outer cover follows the end curvature.
        sheet(
            m,
            fn,
            Polygon(q),
            np.linspace(lo[0], hi[0], 9),
            np.linspace(lo[1], hi[1], 4),
            "lens",
            sign,
            0.006,
        )
    else:
        if c.suv:
            n0 = norm_at(fn, 0.684, 1.013, sign)
            m.lathe(fn(0.684, 1.013), n0, [(0, 0.059), (0.006, 0.057), (0.006, 0.049)], "polished", 20)
        for v in [0.796, 0.907] if c.log else [0.934] if c.suv else [0.742, 0.843]:
            line = Polygon(q).intersection(LineString([(0, v), (1.1, v)]))
            if line.length > 0:
                edge(m, fn, dense(list(line.coords), 0.023), sign, 0.0026, "dark", False, 0.003)
    m.select()
