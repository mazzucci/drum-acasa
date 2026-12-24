"""Metric modelling operations in east, north, up. Write indexed, uncompressed glTF."""

from math import cos, hypot, pi, sin, tau
import struct, json, random
from pathlib import Path
import numpy as np
from contextlib import contextmanager
from collections import defaultdict

W = Path("work")
tiles = {}


def tile(name, i, x=0, y=0, w=512, h=512, mask=False):
    tiles[name] = (i % 4 * 512 + x + 3, i // 4 * 512 + y + 3, w - 6, h - 6, mask)


for j, name in enumerate(
    [
        "Limewash",
        "Standing seam",
        "Grey shingles",
        "Fieldstone",
        "Rubble",
        "July lawn",
        "Flagstone",
        "Timber",
        "Fresco",
        "Saint",
        "Oak relief",
        "Pelargonium",
        "Thuja",
        "Spruce",
        "Earth",
        "Filigree",
    ]
):
    tile(name, j, mask=j in (11, 12, 13, 15))
for j, name in enumerate(["Oxide red", "Walnut", "Oak", "Boarded rail"]):
    tile(name, 7, j * 128, 0, 128)
for j in range(4):
    tile("scene" + str(j), 8, j % 2 * 256, j // 2 * 256, 256, 256)
    tile("saint" + str(j), 9, j * 128, 0, 128, 512)
    tile("flower" + str(j), 11, j % 2 * 256, j // 2 * 256, 256, 256, True)
tile("Oak relief", 10, 0, 0, 256, 512)
tile("Sash", 10, 256, 0, 158, 512)
tile("Lancet", 10, 414, 0, 98, 512)
tile("Root shade", 14, 256, 0, 256, 256, True)
tile("Dense cypress", 12, 0, 136, 512, 376)
tile("Earth", 14, 0, 0, 255, 512)
tile("Bronze", 1, 6, 0, 42, 512)
tile("Sandstone", 3, 112, 90, 70, 95)
groups = defaultdict(lambda: defaultdict(list))
O = (0, 0, 0, 1, 0)


def loc(x, y, z):
    u, v, k, c, s = O
    return (u + x * c - y * s, v + x * s + y * c, k + z)


@contextmanager
def at(x=0, y=0, a=0, z=0):
    global O
    old = O
    C, S = cos(a), sin(a)
    c, s = O[3:]
    O = (*loc(x, y, z), c * C - s * S, s * C + c * S)
    yield
    O = old


def start(far):
    global groups, F
    F = far
    groups.clear()
    random.seed(322)


def part(n):
    global current, current_name
    current = groups[n]
    current_name = n


def face(m, p, uv=None, t=1, norm=None):
    if uv is None:
        uv = ((0, 0), (1, 0), (1, 1), (0, 1))
    u, v, w, h, mask = tiles[m]
    name = m
    if m.startswith(("saint", "scene")):
        name = "Painted icons"
    if m.startswith("flower"):
        name = "Flower beds"
    if m == "Dense cypress":
        name = "Dense cypress"
    if (
        m in ["Standing seam", "Grey shingles", "Fieldstone", "Rubble"]
        and len(p) == 3
        and uv == ((0, 0), (1, 0), (1, 1), (0, 1))
    ):
        uv = ((0, 0), (1, 0), (0.5, 1))
    if F and not mask:
        name = {
            "church": "Lime, zinc and fresco",
            "belltower": "Lime, zinc and oak",
            "garden": "Grass and paving",
            "wall": "Stone and shingles",
        }.get(current_name, "Plaster, shingles and red timber")
    if norm:
        norm = [(x * O[3] - y * O[4], x * O[4] + y * O[3], z) for x, y, z in norm]
    current[name].append(
        ([loc(*l) for l in p], [((u + w * a) / 2048, (v + h * (1 - b)) / 2048) for a, b in uv], t, norm)
    )


def plane(m, x, y, z, w, h, t=1):
    face(m, [(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h)], t=t)


def floor(m, x, y, z, w, h, t=1):
    face(
        m,
        [
            (x - w / 2, y - h / 2, z),
            (x + w / 2, y - h / 2, z),
            (x + w / 2, y + h / 2, z),
            (x - w / 2, y + h / 2, z),
        ],
        t=t,
    )


def rect(x, y, w, h, z):
    return [
        (x - w / 2, y - h / 2, z),
        (x + w / 2, y - h / 2, z),
        (x + w / 2, y + h / 2, z),
        (x - w / 2, y + h / 2, z),
    ]


def box(m, x, y, z, w, h, d, t=1, cap=True, base=False):
    lo = rect(x, y, w, h, z)
    hi = rect(x, y, w, h, z + d)
    for i in range(4):
        face(m, [lo[i - 1], lo[i], hi[i], hi[i - 1]], t=t)
    if cap:
        face(m, hi, t=t)
    if base:
        face(m, lo[::-1], t=t)


def ring(x, y, r, z, n, phase=0):
    return [(x + r * cos(t * tau / n + phase), y + r * sin(t * tau / n + phase), z) for t in range(n)]


def lathe(m, x, y, prof, n=12, t=1, smooth=False, phase=0, cap=True):
    prev = None
    pr = pz = 0.0
    for z, r in prof:
        r = max(0.001, r)
        p = ring(x, y, r, z, n, phase)
        if prev:
            k = (pr - r) / max(0.00001, z - pz)
            normals = ring(0, 0, 1 / hypot(1, k), k / hypot(1, k), n, phase) if smooth else None
            for i in range(n):
                nn = [normals[i - 1], normals[i], normals[i], normals[i - 1]] if smooth else None
                face(m, [prev[i - 1], prev[i], p[i], p[i - 1]], t=t, norm=nn)
        prev = p
        pr = r
        pz = z
    if cap:
        face(m, p, [(0.5 + (u - x) / r * 0.49, 0.5 + (v - y) / r * 0.49) for u, v, _ in p], t)


def beam(m, a, b, w, t=1, n=4):
    x, y, z = a
    u, v, h = b
    dx = u - x
    dy = v - y
    dz = h - z
    L = hypot(dx, dy)
    l = hypot(L, dz)
    if l < 0.0001:
        return
    c, s = (dx / L, dy / L) if L else (1, 0)
    p = []
    q = []
    for i in range(n):
        ang = (i + 0.5) * tau / n
        j = w * cos(ang) * 0.707
        k = w * sin(ang) * 0.707
        off = (-s * j - c * dz / l * k, c * j - s * dz / l * k, L / l * k)
        p.append(tuple(e + f for e, f in zip(a, off)))
        q.append(tuple(e + f for e, f in zip(b, off)))
    for i in range(n):
        face(m, [p[i - 1], p[i], q[i], q[i - 1]], t=t)


def strip(m, p, q, r, s, count=1, t=1):
    def mix(a, b, u):
        return tuple(e + (f - e) * u for e, f in zip(a, b))

    for i in range(count):
        a, b = i / count, (i + 1) / count
        face(m, [mix(p, q, a), mix(p, q, b), mix(s, r, b), mix(s, r, a)], t=t)


def hip(m, x, y, z, w, h, d, inset=None, t=1, fascia=True):
    if inset == None:
        inset = min(w, h) * 0.5
    if m == "Grey shingles":
        inset = min(w, h) * 0.5
    inset = min(inset, min(w, h) * 0.5)
    lo = rect(x, y, w, h, z)
    hi = rect(x, y, max(0.01, w - 2 * inset), max(0.01, h - 2 * inset), z + d)
    for i in range(4):
        l = h if i % 2 == 0 else w
        strip(
            m,
            lo[i - 1],
            lo[i],
            hi[i],
            hi[i - 1],
            max(1, round(l / (7.5 if F else (4.5 if m == "Standing seam" else 5)))),
            t,
        )
    if min(w, h) - inset * 2 > 0.01:
        face(m, hi, t=t)
    if fascia and not F:
        box("Walnut" if m == "Standing seam" else "Bronze", x, y, z - 0.115, w, h, 0.115, 0.76, False, True)
        if min(w, h) - 2 * inset < 0.1:
            beam("Bronze" if m == "Standing seam" else "Oxide red", hi[0], hi[2], 0.105)


def spandrel(m, x, y, z, r, h, d, top, bay, n=12, t=1):
    # Front at y, opening from below to a semicircular intrados
    for i in range(n):
        a, b = pi * (1 - i / n), pi * (1 - (i + 1) / n)
        u = x + cos(a) * r
        v = x + cos(b) * r
        j = z + sin(a) * h
        k = z + sin(b) * h
        face(m, [(u, y, j), (v, y, k), (v, y, top), (u, y, top)], t=t)
        if d:
            face(m, [(v, y + d, k), (u, y + d, j), (u, y + d, top), (v, y + d, top)], t=t)
            face(m, [(u, y + d, j), (v, y + d, k), (v, y, k), (u, y, j)], t=t * 0.76)
    if bay > r * 2:
        for s in (-1, 1):
            box(m, x + s * (bay / 2 + r) * 0.5, y + d * 0.5, z, bay / 2 - r, d, top - z, t, False, True)


def archtrim(m, x, y, z, r, h, b, n=14, t=1):
    for i in range(n):
        a, b1 = i * pi / n, (i + 1) * pi / n
        face(
            m,
            [
                (x + r * cos(a), y, z + h * sin(a)),
                (x + (r + b) * cos(a), y, z + (h + b) * sin(a)),
                (x + (r + b) * cos(b1), y, z + (h + b) * sin(b1)),
                (x + r * cos(b1), y, z + h * sin(b1)),
            ],
            t=t,
        )


def tangent_frames(positions, normals, uvs, indices):
    """Accumulate UV derivatives across the indexed triangles of each smooth patch."""
    p = np.asarray(positions, float)
    n = np.asarray(normals, float)
    st = np.asarray(uvs, float)
    ia, ib, ic = np.asarray(indices).reshape(-1, 3).T
    e1, e2 = p[ib] - p[ia], p[ic] - p[ia]
    u1, v1 = (st[ib] - st[ia]).T
    u2, v2 = (st[ic] - st[ia]).T
    det = u1 * v2 - u2 * v1
    inv = np.divide(1.0, det, where=abs(det) > 1e-14, out=np.zeros_like(det))
    tangent = (e1 * v2[:, None] - e2 * v1[:, None]) * inv[:, None]
    bitangent = (e2 * u1[:, None] - e1 * u2[:, None]) * inv[:, None]
    t = np.zeros_like(p)
    b = np.zeros_like(p)
    for ii in (ia, ib, ic):
        np.add.at(t, ii, tangent)
        np.add.at(b, ii, bitangent)
    t -= n * np.sum(t * n, axis=1, keepdims=True)
    weak = np.linalg.norm(t, axis=1) < 1e-8
    fallback = np.eye(3)[np.argmin(abs(n[weak]), axis=1)]
    t[weak] = np.cross(n[weak], fallback)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    sign = np.where(np.sum(np.cross(n, t) * b, axis=1) < 0, -1.0, 1.0)
    return np.column_stack((t, sign))


def export(path):
    """Pack material primitives, per-corner colours, embedded maps and identity nodes."""
    data = bytearray()
    doc = dict(
        asset=dict(version="2.0", generator="Cheia • metric mesh builder"),
        scene=0,
        scenes=[dict(nodes=[])],
        nodes=[],
        meshes=[],
        bufferViews=[],
        accessors=[],
        images=[],
        textures=[],
        materials=[],
    )

    def view(b):
        data.extend(bytes((-len(data)) % 4))
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=len(b)))
        data.extend(b)
        return len(doc["bufferViews"]) - 1

    for f in ["albedo.png", "normal.jpg", "roughness.jpg"]:
        doc["images"].append(
            dict(
                bufferView=view((W / (("far_" if F else "") + f)).read_bytes()),
                mimeType="image/png" if f.endswith("png") else "image/jpeg",
                name=f.split(".")[0],
            )
        )
        doc["textures"].append(dict(source=len(doc["textures"])))

    def acc(a, typ="VEC3", code=5126, pos=False):
        a = np.asarray(a, {5126: "<f4", 5123: "<u2", 5121: "u1"}[code])
        j = dict(bufferView=view(a.tobytes()), componentType=code, count=len(a), type=typ)
        doc["bufferViews"][j["bufferView"]]["target"] = 34963 if typ == "SCALAR" else 34962
        if pos:
            j.update(min=a.min(axis=0).tolist(), max=a.max(axis=0).tolist())
        if code == 5121:
            j["normalized"] = True
        doc["accessors"].append(j)
        return len(doc["accessors"]) - 1

    mats = {}
    total = 0
    for name, prims in groups.items():
        idx = len(doc["nodes"])
        doc["nodes"].append(dict(name=name, mesh=idx))
        doc["scenes"][0]["nodes"].append(idx)
        mesh = dict(name=name, primitives=[])
        doc["meshes"].append(mesh)
        nt = 0
        for m, fs in prims.items():
            if m not in mats:
                mats[m] = len(mats)
                doc["materials"].append(
                    dict(
                        name=m,
                        doubleSided=True,
                        alphaMode="BLEND"
                        if m == "Root shade"
                        else "MASK"
                        if m in ["Flower beds", "Filigree", "Thuja", "Spruce"]
                        else "OPAQUE",
                        pbrMetallicRoughness=dict(
                            baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)
                        ),
                        normalTexture=dict(index=1, scale=0.68),
                    )
                )
            P = []
            T = []
            N = []
            C = []
            I = []
            lut = {}
            for ps, uv, t, ns in fs:
                if ns is None:
                    x, y, z = ps[0]
                    a, b, c = ps[1]
                    a -= x
                    b -= y
                    c -= z
                    u, v, w = ps[-1]
                    u -= x
                    v -= y
                    w -= z
                    nx, ny, nz = b * w - c * v, c * u - a * w, a * v - b * u
                    l = hypot(nx, ny, nz)
                    if l < 1e-9:
                        continue
                    ns = [(nx / l, ny / l, nz / l)] * len(ps)
                ids = []
                for k, ((x, y, z), (u, v), (a, b, c)) in enumerate(zip(ps, uv, ns)):
                    color = t[k] if isinstance(t, list) else t
                    color = color if isinstance(color, tuple) else (color,) * 3
                    color = tuple(min(255, max(0, round(j * 255))) for j in color) + (255,)
                    key = (x, y, z, u, v, a, b, c, color)
                    if key not in lut:
                        lut[key] = len(P)
                        P.append((x, z, -y))
                        T.append((u, v))
                        N.append((a, c, -b))
                        C.append(color)
                    ids.append(lut[key])
                for j in range(2, len(ids)):
                    if len(set((P[ids[0]], P[ids[j - 1]], P[ids[j]]))) == 3:
                        I.extend([ids[0], ids[j - 1], ids[j]])
            assert len(P) < 65536
            mesh["primitives"].append(
                dict(
                    attributes=dict(
                        POSITION=acc(P, pos=True),
                        NORMAL=acc(N),
                        TANGENT=acc(tangent_frames(P, N, T, I), "VEC4"),
                        TEXCOORD_0=acc(T, "VEC2"),
                        COLOR_0=acc(C, "VEC4", 5121),
                    ),
                    indices=acc(I, "SCALAR", 5123),
                    material=mats[m],
                )
            )
            nt += len(I) // 3
        print(name, nt)
        total += nt
    data.extend(bytes((-len(data)) % 4))
    doc["buffers"] = [dict(byteLength=len(data))]
    j = json.dumps(doc, separators=(",", ":")).encode()
    j += b" " * ((-len(j)) % 4)
    out = (
        struct.pack("<4sIII4s", b"glTF", 2, len(data) + len(j) + 28, len(j), b"JSON")
        + j
        + struct.pack("<I4s", len(data), b"BIN\0")
        + data
    )
    Path(path).write_bytes(out)
    print(path, total, "triangles", len(out), "bytes")
