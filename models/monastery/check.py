"""Sanity checks for the two binary glTF files. Also prints measured bounds and budgets."""

import io, json, struct
import numpy as np
from PIL import Image
from pathlib import Path


def verify(path):
    raw = Path(path).read_bytes()
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", raw)
    assert (magic, version, size, kind) == (b"glTF", 2, len(raw), b"JSON")
    gltf = json.loads(raw[20 : 20 + length])
    n, typ = struct.unpack_from("<I4s", raw, 20 + length)
    buf = raw[28 + length :]
    assert typ == b"BIN\0" and len(buf) == n and len(gltf["buffers"]) == 1 and "extensionsUsed" not in gltf

    def view(i):
        v = gltf["bufferViews"][i]
        u = v["byteOffset"]
        b = v["byteLength"]
        assert u % 4 == 0 and u + b <= len(buf)
        return buf[u : u + b]

    def arr(i):
        a = gltf["accessors"][i]
        b = np.frombuffer(view(a["bufferView"]), {5126: "<f4", 5123: "<u2", 5121: "u1"}[a["componentType"]])
        return b.reshape((a["count"], -1))

    assert [i["name"] for i in gltf["nodes"]] == [
        "church",
        "belltower",
        "cells_south",
        "cells_north",
        "wing_east",
        "small_buildings",
        "wall",
        "garden",
    ]
    assert len(gltf["images"]) == 3
    for i in gltf["images"]:
        im = Image.open(io.BytesIO(view(i["bufferView"])))
        assert im.format in ("PNG", "JPEG") and max(im.size) <= 2048
        print(i["name"], im.size, im.format)
        im.verify()
    total = 0
    draws = 0
    for o in gltf["nodes"]:
        assert set(o) == {"mesh", "name"}
        ct = 0
        points = []
        bad = 0
        for prim in gltf["meshes"][o["mesh"]]["primitives"]:
            draws += 1
            d = {k: arr(v) for k, v in prim["attributes"].items()}
            p = d["POSITION"]
            points.append(p)
            idx = arr(prim["indices"]).reshape(-1, 3)
            assert len(np.unique(np.sort(idx, axis=1), axis=0)) == len(idx)
            ct += len(idx)
            assert idx.max() < len(p) and all(len(x) == len(p) and np.isfinite(x).all() for x in d.values())
            assert np.allclose(np.linalg.norm(d["NORMAL"], axis=1), 1, atol=1e-5)
            tangent = d["TANGENT"]
            assert np.allclose(np.linalg.norm(tangent[:, :3], axis=1), 1, atol=1e-5)
            assert np.all(abs(tangent[:, 3]) == 1)
            assert np.max(abs(np.sum(tangent[:, :3] * d["NORMAL"], axis=1))) < 1e-5
            assert d["TEXCOORD_0"].min() >= 0 and d["TEXCOORD_0"].max() <= 1
            a, b, c = p[idx].transpose(1, 0, 2)
            bad += np.count_nonzero(np.linalg.norm(np.cross(b - a, c - a), axis=1) < 1e-9)
        assert bad == 0
        p = np.vstack(points)
        total += ct
        print("%-16s %6d   max height %5.2f   degenerate %d" % (o["name"], ct, p[:, 1].max(), bad))
    print(path, len(raw), "bytes,", total, "triangles,", draws, "primitives")
    assert total < 4000 if "far" in path else 30000 <= total <= 80000


if __name__ == "__main__":
    for name in ["monastery.glb", "monastery_far.glb"]:
        verify(name)
