"""Arrange the original checkpoints for visual comparison after each modelling pass."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

columns = [
    ("1", "01   /   Initial geometry"),
    ("2b", "02   /   Proportions and glazing"),
    ("3", "03   /   Trim, shading and loads"),
]
names = "sedan suv pickup estate hatch van logs cart truck".split()
width = 582
gutter = 8
height = int(width * 0.595)
board = Image.new("RGB", (3 * width + gutter * 4, 60 + (height + gutter) * 9), "#182127")
labels = ImageDraw.Draw(board)
font = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 23)
for column, (archive, heading) in enumerate(columns):
    x = gutter + column * (width + gutter)
    labels.text((x + 12, 16), heading, fill="#edf1ea", font=font)
    for i, name in enumerate(names):
        camera = "a" if archive == "2b" and i > 5 else "f"
        with Image.open(Path("renders") / archive / (name + "_" + camera + ".jpg")) as im:
            im.thumbnail((width, height), Image.Resampling.LANCZOS)
            board.paste(
                im, (x + (width - im.width) // 2, 60 + i * (height + gutter) + (height - im.height) // 2)
            )
board.save("iterations.jpg", quality=92, subsampling=0)
