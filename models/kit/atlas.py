"""Build one opaque triplet. Only CC0 source files are read here."""

import os, json, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

D = Path("build")
D.mkdir(exist_ok=True)
local = Path(os.getenv("PH_SRC", "/mnt/data/projects/drive-lab/assets/src"))
rng = np.random.default_rng(1041)


def source(key, typ="diff"):
    f = local / f"{key}_{typ}.jpg"
    if not f.exists():
        suff = "nor_gl" if typ == "nor" else typ
        f = D / (key + ("" if typ == "diff" else "_" + typ) + ".jpg")
        if not f.exists():
            url = f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{key}/{key}_{suff}_1k.jpg"
            subprocess.run(["curl", "--retry", "3", "-fsSL", url, "-o", str(f)], check=True)
    return Image.open(f).convert("RGB")


def sample(k, size, typ="diff"):
    return np.asarray(source(k, typ).resize(size, Image.Resampling.LANCZOS), dtype="f")


def noise(w, h, s, t=None):
    v = rng.normal(size=(max(2, round(h / (t or s))), max(2, round(w / s)))).astype("f")
    return np.array(Image.fromarray(v).resize((w, h), Image.Resampling.BICUBIC))


def one(x):
    return np.clip(x, 0, 1)


def mix(a, b, t):
    return a + (b - a) * t[..., None]


def byte(v):
    return np.clip(v, 0, 255).astype("uint8")


atlas = [Image.new("RGB", (2048, 2048), c) for c in [(99, 93, 86), (128, 128, 255), (255, 190, 0)]]
rect = {}


def put(k, x, y, c, r=200, m=0, n=None, strength=0.009, wrap=False):
    h, w = c.shape[:2]
    if n is None:
        gy, gx = np.gradient(gaussian_filter(c.mean(2), 0.55))
        v = np.stack([-gx * strength, gy * strength, np.ones_like(gy)], axis=2)
        n = 127.5 + 127.5 * v / np.linalg.norm(v, axis=2, keepdims=True)
    pbr = np.zeros_like(c)
    pbr[:, :, 0] = 255
    pbr[:, :, 1] = r
    pbr[:, :, 2] = m
    for dest, arr in zip(atlas, [c, n, pbr]):
        dest.paste(
            Image.fromarray(
                np.pad(byte(arr), ((8, 8), (8, 8), (0, 0)), mode="wrap" if wrap else "edge")
            ),
            (x, y),
        )
    rect[k] = [x + 8, y + 8, w, h]


for i, (key, k, x, y, W, H) in enumerate(
    [
        ("wall", "rock_wall_08", 0, 0, 1024, 768),
        ("stone", "stone_wall", 0, 768, 1024, 512),
        ("cast", "dirty_concrete", 0, 1280, 512, 768),
        ("wood", "rough_wood", 512, 1280, 512, 768),
        ("white", "dirty_concrete", 1024, 0, 512, 768),
        ("hay", "thatch_roof_angled", 1536, 0, 512, 768),
        ("roof", "grey_roof_tiles", 1536, 1792, 512, 256),
    ]
):
    w = W - 16
    h = H - 16
    sz = w, h
    c = sample(k, sz)
    n = sample(k, sz, "nor")
    g = c.mean(2)
    v = noise(w, h, 25) + noise(w, h, 5) * 0.6 + noise(w, h, 1) * 0.5
    a = np.linspace(0, 1, h)[:, None]
    mask = one((v + 1.5 * a - 2.15) * 1.7)
    moss = sample("concrete_moss", sz) * [1.12, 1.08, 1.25]
    if key == "wall":
        c = c * [1.15, 1.19, 1.23] + 4
        mask = one((v * 0.62 + a * 1.8 - 1.76) * 1.55)
        mask *= np.minimum(1, np.minimum(np.arange(w), np.arange(w)[::-1]) / 42)
        c = mix(c, moss * 0.86, mask * 0.68) * (1 - 0.36 * a**6)[..., None]
    if key == "stone":
        c = mix(c * [0.69, 0.72, 0.77] + (g - 160)[:, :, None] * 0.31, moss, mask * 0.77)
    if key == "cast":
        c = mix(c * 0.91, moss, mask * 0.62)
    if key == "wood":
        c = c * [1.18, 1.14, 1.06] + (g - 102)[:, :, None] * 0.3
    if key == "white":
        c = mix(c * 0.62 + 107, c * 0.84, one((v + 1.55 * a - 2.3) * 1.9))
        c = mix(c, moss, mask * 0.22 * a)
        n = (n - 128) * 0.62 + 128
    if key == "hay":
        c = c * [1.45, 1.19, 0.77] + [13, 9, 4] + (v * 4 + noise(w, h, 3, 56) * 10)[..., None]
        c *= (1 - 0.32 * a**6)[:, :, None]
    put(key, x, y, c, 205 + v * 9, n=n, wrap=key in ["wall", "roof", "hay"])
# Rolled sheet, exposed iron and oxidized zinc. The edges of the long islands
# coincide with folded edges on the rails.
for j, (k, base) in enumerate(
    [
        ("yellow", [231, 193, 57]),
        ("black", [54, 56, 53]),
        ("zinc", [155, 159, 158]),
        ("paint", [204, 203, 195]),
    ]
):
    w, h = 1008, 112
    grain = noise(w, h, 1)
    v = noise(w, h, 18) * 0.65 + noise(w, h, 5) * 0.62 + grain * 0.48
    edge = np.abs(np.linspace(-1, 1, h))[:, None] ** 9
    flow = noise(w, h, 4, 27)
    score = v + 0.43 * flow + edge * 1.39
    scale = 1.95 if j != 2 else 2.93
    chip = one((score - scale) * 4)
    rust = one((score - scale - 0.4) * 3)
    steel = np.array([111, 102, 84]) + v[..., None] * 9
    c = base + (v * (9 if j != 2 else 13) + grain * 4 + flow * 3 + noise(w, h, 68, 9) * 6)[..., None]
    c = mix(mix(c, steel, chip), np.array([128, 62, 23]) + grain[..., None] * 18, rust)
    put(
        k,
        1024,
        768 + j * 128,
        c,
        (111 if j == 2 else 145) + v * 12 + chip * 51,
        (138 if j == 2 else 9) + chip * 35,
        strength=0.006,
    )
# Original road markings, drawn at 4x and reduced. Coordinates in a 240-unit square.
red = (201, 30, 25)
white = (240, 239, 226)
black = (20, 23, 24)


def sign(k):
    size = (960, 960)
    im = Image.new("RGB", size, white)
    d = ImageDraw.Draw(im)

    def line(points, col, width):
        p = [(round(4 * x), round(4 * y)) for x, y in points]
        d.line(p, fill=col, width=round(4 * width), joint="curve")

    def poly(points, col):
        d.polygon([(4 * x, 4 * y) for x, y in points], fill=col)

    def box(a, col, r=0):
        d.rounded_rectangle([4 * q for q in a], radius=r * 4, fill=col)

    def oval(a, col):
        d.ellipse([4 * q for q in a], fill=col)

    if k in ("40", "50", "end", "pass"):
        im.paste(red if k != "end" else (65, 68, 66), (0, 0, *size))
        if k == "end":
            oval((5, 5, 235, 235), white)
            for t in range(-36, 37, 18):
                line([(0, 240 + t), (240, t)], black, 8)
        else:
            oval((23, 23, 217, 217), (246, 187, 32) if k == "40" else white)
        if k in ("40", "50"):
            box((126, 65, 189, 175), black, 31)
            box((143, 81, 172, 159), white if k == "50" else (246, 187, 32), 15)
            if k == "40":
                poly(
                    [
                        (84, 67),
                        (103, 67),
                        (66, 134),
                        (89, 134),
                        (89, 109),
                        (105, 109),
                        (105, 134),
                        (115, 134),
                        (115, 150),
                        (105, 150),
                        (105, 174),
                        (88, 174),
                        (88, 150),
                        (48, 150),
                        (48, 134),
                    ],
                    black,
                )
            else:
                line(
                    [
                        (109, 75),
                        (65, 75),
                        (62, 117),
                        (73, 111),
                        (89, 110),
                        (100, 116),
                        (105, 128),
                        (105, 148),
                        (99, 160),
                        (88, 166),
                        (74, 166),
                        (62, 159),
                        (58, 151),
                    ],
                    black,
                    17,
                )
        if k == "pass":
            for x, col in [(49, red), (127, black)]:
                box((x, 113, x + 64, 143), col, 6)
                for i in (4, 49):
                    box((x + i, 134, x + i + 11, 151), col, 3)
                poly(
                    [
                        (x + 3, 116),
                        (x + 12, 92),
                        (x + 17, 89),
                        (x + 48, 89),
                        (x + 53, 93),
                        (x + 61, 116),
                    ],
                    col,
                )
                poly([(x + 11, 112), (x + 18, 95), (x + 46, 95), (x + 53, 112)], white)
                for i in (7, 48):
                    oval((x + i, 119, x + i + 9, 128), white)
    if k == "chev":
        poly([(0, 0), (121, 0), (240, 120), (121, 240), (0, 240), (118, 120)], red)
    if k == "curve":
        im.paste(red, (0, 0, *size))
        poly([(120, 42), (32, 217), (208, 217)], white)
        line([(97, 194), (97, 151), (102, 138), (110, 133), (119, 131), (138, 131)], black, 18)
        poly([(128, 109), (156, 131), (128, 153)], black)
    if k == "bus":
        im.paste((21, 67, 144), (0, 0, *size))
        box((21, 20, 219, 195), white, 5)
        box((66, 53, 174, 160), black, 15)
        box((74, 78, 166, 125), white, 4)
        box((88, 61, 152, 70), white, 3)
        for x in (76, 147):
            box((x, 148, x + 17, 173), black, 3)
            oval((x, 136, x + 13, 149), white)
    if k == "village":
        im = Image.new("RGB", (1728, 480), white)
        d = ImageDraw.Draw(im)
        box((4, 4, 428, 116), black, 9)
        box((10, 10, 422, 110), white, 5)
    return im


for i, k in enumerate(["chev", "40", "50", "pass", "curve", "end", "bus", "village"]):
    w, h = (496, 132) if k == "village" else (240, 240)
    c = np.asarray(sign(k).resize((w, h), Image.Resampling.LANCZOS), dtype="f")
    c += (noise(w, h, 1) * 3 + noise(w, h, 12) * 2)[..., None]
    x, y = (1024, 1792) if k == "village" else (1024 + 256 * (i % 4), 1280 + 256 * (i // 4))
    put(k, x, y, c, 114, strength=0)
for im, k in zip(atlas, ["color", "normal", "orm"]):
    im.save(D / (k + ".jpg"), quality=94 if k != "orm" else 90, subsampling=0)
(D / "rect.json").write_text(json.dumps(rect))
