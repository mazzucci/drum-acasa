import ctypes as ct
from pathlib import Path

import numpy as np


def bake(m):
    shader = ct.CDLL(str(Path("renders/visibility.so").absolute())).bake
    shader.argtypes = [ct.c_int, ct.c_int] + [ct.c_void_p] * 4
    shader.restype = None
    arr = [
        part
        for (node, k), parts in m.parts.items()
        if k not in ["glass", "cover", "optic"]
        for part in parts
    ]
    P, N, uv, col, F = zip(*arr)
    p = np.ascontiguousarray(np.concatenate(P), np.float64)
    n = np.ascontiguousarray(np.concatenate(N), np.float64)
    f = np.ascontiguousarray(
        np.concatenate([i + off for i, off in zip(F, np.cumsum([0] + list(map(len, P))))]), np.int32
    )
    ao = np.zeros(len(p))
    shader(len(p), len(f), p.ctypes.data, n.ctypes.data, f.ctypes.data, ao.ctypes.data)
    a = 0
    for c in col:
        c *= ao[a : a + len(c), None]
        a += len(c)
