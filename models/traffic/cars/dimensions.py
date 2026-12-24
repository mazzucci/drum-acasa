"""All dimensions in metres. X to vehicle left, Y aft from front axle, Z up."""

from types import SimpleNamespace

# Wheelbase, length, body width, height (sheet metal), front overhang, tire radius/width, track.
TABLE = {
    "sedan": (2.630, 4.247, 1.742, 1.534, 0.774, 0.305, 0.185, 1.478, "aab6c3", "steel"),
    "suv": (2.673, 4.315, 1.822, 1.625, 0.822, 0.343, 0.215, 1.56, "6c7962", "alloy"),
    "hatch": (2.511, 4.149, 1.735, 1.439, 0.814, 0.302, 0.195, 1.513, "355e89", "star"),
}


def dims(k):
    a = SimpleNamespace(**dict(zip("wb L W H fo r tw tr color style".split(), TABLE[k])))
    a.name = k
    a.w = a.W / 2
    a.F = -a.fo
    a.E = a.L - a.fo
    a.log = k == "sedan"
    a.suv = k == "suv"
    a.golf = k == "hatch"
    return a
