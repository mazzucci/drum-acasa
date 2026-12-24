"""Typeset the catalog and the separately licensed reference comparison.
Only the comparison sheet reads KartaView photographs.
"""

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import json

D = Path("build")
stats = json.loads((D / "stats.json").read_text())
order = json.loads((D / "order.json").read_text())
ink = "#182627"
white = "#f4f3ec"
grey = "#b1bcb8"
rule = "#465657"
yellow = "#f4c541"


def font(size, face="Sans", bold=False):
    return ImageFont.truetype(
        "/usr/share/fonts/truetype/liberation/Liberation"
        + face
        + ("-Bold" if bold else "-Regular")
        + ".ttf",
        size,
    )


def text(draw, x, y, s, size, color=ink, bold=False, mono=False, anchor="lm"):
    draw.text((x, y), s, font=font(size, "Mono" if mono else "Sans", bold), fill=color, anchor=anchor)


def header(canvas, tag, title, note):
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((42, 37, 215, 109), radius=8, fill=yellow)
    text(draw, 129, 72, "DN1A", 47, ink, True, anchor="mm")
    text(draw, 247, 57, title, 44, white, True)
    text(draw, 249, 103, "MĂNECIU   /   CHEIA      +      PRAHOVA, ROMÂNIA", 20, grey, True, True)
    text(draw, canvas.width - 43, 57, tag, 29, yellow, True, True, "rm")
    text(draw, canvas.width - 43, 101, note, 21, white, False, False, "rm")
    return draw


def preview():
    board = Image.open(D / "board.png").convert("RGB")
    bw, bh = board.width // 5, board.height // 7
    w, h = 520, 364
    gap = 9
    pad = 42
    top = 152
    row = h + 66
    canvas = Image.new("RGB", (pad * 2 + 5 * w + 4 * gap, top + 7 * row + 56), ink)
    draw = header(
        canvas,
        "01    /    KIT.GLB",
        "Roadside furniture",
        "35 parts     /     1 shared material     /     2,048 px atlas",
    )
    for i, k in enumerate(order):
        r, c = divmod(i, 5)
        x = pad + c * (w + gap)
        y = top + r * row
        tile = board.crop((c * bw, r * bh, (c + 1) * bw, (r + 1) * bh)).resize(
            (w, h), Image.Resampling.LANCZOS
        )
        canvas.paste(tile, (x, y))
        draw.rectangle((x, y + h, x + w - 1, y + h + 54), fill=white)
        text(draw, x + 15, y + h + 26, k, 24, ink, True, True)
        text(
            draw, x + w - 15, y + h + 27, f"{stats[k]['tris']:,} tri", 19, "#425957", False, True, "rm"
        )
    text(
        draw,
        42,
        canvas.height - 29,
        "ORTHOGRAPHIC VIEWS     /     EACH PART FITTED TO FRAME",
        18,
        grey,
        True,
        True,
    )
    text(
        draw,
        canvas.width - 42,
        canvas.height - 29,
        f"{sum(v['tris'] for v in stats.values()):,} TRIANGLES",
        19,
        white,
        True,
        True,
        "rm",
    )
    canvas.save("preview.jpg", quality=94, subsampling=0)


# Source rectangles are in the original 1280 x 956 frames.
photos = [
    ("05.57", (529, 442, 1279, 817), "rail_yellow"),
    ("04.15", (564, 400, 1280, 758), "parapet_stone   +   parapet_stone_b"),
    ("05.22", (166, 246, 942, 634), "posts_white   +   sign_chevron_right"),
    ("10.09", (819, 347, 1279, 577), "bridge_rail_yellow"),
    ("12.52", (784, 418, 1280, 666), "bridge_rail_steel   +   curb_concrete"),
    ("00.08", (792, 287, 1280, 531), "fence_concrete_columns"),
    ("09.71", (767, 240, 1279, 496), "pole_concrete   +   fence_wood_pickets   +   fence_wood_rails"),
    ("11.52", (850, 246, 1280, 461), "sign_chevron_left"),
    ("13.58", (952, 427, 1224, 563), "km_stone"),
    ("21.16", (745, 355, 1279, 622), "fence_wood_pickets"),
    ("12.69", (0, 407, 490, 652), "parapet_blocks"),
    ("01.98", (337, 298, 779, 519), "fence_wood_brown"),
]


def source(i):
    km, box, name = photos[i]
    return Image.open("refs/km" + km + ".jpg").crop(box)


def compare():
    w = 640
    h = 320
    pad = 42
    g = 24
    top = 161
    rh = 392
    width = 2 * pad + 4 * w + g + 8
    canvas = Image.new("RGB", (width, top + 6 * rh + 86), ink)
    d = header(
        canvas,
        "02    /    FIELD COMPARISON",
        "Roadside details",
        "KartaView reference on the left     /     Blender render on the right",
    )
    for j, i in enumerate([0, 1, 2, 10, 3, 4, 5, 6, 9, 11, 7, 8]):
        km, box, name = photos[i]
        x = pad + (j % 2) * (2 * w + 4 + g)
        y = top + j // 2 * rh
        d.line((x, y, x + 2 * w + 3, y), fill=rule, width=2)
        text(d, x, y + 28, "KM " + km, 22, yellow, True, True)
        text(d, x + 151, y + 28, name, 23, white, True, True)
        for offset, im in [(0, source(i)), (w + 4, Image.open(D / f"shot{i:02}.png"))]:
            # Keep the camera on the kit, clear of the far ends of the test road.
            if offset and i == 2:
                im = im.crop((0, int(.03 * im.height), int(.89 * im.width), int(.92 * im.height)))
            if offset and i in (3, 4):
                im = im.crop((int(.12 * im.width), int(.08 * im.height), im.width, int(.96 * im.height)))
            canvas.paste(im.resize((w, h), Image.Resampling.LANCZOS), (x + offset, y + 53))
    text(
        d,
        pad,
        canvas.height - 56,
        "Reference photographs © KartaView contributors, CC BY-SA 4.0. Cropped and resized for comparison.",
        22,
        white,
    )
    text(
        d,
        pad,
        canvas.height - 25,
        "Game models use original geometry and CC0 texture sources. Scenery is for scale and lighting only.",
        20,
        grey,
    )
    text(
        d,
        width - pad,
        canvas.height - 39,
        "DN1A     /     JULY AFTERNOON",
        21,
        yellow,
        True,
        True,
        "rm",
    )
    canvas.save("compare.jpg", quality=93, subsampling=0)


if __name__ == "__main__":
    preview()
    compare()
