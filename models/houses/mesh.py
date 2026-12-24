"""Small polygon modeller and uncompressed glTF writer. Authoring axes are
(right, toward street, height), converted to (right, height, toward street).
Face normals, tangent signs and UV clipping are computed on export.
"""

import json
import struct
from contextlib import contextmanager
from math import ceil, cos, floor, pi, sin

import numpy as np

from atlas import B, pad, regions

A = np.array
materials = ["wall", "roof", "wood", "stone", "window", "metal", "trim"]
groups = {}
M = np.eye(3)
T = np.zeros(3)


def start(name, w, d):
    global obj
    obj = groups[name] = {"footprint": [w, d], "prims": {}}


@contextmanager
def local(x=0, s=0, z=0, r=0):
    global M, T
    prev = M, T
    c = cos(r)
    b = sin(r)
    T = T + M @ [x, s, z]
    M = M @ [[c, b, 0], [-b, c, 0], [0, 0, 1]]
    yield
    M, T = prev


def mat(m, t, c="ffffff"):
    if isinstance(c, str):
        c = tuple(bytes.fromhex(c))
    return (m, t, A(c) / 255.0)


def tint(m, c):
    return (m[0], m[1], m[2] * c)


def mul(m, c):
    return tint(m, A(tuple(bytes.fromhex(c))) / 255)


def length(a):
    return np.linalg.norm(a)


def unit(a):
    return a / max(length(a), 1.0e-10)


def clip(p, k, val, sign):
    out = []
    a = p[-1]
    da = (a[k] - val) * sign
    for b in p:
        db = (b[k] - val) * sign
        if da * db < 0:
            out.append(a + (b - a) * da / (da - db))
        if db >= 0:
            out.append(b)
        a = b
        da = db
    return out


def face(p, m, side=None, uv=None, ao=1, repeat=False):
    # p consists of a convex polygon. 'side' indicates the visible half-space.
    if len(p) < 3:
        return
    p = A(p, dtype=float)
    if uv is None:
        uv = [[0, 1], [1, 1], [1, 0], [0, 0]][: len(p)]
    n = np.cross(p[1] - p[0], p[2] - p[0])
    if length(n) < 1.0e-8:
        return
    if side is not None and n @ side < 0:
        n = -n
    n = (M @ unit(n))[[0, 2, 1]]
    q = (p @ M.T + T)[:, [0, 2, 1]]
    v = np.column_stack((q, uv, np.broadcast_to(ao, len(p))))
    if not repeat:
        emit(v, m, n)
        return
    for i in range(floor(min(v[:, 3]) + 1.0e-7), ceil(max(v[:, 3]) - 1.0e-7)):
        a = clip(v, 3, i, 1)
        if len(a) < 3:
            continue
        a = clip(a, 3, i + 1, -1)
        if len(a) < 3:
            continue
        for j in range(floor(min(v[:, 4]) + 1.0e-7), ceil(max(v[:, 4]) - 1.0e-7)):
            b = clip(a, 4, j, 1)
            if len(b) < 3:
                continue
            b = clip(b, 4, j + 1, -1)
            if len(b) < 3:
                continue
            b = A(b)
            b[:, 3] -= i
            b[:, 4] -= j
            emit(b, m, n)


def emit(v, m, n):
    name, key, col = m
    P, I = obj["prims"].setdefault(name, ([], []))
    ox, oy, w, h = regions[key]
    p = v[:, :3]
    uv = (v[:, 3:5] * [w - pad * 2, h - pad * 2] + [ox + pad, oy + pad]) / 2048
    # Find a non-collinear basis even when clipping leaves duplicate corners.
    tri = []
    for i in range(1, len(p) - 1):
        e1 = p[i] - p[0]
        e2 = p[i + 1] - p[0]
        area = np.cross(e1, e2) @ n
        if abs(area) < 1.0e-8:
            continue
        tri.extend([0, i, i + 1] if area > 0 else [0, i + 1, i])
        a, b = uv[i] - uv[0]
        c, d = uv[i + 1] - uv[0]
        if abs(a * d - b * c) < 1.0e-15:
            raise ValueError("UV singularity")
        t = unit((e1 * d - e2 * b) / (a * d - b * c))
        hand = 1 if np.cross(n, t) @ ((a * e2 - c * e1) / (a * d - b * c)) > 0 else -1
    if not tri:
        return
    I.extend(len(P) + i for i in tri)
    for pos, tex, ao in zip(p, uv, v[:, 5]):
        P.append([*pos, *n, *t, hand, *tex, *np.clip(col * ao, 0, 1) ** 2.2])


def prism(o, a, b, c, m, ends=True):
    o = A(o)
    a = A(a)
    b = A(b)
    c = A(c)
    for k, (u, v, d) in enumerate([(a, c, b), (b, c, a), (a, b, c)]):
        if not ends and k == 2:
            continue
        l, h = length(u), length(v)
        # Long unbroken pieces of timber use the grain direction.
        U = min(1, l / 2.7)
        V = min(1, h / 2.7)
        uv = [[0, V], [U, V], [U, 0], [0, 0]]
        if h > l and m[1] == "grain":
            uv = [[0, 0], [0, U], [V, U], [V, 0]]
        for j in [-1, 1]:
            q = o if j < 0 else o + d
            face([q, q + u, q + u + v, q + v], m, d * j, uv)


def box(x, s, z, w, d, h, m, ends=True):
    prism([x - w / 2, s - d / 2, z - h / 2], [w, 0, 0], [0, d, 0], [0, 0, h], m, ends)


def beam(a, b, w, h, m, ends=True):
    a = A(a)
    b = A(b)
    u = b - a
    ref = [0, 0, 1] if abs(unit(u)[2]) < 0.98 else [1, 0, 0]
    v = unit(np.cross(u, ref)) * w
    t = unit(np.cross(v, u)) * h
    prism(a - 0.5 * (v + t), u, v, t, m, ends)


def pipe(a, b, r, m, N=6):
    a = A(a)
    b = A(b)
    u = unit(b - a)
    v = unit(np.cross(u, [1, 0, 0] if abs(u[0]) < 0.9 else [0, 0, 1])) * r
    t = np.cross(u, v)

    def p(i):
        return cos(2 * pi * i / N) * v + sin(2 * pi * i / N) * t

    for i in range(N):
        l = p(i)
        k = p(i + 1)
        face([a + l, a + k, b + k, b + l], m, l + k, [[0, 0.8], [0.04, 0.8], [0.04, 0], [0, 0]])


def save():
    buf = bytearray()
    g = dict(
        asset=dict(version="2.0", generator="DN1A | houses"),
        scene=0,
        scenes=[dict(nodes=[])],
        nodes=[],
        meshes=[],
        materials=[],
        textures=[],
        images=[],
        samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)],
        bufferViews=[],
        accessors=[],
    )

    def view(data):
        while len(buf) % 4:
            buf.append(0)
        g["bufferViews"].append(dict(buffer=0, byteOffset=len(buf), byteLength=len(data)))
        buf.extend(data)
        return len(g["bufferViews"]) - 1

    def acc(data, typ, pos=False):
        info = dict(
            bufferView=view(data.tobytes()),
            componentType=5123 if typ == "SCALAR" else 5126,
            count=len(data),
            type=typ,
        )
        if pos:
            info.update(min=data.min(axis=0).tolist(), max=data.max(axis=0).tolist())
        g["accessors"].append(info)
        return len(g["accessors"]) - 1

    for f in ["albedo.jpg", "normal.png", "roughness.png"]:
        g["textures"].append(dict(source=len(g["images"]), sampler=0))
        g["images"].append(
            dict(
                name=f.split(".")[0],
                bufferView=view((B / f).read_bytes()),
                mimeType="image/jpeg" if f.endswith("jpg") else "image/png",
            )
        )
    for m in materials:
        g["materials"].append(
            dict(
                name=m,
                pbrMetallicRoughness=dict(
                    baseColorTexture=dict(index=0),
                    metallicRoughnessTexture=dict(index=2),
                    metallicFactor=0.0,
                    roughnessFactor=1.0,
                ),
                normalTexture=dict(index=1),
            )
        )
    stats = {}
    for i, (name, o) in enumerate(groups.items()):
        g["scenes"][0]["nodes"].append(i)
        g["nodes"].append(dict(mesh=i, name=name, extras=dict(footprint_m=o["footprint"])))
        ps = []
        total = 0
        bounds = []
        for m, (P, I) in o["prims"].items():
            D = A(P, dtype="<f4")
            bounds.append(D[:, :3])
            assert np.isfinite(D).all() and len(D) < 65536
            attrs = {
                key: acc(D[:, a:b], "VEC" + str(b - a), not a)
                for key, a, b in [
                    ("POSITION", 0, 3),
                    ("NORMAL", 3, 6),
                    ("TANGENT", 6, 10),
                    ("TEXCOORD_0", 10, 12),
                    ("COLOR_0", 12, 15),
                ]
            }
            ps.append(
                dict(attributes=attrs, indices=acc(A(I, dtype="<u2"), "SCALAR"), material=materials.index(m))
            )
            total += len(I) // 3
        allp = np.concatenate(bounds)
        stats[name] = dict(
            tris=total,
            foot=o["footprint"],
            low=allp.min(0).round(3).tolist(),
            high=allp.max(0).round(3).tolist(),
        )
        print(name, total, allp.min(0).round(2), allp.max(0).round(2))
        g["meshes"].append(dict(name=name, primitives=ps))
    (B / "counts.json").write_text(json.dumps(stats, indent=2))
    while len(buf) % 4:
        buf.append(0)
    g["buffers"] = [dict(byteLength=len(buf))]
    js = json.dumps(g, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    PathOut = "houses.glb"
    with open(PathOut, "wb") as f:
        f.write(struct.pack("<4s4I", b"glTF", 2, len(js) + len(buf) + 28, len(js), 0x4E4F534A))
        f.write(js)
        f.write(struct.pack("<I4s", len(buf), b"BIN\0"))
        f.write(buf)
