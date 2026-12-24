"""Original preview-only tree cutouts. Coordinates and branch shapes are seeded."""

from PIL import Image, ImageDraw
from math import pi, cos, sin
import random
from pathlib import Path

W = Path("work")
W.mkdir(exist_ok=True)
for v in range(4):
    random.seed(230 + v)
    R = random.uniform
    im = Image.new("RGBA", (650, 1500), (37, 50, 31, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(314, 1500), (337, 1500), (325, 46)], (66, 50, 33))
    for j in range(107):
        y = 1333 - 12 * j
        for k in range(3):
            a = R(-pi, pi)
            length = (y / 1450) ** 0.73 * R(175, 315)
            dx = length * cos(a)
            dy = length * (0.18 + 0.32 * sin(a)) + R(-27, 24)
            u = 325 + dx
            z = y + dy
            g = R(0.48, 0.88) + 0.19 * sin(a)
            d.line((325, y, u, z), (43, 43, 30), max(1, round(y / 430)))
            for i in range(50):
                t = R(0, 1)
                X = 325 + dx * t
                Y = y + dy * t + sin(t * pi) * length * 0.08
                b = R(-1, 1)
                r = (1.14 - t) * length * R(0.03, 0.16) + 5
                cx = X + r * b
                cy = Y + r * R(-1.4, 1.9)
                col = g * R(0.8, 1.33)
                C = (int((45 + v * 4) * col), int((64 + v * 4) * col), int((43 + v * 2) * col))
                d.polygon([(X - 4, Y - 2), (cx, cy), (X + 5, Y + 7)], C)
                for f in range(5):
                    l = R(0.12, 1)
                    x = X + (cx - X) * l
                    h = Y + (cy - Y) * l
                    d.line((x, h, x + R(-10, 10), h + R(-11, 11)), C, width=2)
    im.save(W / ("fir%d.png" % v))
