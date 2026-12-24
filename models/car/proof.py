"""Plate the two images at identical scale. No warping or per-view car edits.
Blackouts conceal any identifying markings on the comparison photographs.
"""

import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_fill_holes, distance_transform_edt as dist, gaussian_filter
from survey import shots
from traces import traces, masks, names
from pathlib import Path


def font(size, bold=False):
    return ImageFont.truetype(
        "/usr/share/fonts/truetype/liberation/LiberationSans-"
        + ("Bold" if bold else "Regular")
        + ".ttf",
        size,
    )


def match(k, save=True):
    d = json.loads(Path("work/cameras.json").read_text())[k]
    ref = Image.open(d["path"]).convert("RGB").resize(d["size"], Image.Resampling.LANCZOS)
    ren = Image.open("work/match_" + k + ".png").convert("RGBA")
    a = np.array(ren.getchannel("A")) > 127
    a = binary_fill_holes(a)
    q = dist(a) - dist(~a)
    p = np.array(traces[k])
    scale = ren.width / 1280
    px = np.round(p * scale).astype(int)
    distpx = abs(q[px[:, 1], px[:, 0]]) / scale
    length = d["f"] * 4.34 / d["params"][3]
    err = np.percentile(distpx, [50, 90, 95, 100])
    stats = dict(
        points=len(p),
        within_two_percent=int(np.sum(distpx <= 0.02 * length)),
        rms=d["rms"],
        nominal_length=length,
        median=err[0],
        p90=err[1],
        p95=err[2],
        peak=err[3],
    )
    print(k, len(p), np.round(err, 2), np.round(100 * err / length, 2))
    if not save:
        return stats
    # Isolate the car for a neutral, same-scale comparison.
    clip = Image.new("L", ref.size, 0)
    dr = ImageDraw.Draw(clip)
    dr.polygon(traces[k], fill=255)
    paper = (236, 237, 234)
    left = Image.composite(ref, Image.new("RGB", ref.size, paper), clip)
    draw = ImageDraw.Draw(left)
    for points in masks[k]:
        draw.polygon(points, fill=(50, 56, 61))
    left.paste(paper, (0, 0, *ref.size), Image.eval(clip, lambda p: 255 - p))
    # Slightly filter the stochastic alpha inside the glass only.
    rgb = np.asarray(ren.convert("RGB")).astype(float)
    alpha = np.array(ren.getchannel("A")) / 255.0
    al = gaussian_filter(alpha, 1.6)
    col = gaussian_filter(rgb * alpha[:, :, None], (1.6, 1.6, 0)) / np.maximum(0.025, al[:, :, None])
    glazed = (al < 0.98) & (q > 4)
    rgb[glazed] = col[glazed]
    alpha[glazed] = al[glazed]
    right = Image.fromarray(
        np.uint8(np.clip(rgb * alpha[:, :, None] + np.array(paper) * (1 - alpha[:, :, None]), 0, 255))
    ).resize(ref.size, Image.Resampling.LANCZOS)
    # trace from rendered alpha, no imagery from the reference in this channel
    teal = (0, 175, 158)
    mask = Image.fromarray(np.uint8(np.clip(2.05 - abs(q), 0, 1) * 255)).resize(
        ref.size, Image.Resampling.LANCZOS
    )
    left.paste(teal, (0, 0, *ref.size), mask)
    orange = (232, 108, 46)
    dr = ImageDraw.Draw(right)
    dr.line(traces[k] + [traces[k][0]], fill=orange, width=2, joint="curve")
    for x, y in traces[k]:
        dr.ellipse((x - 2, y - 2, x + 2, y + 2), fill=orange)
    lo = p.min(axis=0) - [48, 49]
    hi = p.max(axis=0) + [48, 49]
    x0 = max(0, lo[0])
    x1 = min(1280, hi[0])
    y0 = max(0, lo[1])
    y1 = min(ref.height, hi[1])
    crop = (int(x0), int(y0), int(x1), int(y1))
    w, h = x1 - x0, y1 - y0
    w = int(w)
    h = int(h)
    title, filename, by, license = names[k]
    sheet = Image.new("RGB", (2 * w + 42, h + 172), (20, 31, 35))
    dr = ImageDraw.Draw(sheet)
    sheet.paste(left.crop(crop), (14, 91))
    sheet.paste(right.crop(crop), (w + 28, 91))
    dr.text((23, 13), title, fill="white", font=font(30, True))
    dr.text((24, 57), "PHOTO    /    Rendered outline", fill=(75, 219, 196), font=font(19, True))
    dr.text(
        (w + 38, 57), "MODEL    /    Photographed outline", fill=(255, 163, 107), font=font(19, True)
    )
    dr.text(
        (2 * w + 16, 21),
        "%d landmarks     •     %.1f px RMS     •     %.0f px focal length"
        % (d["count"], d["rms"], d["f"]),
        anchor="ra",
        fill=(203, 218, 217),
        font=font(19),
    )
    dr.text((24, h + 104), f"{filename}  /  {by}  /  CC {license}", fill="white", font=font(18, True))
    dr.text(
        (24, h + 132),
        "Wikimedia Commons   •   Cropped and annotated   •   Source and licence links in NOTES.md",
        fill=(196, 205, 205),
        font=font(16),
    )
    dr.text(
        (2 * w + 16, h + 106),
        "Median contour offset   %.1f px    /    %.2f%% of length" % (err[0], 100 * err[0] / length),
        anchor="ra",
        fill="white",
        font=font(19, True),
    )
    dr.text(
        (2 * w + 16, h + 132),
        "Measured at 1280 px image width",
        anchor="ra",
        fill=(196, 205, 205),
        font=font(16),
    )
    sheet.save("match_" + k + ".jpg", quality=94, subsampling=0)
    return stats


if __name__ == "__main__":
    Path("work/fit.json").write_text(json.dumps({k: match(k) for k in shots}, indent=2))
