"""Small hard-surface mesh builder. Construction axes are depth, station, elevation.
Export basis is depth, elevation, -station. All transforms are baked."""

from math import sin, cos, pi
import numpy as np, random, json, struct
from pathlib import Path

D = Path("build")
rect = json.loads((D / "rect.json").read_text())
parts = {}
rng = random.Random(101)
rand = rng.uniform
A = np.array


def unit(v):
    return v / np.linalg.norm(v)


def start(k):
    global mesh
    mesh = parts[k] = [[], [], {}]


def tint(c):
    if isinstance(c, str):
        return A(bytes_to_rgb(c)) / 255
    return np.broadcast_to(c, (3,))


def bytes_to_rgb(s):
    return list(bytes.fromhex(s))


def uvbox(k, w, h):
    aspect = rect[k][2] / rect[k][3]
    phys = {
        "wall": 4,
        "stone": 2.52,
        "white": 1.8,
        "cast": 1.95,
        "wood": 1.65,
        "roof": 3.9,
        "hay": 2.4,
    }.get(k, 3.6)
    u = min(1, max(0.04, w / phys))
    v = min(1, max(0.08, h / phys * aspect))
    x = rand(0, 1 - u)
    y = rand(0, 1 - v)
    return x, y, x + u, y + v


def face(p, k, c=1, uv=None, out=None, shade=None, norm=None):
    pts = A(p, dtype=float)
    a, b, d = pts[0], pts[1], pts[-1]
    n = unit(np.cross(b - a, d - a))
    flip = out is not None and np.dot(n, out) < 0
    if flip:
        n = -n
    if uv is None:
        u = unit(b - a)
        v = np.cross(n, u)
        proj = np.array([pts @ u, pts @ v]).T
        if k in ("stone", "wall") and abs(n[2]) < 0.7:
            proj = np.column_stack((pts[:, 1] if abs(n[0]) > 0.7 else pts[:, 0], pts[:, 2]))
        elif (np.ptp(proj[:, 0]) > np.ptp(proj[:, 1])) == (k in ["wood", "white"]):
            proj = proj[:, ::-1]
        wh = np.ptp(proj, axis=0)
        l, t, r, f = uvbox(k, *wh)
        uv = (proj - proj.min(axis=0)) / np.maximum(wh, 0.00001) * [r - l, f - t] + [l, t]
    x, y, w, h = rect[k]
    ids = []
    base = tint(c)
    V, I, L = mesh
    for j, (pt, (u, v)) in enumerate(zip(pts, uv)):
        n1 = n if norm is None else norm[j]
        color = base if shade is None else base * shade[j]
        rgb = tuple(np.minimum(255, np.maximum(1, np.round(255 * color**2.2))).astype(int))
        key = (
            pt[0],
            pt[2],
            -pt[1],
            n1[0],
            n1[2],
            -n1[1],
            (x + u * w) / 2048,
            (y + (1 - v) * h) / 2048,
            *rgb,
            255,
        )
        if key not in L:
            L[key] = len(V)
            V.append(key)
        ids.append(L[key])
    for i in range(1, len(ids) - 1):
        I.extend([ids[0], ids[i + 1], ids[i]] if flip else [ids[0], ids[i], ids[i + 1]])


def loft(rings, k, c=1, cap=True, fade=None, smooth=False, uv=None):
    rings = A(rings)
    M = len(rings[0])
    centers = rings.mean(axis=1)
    if cap:
        for i, j in [(0, 1), (-1, -2)]:
            face(rings[i], k, c, out=centers[i] - centers[j])
    for j, (r, s) in enumerate(zip(rings, rings[1:])):
        for i in range(M):
            t = (i + 1) % M
            p = [r[i], r[t], s[t], s[i]]
            out = (r[i] + r[t]) / 2 - centers[j]
            normals = None
            if smooth:
                normals = [
                    unit(r[i] - centers[j]),
                    unit(r[t] - centers[j]),
                    unit(s[t] - centers[j + 1]),
                    unit(s[i] - centers[j + 1]),
                ]
            shade = None if fade is None else [fade[j]] * 2 + [fade[j + 1]] * 2
            face(p, k, c, uv(i, j) if uv else None, out, shade, normals)


def outline(a, b, bevel):
    if not bevel:
        return [(-a, -b), (a, -b), (a, b), (-a, b)]
    z = min(bevel, a * 0.85, b * 0.85)
    return [
        (-a + z, -b),
        (a - z, -b),
        (a, -b + z),
        (a, b - z),
        (a - z, b),
        (-a + z, b),
        (-a, b - z),
        (-a, -b + z),
    ]


def beam(a, b, w, d, k, c=1, be=0, fade=None, cap=True, top=1, ref=None):
    a = A(a)
    b = A(b)
    z = unit(b - a)
    if ref is None:
        ref = [1, 0, 0] if abs(z[0]) < 0.99 else [0, 1, 0]
    v = unit(np.cross(z, ref))
    u = np.cross(v, z)
    ring = A([u * x + v * y for x, y in outline(w / 2, d / 2, be)])
    loft([a + ring, b + ring * top], k, c, cap, fade)


def box(x, y, z, w, l, h, k, c=1, be=0, **kw):
    beam((x, y, z - h / 2), (x, y, z + h / 2), w, l, k, c, be, **kw)


def tube(a, b, r, k, c=1, n=8, top=1, cap=True, smooth=True, fade=None):
    a = A(a)
    b = A(b)
    z = unit(b - a)
    u = unit(np.cross(z, [1, 0, 0] if abs(z[0]) < 0.97 else [0, 1, 0]))
    v = np.cross(z, u)
    ring = A([(u * cos(i * 2 * pi / n) + v * sin(i * 2 * pi / n)) * r for i in range(n)])
    loft([a + ring, b + ring * top], k, c, cap, fade, smooth)


def lathe(x, y, profile, k, c=1, n=8):
    rings = [
        [(x + r * cos(i * 2 * pi / n), y + r * sin(i * 2 * pi / n), z) for i in range(n)]
        for z, r in profile
    ]
    loft(rings, k, c, smooth=True)


def tangent_frame(vs, indices):
    """Accumulate UV derivatives on each hard-edged island, splitting mirrored seams."""
    def normalize(rows):
        return rows / np.linalg.norm(rows, axis=1, keepdims=True)

    v = vs[indices]
    a, b = v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]
    det = a[:, 6] * b[:, 7] - a[:, 7] * b[:, 6]
    assert np.all(np.abs(det) > 1e-13)
    sign = np.sign(det)
    # Separate triangles whose bitangents would otherwise cancel.
    keys, lookup = np.unique(indices * 2 + (sign < 0)[:, None], return_inverse=True)
    vertices = vs[keys // 2]
    triangles = lookup.reshape(-1, 3)
    du = normalize((a[:, :3] * b[:, 7:8] - b[:, :3] * a[:, 7:8]) / det[:, None])
    tan = np.zeros_like(vertices[:, :3])
    for corner in range(3):
        np.add.at(tan, triangles[:, corner], du)
    normals = vertices[:, 3:6]
    tan = normalize(tan - normals * (tan * normals).sum(axis=1, keepdims=True))
    frame = np.column_stack((tan, 1 - 2 * (keys % 2))).astype("<f4")
    assert np.isfinite(frame).all()
    return vertices, triangles, frame


def save():
    G = dict(
        asset=dict(version="2.0", generator="DN1A • road furniture"),
        scene=0,
        scenes=[dict(nodes=list(range(len(parts))))],
        nodes=[],
        meshes=[],
        accessors=[],
        bufferViews=[],
        images=[],
        textures=[],
        materials=[],
    )
    buf = bytearray()

    def view(data, **kw):
        while len(buf) % 4:
            buf.append(0)
        G["bufferViews"].append(dict(buffer=0, byteLength=len(data), byteOffset=len(buf), **kw))
        buf.extend(data)
        return len(G["bufferViews"]) - 1

    def acc(view, count, t, ct, **kw):
        G["accessors"].append(dict(bufferView=view, count=count, type=t, componentType=ct, **kw))
        return len(G["accessors"]) - 1

    for i, k in enumerate(["color", "normal", "orm"]):
        G["images"].append(
            dict(
                name="DN1A_" + k,
                bufferView=view((D / (k + ".jpg")).read_bytes()),
                mimeType="image/jpeg",
            )
        )
        G["textures"].append(dict(source=i))
    G["materials"].append(
        dict(
            name="DN1A • roadside",
            pbrMetallicRoughness=dict(
                baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)
            ),
            normalTexture=dict(index=1, scale=0.85),
        )
    )
    report = {}
    for name, (V, I, L) in parts.items():
        vs = np.array(V)
        # Trim the millimetric overhang of canted rails, rubble and pole feet.
        vs[:, 1] = np.maximum(vs[:, 1], 0)
        if name == "lattice_pylon":
            vs[:, 1] = np.minimum(vs[:, 1], 28)
        if name.startswith("fence_") or name.startswith("parapet_"):
            vs[:, 2] = np.clip(vs[:, 2], -3 if name.startswith("fence_") else -4, 0)
        # Warped rubble polygons and drooping straw can fold past the fan axis.
        # Check every triangle against the intended outward shading hemisphere.
        indices = np.array(I).reshape(-1, 3)
        points = vs[indices, :3]
        cross = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
        flip = (cross * vs[indices, 3:6].mean(axis=1)).sum(axis=1) < 0
        indices[flip] = indices[flip, ::-1]
        vs, indices, tangents = tangent_frame(vs, indices)
        I = indices.ravel()
        assert np.isfinite(vs).all(), name
        lo = vs[:, :3].min(0)
        hi = vs[:, :3].max(0)
        report[name] = dict(
            tris=len(I) // 3, vertices=len(vs), min=lo.round(5).tolist(), max=hi.round(5).tolist()
        )
        print(name, len(I) // 3, np.round(hi - lo, 3))
        attr = {"TANGENT": acc(view(tangents.tobytes(), target=34962), len(vs), "VEC4", 5126)}
        for key, b, e, t in [
            ("POSITION", 0, 3, "VEC3"),
            ("NORMAL", 3, 6, "VEC3"),
            ("TEXCOORD_0", 6, 8, "VEC2"),
            ("COLOR_0", 8, 12, "VEC4"),
        ]:
            data = vs[:, b:e].astype("u1" if b == 8 else "<f4")
            args = (
                dict(min=data.min(0).tolist(), max=data.max(0).tolist())
                if b == 0
                else dict(normalized=True)
                if b == 8
                else {}
            )
            attr[key] = acc(
                view(data.tobytes(), target=34962), len(vs), t, 5121 if b == 8 else 5126, **args
            )
        ix = acc(view(np.array(I, dtype="<u2").tobytes(), target=34963), len(I), "SCALAR", 5123)
        G["nodes"].append(dict(name=name, mesh=len(G["meshes"])))
        G["meshes"].append(dict(name=name, primitives=[dict(attributes=attr, indices=ix, material=0)]))
    while len(buf) % 4:
        buf.append(0)
    G["buffers"] = [dict(byteLength=len(buf))]
    js = json.dumps(G, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    Path("kit.glb").write_bytes(
        struct.pack("<4s4I", b"glTF", 2, len(js) + len(buf) + 28, len(js), 0x4E4F534A)
        + js
        + struct.pack("<I4s", len(buf), b"BIN\0")
        + buf
    )
    (D / "stats.json").write_text(json.dumps(report, indent=2))
