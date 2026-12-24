"""Small procedural mesh and GLB writer. Coordinates in metres, X right, Y forward, Z up."""

import io
import json
import struct
from collections import defaultdict
from math import atan2, cos, pi, sin

import numpy as np

V = lambda p: np.array(p, dtype=float)
X, Y, Z = np.eye(3)


def unit(v):
    return v / max(np.linalg.norm(v), 1.0e-12)


def linear(h):
    return [((int(h[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)]


def xyz(a):
    return np.stack([a[..., 0], a[..., 2], -a[..., 1]], axis=-1)


def init():
    global parts, origins, mat, images, active, angles
    angles = {}
    parts = defaultdict(lambda: defaultdict(list))
    origins = {}
    mat = {}
    images = {}
    active = "body"


def node(n, o=(0, 0, 0)):
    global active
    active = n
    origins[n] = V(o)


def spin_axis(d):
    """Set local glTF +Z to the tilted steering column, preserving bind pose."""
    assert abs(d[0]) < 1e-8
    angles[active] = atan2(-d[2], -d[1])


def texture(n, im):
    f = io.BytesIO()
    im.save(f, format="PNG", optimize=True)
    images[n] = f.getvalue()
    return n


def material(n, h, rough=0.45, metal=0, alpha=1, tex=None, coat=0, emit=0):
    p = dict(baseColorFactor=linear(h) + [alpha], metallicFactor=metal, roughnessFactor=rough)
    if tex:
        p["baseColorTexture"] = dict(index=list(images).index(tex))
    m = dict(name=n, pbrMetallicRoughness=p, doubleSided=True)
    if coat:
        m["extensions"] = {
            "KHR_materials_clearcoat": dict(clearcoatFactor=coat, clearcoatRoughnessFactor=0.19)
        }
    if alpha < 1:
        m["alphaMode"] = "BLEND"
    if emit:
        m["emissiveFactor"] = [a * emit for a in linear(h)]
    mat[n] = m
    return n


def add(m, v, t, n=None, uv=None):
    v = V(v)
    t = np.asarray(t, dtype=int).reshape(-1, 3)
    c = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    keep = np.linalg.norm(c, axis=1) > 1.0e-10
    if n is None:
        n = np.zeros_like(v)
        for i in range(3):
            np.add.at(n, t[:, i], c)
    else:
        n = V(n)
    lens = np.linalg.norm(n, axis=1)
    n[lens < 1.0e-10] = Z
    n /= np.linalg.norm(n, axis=1)[:, None]
    if m == "paint":
        uv = np.stack(
            [
                0.5 + v[:, 1] / 4.6,
                1 - v[:, 2] / 1.6 + v[:, 0] * np.clip((v[:, 2] - 0.715) * 4, 0, 1) * 0.133,
            ],
            axis=-1,
        )
    elif m == "brightwork":
        uv = np.column_stack([v[:, 0] * 4.2 + v[:, 1] * 3.8, v[:, 2] * 4.2 + v[:, 1] * 1.43])
    elif uv is None and "baseColorTexture" in mat[m]["pbrMetallicRoughness"]:
        uv = np.stack([v[:, 1] * 0.75 + v[:, 0] * 0.75, 1 - v[:, 2]], axis=-1)
    parts[active][m].append((v, t[keep], n, uv))


def face(m, pts, uv=None, flip=False):
    if flip:
        pts = pts[::-1]
        uv = uv[::-1] if uv is not None else None
    add(m, pts, [(0, i, i + 1) for i in range(1, len(pts) - 1)], uv=uv)


def quad(m, a, b, c, d, flip=False):
    face(m, [a, b, c, d], [(0, 1), (1, 1), (1, 0), (0, 0)], flip)


def grid(m, pts, wrap=False, flip=False, n=None, uv=None):
    a = V(pts)
    h, w, _ = a.shape
    i, j = np.mgrid[: h - 1, : w if wrap else w - 1]
    p = (i * w + j).ravel()
    q = (i * w + (j + 1) % w).ravel()
    t = np.stack([p, q, q + w, p, q + w, p + w], axis=1).reshape(-1, 3)
    if flip:
        t = t[:, ::-1]
    add(
        m,
        a.reshape(-1, 3),
        t,
        None if n is None else V(n).reshape(-1, 3),
        None if uv is None else V(uv).reshape(-1, 2),
    )


def axes(d):
    d = unit(V(d))
    u = unit(np.cross(Y if abs(d[1]) < 0.9 else Z, d))
    return u, np.cross(d, u), d


def rings(m, c, axis, profile, k=16, rev=False, cap=False):
    # Axial ordinate, radius. Profile travels in positive axial direction.
    u, v, d = axes(axis)
    a = np.arange(k) * 2 * pi / k
    dirs = np.outer(np.cos(a), u) + np.outer(np.sin(a), v)
    rows = [c + t * d + r * dirs for t, r in profile]
    grid(m, rows, True, rev)
    if cap:
        face(m, rows[0], flip=not rev)
        face(m, rows[-1], flip=rev)


def cyl(m, a, b, r, k=12, r2=None):
    a = V(a)
    d = V(b) - a
    rings(m, a, d, [(0, r), (np.linalg.norm(d), r if r2 is None else r2)], k, cap=True)


def tube(m, pts, r, k=6, closed=False):
    p = V(pts)
    rows = []
    norm = []
    u = None
    for i, c in enumerate(p):
        a = unit(c - p[i - 1]) if i or closed else unit(p[1] - c)
        b = unit(p[(i + 1) % len(p)] - c) if i + 1 < len(p) or closed else a
        d = unit(a + b)
        u = axes(d)[0] if u is None else unit(u - np.dot(u, d) * d)
        v = np.cross(d, u)
        ang = np.arange(k) * 2 * pi / k
        dirs = np.outer(np.cos(ang), u) + np.outer(np.sin(ang), v)
        rows.append(c + r * dirs)
        norm.append(dirs)
    if closed:
        rows.append(rows[0])
        norm.append(norm[0])
    grid(m, rows, True, n=norm)


def hoop(m, c, d, R, r, k=32, l=6):
    u, v, _ = axes(d)
    tube(
        m, [c + R * (cos(i * 2 * pi / k) * u + sin(i * 2 * pi / k) * v) for i in range(k)], r, l, True
    )


I = np.eye(3)


def rot(axis, a):
    i = (axis + 1) % 3
    j = (i + 1) % 3
    A = I.copy()
    A[i, i] = A[j, j] = cos(a)
    A[i, j] = -sin(a)
    A[j, i] = sin(a)
    return A


def box(m, c, size, r=0, k=1, A=I):
    c = V(c)
    s = V(size) * 0.5
    r = min(r, min(s) * 0.97)
    if not r:
        for i in range(3):
            u = A[:, (i + 1) % 3] * s[(i + 1) % 3]
            v = A[:, (i + 2) % 3] * s[(i + 2) % 3]
            d = A[:, i] * s[i]
            for f in [-1, 1]:
                p = c + d * f
                quad(m, p - u - v, p + u - v, p + u + v, p - u + v, f < 0)
        return
    # Rounded cuboid with analytic normals at the fillets and planar end caps.
    dirs = []
    base = []
    for j, (x, y) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
        for a in np.linspace(j * pi / 2, (j + 1) * pi / 2, k + 1):
            dirs.append([cos(a), sin(a), 0])
            base.append([(s[0] - r) * x, (s[1] - r) * y, 0])
    base = V(base)
    dirs = V(dirs)
    rows = []
    ns = []
    for sg in [-1, 1]:
        for a in np.linspace(-pi / 2, 0, k + 1) if sg < 0 else np.linspace(0, pi / 2, k + 1):
            n = cos(a) * dirs + sin(a) * Z
            rows.append(c + (base + sg * (s[2] - r) * Z + r * n) @ A.T)
            ns.append(n @ A.T)
    grid(m, rows, True, n=ns)
    for i in (0, -1):
        face(m, rows[i], flip=i == 0)


def tangent_frame(a, t):
    """Angle-averaged UV derivatives, with separate corners on mirrored islands."""
    v, n, uv = a[:, :3].astype(float), a[:, 3:6].astype(float), a[:, 6:].astype(float)
    du, dv = (uv[t[:, j]] - uv[t[:, 0]] for j in (1, 2))
    pu, pv = (v[t[:, j]] - v[t[:, 0]] for j in (1, 2))
    det = du[:, 0] * dv[:, 1] - du[:, 1] * dv[:, 0]
    inv = np.where(abs(det) > 1e-12, 1 / np.where(det == 0, 1, det), 0)[:, None]
    dp = (pu * dv[:, 1, None] - pv * du[:, 1, None]) * inv
    dq = (pv * du[:, 0, None] - pu * dv[:, 0, None]) * inv
    orient = np.sum(np.cross(dp, dq) * n[t].sum(axis=1), axis=1) < 0
    remap, idx = np.unique(t + len(a) * orient[:, None], return_inverse=True)
    idx = idx.reshape(-1, 3)
    A = a[remap % len(a)]
    N = n[remap % len(a)]
    S = np.zeros_like(N)
    dp /= np.maximum(1.0e-12, np.linalg.norm(dp, axis=1)[:, None])
    for i in range(3):
        x = v[t[:, (i + 1) % 3]] - v[t[:, i]]
        y = v[t[:, (i + 2) % 3]] - v[t[:, i]]
        ang = np.arctan2(np.linalg.norm(np.cross(x, y), axis=1), (x * y).sum(1))
        np.add.at(S, idx[:, i], dp * ang[:, None])
    N /= np.linalg.norm(N, axis=1)[:, None]
    S -= N * (S * N).sum(axis=1)[:, None]
    bad = np.linalg.norm(S, axis=1) < 1.0e-8
    S[bad] = np.cross(N[bad], np.eye(3)[np.argmin(abs(N[bad]), axis=1)])
    S /= np.linalg.norm(S, axis=1)[:, None]
    return A, idx, np.column_stack([S, np.where(remap >= len(a), -1, 1)])


def save(name):
    # A distance mesh may omit entire finishes and maps.
    used = {k for g in parts.values() for k in g}
    materials = {k: m for k, m in mat.items() if k in used}
    texrefs = [
        p[k]
        for m in materials.values()
        for p in [m, m["pbrMetallicRoughness"]]
        for k in ("baseColorTexture", "normalTexture")
        if k in p
    ]
    used_images = sorted(set(t["index"] for t in texrefs))
    output_images = {k: b for i, (k, b) in enumerate(images.items()) if i in used_images}
    for t in texrefs:
        t["index"] = used_images.index(t["index"])
    data = bytearray()
    views = []
    acc = []
    nodes = []
    meshes = []
    stats = {}

    def view(b):
        off = len(data)
        data.extend(b)
        data.extend(b"\0" * (-len(b) % 4))
        views.append(dict(buffer=0, byteOffset=off, byteLength=len(b)))
        return len(views) - 1

    def accessor(a, index=False):
        a = np.array(a, dtype="<u2" if index else "<f4")
        entry = dict(
            bufferView=view(a.tobytes()),
            componentType=5123 if index else 5126,
            count=len(a),
            type="SCALAR" if index else "VEC%d" % a.shape[1],
        )
        if not index:
            entry.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        views[entry["bufferView"]]["target"] = 34963 if index else 34962
        acc.append(entry)
        return len(acc) - 1

    for key, groups in parts.items():
        prim = []
        o = origins.get(key, V([0, 0, 0]))
        stats[key] = 0
        for m, chunks in groups.items():
            vs = []
            ns = []
            ts = []
            uvs = []
            count = 0
            for v, t, n, uv in chunks:
                vs.append(v - o)
                ns.append(n)
                ts.append(t + count)
                count += len(v)
                if uv is not None:
                    uvs.append(uv)
            v = xyz(np.vstack(vs))
            n = xyz(np.vstack(ns))
            t = np.vstack(ts)
            if key in angles:
                v = v @ rot(0, angles[key])
                n = n @ rot(0, angles[key])
            # Weld only identical corners, preserving UV seams and hard normals.
            textured = "baseColorTexture" in mat[m]["pbrMetallicRoughness"]
            a = np.column_stack([v, n, np.vstack(uvs)] if textured else [v, n]).astype("f")
            a, inv = np.unique(a, axis=0, return_inverse=True)
            t = inv.reshape(-1)[t]
            tan = None
            if "normalTexture" in mat[m]:
                a, t, tan = tangent_frame(a, t)
            assert len(a) < 65536
            attrs = {"POSITION": accessor(a[:, :3]), "NORMAL": accessor(a[:, 3:6])}
            if tan is not None:
                attrs["TANGENT"] = accessor(tan)
            if textured:
                attrs["TEXCOORD_0"] = accessor(a[:, 6:])
            prim.append(
                dict(
                    attributes=attrs,
                    indices=accessor(t.ravel(), True),
                    material=list(materials).index(m),
                )
            )
            stats[key] += len(t)
        nodes.append(dict(name=key, translation=xyz(o).tolist(), mesh=len(meshes)))
        meshes.append(dict(name=key, primitives=prim))
        if key in angles:
            a = angles[key] / 2
            nodes[-1]["rotation"] = [sin(a), 0, 0, cos(a)]
    doc = dict(
        asset={"version": "2.0", "generator": "DN1A / procedural coachwork"},
        scene=0,
        scenes=[dict(nodes=list(range(len(nodes))))],
        nodes=nodes,
        meshes=meshes,
        materials=list(materials.values()),
        bufferViews=views,
        accessors=acc,
        extensionsUsed=["KHR_materials_clearcoat"],
    )
    if output_images:
        doc["images"] = [
            dict(name=k, bufferView=view(b), mimeType="image/png") for k, b in output_images.items()
        ]
        doc["textures"] = [dict(source=i) for i in range(len(output_images))]
    doc["buffers"] = [dict(byteLength=len(data))]
    raw = json.dumps(doc, separators=(",", ":")).encode()
    raw += b" " * (-len(raw) % 4)
    with open(name + ".glb", "wb") as f:
        f.write(
            struct.pack("<4s3I", b"glTF", 2, 28 + len(data) + len(raw), len(raw))
            + b"JSON"
            + raw
            + struct.pack("<I4s", len(data), b"BIN\0")
            + data
        )
        print(name, f.tell(), sum(stats.values()), stats)
