"""Coachwork stations. Local longitudinal dimensions allow for swept ends.
X right, positive Y towards engine, Z up. All the skins share design edges."""

from math import pi, sin
from functools import lru_cache
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from shapely import Polygon, LineString, box as rect, constrained_delaunay_triangles
from mesh import V, X, Y, Z, unit, node, grid, add, face, tube, cyl

P, B, C, D, S, T, W = "paint", "seal", "brightwork", "cavity", "alloy", "tyre", "window"
both = (-1, 1)
ax = 1.2205
F, R = 1.96, -2.14
A, K = 0.746, -1.515


def step(a, b, x):
    t = max(0, min(1, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def spline(q, mono=False):
    c = (PchipInterpolator if mono else CubicSpline)(*np.array(q).T)

    @lru_cache(None)
    def val(x):
        return float(c(x))

    return val


# Exchange tangent and curvature across stations, keeping the large panels quiet.
width = spline(
    [
        (-2.14, 0.753),
        (-2.05, 0.768),
        (-1.74, 0.789),
        (-1.24, 0.801),
        (-0.73, 0.810),
        (0, 0.815),
        (0.7, 0.81794),
        (1.21, 0.8111),
        (1.68, 0.797),
        (1.91, 0.773),
        (1.96, 0.76),
    ]
)
waist = spline(
    [
        (-2.14, 0.616),
        (-1.83, 0.657),
        (-1.42, 0.711),
        (-1.14, 0.716),
        (-0.72, 0.698),
        (0.07, 0.692),
        (0.9, 0.692),
        (1.5, 0.686),
        (1.96, 0.679),
    ]
)
belt = spline(
    [
        (-2.14, 0.75),
        (-1.88, 0.827),
        (-1.61, 0.902),
        (-1.515, 0.921),
        (-1.27, 0.935),
        (-0.94, 0.924),
        (-0.43, 0.91),
        (0.25, 0.9),
        (0.746, 0.892),
        (1.06, 0.876),
        (1.55, 0.83),
        (1.91, 0.776),
        (1.96, 0.761),
    ]
)
edge = spline(
    [
        (-2.14, 0.669),
        (-1.75, 0.685),
        (-1.515, 0.707),
        (-1.17, 0.714),
        (-0.45, 0.721),
        (0.24, 0.724),
        (0.746, 0.717),
        (1.08, 0.701),
        (1.72, 0.674),
        (1.96, 0.65),
    ]
)
rocker = spline(
    [
        (-2.14, 0.395),
        (-2.02, 0.317),
        (-1.73, 0.266),
        (-1.57, 0.249),
        (-0.77, 0.237),
        (0.85, 0.225),
        (1.58, 0.251),
        (1.72, 0.285),
        (1.86, 0.337),
        (1.96, 0.384),
    ],
    True,
)


def front(x, z):
    return 2.007 + 0.216 * (z - 0.67) - 0.142 * x * x - 0.066 * (abs(x) / 0.76) ** 32


def rear(x, z):
    return -2.155 - 0.105 * (z - 0.63) + 0.057 * x * x + 0.047 * (abs(x) / 0.753) ** 34


def place(x, y, z):
    sy = step(1.39, F, y)
    ry = step(-1.71, R, y)
    # A normalised end radius keeps successive plan sections from folding
    # where the wing is wider than the grille.
    if sy:
        y += sy * (front(x, z) - F + 0.066 * ((abs(x) / 0.76) ** 32 - (abs(x) / width(y)) ** 32))
    elif ry:
        y += ry * (rear(x, z) - R - 0.047 * ((abs(x) / 0.753) ** 34 - (abs(x) / width(y)) ** 34))
    return V([x, y, z])


def skinx(y, z):
    v = waist(y) - z
    return (
        width(y)
        - 0.015 * v
        - 0.104 * v * v
        - 0.72 * max(0, 0.485 - z) ** 2
        - 0.24 * max(0, 0.38 - z) ** 2
    )


# v<0 in metres under the crease. 0..0.20 is the shoulder's Bezier parameter.
def flank(y, v, s=1):
    h = waist(y)
    if v <= 0:
        z = h + v
        return place(s * skinx(y, z), y, z)
    t = v * 5
    f = 1 - t
    w = width(y)
    e = edge(y)
    b = belt(y)
    # A small top roll opens out into broad wings ahead of the scuttle.
    hood = step(0.70, 1.32, y)
    trunk = step(-1.25, -1.7, y)
    q = 0.22 + 0.46 * hood + 0.21 * trunk
    x = w - (w - e) * (3 * f * f * t * 0.162 + 3 * f * t * t * (1 - q) + t**3)
    z = h + (b - h) * (
        3 * f * f * t * 0.355 + 3 * f * t * t * (0.85 + 0.113 * hood + 0.072 * trunk) + t**3
    )
    return place(s * x, y, z)


def outward(fn, u, v, s):
    p = fn(u + 0.00001, v) - fn(u - 0.00001, v)
    q = fn(u, v + 0.00001) - fn(u, v - 0.00001)
    return s * unit(np.cross(p, q))


def split_rim(yz):
    return [(y, z - waist(y)) for y, z in yz]


def sample(seq, n=3):
    a = np.array(seq)
    d = np.r_[0, np.linalg.norm(np.diff(a, axis=0), axis=1).cumsum()]
    return CubicSpline(d, a)(np.linspace(0, d[-1], n * (len(d) - 1) + 1))


def arch(front_axle):
    if front_axle:
        yz = [
            (0.842, 0.229),
            (0.847, 0.335),
            (0.866, 0.42),
            (0.923, 0.518),
            (1.009, 0.590),
            (1.115, 0.629),
            (1.217, 0.639),
            (1.327, 0.624),
            (1.428, 0.574),
            (1.51, 0.488),
            (1.567, 0.373),
            (1.599, 0.254),
        ]
    else:
        yz = [
            (-1.601, 0.251),
            (-1.582, 0.34),
            (-1.533, 0.411),
            (-1.45, 0.466),
            (-1.321, 0.511),
            (-1.219, 0.528),
            (-1.112, 0.531),
            (-1.013, 0.517),
            (-0.931, 0.475),
            (-0.881, 0.418),
            (-0.845, 0.331),
            (-0.833, 0.238),
        ]
    pts = sample(yz, 4)
    angles = np.gradient(pts, axis=0)
    n = np.column_stack([-angles[:, 1], angles[:, 0]])
    return pts, n / np.linalg.norm(n, axis=1)[:, None]


def doorcuts():
    return [
        split_rim(sample([(0.753, 0.311), (0.761, 0.465), (0.76, 0.65), (0.757, waist(0.757))], 4))
        + [(0.752, 0.057), (0.74, 0.116), (0.738, 0.16), (0.746, 0.2)],
        split_rim(
            sample([(-0.193, 0.307), (-0.187, 0.448), (-0.189, 0.60), (-0.20, waist(-0.20))], 4)
        )
        + [(-0.205, 0.056), (-0.215, 0.157), (-0.218, 0.20)],
        split_rim(
            sample(
                [
                    (-0.796, 0.303),
                    (-0.808, 0.373),
                    (-0.847, 0.444),
                    (-0.933, 0.515),
                    (-1.046, 0.559),
                    (-1.069, 0.57),
                    (-1.084, 0.623),
                    (-1.103, waist(-1.103)),
                ],
                3,
            )
        )
        + [(-1.116, 0.064), (-1.119, 0.109), (-1.111, 0.159), (-1.095, 0.2)],
        split_rim([(y, 0.307 - 0.006 * y) for y in np.linspace(-0.796, 0.753, 24)]),
    ]


def arches(s):
    outline = [(R, rocker(R))]
    for fr in [False, True]:
        arc, n = arch(fr)
        for y in np.linspace(outline[-1][0], (arc + 0.032 * n)[0, 0], 12)[1:-1]:
            outline.append((y, rocker(y)))

        def lip(w, dh):
            return [place(s * (skinx(y, z) + dh), y, z) for y, z in arc + w * n]

        outline.extend(arc + 0.032 * n)
        # Swaged flat, radius, folded return and black inner arch.
        grid(
            P,
            [
                lip(w, d)
                for w, d in [
                    (0.032, 0),
                    (0.028, 0.0006),
                    (0.024, 0.0026),
                    (0.007, 0.006),
                    (0.003, 0.0057),
                    (0, 0.003),
                    (-0.001, -0.001),
                    (0.002, -0.018),
                ]
            ],
            flip=s > 0,
        )
        inn = V(lip(0.002, -0.018))
        far = inn.copy()
        far[:, 0] = s * 0.512
        if not fr:
            far[:, 2] += 0.124 * np.sin(np.linspace(0, pi, len(far)))
        mid = inn.copy()
        mid[:, 0] = s * 0.742
        mid[:, 2] += (0.04 if fr else 0.124) * np.sin(np.linspace(0, pi, len(far)))
        grid(D, [inn, mid, far])
        face(D, [V([s * 0.512, ax if fr else -ax, 0.228]), *far])
    outline.extend((y, rocker(y)) for y in np.linspace(outline[-1][0], F, 12)[1:])
    return outline


def tri_patch(poly, fn, normal, m):
    if poly.is_empty:
        return
    ts = constrained_delaunay_triangles(poly)
    uvs = np.array([list(t.exterior.coords)[:3] for t in ts.geoms])
    if not len(uvs):
        return
    pts, ids = np.unique(uvs.reshape(-1, 2), axis=0, return_inverse=True)
    v = V([fn(u, w) for u, w in pts])
    n = V([normal(u, w) for u, w in pts])
    t = ids.reshape(-1, 3)
    c = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    b = (c * n[t[:, 0]]).sum(1) < 0
    t[b] = t[b][:, ::-1]
    add(m, v, t, n)


def side(s):
    node("body")
    base = arches(s)
    outline = split_rim(base) + [(F, 0.2), (R, 0.2)]
    cuts = doorcuts()
    skin = Polygon(outline)
    for pts in cuts:
        skin = skin.difference(LineString(pts).buffer(0.0031, quad_segs=2, cap_style=3))

    def fn(y, v):
        return flank(y, v, s)

    @lru_cache(None)
    def norm(y, v):
        return outward(fn, y, v, s)

    # Form narrow strips at the fold. Triangulate only after intersecting with
    # the wheel openings and the four door gaps in developed coordinates.
    ys = np.unique(
        np.r_[np.linspace(R, -1.92, 7), np.linspace(-1.92, 1.64, 44), np.linspace(1.64, F, 10), K, A]
    )
    vs = [
        -0.55,
        -0.472,
        -0.45,
        -0.425,
        -0.395,
        -0.36,
        -0.32,
        -0.265,
        -0.2,
        -0.12,
        -0.052,
        -0.009,
        -0.002,
        0,
        0.003,
        0.012,
        0.046,
        0.082,
        0.118,
        0.148,
        0.17,
        0.189,
        0.2,
    ]
    for a, b in zip(ys, ys[1:]):
        strip = skin.intersection(rect(a, -0.6, b, 0.21))
        for v, w in zip(vs, vs[1:]):
            tri_patch(strip.intersection(rect(a, v, b, w)), fn, norm, P)
    for cut in cuts:
        # Sample at the crease too, to keep the return depth even.
        uv = np.array(
            [
                q
                for a, b in zip(cut, cut[1:])
                for q in np.linspace(
                    a, b, max(2, int(np.linalg.norm(V(a) - b) / 0.013) + 1), endpoint=False
                )
            ]
            + [cut[-1]]
        )
        path = V([fn(*q) for q in uv])
        normals = V([norm(*q) for q in uv])
        tan = np.gradient(path, axis=0)
        offset = V([unit(np.cross(i, j)) for i, j in zip(tan, normals)])

        def row(w, d):
            return path + offset * w + normals * d

        for j in both:
            grid(
                P,
                [row(j * 0.0041, 0.00026), row(j * 0.0025, -0.00068), row(j * 0.00222, -0.0046)],
                flip=j > 0,
            )
        grid(D, [row(-0.00285, -0.0038), row(0.00285, -0.0038)])
        grid(B, [row(-0.00217, -0.00047), row(0.00217, -0.00047)])
    # Rocker pinch weld, sill bead, and the lower returns of both valances
    for y0, y1 in [(R, -1.59), (-0.84, 0.851), (1.588, F)]:
        ys = np.linspace(y0, y1, 24)
        ln = V([fn(y, rocker(y) - waist(y)) for y in ys])
        grid(
            P,
            [
                ln,
                ln - s * 0.018 * X - 0.013 * Z,
                ln - s * 0.072 * X - 0.024 * Z,
                ln - s * 0.225 * X - 0.024 * Z,
            ],
            flip=s > 0,
        )
    ys = np.linspace(-0.796, 0.757, 25)
    path = V([fn(y, 0.286 - 0.006 * y - waist(y)) for y in ys])
    node("chrome")
    tube(B, path, 0.009, 7)
    tube(C, path + s * 0.009 * X, 0.008, 7)
    node("body")


# Roof and glass are referenced to common rails. Both screens have considerable
# sweep in plan, with a crowned header rolled under at each side.
Af, Kr = 0.307, -1.111


def rail(y, v, s=1):
    w = (1 - v) * edge(y) + v * (0.637 - 0.013 * ((y + 0.405) / 0.75) ** 2) + 0.008 * sin(pi * v)
    top = 1.3848 - 0.042 * ((y + 0.406) / 0.72) ** 2 - 0.010 * ((y + 0.406) / 0.72) ** 6
    return V([s * w, y, belt(y) + (top - belt(y)) * v])


def endpoints(h, v):
    return A + (Af - A) * v if h == 1 else K + (Kr - K) * v


def screen(h, u, v):
    p = rail(endpoints(h, v), v)
    c = 1 - u * u
    bow = 0.096 - 0.024 * v if h > 0 else 0.057 - 0.013 * v
    return (
        p * V([u, 1, 1])
        + V([0, h * bow * c, ((0.031 if h > 0 else 0.024) + 0.008 * v) * c])
        + V([0, h * 0.01, 0.008]) * sin(pi * v)
    )


def deck(h, u, t):
    # u relative to edge. t from screen base to leading/trailing edge
    y0, y1 = (A, F) if h > 0 else (K, R)
    y = y0 + t * (y1 - y0)
    c = 1 - u * u
    x = edge(y) * u
    if h > 0:
        z = belt(y) + (0.031 - 0.012 * t) * c
        z += 0.0063 * (1 - step(0.067, 0.089, abs(x))) * step(0.233, 0.271, t) * step(0.964, 0.937, t)
        z -= 0.0045 * step(0.98, 1, t)
        bow = 0.096 * c * (1 - t)
    else:
        z = belt(y) + (0.024 - 0.010 * t) * c - 0.024 * sin(pi * t) * c - 0.010 * step(0.93, 1, t)
        z += 0.007 * step(0.81, 0.91, abs(u)) * (1 - step(0.92, 0.999, abs(u))) * sin(pi * t)
        bow = -0.057 * c * (1 - t)
    return place(x, y, z) + Y * bow


def hood(h):
    node("body")
    us = np.array(
        [
            0,
            0.092,
            0.103,
            0.111,
            0.118,
            0.127,
            0.141,
            0.19,
            0.31,
            0.44,
            0.59,
            0.74,
            0.824,
            0.889,
            0.92,
            0.955,
            0.982,
            1.0,
        ]
    )
    us = np.r_[-us[:0:-1], us]
    ts = np.unique(
        np.r_[
            np.linspace(0, 1, 19),
            0.175,
            0.205,
            0.231,
            0.245,
            0.26,
            0.272,
            0.93,
            0.945,
            0.957,
            0.965,
            0.98,
            0.992,
        ]
    )

    # Strip over the gap is replaced with two recessed chamfers and a dark base.
    def path(u, t, d=0):
        return deck(h, u, t) + Z * d

    t0 = 0.167 if h > 0 else 0.015

    def part(u, t):
        if abs(u) > 0.9:
            if h > 0:
                return u * (1 - (0.08 - 0.052 * t))
            return u * 0.981
        k = 0.92 + 0.052 * t if h > 0 else 0.981
        return u * k

    grid(P, [[path(u, t) for u in us] for t in [0, t0 - 0.002]], flip=h < 0)
    ts = np.r_[t0 + 0.002, ts[ts > t0 + 0.002]]
    grid(P, [[path(part(u, t), t) for u in us] for t in ts], flip=h < 0)
    grid(D, [[path(u, t, -0.003) for u in us] for t in [t0 - 0.005, t0 + 0.006]], flip=h < 0)
    for a in both:
        grid(
            P,
            [[path(u, t0 + a * 0.002) for u in us], [path(u, t0 + a * 0.00175, -0.0035) for u in us]],
            flip=a * h < 0,
        )
    for s in both:

        def r(d=0, z=0):
            return [path(part(s, t) + s * d, t, z) for t in ts]

        grid(P, [r(0.0077), [path(s, t) for t in ts]], flip=s * h > 0)
        grid(P, [r(), r(0.001, -0.004)], flip=s * h > 0)
        grid(P, [r(0.0077), r(0.0056, -0.004)], flip=s * h < 0)
        grid(D, [r(0.0001, -0.0004), r(0.00735, -0.0004)], flip=s * h > 0)
    for s in both:
        pts = [path(part(s, t) + s * 0.0036, t, 0.0002) for t in ts]
        tube(B, pts, 0.00182, 5)
    if h > 0:
        for s in both:
            for u in np.linspace(0.024, 0.581, 27):
                a, b = path(s * u, 0.052), path(s * u, 0.106)
                tube(D, [a + Z * 0.0015, b + Z * 0.0015], 0.0042, 5)
            p = path(s * 0.468, 0.127)
            cyl(C, p, p + 0.007 * Z, 0.009, 8, 0.004)


def roof(u, t):
    y = Kr + t * (Af - Kr)
    a = rail(y, 1)
    w = 1 - u * u
    z = (
        a[2]
        + w * (0.032 + 0.007 * t)
        + (0.017 - 0.002 * sin(pi * t)) * (1 - u**12) * sin(pi * t) ** 0.55
    )
    z += 0.018 * (abs(u) ** 1.8 - abs(u) ** 10) * sin(pi * t) ** 0.6
    return V([u * a[0], y + (0.072 * t - 0.044 * (1 - t)) * w, z])


def loop_rounded(p, r, n=5):
    # Quadratic corner fillets, then subdivide long tangents
    result = []
    for i, b in enumerate(p):
        b = V(b)
        a = V(p[i - 1])
        c = V(p[(i + 1) % len(p)])
        rad = r if np.isscalar(r) else r[i]
        a = b + unit(a - b) * rad
        c = b + unit(c - b) * rad
        result.extend(
            (1 - t) ** 2 * a + 2 * (1 - t) * t * b + t * t * c for t in np.linspace(0, 1, n + 1)
        )
    return densify(result, 0.105)


def densify(loop, dist):
    out = []
    for i, p in enumerate(loop):
        q = loop[(i + 1) % len(loop)]
        out.extend(
            np.linspace(p, q, max(1, int(np.ceil(np.linalg.norm(q - p) / dist))), endpoint=False)
        )
    return V(out)


def punched(outer, holes, fn, sgn, xs, ys):
    """Triangulate a subdivided trimmed sheet and its inset lights separately."""
    frame = Polygon(outer, [list(h) for h in holes])

    def norm(u, v):
        return outward(fn, u, v, sgn)

    def build(poly, m, d):
        for a, b in zip(xs, xs[1:]):
            strip = poly.intersection(rect(a, -2, b, 2))
            if strip.is_empty:
                continue
            for v, w in zip(ys, ys[1:]):
                tri_patch(
                    strip.intersection(rect(a, v, b, w)),
                    lambda u, v: fn(u, v) + norm(u, v) * d,
                    norm,
                    m,
                )

    node("body")
    build(frame, P, 0)
    for hole in holes:
        node("glass")
        build(Polygon(hole), W, -0.007)
        p = V([fn(*q) for q in hole])
        n = V([norm(*q) for q in hole])
        node("body")
        grid(B, [p + 0.001 * n, p - 0.018 * n], True)
        tube(B, p - 0.001 * n, 0.013 if len(hole) > 48 else 0.0092, 6, True)
        node("chrome")
        tube(C, p + 0.008 * n, 0.0037, 5, True)
    node("body")


def greenhouse():
    node("body")
    us = np.array([0, 0.16, 0.32, 0.48, 0.64, 0.74, 0.82, 0.888, 0.94, 0.975, 0.993, 1])
    ts = np.r_[
        0,
        0.006,
        0.017,
        0.038,
        0.075,
        0.125,
        np.linspace(0.18, 0.82, 12),
        0.875,
        0.925,
        0.962,
        0.983,
        0.994,
        1,
    ]
    grid(P, [[roof(u, t) for u in np.r_[-us[:0:-1], us]] for t in ts])
    for h in both:
        pane = loop_rounded(
            [(-0.657, 0.070), (0.657, 0.070), (0.647, 0.567), (-0.647, 0.567)],
            [0.066, 0.066, 0.099, 0.099],
            7,
        )
        if h < 0:
            pane[:, 1] = pane[:, 1] * 1.08 - 0.051
        punched(
            [(-0.69, 0), (0.69, 0), (0.69, 0.60), (-0.69, 0.60)],
            [pane],
            lambda u, v: screen(h, u / 0.69, v / 0.6),
            -h,
            np.linspace(-0.69, 0.69, 25),
            np.linspace(0, 0.6, 9),
        )
    for s in both:
        outline = [(K, 0), (A, 0), (Af, 0.5), (Kr, 0.5)]
        # Two main lights and the little fixed triangle at the rear.
        frontwin = loop_rounded(
            [
                (-0.176, 0.022),
                (0.678, 0.022),
                (0.309, 0.404),
                (0.210, 0.444),
                (0.062, 0.459),
                (-0.184, 0.462),
            ],
            [0.015, 0.034, 0.032, 0.037, 0.034, 0.044],
            4,
        )
        backwin = loop_rounded(
            [
                (-0.961, 0.023),
                (-0.258, 0.023),
                (-0.265, 0.463),
                (-0.817, 0.46),
                (-0.886, 0.451),
                (-0.956, 0.313),
            ],
            [0.011, 0.011, 0.045, 0.023, 0.021, 0.018],
            4,
        )
        quarter = loop_rounded(
            [(-1.074, 0.033), (-0.976, 0.023), (-0.973, 0.278)], [0.018, 0.009, 0.006], 3
        )

        def fn(y, z):
            return rail(y, z * 2, s)

        punched(
            outline,
            [frontwin, backwin, quarter],
            fn,
            s,
            np.linspace(K, A, 24),
            np.linspace(0, 0.5, 8),
        )
        node("chrome")
        for y0, y1 in [(-0.218, -0.226), (-1.095, -0.889)]:
            tube(
                B,
                [
                    rail(y0 * (1 - v) + y1 * v, v, s) + s * X * 0.001
                    for v in np.linspace(0, 0.986, 10)
                ],
                0.0031,
                5,
            )
        pts = [rail(endpoints(1, v), v, s) for v in np.linspace(0, 0.876, 9)]
        pts += [
            rail(y, v, s) for y, v in [(0.338, 0.922), (0.313, 0.953), (0.284, 0.976), (0.235, 0.992)]
        ]
        pts += [rail(y, 1, s) for y in np.linspace(0.185, -0.986, 21)]
        pts += [rail(y, v, s) for y, v in [(-1.028, 0.998), (-1.075, 0.99), (-1.105, 0.978)]]
        tube(B, V(pts) + s * 0.003 * X, 0.0095, 6)
        tube(C, V(pts) + s * 0.010 * X + 0.002 * Z, 0.0067, 6)

        # The sail outlet on the early shell is a long black slot with cross vanes.
        def vent(t, dy=0, d=0.002):
            return rail(-1.21 + 0.245 * t + dy, 0.13 + 0.724 * t, s) + s * d * X

        ts = np.linspace(0, 1, 9)
        grid(D, [[vent(t, u) for u in [-0.017, 0.017]] for t in ts], flip=s < 0)
        for j in both:
            tube(S, [vent(t, j * 0.019, 0.003) for t in ts], 0.00265, 5)
        for t in np.linspace(0, 1, 5):
            tube(S, [vent(t, v, 0.005) for v in [-0.018, 0.018]], 0.003, 5)
        node("body")
    # Pantograph arms, pivot bosses and curved blades on the outside of the screen.
    node("chrome")
    for u in [-0.5, 0.298]:

        def sw(x, v, d):
            return screen(1, x, v) + V([0, 0.77, 0.64]) * d

        a = sw(u, 0.047, 0.012)
        cyl(S, a - 0.019 * Z, a + 0.014 * Z, 0.015, 10)
        tube(
            S, [a, a + 0.016 * Z, sw(u + 0.126, 0.161, 0.032), sw(u + 0.334, 0.166, 0.029)], 0.0061, 6
        )
        for m, r, d in [(B, 0.006, 0.011), (S, 0.004, 0.02)]:
            tube(
                m,
                [
                    sw(u + t, 0.127 + 0.093 * t, d + 0.005 * sin(4 * t))
                    for t in np.linspace(0.011, 0.65, 11)
                ],
                r,
                5,
            )
    node("body")
