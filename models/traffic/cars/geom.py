"""Develop and trim curved sheets in metres. Keep analytic surface normals at cut edges."""

from functools import lru_cache

import numpy as np
from scipy.interpolate import PchipInterpolator
from shapely import box, constrained_delaunay_triangles

from meshlib import V, unit

X, Y, Z = np.eye(3)
both = (-1, 1)


def smooth(a, b, u):
    f = max(0, min(1, (u - a) / (b - a)))
    return f * f * (3 - 2 * f)


def curve(knots):
    g = PchipInterpolator(*np.asarray(knots).T)

    @lru_cache(None)
    def at(t):
        return float(g(t))

    return at


def loop(keys, rad=0.025, n=3, span=0.125):
    """Trim each adjacent tangent by a measured distance, then round the corner."""
    a = V(keys, float)
    seq = []
    for i, (p, q, r) in enumerate(zip(np.roll(a, 1, 0), a, np.roll(a, -1, 0))):
        d = rad if np.isscalar(rad) else rad[i]
        t = q + unit(p - q) * min(0.48 * np.linalg.norm(p - q), d)
        u = q + unit(r - q) * min(0.48 * np.linalg.norm(q - r), d)
        seq.extend(
            (1 - f) ** 2 * t + 2 * f * (1 - f) * q + f * f * u for f in np.linspace(0, 1, n if d else 1)
        )
    return dense(seq, span, True)


def dense(seq, span, closed=False):
    p = []
    for a, b in zip(seq, list(seq[1:]) + ([seq[0]] if closed else [])):
        n = max(1, int(np.ceil(np.linalg.norm(V(a) - b) / span)))
        p.extend(np.linspace(a, b, n, endpoint=False))
    if not closed:
        p.append(seq[-1])
    return V(p)


def sheet(m, fn, poly, xs, ys, material, normal, shift=0, uvfn=None):
    """Split on curvature stations before constrained triangulation of the openings."""
    if poly.is_empty:
        return
    ts = []
    for a, b in zip(xs, xs[1:]):
        strip = poly.intersection(box(a, -6, b, 6))
        if strip.is_empty:
            continue
        for v, w in zip(ys, ys[1:]):
            piece = strip.intersection(box(-6, v, 6, w))
            if piece.area < 1.0e-10:
                continue
            for t in constrained_delaunay_triangles(piece).geoms:
                ts.append(list(t.exterior.coords)[:3])
    if not ts:
        return
    pts, ids = np.unique(np.round(np.array(ts).reshape(-1, 2), 7), axis=0, return_inverse=True)
    f = ids.reshape(-1, 3)
    P = V([fn(x, y) for x, y in pts])
    dp = V([fn(x + 0.00005, y) - fn(x - 0.00005, y) for x, y in pts])
    dq = V([fn(x, y + 0.00005) - fn(x, y - 0.00005) for x, y in pts])
    N = np.cross(dp, dq) * normal
    N /= np.maximum(1e-10, np.linalg.norm(N, axis=1)[:, None])
    P += N * shift
    t = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
    flip = (t * N[f[:, 0]]).sum(axis=1) < 0
    f[flip] = f[flip][:, ::-1]
    uv = None if uvfn is None else V([uvfn(*v) for v in pts])
    m.add(P, f, material, uv=uv, normals=N)


def ribbon(m, path, out, w, c="dark", looped=False, thick=0.0008):
    path = V(path)
    tang = np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0)
    if not looped:
        tang[0] = path[1] - path[0]
        tang[-1] = path[-1] - path[-2]
    u = np.cross(tang, out)
    u /= np.maximum(1e-10, np.linalg.norm(u, axis=1)[:, None])
    p = path + V(out) * thick
    m.grid([p - u * w, p + u * w], c, np.mean(np.broadcast_to(out, p.shape), 0), wrap=looped)


def norm_at(fn, u, v, sgn):
    return unit(np.cross(fn(u + 1e-5, v) - fn(u - 1e-5, v), fn(u, v + 1e-5) - fn(u, v - 1e-5))) * sgn


def edge(m, fn, q, sgn, r=0.003, c="dark", closed=False, d=0.001):
    p = V([fn(*v) for v in q])
    n = V([norm_at(fn, *v, sgn) for v in q])
    ribbon(m, p, n, r, c, closed, d)


def ruled(m, fn, us, vs, c, normal):
    m.grid([[fn(u, v) for u in us] for v in vs], c, normal)
