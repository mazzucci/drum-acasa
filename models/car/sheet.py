"""Publish JPEGs from the individual Cycles renders."""

from pathlib import Path
from PIL import Image, ImageOps
import sys


def pic(n):
    return Image.open("work/" + n + ".png").convert("RGB")


def jpg(im, n):
    im.save(n + ".jpg", quality=95, subsampling=0, optimize=True)
    print(n + ".jpg", im.size, Path(n + ".jpg").stat().st_size)


def preview():
    paper = (235, 231, 222)
    board = Image.new("RGB", (2442, 1394), paper)
    for n, x in [("back", 14), ("front", 1226)]:
        im = pic(n)
        # Trim the far edge of the studio floor.
        im = im.crop((0, round(im.height * 0.052), im.width, im.height))
        board.paste(ImageOps.fit(im, (1200, 710), method=Image.Resampling.LANCZOS), (x, 14))
    board.paste(
        ImageOps.fit(pic("bareside"), (1320, 644), method=Image.Resampling.LANCZOS), (14, 736)
    )
    board.paste(
        ImageOps.fit(pic("inside"), (1082, 644), method=Image.Resampling.LANCZOS), (1346, 736)
    )
    jpg(board, "preview")


def beauty():
    jpg(pic("finalbeauty"), "beauty")


def stripes():
    board = Image.new("RGB", (2004, 636), (39, 42, 46))
    for j, k in enumerate(["stripe", "stripe2"]):
        im = Image.open("work/" + k + ".png").convert("RGBA")
        im.thumbnail((984, 624), Image.Resampling.LANCZOS)
        board.paste(im, (12 + j * 996, (636 - im.height) // 2), im)
    jpg(board, "reflections")


if __name__ == "__main__":
    for n in sys.argv[1:] or ["preview", "beauty", "stripes"]:
        {"preview": preview, "beauty": beauty, "stripes": stripes}[n]()
