import sys

from PIL import Image, ImageDraw


def file(f):
    return ("refs/" if "-" in f else "study/") + f + ".jpg"


def get(f):
    im = Image.open(file(f)).convert("RGB")
    return im.resize((600, round(600 * im.height / im.width)), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    args = sys.argv[1:]
    ims = [get(f) for f in args]
    heights = [max(i.height for i in ims[j : j + 2]) for j in range(0, len(ims), 2)]
    out = Image.new("RGB", (1200, sum(heights)))
    for j, (im, f) in enumerate(zip(ims, args)):
        d = ImageDraw.Draw(im, "RGBA")
        for x in range(0, 600, 50):
            d.line((x, 0, x, im.height), (0, 255, 255, 80))
            d.text((x, 0), str(x), stroke_width=1, stroke_fill="black")
        for y in range(50, im.height, 50):
            d.line((0, y, 600, y), (255, 255, 0, 90))
            d.text((0, y), str(y), stroke_width=1, stroke_fill="black")
        d.text((16, 18), f, stroke_width=1, stroke_fill="black")
        out.paste(im, (600 * (j % 2), sum(heights[: j // 2])))
    out.save("guide.jpg", quality=93)
