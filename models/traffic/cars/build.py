import json
import sys
from pathlib import Path

import numpy as np

from coach import Shell, both
from dimensions import TABLE
from ends import nose


def make(k):
    c = Shell(k)
    m = c.m
    for s in both:
        c.sides(s)
    c.cabin()
    for h in both:
        nose(c, h)
    # Enforce the surveyed bumper-to-bumper length on all the associated landmarks too.
    xyz = np.concatenate(
        [p[0] for (node, mat), a in m.parts.items() for p in a if not node.startswith("wheel")]
    )
    lo, hi = xyz[:, 1].min(), xyz[:, 1].max()

    def fit(q):
        a = np.atleast_2d(q).copy()
        y = a[:, 1]
        y += (c.F - lo) * np.clip((c.F + 0.48 - y) / (c.F + 0.48 - lo), 0, 1) + (c.E - hi) * np.clip(
            (y - c.E + 0.48) / (hi - c.E + 0.48), 0, 1
        )
        return a.reshape(np.shape(q)).tolist()

    m.fitted_length(c.F, c.E)
    Path("work/" + k + ".json").write_text(
        json.dumps(
            {a: {v: fit(q) for v, q in d.items()} for a, d in [("marks", c.marks), ("paths", c.paths)]},
            indent=1,
        )
    )
    m.save()


if __name__ == "__main__":
    for k in sys.argv[1:] or TABLE:
        make(k)
