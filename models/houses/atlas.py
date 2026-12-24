"""Generate three shared PBR maps. This file never opens the street photographs."""

import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

B = Path("build")
SRC = Path("/mnt/data/projects/drive-lab/assets/src")
regions = {
    "tile": (0, 0, 768, 704),
    "old": (768, 0, 640, 704),
    "lime": (1408, 0, 640, 704),
    "board": (0, 704, 768, 320),
    "paint": (0, 1024, 768, 320),
    "rock": (768, 704, 640, 640),
    "zinc": (1408, 704, 640, 640),
}
for i, k in enumerate("casement lace net sash white shop door panel arch grain rust light".split()):
    regions[k] = (i % 6 * 336, 1344 + i // 6 * 352, 336, 352)
pad = 9


def get(n, t):
    if n == "stone_wall" and t != "rough":
        p = SRC / (n + "_" + t.replace("nor_gl", "nor") + ".jpg")
        if p.exists():
            return p
    p = B / (n + ("" if t == "diff" else "_" + t) + ".jpg")
    if not p.exists():
        subprocess.run(
            [
                "curl",
                "--retry",
                "3",
                "-fsSL",
                f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{n}/{n}_{t}_1k.jpg",
                "-o",
                str(p),
            ],
            check=True,
        )
    return p


def rgb(a):
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def norm(a):
    return a / np.maximum(0.001, np.linalg.norm(a, axis=-1, keepdims=True))


def bump(h):
    dy, dx = np.gradient(h)
    return norm(np.stack([-dx, dy, np.ones_like(dx)], axis=2))


def noise(w, h, x, y):
    return np.array(
        Image.fromarray(rng.normal(size=(y, x)).astype("f")).resize((w, h), Image.Resampling.BICUBIC)
    )


def build():
    global rng
    B.mkdir(exist_ok=True)
    rng = np.random.default_rng(41)
    maps = [Image.new("RGB", (2048, 2048), c) for c in [(90, 80, 70), (128, 128, 255), (255, 210, 0)]]
    for key, (ox, oy, W, H) in regions.items():
        w, h = W - pad * 2, H - pad * 2
        Y, X = np.mgrid[:h, :w]
        x = X / w
        y = Y / h

        def src(n, repeat=(1, 1)):
            def channel(t):
                s = (round(w / repeat[0]), round(h / repeat[1]))
                im = Image.open(get(n, t)).convert("RGB").resize(s, Image.Resampling.LANCZOS)
                return np.tile(np.array(im, dtype="f"), (repeat[1] + 1, repeat[0] + 1, 1))[:h, :w]

            return channel("diff"), channel("nor_gl") / 127.5 - 1, channel("rough")[:, :, 0]

        normal = np.zeros((h, w, 3))
        normal[:, :, 2] = 1
        rough = np.full((h, w), 210.0)
        if key in ("tile", "old", "rock", "lime", "board", "paint", "grain", "zinc", "rust", "light"):
            n, rep = {
                "tile": ("roof_tiles", (2, 2)),
                "old": ("roof_tiles_14", (2, 2)),
                "board": ("weathered_plank_siding", (1, 1)),
                "paint": ("weathered_plank_siding", (1, 1)),
                "rock": ("stone_wall", (1, 1)),
                "lime": ("painted_plaster_wall", (1, 1)),
                "grain": ("brown_planks_08", (1, 1)),
                "rust": ("rusty_metal_sheet", (1, 1)),
                "zinc": ("rusty_metal_sheet", (1, 1)),
                "light": ("painted_plaster_wall", (1, 1)),
            }[key]
            c, normal, rough = src(n, rep)
            v = c.mean(axis=2)
            if key in ("lime", "light"):
                stains = noise(w, h, 55, 4) * 4 + noise(w, h, 17, 8) * 4
                v = (
                    221
                    + (v - v.mean()) * (0.75 if key == "lime" else 0.43)
                    + stains * (1 if key == "lime" else 0.34)
                )
                if key == "lime":
                    v -= np.maximum(0, y - 0.81) ** 2 * (380 + noise(w, h, 100, 3) * 180)
                    v -= np.exp(-y * 13) * (33 + noise(w, h, 150, 2) * 8)
                    streak = np.maximum(0, noise(w, h, 152, 3) - 0.94)
                    v -= streak * (np.exp(-y * 6) + np.exp((y - 1) * 8)) * 24
                    v -= np.clip(noise(w, h, 39, 27) + noise(w, h, 235, 173) * 0.38 - 1.15, 0, 2) * 15
                c = v[:, :, None] * [1, 0.988, 0.965]
                normal[:, :, :2] *= 0.55
            if key == "rock":
                c = (c - 160) * 1.34 + [154, 154, 161]
            if key == "paint":
                c = (204 + (v - v.mean()) * 1.43)[:, :, None] * [1, 0.971, 0.891]
            if key in ("board", "grain"):
                c = c * [1.15, 1.02, 0.9] if key == "grain" else c * [1.96, 1.57, 1.26]
                if key == "board":
                    c += noise(w, h, 8, 84)[:, :, None] * 5
            if key in ("tile", "old"):
                if key == "old":
                    c = c * [1.33, 1.01, 0.82]
                else:
                    c = (
                        (v[:, :, None] - v.mean()) * [1.38, 0.73, 0.51]
                        + [145, 54, 39]
                        + noise(w, h, 30, 22)[:, :, None] * 8
                    )
                rough = rough * 0.47 + 102
            if key in ("zinc", "rust"):
                d = (X % (w / 10)) / (w / 10)
                seam = np.exp(-(((d - 0.07) / 0.019) ** 2))
                rust = np.clip((c[:, :, 0] - c[:, :, 2] - 9) / 26, 0, 1)
                rust *= np.clip(y * 2.45 + noise(w, h, 11, 5) * 0.56 - 1.79, 0, 1) if key == "rust" else 0.07
                c = (
                    (v - v.mean()) * 0.55
                    + 176
                    + 13 * noise(w, h, 11, 2)
                    + seam * 44
                    - np.roll(seam, 2, axis=1) * 99
                )[:, :, None] * [0.94, 0.975, 1.0]
                c = c * (1 - rust[:, :, None] * 0.84) + rust[:, :, None] * [118, 60, 29]
                normal = bump(seam * 3 + noise(w, h, 31, 8) * 0.38 + v * 0.008)
                rough = 125 + rust * 85 + noise(w, h, 32, 18) * 7
        else:
            # Original window elevations. Layer net curtains, rolled blinds, reflected
            # light and joinery in linear order from the interior to the exterior.
            a = key
            horizon = 0.36 + 0.12 * np.sin(x * 4) + 0.05 * noise(w, h, 28, 1) + 0.019 * noise(w, h, 156, 2)
            sky = np.clip(1 - y * 1.5, 0, 1) * (y < horizon)
            v = 28 + noise(w, h, 12, 12) * 3 + noise(w, h, 98, 102) * 1.7
            c = v[:, :, None] * [0.83, 0.98, 1.02] + sky[:, :, None] * [30, 42, 57]
            if a in ("casement", "net", "white", "lace", "sash"):
                fold = np.sin(x * 104 + np.sin(x * 74) * 0.64 + y * 1.6)
                edge = {"casement": 0.15, "lace": 0.34, "net": 0.6, "white": 0.09, "sash": 0.22}[a]
                curtain = np.clip((edge - np.abs(np.sin(y * 2.34)) * 0.07 - np.minimum(x, 1 - x)) * 95, 0, 1)
                v = 69 + fold * 23 + noise(w, h, 70, 3) * 11 + noise(w, h, 220, 280) * 9
                v += (np.sin(x * 176) * np.cos(y * 256) > 0.66) * 22
                c += (v * curtain)[:, :, None] * [1, 0.93, 0.81]
                if a == "sash":
                    c[y < 0.3] = (146 - 27 * (Y[y < 0.3] % 6 < 2))[:, None] * [1, 0.95, 0.86]
            if a == "arch":
                c += ((np.sin(x * 28 + y * 54) * np.sin(x * 28 - y * 54))[:, :, None] + 1) * [19, 14, 6]
                c[(np.abs(np.sin(x * 27 + y * 54)) < 0.16) | (np.abs(np.sin(x * 27 - y * 54)) < 0.16)] = [
                    26,
                    21,
                    17,
                ]
            if a == "shop":
                c += np.clip(noise(w, h, 18, 1)[:, :, None] * 12, 0, 28)
                for row in range(3):
                    for col in range(17):
                        xx = col * 19
                        yy = 175 + row * 54
                        c[yy - rng.integers(16, 42) : yy, xx : xx + 13] = rng.integers(33, 102, 3)
                    c[yy : yy + 4] = [103, 94, 80]
            relief = np.zeros((h, w))
            rough[:] = 56
            pale = a in ("net", "white", "sash", "shop")
            frame = np.array([212, 208, 191] if pale else [117, 78, 49])

            def bar(x0, y0, x1, y1, tint=1):
                mask = (x >= x0) & (y >= y0) & (x <= x1) & (y <= y1)
                border = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y))
                c[mask] = frame * tint
                c[(border < 0.007) & mask] *= 0.63
                c[(border < 0) & (border > -0.01)] *= 0.51
                relief[mask] = tint * 2
                rough[mask] = 167

            if a in ("door", "panel"):
                if a == "panel":
                    c[:] = [80, 51, 30]
                for j in range(2):
                    for z0, z1 in [(0.1, 0.64), (0.68, 0.95)] if a == "panel" else [(0.66, 0.94)]:
                        x0 = 0.08 + j * 0.44
                        for u, t in [(0, 0.72), (0.013, 1.26), (0.036, 0.72), (0.05, 0.93)]:
                            bar(x0 + u, z0 + u * 0.5, x0 + 0.4 - u, z1 - u * 0.5, t)
                bar(0.43, 0.02, 0.56, 0.98)
                bar(0.02, 0.608, 0.98, 0.66)
                bar(0.825, 0.49, 0.86, 0.62, 0.44)
                bar(0.73, 0.517, 0.868, 0.533, 1.8)
            elif a != "arch":
                for pos in [0.32, 0.68] if a in ("sash", "casement", "shop") else [0.5]:
                    bar(pos - 0.02, 0, pos + 0.02, 1)
                if a in ("casement", "lace", "shop", "net"):
                    bar(0, 0.24, 1, 0.28)
            else:
                bar(0.47, 0, 0.53, 1, 0.6)
                bar(0, 0.48, 1, 0.5, 0.6)
            for i in [0, 0.949]:
                bar(i, 0, i + 0.051, 1)
                bar(0, i, 1, i + 0.051)
            c *= np.minimum(1, 0.55 + np.minimum(np.minimum(x, 1 - x), y) * 4)[:, :, None]
            c += noise(w, h, 190, 170)[:, :, None] * 3
            normal = bump(relief)
        ims = [
            rgb(c),
            rgb(norm(normal) * 127.5 + 127.5),
            rgb(np.stack([np.full_like(rough, 255), rough, np.zeros_like(rough)], axis=2)),
        ]
        for i, im in enumerate(ims):
            padded = np.pad(np.array(im), ((pad, pad), (pad, pad), (0, 0)), mode="edge")
            maps[i].paste(Image.fromarray(padded), (ox, oy))
    maps[0].save(B / "albedo.jpg", quality=94, subsampling=0)
    maps[1].save(B / "normal.png", compress_level=8)
    maps[2].save(B / "roughness.png", compress_level=8)


if __name__ == "__main__":
    build()
