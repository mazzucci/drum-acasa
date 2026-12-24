"""Convert straight-alpha Cycles PNGs to runtime sprites and make proof sheets."""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "work" / "raw"
OUT = ROOT / "out"
ROWS = [
    ["beech_a", "beech_b", "birch_a", "spruce_open_a"],
    ["alder_a", "alder_b", "walnut_a", "spruce_open_b"],
    ["plum_a", "bush_a", "bush_b"],
    ["weeds_a", "weeds_b", "weeds_c"],
]
NAMES = [n for row in ROWS for n in row]
SKY = "#9dcef0"
FOREST = "#21412f"


def grade(rgb, alpha, name):
    """Approximate the contrast of the July reference exposures in sRGB."""
    rgb = rgb.astype(np.float32)
    luma = rgb @ np.array([0.24, 0.68, 0.08], np.float32)
    # Evaluate light on the scale of a spray, without mixing in the background.
    avg = gaussian_filter(luma * alpha, 1.75) / np.maximum(0.001, gaussian_filter(alpha, 1.75))
    gain = np.interp(
        avg, [0, 32, 56, 83, 117, 158, 210, 255], [0.84, 0.86, 0.92, 1.045, 1.19, 1.15, 1.04, 1.0]
    )
    if name.startswith("weeds"):
        gain = 0.6 * gain + 0.51
    if name.startswith("spruce"):
        # The exposed shoots are warmer than the blue-green interior.
        sun = np.clip((avg - 40) / 54, 0, 1)
        gain += -0.038 + 0.156 * sun
        rgb[:, :, 2] *= 0.95 - 0.16 * sun
        rgb[:, :, 0] *= 1.015 + 0.047 * sun
    if name.startswith("birch"):
        # Preserve the silvery highlights on the trunk.
        chlorophyll = np.clip((rgb[:, :, 1] - rgb[:, :, 0]) / 15, 0, 1)
        gain *= 1 - 0.064 * chlorophyll
        rgb[:, :, 1] *= 1 - 0.031 * chlorophyll
    rgb = (rgb * 0.90 + luma[..., None] * 0.10) * gain[..., None]
    # Avoid a green-black cast in occluded leaves.
    rgb += np.array([1.0, 2.0, 5.0]) * np.clip(1 - avg[..., None] / 120, 0, 1)
    return np.clip(rgb + 0.5, 0, 255).astype(np.uint8)


def process(p):
    # Blender writes unassociated RGBA. Pillow takes the top byte of each
    # 16-bit channel. Do not unpremultiply the colors a second time.
    rgba = np.array(Image.open(p))
    alpha = rgba[:, :, 3]
    rgb = grade(rgba[:, :, :3], alpha.astype(np.float32) / 255, p.stem)
    # Project into the entire transparent region, even far beyond a bilinear
    # footprint. Ignore near-zero coverage when choosing a stable donor.
    nearest = distance_transform_edt(alpha < 24, return_distances=False, return_indices=True)
    filled = rgb[tuple(nearest)]
    w = np.minimum(1, alpha.astype(np.float32) / 24)[:, :, None]
    rgba[:, :, :3] = np.rint(rgb * w + filled * (1 - w)).astype(np.uint8)
    return Image.fromarray(rgba)


def font(size, bold=False):
    family = "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"
    try:
        return ImageFont.truetype(family, size)
    except OSError:
        return ImageFont.load_default(size=size)


def overview(sizes):
    margin = 36
    gutter = 16
    width = 2208
    heights = [534, 478, 364, 217]
    full = width + 2 * margin
    page = Image.new("RGB", (full, 146 + sum(heights) + len(ROWS) * 80 + 25), "#f3f2e9")
    ink = "#142f27"
    dr = ImageDraw.Draw(page)
    dr.text((margin, 32), "DN1A    /    Măneciu – Cheia", font=font(44, True), fill=ink)
    dr.text((margin, 94), "July afternoon     •     Roadside vegetation", font=font(23), fill="#4a6858")
    dr.text(
        (full - margin, 47),
        "14 PLANTS     /     8 DIRECTIONS",
        font=font(21, True),
        anchor="ra",
        fill=ink,
    )
    dr.text(
        (full - margin, 94),
        "Southwest view on blue     /     East view on green",
        font=font(21),
        anchor="ra",
        fill="#4a6858",
    )
    y = 146
    for row, h in zip(ROWS, heights):
        for j, name in enumerate(row):
            w = (width - (len(row) - 1) * gutter) // len(row)
            x = margin + j * (w + gutter)
            for k, (i, bg) in enumerate(((5, SKY), (2, FOREST))):
                tile = Image.new("RGB", (w // 2, h), bg)
                im = Image.open(OUT / f"{name}_{i}.png")
                # Native resolution on the two top rows. Only enlarge the
                # short plants for clarity in the printed lower panels.
                zoom = min(1 if len(row) == 4 else 1.32, (h - 14) / (im.height - im.getbbox()[1]))
                if zoom != 1:
                    im = im.resize(
                        (round(im.width * zoom), round(im.height * zoom)), Image.Resampling.LANCZOS
                    )
                tile.paste(im, ((tile.width - im.width) // 2, h - im.height), im)
                page.paste(tile, (x + k * tile.width, y))
            dr.text((x + 1, y + h + 13), name, fill=ink, font=font(24, True))
            dr.text(
                (x + w - 2, y + h + 14),
                f"{sizes[name]['height']:g} m",
                anchor="ra",
                fill="#496450",
                font=font(22),
            )
        y += h + 80
    page.save(ROOT / "preview.jpg", quality=96, subsampling=0)


def check(name, im, metrics):
    rgba = np.asarray(im)
    a = rgba[:, :, 3]
    height = 256 if name.startswith("weeds") else 512
    assert im.mode == "RGBA" and im.size == (256, height)
    assert not a[0].any() and not a[:, 0].any() and not a[:, -1].any(), name
    assert a[-1].any() and a.max() == 255, name
    assert np.count_nonzero((a > 0) & (a < 255)) > 120
    assert not np.any((a == 0) & (rgba[:, :, :3].max(axis=2) == 0)), name
    estimate = np.where(a.max(axis=1) > 0)[0][0]
    expected = height * (1 - metrics["height"] / metrics["frame"])
    assert abs(estimate - expected) < 4, (name, estimate, expected)
    assert a[-1, 125:131].max() > 100, name
    if name.startswith("weeds"):
        span = np.ptp(np.nonzero(a > 3)[1]) * metrics["frame"] / im.width
        assert 1.43 < span < 1.52, (name, span)


def finish():
    OUT.mkdir(exist_ok=True)
    sizes = {}
    totals = []
    for name in NAMES:
        metrics = json.loads((RAW / f"{name}.json").read_text())
        sizes[name] = {k: metrics[k] for k in ("height", "frame")}
        files = []
        for i in range(8):
            path = OUT / f"{name}_{i}.png"
            im = process(RAW / path.name)
            check(name, im, metrics)
            im.save(path, compress_level=9)
            files.append(path.stat().st_size)
        totals.append(sum(files))
        print(
            f"| `{name}` | {metrics['height']:g} | {metrics['frame']:g} | {metrics['triangles']:,} | {min(files):,}–{max(files):,} | {sum(files):,} |"
        )
    (OUT / "sizes.json").write_text(json.dumps(sizes, indent=2) + "\n")
    overview(sizes)
    print(sum(totals), "bytes in 112 PNGs")


if __name__ == "__main__":
    finish()
