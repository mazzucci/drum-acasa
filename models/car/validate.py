"""Offline GLB, geometry, node and PBR smoke test, including all embedded images."""

import json, struct, io
import numpy as np
from PIL import Image
from pathlib import Path

expected = set(
    "body glass chrome lights_head lights_brake wheel_fl wheel_fr wheel_rl wheel_rr interior rack steering_wheel".split()
)


def check(file):
    raw = Path(file).read_bytes()
    magic, ver, total, size, typ = struct.unpack_from("<4sIII4s", raw)
    assert magic == b"glTF" and typ == b"JSON" and ver == 2 and total == len(raw)
    d = json.loads(raw[20 : 20 + size])
    length, typ = struct.unpack_from("<I4s", raw, size + 20)
    assert typ == b"BIN\0" and length == len(raw) - size - 28
    b = memoryview(raw)[size + 28 :]

    def view(i):
        v = d["bufferViews"][i]
        return b[v["byteOffset"] : v["byteOffset"] + v["byteLength"]]

    def acc(i):
        a = d["accessors"][i]
        return np.frombuffer(
            view(a["bufferView"]), dtype={5123: "<u2", 5126: "<f4"}[a["componentType"]]
        ).reshape(a["count"], -1)

    assert set(d.get("extensionsUsed", [])) <= {"KHR_materials_clearcoat"}
    assert {n["name"] for n in d["nodes"]} == expected
    assert any(m["name"] == "paint" for m in d["materials"])
    images = {}
    for im in d.get("images", []):
        assert im["mimeType"] in ["image/png", "image/jpeg"]
        pic = Image.open(io.BytesIO(view(im["bufferView"])))
        pic.load()
        assert max(pic.size) <= 2048
        images[im["name"]] = list(pic.size)
    count = {}
    prims = 0
    bounds = {}
    shell = []
    for node in d["nodes"]:
        key = node["name"]
        o = node["translation"]
        if key.startswith("wheel_"):
            assert "rotation" not in node
            assert np.allclose(
                o,
                [
                    0.656 * (-1 if key[-1] == "l" else 1),
                    0.289,
                    1.2205 * (-1 if key[-2] == "f" else 1),
                ],
            )
        count[key] = 0
        pos = []
        for p in d["meshes"][node["mesh"]]["primitives"]:
            assert p.get("mode", 4) == 4
            prims += 1
            attrs = {k: acc(j) for k, j in p["attributes"].items()}
            idx = acc(p["indices"]).ravel()
            assert len(idx) % 3 == 0
            v = attrs["POSITION"]
            n = attrs["NORMAL"]
            assert idx.max() < len(v) and all(
                len(a) == len(v) and np.isfinite(a).all() for a in attrs.values()
            )
            assert np.max(abs(np.linalg.norm(n, axis=1) - 1)) < 1e-5
            if "TANGENT" in attrs:
                t = attrs["TANGENT"]
                assert np.max(abs((t[:, :3] * n).sum(1))) < 1e-4
                assert (
                    np.max(abs(np.linalg.norm(t[:, :3], axis=1) - 1)) < 1e-5
                    and (np.abs(t[:, 3]) == 1).all()
                )
            count[key] += len(idx) // 3
            pos.append(v + o)
            if d["materials"][p["material"]]["name"] == "paint":
                shell.append(v)
        pos = np.vstack(pos)
        bounds[key] = [pos.min(0).tolist(), pos.max(0).tolist()]
    shell = np.vstack(shell)
    dim = np.array(bounds["chrome"])
    wheel = np.array(bounds["wheel_fl"])
    total = sum(count.values())
    print(file, len(raw), "bytes", total, "triangles", prims, "primitives", len(images), "images")
    print("paint bounds", shell.min(0), shell.max(0), "extremes", dim[:, 2])
    print("hubs", wheel, "wheelbase and track OK")
    assert (11000 <= total <= 13000) if "lod" in file else (70000 <= total <= 120000)
    assert abs(np.ptp(dim[:, 2]) - 4.34) < 0.0001 and abs(wheel[0, 1]) < 0.001
    assert abs(np.ptp(shell[:, 0]) - 1.636) < 0.008 and abs(shell[:, 1].max() - 1.435) < 0.005
    return dict(
        file=file,
        bytes=len(raw),
        triangles=total,
        primitives=prims,
        counts=count,
        images=images,
        bounds=bounds,
    )


if __name__ == "__main__":
    Path("work").mkdir(exist_ok=True)
    Path("work/results.json").write_text(
        json.dumps([check(f) for f in ["car.glb", "car_lod.glb"]], indent=2)
    )
