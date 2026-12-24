"""Small indexed glTF loft modeller. Coordinates across, aft of front axle, up."""

import io
import json
import random
import struct
from collections import defaultdict
from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

V = np.asarray


def unit(x):
    return x / max(1.0e-10, np.linalg.norm(x))


def lerp(a, b, t):
    return V(a) * (1 - t) + V(b) * t


def sample(points, s):
    k = [p[0] for p in points]
    return np.interp(s, k, [p[1] for p in points])


def lin(hex):
    if not isinstance(hex, str):
        return V(hex)
    x = V(list(bytes.fromhex(hex)), float) / 255
    return np.where(x < 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def surface_tex(name):
    # One atlas. Upper half is road film and tiny flecks, lower half is specific to cargo.
    rng = np.random.default_rng(43)
    y, x = np.mgrid[0:1024, 0:1024]

    def noise(s, t=None):
        f = gaussian_filter(rng.normal(size=x.shape), (s, t or s), mode="wrap")
        return f / f.std()

    n = noise(2) + 0.65 * noise(12) + 0.3 * noise(25, 2)
    film = np.clip((y / 512) ** 3 * (0.70 + n * 0.23 + rng.normal(size=x.shape) * 0.26), 0, 1.3)
    col = (0.985 + 0.007 * n + 0.009 * noise(0.45))[..., None] - film[..., None] * [0.20, 0.235, 0.275]
    if name == "logs":
        bark = 0.71 + 0.105 * noise(1, 14) + 0.123 * noise(4, 44) + 0.09 * noise(0.4, 2) + 0.045 * n
        col[512:] = bark[512:, :, None] * [1, 0.95, 0.86]
    elif name == "cart":
        h = Image.new("RGB", (1024, 512), (122, 91, 46))
        d = ImageDraw.Draw(h)
        r = random.Random(68)
        for j in range(44000):
            a, b = r.randrange(-100, 1100), r.randrange(-60, 580)
            ang = r.uniform(-pi, pi)
            l = r.randrange(10, 72)
            f = r.uniform(0.42, 1.12)
            d.line(
                (a, b, a + cos(ang) * l, b + sin(ang) * l),
                fill=tuple(int(c * f) for c in (222, 188, 105)),
                width=r.choice([1, 1, 2]),
            )
        col[512:] = V(h) / 255 * (0.93 + noise(10)[512:, :, None] * 0.13)
    elif name == "truck":
        xx = x / 1024 * 2 * pi
        yy = (y - 512) / 512
        p = xx * 8 + 0.6 * np.sin(xx * 4 + yy * 6) + noise(38, 6) * 0.25
        f = (
            0.934
            + 0.009 * n
            + 0.01 * noise(20, 2)
            + (0.017 + 0.044 * yy**8) * np.cos(p * 3)
            + 0.013 * np.sin(2 * p)
            - 0.12 * yy**7
        )
        col[512:] = f[512:, :, None]
    else:  # pressed optic fluting
        f = 0.86 + 0.098 * np.sin(x * 0.7) + 0.061 * np.cos(y * 1.3) + 0.049 * noise(0.45)
        col[512:] = f[512:, :, None]
    b = io.BytesIO()
    Image.fromarray(np.uint8(np.clip(col * 255, 0, 255))).save(b, "JPEG", quality=89, subsampling=0)
    return b.getvalue()


# Base colours in sRGB. Non-painted details share materials using vertex colours.
palette = {
    "rubber": "282728",
    "dark": "14171b",
    "black": "090b0e",
    "trim": "2d3033",
    "liner": "101012",
    "alloy": "bbbcb9",
    "steel": "888986",
    "chrome": "d0d1ce",
    "glass": "233640",
    "red": "ad0917",
    "amber": "ff790b",
    "clear": "d9e2e3",
    "white": "e8e8e3",
    "blue": "11429d",
    "cloth": "39373a",
    "old": "645648",
    "wood": "9c673c",
    "bark": "795239",
    "hay": "ffffff",
    "canvas": "fafaf8",
    "plate": "e4e5dc",
    "lens": "cfe4ed",
}
pbr = {
    "paint": (0.355, 0.249, 1),
    "metal": (0.77, 0.32, 1),
    "bright": (0.9, 0.16, 1),
    "matte": (0.02, 0.68, 1),
    "glass": (0.13, 0.128, 0.655),
    "optic": (0.21, 0.181, 1),
    "cover": (0.065, 0.129, 0.165),
    "vinyl": (0.04, 0.47, 1),
}
types = dict(
    steel="metal",
    alloy="metal",
    chrome="bright",
    glass="glass",
    red="optic",
    amber="optic",
    clear="optic",
    lens="cover",
    trim="vinyl",
    plate="vinyl",
    canvas="vinyl",
)


class Model:
    def __init__(self, name, wb, paint):
        self.name = name
        self.offset = V([0, wb / 2, 0])
        self.paint = lin(paint)
        self.orig = {"body": self.offset}
        self.parent = {}
        self.parts = defaultdict(list)
        self.node = "body"
        self.rng = random.Random(301)
        self.count = 0

    def select(self, node="body", origin=None, parent="body"):
        self.node = node
        if node not in self.orig:
            self.orig[node] = self.offset if origin is None else V(origin)
            self.parent[node] = parent

    def add(self, P, F, c, normal=None, smooth=True, uv=None, shade=1):
        P = V(P, float).reshape(-1, 3)
        F = V(F, int).reshape(-1, 3)
        a, b, d = P[F].transpose(1, 0, 2)
        N = np.cross(b - a, d - a)
        keep = np.linalg.norm(N, axis=1) > 1.0e-10
        N = N[keep]
        F = F[keep]
        if len(F) == 0:
            return
        if normal is not None and np.dot(N.sum(0), normal) < 0:
            F = F[:, ::-1]
            N = -N
        if uv is None:
            h = P[:, 2]
            u = P[:, 1] * 0.213 + P[:, 0] * 0.355
            v = np.clip(0.58 - h * 0.51, 0.02, 0.48)
            if c in ("red", "clear", "amber", "lens", "chrome") and self.name not in (
                "truck",
                "logs",
                "cart",
            ):
                u = P[:, 0] * 0.85 + P[:, 1] * 0.56
                v = 0.51 + np.mod(h, 0.48)
            if c == "hay":
                u = P[:, 1] * 0.83 + P[:, 0] * 0.7
                v = np.clip(1.17 - h * 0.275, 0.51, 0.99)
            uv = np.stack([u, v], 1)
        uv = V(uv).reshape(-1, 2)
        if smooth:
            ns = np.zeros_like(P)
            for i in range(3):
                np.add.at(ns, F[:, i], N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1.0e-16))
            N = ns
        else:
            P = P[F.ravel()]
            uv = uv[F.ravel()]
            N = np.repeat(N, 3, 0)
            F = np.arange(len(P)).reshape(-1, 3)
        N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1.0e-12)
        N[np.linalg.norm(N, axis=1) < 0.5] = [0, 0, 1]
        k = types.get(c, "matte") if isinstance(c, str) else "matte"
        if c == "paint":
            k = "paint"
            rgb = np.ones(3)
        else:
            rgb = lin(palette.get(c, c))
        ao = np.clip(0.65 + P[:, 2] * 0.75, 0.68, 1) * np.clip(1 + np.minimum(0, N[:, 2]) * 0.26, 0, 1)
        if k in ("cover", "glass"):
            ao[:] = 1
        col = ao[:, None] * rgb * shade
        self.parts[self.node, k].append((P, N, uv, col, F))
        self.count += len(F)

    def grid(self, rows, c, n=None, wrap=False, smooth=True, uv=None, shade=1, flip=False):
        r = V(rows)
        a, b = r.shape[:2]
        i, j = np.mgrid[0 : a - 1, 0 : b if wrap else b - 1]
        p = i * b + j
        q = i * b + (j + 1) % b
        f = np.stack([p, q, q + b, p, q + b, p + b], 2).reshape(-1, 3)
        self.add(r, f[:, ::-1] if flip else f, c, n, smooth, uv, shade)

    def cap(self, pts, c, n=None, shade=1):
        self.add(pts, [(0, i, i + 1) for i in range(1, len(pts) - 1)], c, n, False, shade=shade)

    def box(self, o, size, c, b=0, ax=2, R=None, shade=1):
        h = V(size) * 0.5

        def pos(p):
            p = np.roll(V(p), ax - 2, axis=-1)
            return (p if R is None else p @ R.T) + o

        x, y, z = np.roll(h, 2 - ax)
        b = min(b, min(h) * 0.92)
        if b < 0.0001:
            p = pos([[i * x, j * y, k * z] for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)])
            self.add(
                p,
                [
                    [a, b, d]
                    for i, j, k, l in [
                        (0, 2, 3, 1),
                        (4, 5, 7, 6),
                        (0, 1, 5, 4),
                        (2, 6, 7, 3),
                        (1, 3, 7, 5),
                        (0, 4, 6, 2),
                    ]
                    for a, b, d in [(i, j, k), (i, k, l)]
                ],
                c,
                smooth=False,
                shade=shade,
            )
            return

        def ring(z0, r):
            return pos(
                [
                    [(x - b) * i + r * cos(t), (y - b) * j + r * sin(t), z0]
                    for k, (i, j) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)])
                    for t in [k * pi / 2, (k + 1) * pi / 2]
                ]
            )

        rings = [ring(z0, r) for z0, r in [(-z, b * 0.08), (-z + b, b), (z - b, b), (z, b * 0.08)]]
        self.grid(rings, c, wrap=True, shade=shade, smooth=False)
        self.cap(rings[0][::-1], c, shade=shade)
        self.cap(rings[-1], c, shade=shade)

    def lathe(self, o, axis, prof, c, N=24, caps=False, shade=1):
        u = unit(V(axis))
        v = unit(np.cross(u, [0, 0, 1] if abs(u[2]) < 0.9 else [1, 0, 0]))
        w = np.cross(u, v)
        t = np.arange(N)[:, None] * 2 * pi / N
        vec = np.cos(t) * v + np.sin(t) * w
        rings = [o + u * d + r * vec for d, r in prof]
        self.grid(rings, c, wrap=True, shade=shade)
        if caps:
            self.cap(rings[0][::-1], c, shade=shade)
            self.cap(rings[-1], c, shade=shade)

    def cyl(self, a, b, r, c, N=10, r2=None, cap=True):
        ab = V(b) - a
        self.lathe(a, ab, [(0, r), (np.linalg.norm(ab), r if r2 is None else r2)], c, N, cap)

    def pipe(self, pts, r, c, N=6, loop=False):
        p = V(pts, float)
        tang = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0)
        if not loop:
            tang[0] = p[1] - p[0]
            tang[-1] = p[-1] - p[-2]
        rings = []
        v = np.eye(3)[np.argmin(abs(tang[0]))]
        t = np.arange(N)[:, None] * 2 * pi / N
        for o, d in zip(p, tang):
            u = unit(d)
            v = unit(v - np.dot(v, u) * u)
            w = np.cross(u, v)
            rings.append(o + r * (v * np.cos(t) + w * np.sin(t)))
        if loop:
            rings.append(rings[0])
        self.grid(rings, c, wrap=True)

    def oval(self, o, h, c, N=12, m=7, R=None):
        rings = []
        for a in np.linspace(-pi / 2, pi / 2, m + 1):
            ring = V([[cos(t) * cos(a), sin(t) * cos(a), sin(a)] for t in np.arange(N) * 2 * pi / N]) * h
            rings.append(o + (ring if R is None else ring @ R.T))
        self.grid(rings, c, wrap=True)

    def fitted_length(self, front, rear):
        # Reshape only overhangs. Wheels and joint origins stay at the measured stations.
        pts = [p for (node, k), arr in self.parts.items() if not node.startswith("wheel") for p, *_ in arr]
        lo = min(p[:, 1].min() for p in pts)
        hi = max(p[:, 1].max() for p in pts)
        for p in pts:
            y = p[:, 1]
            y += (front - lo) * np.clip((front + 0.48 - y) / (front + 0.48 - lo), 0, 1) + (
                rear - hi
            ) * np.clip((y - rear + 0.48) / (hi - rear + 0.48), 0, 1)

    def save(self):
        from shade import bake

        bake(self)

        def conv(p):
            return p[..., [0, 2, 1]] * [-1, 1, 1]

        js = dict(
            asset={"version": "2.0", "generator": "DN1A / meshlib"},
            scene=0,
            scenes=[{"nodes": [0]}],
            nodes=[],
            meshes=[],
            materials=[],
            textures=[{"source": 0}],
            images=[],
            buffers=[],
            bufferViews=[],
            accessors=[],
        )
        buf = bytearray()

        def view(data):
            i = len(js["bufferViews"])
            js["bufferViews"].append(dict(buffer=0, byteOffset=len(buf), byteLength=len(data)))
            buf.extend(data)
            buf.extend(b"\0" * (-len(buf) % 4))
            return i

        def acc(a, ty="f", pos=False):
            a = V(a, {"f": "<f4", "u": "<u2", "c": "<u2"}[ty])
            d = dict(
                bufferView=view(a.tobytes()),
                componentType=5126 if ty == "f" else 5123,
                count=len(a),
                type="SCALAR" if a.ndim == 1 else "VEC" + str(a.shape[1]),
            )
            js["bufferViews"][d["bufferView"]]["target"] = 34963 if ty == "u" else 34962
            if ty == "c":
                d["normalized"] = True
            if pos:
                d.update(min=a.min(0).tolist(), max=a.max(0).tolist())
            js["accessors"].append(d)
            return len(js["accessors"]) - 1

        js["images"].append(dict(bufferView=view(surface_tex(self.name)), mimeType="image/jpeg"))
        mats = {}
        names = list(self.orig)
        for name in names:
            o = self.orig[name]
            par = self.parent.get(name)
            pr = []
            nd = dict(name=name, translation=conv(o - self.orig.get(par, self.offset)).tolist())
            kids = [names.index(k) for k, v in self.parent.items() if v == name]
            if kids:
                nd["children"] = kids
            for (node, k), arr in self.parts.items():
                if node != name:
                    continue
                if k not in mats:
                    mats[k] = len(mats)
                    metal, rough, alpha = pbr[k]
                    m = dict(
                        name=k,
                        doubleSided=True,
                        pbrMetallicRoughness=dict(
                            baseColorTexture={"index": 0},
                            baseColorFactor=[*(self.paint.tolist() if k == "paint" else [1, 1, 1]), alpha],
                            metallicFactor=metal,
                            roughnessFactor=rough,
                        ),
                    )
                    if alpha < 1:
                        m.update(alphaMode="BLEND", doubleSided=(k == "cover"))
                    js["materials"].append(m)
                p, n, uv, col, f = zip(*arr)
                idx = np.concatenate(
                    [i + off for i, off in zip(f, np.cumsum([0] + list(map(len, p))))]
                ).ravel()
                assert idx.max() < 65536
                attr = dict(
                    POSITION=acc(conv(np.concatenate(p) - o), pos=True),
                    NORMAL=acc(conv(np.concatenate(n))),
                    TEXCOORD_0=acc(np.concatenate(uv)),
                    COLOR_0=acc(
                        np.rint(
                            np.clip(np.pad(np.concatenate(col), ((0, 0), (0, 1)), constant_values=1), 0, 1)
                            * 65535
                        ),
                        "c",
                    ),
                )
                pr.append(dict(attributes=attr, indices=acc(idx, "u"), material=mats[k]))
            if pr:
                nd["mesh"] = len(js["meshes"])
                js["meshes"].append(dict(name=name, primitives=pr))
            js["nodes"].append(nd)
        js["buffers"] = [{"byteLength": len(buf)}]
        data = json.dumps(js, separators=(",", ":")).encode()
        data += b" " * (-len(data) % 4)
        file = ("" if self.name == "cart" else "traffic_") + self.name + ".glb"
        with open(file + ".tmp", "wb") as fp:
            fp.write(
                struct.pack("<4s4I", b"glTF", 2, len(data) + len(buf) + 28, len(data), 0x4E4F534A)
                + data
                + struct.pack("<I4s", len(buf), b"BIN\x00")
                + buf
            )
        import os

        os.replace(file + ".tmp", file)
        print(file, self.count, "tris", flush=True)
