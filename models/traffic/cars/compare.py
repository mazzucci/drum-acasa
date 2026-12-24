"""Daylight contact sheet and four paired photographic checks per car.

Photo pixels are confined to the left-hand panels. The contour of the GLB is
rasterised directly from the indexed triangles for subpixel edge placement.
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_fill_holes, gaussian_filter

from calibrate import measure, path, pix
from dimensions import TABLE, dims
from optics import project
from picks import shots

frames = Path("renders/final")
sources = json.loads(Path("sources.json").read_text())
cameras = json.loads(Path("cameras.json").read_text())
views = dict(quarter="Front three-quarter", rear="Rear three-quarter", side="Side", front="Front")
paper = (236, 237, 234)
ink = (20, 31, 35)
teal = (0, 175, 158)
amber = (234, 111, 44)
pale = (186, 204, 204)


def font(size, bold=False):
    name = "LiberationSans-" + ("Bold" if bold else "Regular") + ".ttf"
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/liberation/" + name, size)
    except OSError:
        return ImageFont.load_default(size=size)


def save(im, file):
    im.save(file, quality=95, subsampling=0, optimize=True)


def preview():
    panels = [Image.open(frames / f"{k}_{v}.jpg") for k in TABLE for v in "fr"]
    w, h = panels[0].size
    canvas = Image.new("RGB", (2 * w + 10, h * 3 + 20), ink)
    for i, panel in enumerate(panels):
        assert panel.size == (w, h)
        canvas.paste(panel, ((i % 2) * (w + 10), (i // 2) * (h + 10)))
    save(canvas, "preview.jpg")


def stats(values, length):
    ratio = np.abs(values) * 100 / length
    return dict(
        n=len(ratio),
        median=float(np.median(ratio)),
        p95=float(np.percentile(ratio, 95)),
        peak=float(np.max(ratio)),
        outside=int((ratio > 2).sum()),
    )


def totals(key):
    camera = cameras[key]
    length = camera["nominal"]
    lamps = []
    glass = []
    for name, values in camera["features"].items():
        (lamps if name.startswith(("head", "tail")) else glass).extend(values)
    return {
        k: stats(v, length)
        for k, v in [("silhouette", camera["outline"]), ("lamps", lamps), ("glass", glass)]
    }


def points(q, n=1):
    return [tuple(a) for a in np.round(np.array(q) * n).astype(int).tolist()]


def pair(key):
    s = shots[key]
    camera = cameras[key]
    c = dims(s["car"])
    size = tuple(camera["size"])
    W, H = size
    double = (W * 2, H * 2)
    f = Image.open(path(s["code"])).convert("RGB").resize(size, Image.Resampling.LANCZOS)
    mask = pix(c, camera["params"], size)
    _, d = measure(mask, s["outline"])
    render = Image.open(frames / (key + ".png")).convert("RGBA")
    assert render.size == size
    alpha = np.array(render.getchannel("A")) / 255.0
    # Check the independent Blender projection against the indexed mesh.
    coverage = binary_fill_holes(alpha > 0.25)
    projected = mask[::2, ::2]
    iou = (coverage & projected).sum() / (coverage | projected).sum()
    print(key, "render vs mesh IoU", round(iou, 4))
    assert iou > 0.954, (key, iou)
    clip = Image.new("L", double)
    ImageDraw.Draw(clip).polygon(points(s["outline"], 2), 255)
    redacted = ImageDraw.Draw(f)
    for polygon in s["masks"]:
        redacted.polygon(points(polygon), (48, 55, 61))
    left = Image.composite(f, Image.new("RGB", size, paper), clip.resize(size, Image.Resampling.LANCZOS))
    edge = Image.fromarray(np.uint8(np.clip(2.3 - abs(d), 0, 1) * 255))
    left.paste(teal, (0, 0, W, H), edge.resize(size, Image.Resampling.LANCZOS))
    # Model opening contours on the photo, observed points on the model.
    lines = Image.new("RGBA", double)
    draw = ImageDraw.Draw(lines)
    data = json.loads(Path("work/" + s["car"] + ".json").read_text())
    for tag in s["features"]:
        path3 = data["paths"][tag]
        q = points(project(c, camera["params"], path3, size), 2)
        draw.line(q + [q[0]], fill=(10, 214, 204, 238), width=3, joint="curve")
    left = Image.alpha_composite(
        left.convert("RGBA"), lines.resize(size, Image.Resampling.LANCZOS)
    ).convert("RGB")
    # Suppress sample noise only where the camera sees through the window.
    rgb = np.asarray(render.convert("RGB"), float)
    filtered = gaussian_filter(alpha, 1.15)
    color = gaussian_filter(rgb * alpha[:, :, None], (1.15, 1.15, 0)) / np.maximum(
        0.025, filtered[:, :, None]
    )
    glass = (filtered < 0.985) & (d[::2, ::2] > 5)
    rgb[glass] = color[glass]
    alpha[glass] = filtered[glass]
    right = Image.fromarray(
        np.uint8(np.clip(rgb * alpha[:, :, None] + np.asarray(paper) * (1 - alpha[:, :, None]), 0, 255))
    )
    lines = Image.new("RGBA", double)
    dr = ImageDraw.Draw(lines)
    q = points(s["outline"], 2)
    dr.line(q + [q[0]], fill=amber, width=3, joint="curve")
    for x, y in q:
        dr.ellipse((x - 4, y - 4, x + 4, y + 4), fill=amber)
    for tags in s["features"].values():
        for x, y in points(tags, 2):
            dr.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(255, 177, 82), outline=(130, 66, 26), width=1)
    right = Image.alpha_composite(
        right.convert("RGBA"), lines.resize(size, Image.Resampling.LANCZOS)
    ).convert("RGB")
    ys, xs = np.where(projected | (np.asarray(clip)[::2, ::2] > 0))
    y0 = max(0, ys.min() - 26)
    y1 = min(H, ys.max() + 27)
    return [v.crop((0, y0, W, y1)) for v in [left, right]]


def sheet(k, report):
    keys = [k + "_" + v for v in views]
    pairs = [pair(key) for key in keys]
    w = 960
    gap = 14
    x = 2 * gap + w
    W = w * 2 + gap * 3
    H = sum(p[0].height + 95 for p in pairs) + 122
    canvas = Image.new("RGB", (W, H), ink)
    draw = ImageDraw.Draw(canvas)

    def label(a, b, text, sz=18, bold=False, color=pale, anchor="la"):
        draw.text((a, b), text, font=font(sz, bold), fill=color, anchor=anchor)

    label(23, 15, "DN1A     /     " + k.upper(), 32, True, "white")
    label(
        W - 23,
        23,
        "Four fitted cameras     •     Width 960 px     •     Offsets as a percentage of body length",
        20,
        False,
        pale,
        "ra",
    )
    label(23, 64, "PHOTO     /     Projected body, lamps and glass", 21, True, (80, 226, 203))
    label(
        x + 9,
        64,
        "MODEL     /     Hand-traced body and measured lamp and glass points",
        21,
        True,
        (255, 164, 109),
    )
    y = 99
    for i, (key, (left, right)) in enumerate(zip(keys, pairs)):
        s = shots[key]
        a = sources[s["code"]]
        cam = cameras[key]
        scores = report[key]
        canvas.paste(left, (gap, y))
        canvas.paste(right, (x, y))
        y += left.height + 12
        label(23, y, views[s["view"]], 21, True, "white")
        label(
            23,
            y + 29,
            "Wikimedia Commons     /     "
            + a["author"]
            + "     /     "
            + a["license"]
            + "     /     "
            + s["code"],
            17,
        )
        label(x + 9, y, "Maximum sampled offset", 20, True, "white")
        label(
            W - 23,
            y,
            "      ".join("%s   %.2f%%" % (n.capitalize(), m["peak"]) for n, m in scores.items()),
            19,
            True,
            "white",
            "ra",
        )
        label(
            x + 9,
            y + 29,
            "%d outline points     /     %d lamp points     /     %d glass points"
            % tuple(m["n"] for m in scores.values()),
            17,
        )
        label(W - 23, y + 29, "Focal length    %.0f px" % cam["f"], 17, False, pale, "ra")
        y += 83
    label(
        23,
        y - 15,
        "Photos cropped, masked and annotated. Individual sources and terms are in CREDITS.md.",
        16,
    )
    save(canvas, "match_" + k + ".jpg")


def iterations():
    stages = ["1", "2", "3", "final"]
    if not all((Path("renders") / s / "sedan_f.jpg").exists() for s in stages):
        return
    w, h = 560, 333
    canvas = Image.new("RGB", (4 * (w + 6) + 6, 6 * (h + 6) + 52), ink)
    dr = ImageDraw.Draw(canvas)
    for col, s in enumerate(stages):
        dr.text(
            (16 + col * (w + 6), 13),
            "PASS  " + s if col < 3 else "FINAL",
            font=font(20, True),
            fill=(221, 236, 230),
        )
        for i, k in enumerate(TABLE):
            for j, v in enumerate("fr"):
                f = Image.open(Path("renders") / s / f"{k}_{v}.jpg")
                canvas.paste(
                    f.resize((w, h), Image.Resampling.LANCZOS),
                    (6 + col * (w + 6), 52 + (2 * i + j) * (h + 6)),
                )
    save(canvas, "iterations.jpg")


if __name__ == "__main__":
    report = {key: totals(key) for key in shots}
    Path("fit.json").write_text(json.dumps(report, indent=2) + "\n")
    preview()
    for k in TABLE:
        sheet(k, report)
    iterations()
