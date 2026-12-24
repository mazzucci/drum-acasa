import json
import struct
from pathlib import Path

import numpy as np

V = np.asarray


def load(name):
    b = Path("traffic_" + name + ".glb").read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20 : 20 + n])
    data = b[28 + n :]

    def access(i):
        e = j["accessors"][i]
        v = j["bufferViews"][e["bufferView"]]
        a = np.frombuffer(
            data,
            dtype={5126: "<f4", 5123: "<u2"}[e["componentType"]],
            count=e["count"] * (3 if e["type"] == "VEC3" else 1),
            offset=v["byteOffset"],
        )
        return a.reshape(-1, 3)

    out = []

    def rec(i, T):
        nd = j["nodes"][i]
        origin = V(nd["translation"]) + T
        for p in j["meshes"][nd["mesh"]]["primitives"]:
            xyz = access(p["attributes"]["POSITION"]) + origin
            out.append(
                (
                    nd["name"],
                    j["materials"][p["material"]]["name"],
                    xyz[:, [0, 2, 1]] * [-1, 1, 1],
                    access(p["indices"]),
                )
            )
        for child in nd.get("children", []):
            rec(child, origin)

    rec(0, 0)
    return out
