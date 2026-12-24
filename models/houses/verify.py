"""Validate the delivered bytes, independently of the model builder."""

import io
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image


def verify():
    glb = Path("houses.glb").read_bytes()
    magic, version, total, jlen, chunk = struct.unpack_from("<4s4I", glb)
    assert (magic, version, total, chunk) == (b"glTF", 2, len(glb), 0x4E4F534A)
    data = json.loads(glb[20 : 20 + jlen])
    length, kind = struct.unpack_from("<I4s", glb, 20 + jlen)
    buf = glb[28 + jlen :]
    assert kind == b"BIN\0" and length == len(buf) == data["buffers"][0]["byteLength"]
    assert "extensionsUsed" not in data and "uri" not in data["buffers"][0]

    def view(i):
        v = data["bufferViews"][i]
        k = v["byteOffset"]
        return buf[k : k + v["byteLength"]]

    def array(i):
        a = data["accessors"][i]
        v = np.frombuffer(view(a["bufferView"]), dtype={5123: "<u2", 5126: "<f4"}[a["componentType"]])
        assert np.isfinite(v).all()
        return v.reshape(a["count"], -1)

    assert len(data["textures"]) == len(data["images"]) == 3
    for a in data["images"]:
        raw = view(a["bufferView"])
        im = Image.open(io.BytesIO(raw))
        assert im.size == (2048, 2048) and im.format in ["JPEG", "PNG"]
        im.verify()
        print(a["name"], len(raw), "bytes")
    assert sorted(m["name"] for m in data["materials"]) == sorted(
        "wall roof wood stone window metal trim".split()
    )
    for m in data["materials"]:
        p = m["pbrMetallicRoughness"]
        assert (
            p["baseColorTexture"]["index"],
            m["normalTexture"]["index"],
            p["metallicRoughnessTexture"]["index"],
        ) == (0, 1, 2)
    names = "house_old_a house_old_b house_80s_a house_80s_b house_new_a house_new_b chalet_a chalet_b block_a shed_a shed_b shop_a gas_station church_a".split()
    assert sorted(n["name"] for n in data["nodes"]) == sorted(names)
    assert sorted(data["scenes"][0]["nodes"]) == list(range(14))
    tally = 0
    for n in data["nodes"]:
        assert not set(n).intersection(("translation", "scale", "matrix", "rotation", "children"))
        name = n["name"]
        count = 0
        points = []
        for p in data["meshes"][n["mesh"]]["primitives"]:
            a = {k: array(i) for k, i in p["attributes"].items()}
            P, N, T, U, C = [a[k] for k in ("POSITION", "NORMAL", "TANGENT", "TEXCOORD_0", "COLOR_0")]
            I = array(p["indices"]).reshape(-1, 3)
            assert I.max() < len(P) == len(N) == len(T) == len(U) == len(C)
            count += len(I)
            points.extend(P)
            assert 0 <= U.min() <= U.max() <= 1 and 0 <= C.min() <= C.max() <= 1
            assert np.allclose(np.linalg.norm(N, axis=1), 1)
            assert np.allclose(np.linalg.norm(T[:, :3], axis=1), 1) and np.all(np.abs(T[:, 3]) == 1)
            assert abs((N * T[:, :3]).sum(1)).max() < 0.0001
            x, y, z = P[I].transpose(1, 0, 2)
            dots = (np.cross(y - x, z - x) * N[I[:, 0]]).sum(1)
            if np.any(dots <= 0):
                print("Bad face", name, p["material"], P[I[dots <= 0]][:2])
            assert dots.min() > 0
        h = np.array(points)[:, 1]
        assert h.min() == 0 and (name != "church_a" or h.max() == 22)
        print(name, count, round(float(h.max()), 3))
        assert 1000 <= count <= 4000
        tally += count
    print("Total", tally, "triangles,", total, "bytes")


if __name__ == "__main__":
    verify()
