"""Read back binary glTF accessors and check runtime budgets and placement."""

import struct, json, io
from pathlib import Path
from PIL import Image
import numpy as np

raw = Path("kit.glb").read_bytes()
magic, ver, length, n, tag = struct.unpack_from("<4s4I", raw)
assert magic == b"glTF" and ver == 2 and length == len(raw) and tag == 0x4E4F534A
g = json.loads(raw[20 : 20 + n])
blob = raw[28 + n :]
assert len(blob) == g["buffers"][0]["byteLength"] and not g.get("extensionsUsed")
assert len(g["materials"]) == 1 and len(g["images"]) == 3


def view(i):
    v = g["bufferViews"][i]
    return blob[v["byteOffset"] : v["byteOffset"] + v["byteLength"]]


def array(i):
    a = g["accessors"][i]
    return np.frombuffer(
        view(a["bufferView"]), dtype={5126: "<f4", 5123: "<u2", 5121: "u1"}[a["componentType"]]
    ).reshape(a["count"], -1)


for img in g["images"]:
    b = view(img["bufferView"])
    im = Image.open(io.BytesIO(b))
    assert im.size == (2048, 2048) and im.format == "JPEG"
    im.verify()
    print(img["name"], len(b))
assert len(g["nodes"]) == len(g["meshes"]) == len(set(g["scenes"][0]["nodes"])) == 35
t = 0
for node in g["nodes"]:
    k = node["name"]
    assert set(node) == {"name", "mesh"}
    (p,) = g["meshes"][node["mesh"]]["primitives"]
    assert p["material"] == 0
    a = p["attributes"]
    v = array(a["POSITION"])
    i = array(p["indices"]).reshape(-1, 3)
    norm = array(a["NORMAL"])
    tangents = array(a["TANGENT"])
    assert np.allclose(np.linalg.norm(tangents[:, :3], axis=1), 1)
    assert np.max(np.abs((tangents[:, :3] * norm).sum(axis=1))) < 1e-5
    assert np.all(np.abs(tangents[:, 3]) == 1)
    uv = array(a["TEXCOORD_0"])
    assert i.max() < len(v) and 200 <= len(i) <= 1500 and np.isfinite(v).all()
    assert np.allclose(np.linalg.norm(norm, axis=1), 1) and uv.min() >= 0 and uv.max() <= 1
    t += len(i)
    assert abs(v[:, 1].min()) < 0.0001, k
    if k in ("pole_concrete", "pole_wood", "lattice_pylon"):
        assert (
            abs(v[:, 1].max() - {"pole_concrete": 9, "pole_wood": 8, "lattice_pylon": 28}[k]) < 0.0001
        )
    if k.startswith("fence_") or k.startswith(
        ("rail_", "bridge_", "parapet_", "retaining_", "curb_", "posts_", "barrier_")
    ):
        pitch = (
            3 if k.startswith("fence_") or k == "bridge_rail_yellow" else 2.25 if k == "rail_end" else 4
        )
        assert v[:, 2].min() >= -pitch and v[:, 2].max() <= 0, k
        if k not in ["parapet_blocks", "posts_white"]:
            assert np.ptp(v[:, 2]) >= pitch - 0.005
    cross = np.cross(v[i[:, 1]] - v[i[:, 0]], v[i[:, 2]] - v[i[:, 0]])
    zero = (np.linalg.norm(cross, axis=1) < 1e-10).sum()
    inverted = (np.sum(cross * norm[i].mean(axis=1), axis=1) <= 0).sum()
    assert not zero and not inverted, (k, zero, inverted)
print(len(g["nodes"]), "parts,", t, "triangles,", length, "bytes")
