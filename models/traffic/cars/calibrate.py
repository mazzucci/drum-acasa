"""Perspective survey and inspection from the exported geometry. 960 px calibration width."""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_fill_holes, distance_transform_edt

from dimensions import dims
from optics import frame, project, solve
from picks import shots
from readglb import load


def path(name):
    return next(
        str(p / (name + ".jpg"))
        for p in map(Path, ["study", "previous/study", "refs"])
        if (p / (name + ".jpg")).is_file()
    )


@lru_cache(None)
def mesh(k):
    p = []
    f = []
    i = 0
    for name, m, xyz, faces in load(k):
        p.extend(xyz)
        f.extend(faces + i)
        i += len(xyz)
    p = np.array(p)
    p[:, 1] += dims(k).wb / 2
    return p, np.array(f)


def pix(c, p, size):
    def proj(xyz):
        return project(c, p, xyz, size)

    xyz, f = mesh(c.name)
    q = np.round(proj(xyz) * 2).astype(int)
    clip = Image.new("1", tuple(np.array(size) * 2))
    dr = ImageDraw.Draw(clip)
    for t in q[f].reshape(-1, 6).tolist():
        dr.polygon(t, 1)
    mask = binary_fill_holes(np.asarray(clip))
    return mask


def measure(mask, pts):
    q = np.array(pts).round().astype(int) * 2
    q = np.clip(q, 0, np.array(mask.shape[::-1]) - 1)
    d = distance_transform_edt(mask) - distance_transform_edt(~mask)
    return d[q[:, 1], q[:, 0]] / 2, d


def camera(key, detail=False):
    shot = shots[key]
    k = shot["car"]
    c = dims(k)
    data = json.loads(Path("work/" + k + ".json").read_text())
    photo = Image.open(path(shot["code"])).convert("RGB")
    size = [960, round(960 * photo.height / photo.width)]
    points = np.array([data["marks"][v] for v in shot["clicks"]])
    obs = np.array(list(shot["clicks"].values()))
    p = solve(c, *shot["start"], points, obs, size)
    # Lift focal-length/translation ambiguity in the shallow views using support
    # lines on the measured silhouette, plus point-to-curve distances on the lights.
    from scipy.optimize import least_squares
    from scipy.spatial import ConvexHull

    xyz = mesh(k)[0]
    hull = xyz[ConvexHull(xyz).vertices]
    boundary = np.array(shot["outline"])
    ang = np.arange(48) * np.pi / 24
    directions = np.array([np.cos(ang), np.sin(ang)])
    extent = (boundary @ directions).max(0)
    targets = []
    for tag, arr in shot["features"].items():
        targets.append((np.array(data["paths"][tag]), np.array(arr)))
    a, e, l = shot["start"]
    weight = np.array(
        [
            1.6
            if n[:-1] in ["hub", "aft"]
            else 0.68
            if n[:-1] in ["ground", "backfoot", "mirror"]
            else 0.48
            if n in ["boot", "snout", "crown"]
            else 0.78
            for n in shot["clicks"]
        ]
    )

    def fit(t):
        def screen(q):
            return project(c, t, q, size)

        terms = [
            ((screen(points) - obs) * weight[:, None]).ravel(),
            ((screen(hull) @ directions).max(0) - extent) * 0.78,
            [np.log(t[-1] / l) * 6, t[2] * 36, max(0, 0.016 - t[1]) * 180],
        ]
        for path3, target in targets:
            q = screen(path3)
            v = np.roll(q, -1, axis=0) - q
            w = target[:, None, :] - q
            frac = np.clip((w * v).sum(2) / np.maximum(1.0e-8, (v * v).sum(1)), 0, 1)
            terms.append(np.linalg.norm(w - v * frac[:, :, None], axis=2).min(1) * 0.82)
        return np.concatenate(terms)

    p = least_squares(
        fit,
        p,
        bounds=([-3.6, -0.13, -0.31, 2.65, -6, -6, 340], [3.6, 1, 0.31, 65, 6, 6, 11000]),
        loss="soft_l1",
        f_scale=8,
        x_scale="jac",
        max_nfev=80,
    ).x
    # Six rounds of point-to-contour pose refinement. Find visible boundary
    # pixels in a fresh raster of the same rigid car and back-project the
    # correspondence at the depth of its nearest projected vertex.
    from scipy.ndimage import binary_erosion
    from scipy.spatial import cKDTree

    for repeat in range(6):
        mask = pix(c, p, size)
        edge = np.argwhere(mask & ~binary_erosion(mask))[:, ::-1] / 2
        distance, idx = cKDTree(edge).query(boundary)
        matched = edge[idx]
        R, C = frame(c, p)
        q = project(c, p, xyz, size)
        _, ids = cKDTree(q).query(matched)
        depth = (C - xyz[ids]) @ R[2]
        ray = (matched - np.asarray(size) / 2) / [p[-1], -p[-1]]
        anchor = C + (ray @ R[:2] - R[2]) * depth[:, None]
        unit = (boundary - matched) / np.maximum(1e-8, distance[:, None])

        def refine(x):
            a = fit(x)
            outline = ((project(c, x, anchor, size) - boundary) * unit).sum(1)
            bound = 0.014 * c.L * x[-1] / x[3]
            features = a[-sum(len(v) for _, v in targets) :] / 0.82
            return np.r_[
                np.arcsinh(a / 8) * 8,
                outline * 0.77,
                np.maximum(abs(outline) - bound, 0) * 6,
                np.maximum(features - bound, 0) * 4,
            ]

        t = least_squares(
            refine,
            p,
            bounds=([-3.6, -0.13, -0.31, 2.65, -6, -6, 340], [3.6, 1, 0.31, 65, 6, 6, 11000]),
            x_scale="jac",
            max_nfev=25,
        ).x
        p = 0.25 * p + 0.75 * t

    def proj(a):
        return project(c, p, a, size)

    residual = proj(points) - obs
    R, C = frame(c, p)
    nominal = c.L * p[-1] / p[3]
    rms = np.mean(np.sum(residual**2, axis=1)) ** 0.5
    if detail:
        print(" ".join("%s%+d,%+d" % (n, *np.rint(d)) for n, d in zip(shot["clicks"], residual)))
    im = photo.resize(size)
    mask = pix(c, p, size)
    dist, d = measure(mask, shot["outline"])
    im.paste((0, 255, 180), (0, 0, *size), Image.fromarray(np.uint8((abs(d) <= 1) * 255)).resize(size))
    dr = ImageDraw.Draw(im)
    score = {}
    for tag, marks in shot["features"].items():
        q = proj(data["paths"][tag])
        a, b = q, np.roll(q, -1, axis=0)
        v = b - a
        w = np.array(marks)[:, None, :] - a
        f = np.clip((w * v).sum(2) / np.maximum(1.0e-8, (v * v).sum(1)), 0, 1)
        ds = np.linalg.norm(w - v * f[:, :, None], axis=2).min(1)
        score[tag] = ds.tolist()
        dr.line([tuple(e) for e in list(q) + [q[0]]], fill="#00ffff", width=2)
        for x, y in marks:
            dr.ellipse((x - 2, y - 2, x + 2, y + 2), fill="#ff8a00")
    im.save("work/" + key + ".jpg", quality=93)
    print(
        key,
        np.round([np.degrees(p[0]), np.degrees(p[1]), p[3], p[-1], nominal, rms], 2),
        "outline %",
        np.round(np.percentile(abs(dist), [50, 95, 100]) * 100 / nominal, 2),
        "miss",
        [(x, round(v)) for x, v in zip(shot["outline"], dist) if abs(v) > 0.02 * nominal],
        "features",
        [(q, round(np.mean(a), 1), round(np.max(a), 1)) for q, a in score.items()],
    )
    return dict(
        size=size,
        R=R.tolist(),
        C=C.tolist(),
        f=p[-1],
        params=p.tolist(),
        nominal=nominal,
        rms=rms,
        outline=dist.tolist(),
        features=score,
    )


if __name__ == "__main__":
    import sys

    Path("cameras.json").write_text(
        json.dumps({k: camera(k, "-v" in sys.argv) for k in shots}, indent=1)
    )
