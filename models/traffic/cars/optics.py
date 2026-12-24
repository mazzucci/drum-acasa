"""Pinhole camera coordinates and robust seven-parameter pose estimate."""

import numpy as np
from scipy.optimize import least_squares


def frame(c, p):
    a, e, r, d, tx, ty, f = p
    eye = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
    h = np.array([np.cos(a), np.sin(a), 0])
    v = np.cross(eye, h)
    R = np.stack([h * np.cos(r) + v * np.sin(r), v * np.cos(r) - h * np.sin(r), eye])
    C = np.array([0, c.wb / 2, c.H / 2]) + R.T @ np.array([tx, ty, d])
    return R, C


def project(c, p, xyz, size):
    R, C = frame(c, p)
    q = (np.asarray(xyz) - C) @ R.T
    return q[..., :2] / q[..., 2, None] * [-p[-1], p[-1]] + np.asarray(size) / 2


def solve(c, a, e, l, points, obs, size, prior=0.42):
    def err(p):
        return np.r_[
            (project(c, p, points, size) - obs).flatten(), 3 * np.log(p[-1] / l) / prior, p[2] * 23
        ]

    d0 = l * c.L / size[0]
    start = [np.deg2rad(a), np.deg2rad(e), 0, max(3.5, d0), 0, 0, l]
    return least_squares(
        err,
        start,
        bounds=([-3.6, -0.25, -0.36, 2.65, -6, -6, 340], [3.6, 1, 0.36, 65, 6, 6, 11000]),
        loss="soft_l1",
        f_scale=5,
        x_scale="jac",
    ).x


def unproject(c, p, pixels, axis, x, size):
    R, C = frame(c, p)
    rays = ((np.atleast_2d(pixels) - np.array(size) / 2) / [p[-1], -p[-1]]) @ R[:2] - R[2]
    return C + rays * ((x - C[axis]) / rays[:, axis])[:, None]
