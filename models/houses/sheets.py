"""Typeset the review boards. Only the comparison board reads the road photos."""

import json

from PIL import Image, ImageDraw, ImageFont, ImageOps

from atlas import B

stats = json.loads((B / "counts.json").read_text())
ink = "#1b2a2b"
page = "#f6f5f1"
note = "#4e5e5e"
red = "#aa4028"


def font(n, style="Regular"):
    return ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-" + style + ".ttf", n)


def line(pos, txt, sz, c=ink, b=False, right=False):
    draw.text(pos, txt, fill=c, font=font(sz, "Bold" if b else "Regular"), anchor="rs" if right else "ls")


def heading(width, kind, desc):
    draw.rectangle((0, 0, width, 142), fill=ink)
    draw.rectangle((42, 36, 50, 104), fill="#e07952")
    line((74, 75), "DN1A    /    Măneciu – Cheia", 47, page, True)
    line((75, 111), desc, 23, "#bdcccc")
    line((width - 47, 82), kind, 32, page, True, True)


def render(name, folder):
    return Image.open(B / folder / (name + ".png")).convert("RGB")


def fit(im, w, h, fill=None):
    if fill is None:
        return ImageOps.fit(im, (w, h), method=Image.Resampling.LANCZOS)
    out = Image.new("RGB", (w, h), fill)
    im = ImageOps.contain(im, (w, h), method=Image.Resampling.LANCZOS)
    out.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return out


def preview():
    global img, draw
    w = 680
    h = 544
    g = 18
    cap = 70
    row = h + cap
    width = 4 * w + 3 * g + 84
    img = Image.new("RGB", (width, 178 + 4 * row + 51), page)
    draw = ImageDraw.Draw(img)
    heading(
        width,
        "BUILDING KIT     /     14 MODELS",
        "July afternoon    ·    Nominal footprints in metres    ·    Individual views fitted to frame",
    )
    places = [(i % 4, i // 4, 1, 1) for i in range(8)] + [
        (0, 2, 2, 1),
        (0, 3, 1, 1),
        (1, 3, 1, 1),
        (2, 2, 1, 1),
        (2, 3, 1, 1),
        (3, 2, 1, 2),
    ]
    for (name, d), (c, r, cw, rh) in zip(stats.items(), places):
        x = 42 + (w + g) * c
        y = 175 + r * row
        W = w * cw + (cw - 1) * g
        H = h + (rh - 1) * row
        pic = render(name, "final")
        img.paste(fit(pic, W, H), (x, y))
        line((x + 2, y + H + 38), name, 29, ink, True)
        a, b = d["foot"]
        line((x + W - 2, y + H + 37), f"{a:g} × {b:g} m     /     {d['tris']:,} tris", 23, note, False, True)
    line(
        (42, img.height - 24),
        "glTF 2.0     /     Y up    ·    +Z street front    ·    X ridge    ·    2,048 px shared atlas",
        23,
        note,
    )
    line(
        (width - 42, img.height - 24),
        f"{sum(v['tris'] for v in stats.values()):,} triangles",
        23,
        red,
        True,
        True,
    )
    img.save("preview.jpg", quality=94, subsampling=0)


pairs = [
    ("02.87", (0, 204, 336, 474), "house_old_a", "Low hip, clay tile and sheltered entrance"),
    ("01.98", (936, 169, 1270, 399), "house_old_b", "Folded zinc seams and rust along the drip edge"),
    ("02.34", (835, 69, 1176, 386), "block_a", "Replastered bays and enclosed balconies"),
    ("01.89", (402, 158, 665, 384), "shed_a", "Boarded loft and galvanised roof"),
    ("09.71", (978, 137, 1280, 414), "chalet_a", "Honey-coloured boarding and deep eaves"),
    ("21.49", (957, 35, 1280, 369), "chalet_b", "Painted siding and long timber rails"),
    ("20.72", (948, 144, 1280, 413), "house_new_a", "Red intersecting gables and deep dormers"),
    ("21.25", (969, 94, 1280, 425), "house_new_b", "Ochre stucco and stacked timber balconies"),
]


def compare():
    global img, draw
    W = 534
    H = 400
    col = W * 2 + 59
    row = H + 109
    width = col * 2 + 42
    img = Image.new("RGB", (width, 185 + 4 * row + 106), page)
    draw = ImageDraw.Draw(img)
    heading(
        width,
        "FIELD COMPARISON",
        "Street photograph at left    ·    Model at right    ·    Paired by architectural detail",
    )
    for i, (km, b, name, desc) in enumerate(pairs):
        x = 42 + i % 2 * col
        y = 188 + i // 2 * row
        line((x, y), "KM  " + km, 22, red, True)
        line((x + W + 9, y), name, 24, ink, True)
        ref = Image.open("refs/km" + km + ".jpg").crop(b)
        img.paste(fit(ref, W, H), (x, y + 15))
        img.paste(fit(render(name, "road"), W, H), (x + W + 9, y + 15))
        line((x, y + H + 50), desc, 24, note)
    draw.line((42, img.height - 114, width - 42, img.height - 114), fill="#b9bfbc", width=2)
    line(
        (42, img.height - 71),
        "Street photographs © KartaView contributors    ·    Cropped and resized    ·    CC BY-SA 4.0    ·    https://creativecommons.org/licenses/by-sa/4.0/",
        22,
        ink,
        True,
    )
    line(
        (42, img.height - 36),
        "Photographs are used only on this comparison sheet. All building textures come from original procedural work and CC0 Poly Haven materials.",
        21,
        note,
    )
    img.save("compare.jpg", quality=94, subsampling=0)


if __name__ == "__main__":
    preview()
    compare()
