"""Check the glTF container, scene graph, world bounds, hubs and texture contract."""

import io
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from match import load, points, sets
from roadcars import spec


def verify(name, strict=True):
    f = Path(("" if name == "cart" else "traffic_") + name + ".glb")
    data = f.read_bytes()
    magic, v, n, jlen, t = struct.unpack_from("<4sIIII", data)
    assert (magic, v, n, t) == (b"glTF", 2, len(data), 0x4E4F534A)
    j = json.loads(data[20 : 20 + jlen])
    b = data[28 + jlen :]
    assert len(j["images"]) == len(j["textures"]) == 1 and not j.get("extensionsUsed")
    assert len(j["buffers"]) == 1 and "uri" not in j["buffers"][0]
    view = j["bufferViews"][j["images"][0]["bufferView"]]
    with Image.open(io.BytesIO(b[view["byteOffset"] : view["byteOffset"] + view["byteLength"]])) as im:
        assert max(im.size) <= 1024 and im.format == "JPEG"
        im.verify()
    for mesh in j["meshes"]:
        for primitive in mesh["primitives"]:
            assert primitive.get("mode", 4) == 4
            for semantic, idx in primitive["attributes"].items():
                a = j["accessors"][idx]
                bv = j["bufferViews"][a["bufferView"]]
                assert (bv["byteOffset"] + a.get("byteOffset", 0)) % 4 == 0
                if semantic == "COLOR_0":
                    assert a["type"] == "VEC4" and a["normalized"]
    nodes = {nd["name"]: nd for nd in j["nodes"]}
    assert len(nodes) == len(j["nodes"]) and {"body", "lights_head", "lights_brake"} <= nodes.keys()
    assert nodes["body"]["translation"] == [0, 0, 0] and any(m["name"] == "paint" for m in j["materials"])
    assert j["scenes"][0]["nodes"] == [0] and j["nodes"][0]["name"] == "body"
    parent = {j["nodes"][i]["name"]: nd["name"] for nd in nodes.values() for i in nd.get("children", [])}
    if name == "cart":
        assert parent["horse"] == "body"
        for limb in ("front_L", "front_R", "hind_L", "hind_R"):
            assert parent["leg_" + limb] == "horse" and parent["cannon_" + limb] == "leg_" + limb
    wb = points(name)[0]
    axles = {"truck": (0, 3.8, 10.094, 11.404, 12.714), "logs": (0, 4.50, 5.85)}.get(name, (0, wb))
    expected = {f"wheel_{side}{round(mm * 1000)}": mm - wb / 2 for side in ["L", "R"] for mm in axles}
    assert {k for k in nodes if k.startswith("wheel_")} == expected.keys()
    obs = load(name)
    p = np.concatenate([a for _, _, a, _ in obs])
    assert np.isfinite(p).all()
    for k, z in expected.items():
        wh = np.concatenate([a for node, _, a, _ in obs if node == k])
        o = nodes[k]["translation"]
        assert parent[k] == "body" and abs(o[2] - z) < 1e-5
        assert (o[0] < 0) == k.startswith("wheel_L")
        assert abs((wh[:, 1].min() + wh[:, 1].max()) * 0.5 - o[2]) < 0.002
        assert abs(wh[:, 2].min()) < 0.002 and abs(wh[:, 2].max() * 0.5 - o[1]) < 0.002
    for node, mat, a, i in obs:
        assert i.max() < len(a)
    tris = sum(len(i) for _, _, _, i in obs)
    dims = np.ptp(p, 0)
    nominal = spec[name][1] if name in spec else {"logs": 9.36, "truck": 16.5, "cart": 5.885}[name]
    assert abs(p[:, 2].min()) < 0.002 and abs(dims[1] - nominal) < 0.002
    print(f.name, n, tris, "dims", np.round(dims, 3), "primitives", len(obs), flush=True)
    if strict:
        assert 10000 <= tris <= 25000
    return [str(f), n, tris, *np.round(dims, 4).tolist(), len(obs)]


if __name__ == "__main__":
    rows = [verify(k, "--report" not in sys.argv) for k in sets]
    Path("inventory.json").write_text(json.dumps(rows, indent=2) + "\n")
