"""Audit the exported pixels and render every heading against both backgrounds."""

import json

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt

from finish import FOREST, NAMES, OUT, ROOT, SKY, check, font


def box_filter(im, factor):
    # Deliberately reduce RGB and alpha independently as a test of the bleed.
    a = np.array(im, dtype=np.float32)
    h, w, _ = a.shape
    values = a.reshape(h // factor, factor, w // factor, factor, 4).mean(axis=(1, 3))
    return Image.fromarray(np.rint(values).astype(np.uint8))


def audit():
    sizes = json.loads((OUT / "sizes.json").read_text())
    assert set(sizes) == set(NAMES)
    expected = {f"{name}_{i}.png" for name in NAMES for i in range(8)}
    assert expected == {p.name for p in OUT.glob("*.png")}
    differences = []
    # Each row contains the same eight camera positions on both backgrounds.
    width = 8 * 256
    headings = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    band_heights = [
        round(sizes[n]["height"] / sizes[n]["frame"] * (128 if n.startswith("weeds") else 256)) + 14
        for n in NAMES
    ]
    canvas = Image.new("RGB", (width, sum(band_heights) + 40 * len(NAMES) + 58), "#152721")
    draw = ImageDraw.Draw(canvas)
    for i, d in enumerate(headings):
        draw.text((256 * i + 128, 17), f"{i}   {d}", anchor="ma", fill="white", font=font(23, True))
    y = 58
    for name, h in zip(NAMES, band_heights):
        alphas = []
        draw.text((14, y + 9), name, fill="white", font=font(19, True))
        y += 40
        for i in range(8):
            path = OUT / f"{name}_{i}.png"
            im = Image.open(path)
            check(name, im, sizes[name])
            a = np.asarray(im)
            alpha = a[:, :, 3]
            nearest = distance_transform_edt(alpha < 24, return_distances=False, return_indices=True)
            zero = alpha == 0
            assert np.array_equal(a[zero, :3], a[tuple(nearest)][:, :, :3][zero]), path
            alphas.append(alpha.astype(np.float32))
            # Opposite cameras must see mirrored coverage of the same mesh.
            if i >= 4:
                other = np.fliplr(alphas[i - 4])
                delta = np.abs(other - alphas[i]).sum() / np.maximum(other, alphas[i]).sum()
                assert delta < 0.08, (path, delta)
                differences.append(delta)
            small = box_filter(im, 2)
            for j, color in enumerate((SKY, FOREST)):
                tile = Image.new("RGB", (128, h), color)
                tile.paste(small, (0, h - small.height), small)
                canvas.paste(tile, (i * 256 + j * 128, y))
        y += h
    print(f"Checked {len(expected)} files. Maximum opposing alpha error {max(differences):.2%}.")
    canvas.save(ROOT / "angles.jpg", quality=95, subsampling=0)


if __name__ == "__main__":
    audit()
