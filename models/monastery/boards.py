"""Make review sheets. The references are read only here, never by the asset build."""

from PIL import Image, ImageDraw, ImageFont, ImageOps
from pathlib import Path
import json, os

W = Path("work")
refs = Path("refs")


def render(name):
    return Image.open(W / ("review_" + name + ".png")).convert("RGB")


def font(size, bold=True):
    return ImageFont.truetype(
        str(
            Path(os.getenv("FONT_DIR", "/usr/share/fonts/truetype/liberation"))
            / ("LiberationSans-" + ("Bold" if bold else "Regular") + ".ttf")
        ),
        size,
    )


bg = "#161d20"
ink = "#f4f1e9"
accent = "#dfbe85"
muted = "#bac6c7"


def put(board, x, y, s, size, col=ink, bold=True, anchor="lm"):
    ImageDraw.Draw(board).text((x, y), s, font=font(size, bold), fill=col, anchor=anchor)


def paste(board, im, x, y, w, h):
    im = ImageOps.contain(im, (w, h), Image.Resampling.LANCZOS)
    board.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))


def preview():
    views = [
        ("road", "01    DN1A", "Looking north-east from the road"),
        ("porch", "02    WEST PORCH", "Looking east from the courtyard gate"),
        ("above", "03    ENCLOSURE", "Aerial view from the south-west"),
    ]
    panels = [render(n) for n, _, _ in views]
    h = sum(im.height for im in panels) + 148 + len(panels) * 76 + 35
    b = Image.new("RGB", (panels[0].width + 80, h), bg)
    put(b, 40, 58, "Mănăstirea Cheia", 57)
    put(b, 42, 114, "DN1A     /     PRAHOVA, ROMANIA", 23, accent)
    put(b, b.width - 42, 104, "July afternoon     •     3D reconstruction", 26, muted, False, "rm")
    y = 148
    for (_, label, desc), im in zip(views, panels):
        b.paste(im, (40, y))
        y += im.height
        put(b, 42, y + 33, label, 22, accent)
        put(b, b.width - 43, y + 33, desc, 23, ink, False, "rm")
        y += 76
    b.save("preview.jpg", quality=94, subsampling=0, optimize=True)


def comparisons():
    entries = [
        ("03", "porch", "West porch", 599),
        ("12", "arcade", "Through the bell tower", 495),
        ("39", "gate", "Outer gate", 800),
        ("35", "side", "Church from the south-east", 599),
        ("08", "cells", "South cells and refectory", 599),
        ("32", "chapel", "Paraclis and east wing", 599),
    ]
    credits = {i["file"][:2]: i for i in json.loads((refs / "credits.json").read_text())}
    H = sum(i[3] + 106 for i in entries) + 185
    b = Image.new("RGB", (1680, H), bg)
    put(b, 35, 50, "Mănăstirea Cheia", 45)
    put(
        b,
        1646,
        54,
        "PHOTOGRAPHIC COMPARISON     /     APPROXIMATE CAMERA POSITIONS",
        19,
        accent,
        True,
        "rm",
    )
    put(b, 36, 119, "Wikimedia Commons", 26, muted)
    put(b, 856, 119, "Rendered model", 26, muted)
    y = 159
    for code, n, desc, h in entries:
        photo = Image.open(refs / (code + ".jpg")).convert("RGB")
        paste(b, photo, 32, y, 798, h)
        paste(b, render(n), 850, y, 798, h)
        y += h
        c = credits[code]
        put(
            b,
            36,
            y + 32,
            "Ref. " + code + "    /    " + c["author"] + "    /    " + c["license"],
            21,
            muted,
            False,
        )
        put(b, 857, y + 32, desc, 23, ink)
        ImageDraw.Draw(b).line((35, y + 72, 1645, y + 72), fill="#495252", width=1)
        y += 106
    b.save("compare.jpg", quality=93, subsampling=0, optimize=True)


if __name__ == "__main__":
    preview()
    comparisons()
