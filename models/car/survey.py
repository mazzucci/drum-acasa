"""Pixel survey and perspective bundle. The car axes here are X right, Y forward, Z up.
Positive azimuth is around toward the passenger door from head on.
All locations in photo pixels at the stated calibration width.
"""

import json, os
import numpy as np
from scipy.optimize import least_squares
from PIL import Image
from sources import reference

# R is the passenger side, L driver's. Coordinates for visible face, not axle pivot.
points = {}
for s, k in [(1, "R"), (-1, "L")]:
    for n, x, y, z in [
        ("F", 0.732, 1.2205, 0.289),
        ("B", 0.732, -1.2205, 0.289),
        ("lamp", 0.559, 1.986, 0.666),
        ("mark", 0.55, 1.948, 0.51),
        ("mask", 0.72, 1.93, 0.661),
        ("over", 0.356, 2.077, 0.445),
        ("bonnet", 0.632, 1.968, 0.757),
        ("corner", 0.798, 1.757, 0.445),
        ("A", 0.717, 0.746, 0.894),
        ("At", 0.627, 0.281, 1.353),
        ("D", 0.721, -0.218, 0.91),
        ("Dt", 0.634, -0.23, 1.365),
        ("C", 0.71, -1.103, 0.924),
        ("Ct", 0.632, -0.88, 1.36),
        ("glass", 0.666, 0.718, 0.954),
        ("top", 0.586, 0.347, 1.324),
        ("end", 0.666, -1.495, 0.943),
        ("roof", 0.58, -1.091, 1.317),
        ("tail", 0.59, -2.156, 0.599),
        ("boot", 0.657, -2.139, 0.742),
        ("rub", 0.413, -2.218, 0.43),
        ("return", 0.789, -2.07, 0.428),
        ("handle", 0.808, -0.084, 0.83),
        ("pull", 0.808, -0.978, 0.844),
        ("farch", 0.815, 1.22, 0.639),
        ("barch", 0.794, -1.22, 0.525),
        ("door", 0.78, 0.756, 0.31),
        ("sill", 0.776, -0.808, 0.31),
    ]:
        points[n + k] = [s * x, y, z]
points.update(
    key=[0, -2.164, 0.718],
    fuel=[0.292, -2.158, 0.531],
    hood=[0, 2.023, 0.775],
    crown=[0, -0.45, 1.435],
    snout=[0, 2.038, 0.421],
    deck=[0, -2.16, 0.77],
)
# (source, y-axis azimuth, elevation, estimated focal length in pixels, landmark clicks)
shots = {
    "quarter": (
        "1300cat-17",
        53,
        12,
        1300,
        dict(
            FR=(678, 611),
            BR=(275, 452),
            lampR=(950, 527),
            lampL=(1128, 487),
            bonnetR=(952, 493),
            markR=(952, 585),
            maskR=(911, 538),
            cornerR=(832, 619),
            overR=(1026, 611),
            overL=(1137, 559),
            AR=(584, 364),
            AtR=(519, 220),
            DR=(406, 323),
            DtR=(433, 201),
            CR=(294, 285),
            CtR=(346, 191),
            glassR=(591, 334),
            topR=(543, 213),
            topL=(755, 224),
            glassL=(845, 328),
            handleR=(423, 343),
            pullR=(298, 316),
            farchR=(648, 479),
            barchR=(257, 373),
            doorR=(567, 543),
            sillR=(311, 446),
            returnR=(189, 367),
        ),
    ),
    "blue": (
        "1300cat-19",
        -30,
        12,
        1400,
        dict(
            FL=(909, 646),
            BL=(1102, 451),
            lampR=(326, 499),
            lampL=(740, 566),
            bonnetL=(766, 528),
            bonnetR=(291, 454),
            maskL=(814, 572),
            maskR=(271, 484),
            markL=(734, 631),
            markR=(317, 555),
            overL=(627, 664),
            overR=(358, 613),
            cornerL=(846, 663),
            AL=(975, 375),
            AtL=(994, 202),
            DL=(1037, 319),
            DtL=(1028, 182),
            CL=(1103, 284),
            CtL=(1071, 172),
            glassR=(535, 304),
            topR=(619, 177),
            topL=(973, 204),
            glassL=(958, 341),
            handleL=(1056, 349),
            pullL=(1105, 315),
            farchL=(937, 510),
            barchL=(1115, 380),
            returnL=(1142, 368),
            hood=(520, 501),
        ),
    ),
    "front": (
        "look80",
        0,
        6,
        2100,
        dict(
            lampR=(311, 466),
            lampL=(958, 469),
            bonnetR=(263, 406),
            bonnetL=(1002, 411),
            maskR=(217, 463),
            maskL=(1050, 466),
            markR=(305, 548),
            markL=(958, 554),
            overR=(419, 604),
            overL=(846, 606),
            AR=(318, 313),
            AL=(950, 316),
            glassR=(356, 279),
            topR=(397, 140),
            topL=(864, 140),
            glassL=(912, 280),
            hood=(633, 408),
            contactR=(297, 752),
            contactL=(961, 749),
        ),
    ),
    "quarter_rear": (
        "look82",
        134,
        6,
        1500,
        dict(
            FR=(1131, 512),
            BR=(840, 642),
            tailL=(133, 446),
            tailR=(515, 485),
            bootL=(112, 380),
            bootR=(539, 395),
            rubL=(144, 531),
            rubR=(403, 583),
            key=(265, 394),
            fuel=(384, 492),
            returnR=(642, 591),
            roofL=(478, 183),
            roofR=(807, 156),
            endL=(348, 298),
            endR=(753, 294),
            CR=(875, 319),
            CtR=(898, 161),
            DR=(1000, 343),
            DtR=(976, 196),
            AR=(1096, 354),
            AtR=(1035, 227),
            handleR=(1034, 366),
            pullR=(908, 364),
            barchR=(869, 489),
            sillR=(933, 568),
        ),
    ),
    "rear": (
        "look33",
        166,
        26,
        1100,
        dict(
            tailL=(228, 471),
            tailR=(699, 509),
            bootL=(198, 410),
            bootR=(726, 456),
            rubL=(291, 550),
            rubR=(616, 574),
            key=(443, 450),
            fuel=(567, 512),
            returnR=(786, 554),
            roofL=(417, 124),
            roofR=(754, 139),
            endL=(321, 262),
            endR=(765, 286),
            CR=(810, 257),
            CtR=(796, 129),
            DR=(831, 221),
            pullR=(825, 286),
            handleR=(841, 225),
        ),
    ),
    "side": (
        "look224",
        -76,
        11,
        1400,
        dict(
            FL=(358, 585),
            BL=(1045, 504),
            AL=(510, 364),
            AtL=(639, 232),
            DL=(795, 343),
            DtL=(789, 205),
            CL=(1017, 319),
            CtL=(939, 204),
            glassL=(507, 328),
            glassR=(413, 296),
            topL=(613, 215),
            topR=(527, 204),
            handleL=(779, 365),
            pullL=(993, 354),
            farchL=(358, 460),
            barchL=(1050, 430),
            doorL=(504, 543),
            sillL=(953, 498),
            returnL=(1213, 441),
            maskL=(99, 465),
            bonnetL=(84, 429),
            cornerL=(155, 550),
            overL=(53, 518),
        ),
    ),
}
for key, v in points.items():
    if key not in ["FL", "FR", "BR", "BL"]:
        v[2] += (0.034 - 0.003 * v[1]) * np.clip((1.418 - v[2]) / 0.41, 0, 1)
points.update(contactR=(0.656, 1.2205, 0), contactL=(-0.656, 1.2205, 0))


def frame(p):
    a, e, r, depth, tx, ty, f = p
    z = np.array([np.cos(e) * np.sin(a), np.cos(e) * np.cos(a), np.sin(e)])
    x = np.array([-np.cos(a), np.sin(a), 0])
    y = np.cross(z, x)
    R = np.array([x * np.cos(r) + y * np.sin(r), y * np.cos(r) - x * np.sin(r), z])
    return R, np.array([0, 0, 0.716]) + R.T @ np.array([tx, ty, depth])


def project(p, P, size):
    R, c = frame(p)
    q = (np.array(P) - c) @ R.T
    return q[..., :2] / q[..., 2, None] * [-p[-1], p[-1]] + np.array(size) / 2


def solve(name, verbose=True):
    f, a, e, l, clicks = shots[name]
    path = reference(f)
    im = Image.open(path)
    size = [1280, round(1280 * im.height / im.width)]
    obs = np.array(list(clicks.values()))
    pts = np.array([points[k] for k in clicks])

    def err(p):
        return project(p, pts, size) - obs

    p = least_squares(
        lambda p: err(p).ravel(),
        [np.deg2rad(a), np.deg2rad(e), 0, 6, 0, 0, l],
        bounds=([-4, -0.35, -0.4, 2.5, -6, -6, 450], [4, 0.95, 0.4, 60, 6, 6, 9000]),
        loss="soft_l1",
        f_scale=6,
        x_scale="jac",
    ).x
    delta = err(p)
    rms = np.sqrt(np.mean(np.sum(delta**2, axis=1)))
    if verbose:
        print(name, np.round(np.r_[np.degrees(p[:3]), p[3:]], 3), "RMS %.1fpx" % rms)
        print(" ".join("%s%+d,%+d" % (k, *np.round(v)) for k, v in zip(clicks, delta)))
    R, C = frame(p)
    return dict(
        path=path,
        size=size,
        R=R.tolist(),
        eye=C.tolist(),
        f=p[-1],
        rms=rms,
        count=len(pts),
        params=p.tolist(),
        clicks=clicks,
    )


if __name__ == "__main__":
    os.makedirs("work", exist_ok=True)
    json.dump({k: solve(k) for k in shots}, open("work/cameras.json", "w"), indent=1)
