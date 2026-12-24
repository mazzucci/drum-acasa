"""Contact sheets of actual Cycles frames. No street photography in any preview."""

import sys
from pathlib import Path

from PIL import Image

root = Path("renders")


def sheet(path, view, width, output):
    gap = round(width * 0.004)
    rows = [["sedan", "suv", "pickup"], ["estate", "hatch", "van"], ["logs", "cart"], ["truck"]]
    heights = [round(width * x) for x in (0.195, 0.195, 0.295, 0.412)]
    page = Image.new("RGB", (width, sum(heights) + 5 * gap), "#e9e7e1")
    y = gap
    for row, h in zip(rows, heights):
        side = (width - gap * (len(row) + 1)) // len(row)
        for j, name in enumerate(row):
            im = Image.open(path / (name + "_" + view + ".jpg"))
            if name == "truck":
                # Crop the unoccupied asphalt at the upper and lower edges.
                trim = (im.height - round(im.width * h / side)) // 2
                im = im.crop((0, trim, im.width, im.height - trim))
            page.paste(im.resize((side, h), Image.Resampling.LANCZOS), (gap + j * (side + gap), y))
        y += h + gap
    page.save(output, quality=95, subsampling=0)


if __name__ == "__main__":
    for view in sys.argv[1:] or ["f", "r"]:
        sheet(root / "day", view, 2650 if view == "f" else 2050, "preview.jpg" if view == "f" else "rear.jpg")
