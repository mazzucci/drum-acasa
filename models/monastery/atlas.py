"""Paint one PBR sheet. No dependency on the photographic reference directory."""

import os, math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt

src = Path(os.getenv("PH_ASSETS", "/mnt/data/projects/drive-lab/assets/src"))
work = Path("work")
work.mkdir(exist_ok=True)
rng = np.random.default_rng(98)
random.seed(75)
R = random.uniform
pick = random.choice
A = Image.new("RGBA", (2048, 2048), (255, 255, 255, 255))
N = Image.new("RGB", A.size, (128, 128, 255))
M = Image.new("RGB", A.size, (255, 216, 0))
S = 512
y, x = np.mgrid[:S, :S]


def noise(w, h=None):
    return np.asarray(Image.fromarray(rng.normal(size=(h or w, w)).astype("f")).resize((S, S), 3))


def rgb(c):
    return Image.fromarray(np.clip(c, 0, 255).astype("uint8"))


def tint(c, n):
    return np.array(c) + n[..., None]


def ph(t, suf="diff"):
    return np.asarray(Image.open(src / (t + "_" + suf + ".jpg")).convert("RGB").resize((S, S), 1)).astype(
        float
    )


def tile(i, c, r=208, n=None, k=0.0, metal=0):
    p = (512 * (i % 4), 512 * (i // 4))
    if isinstance(c, np.ndarray):
        c = rgb(c)
    A.paste(c, p)
    if n is None:
        v = np.asarray(c.convert("L"), float)
        b, a = np.gradient(v)
        d = np.stack([-a * k, b * k, np.ones_like(a)], 2)
        n = 127.5 + 127.5 * d / np.linalg.norm(d, axis=-1, keepdims=True)
    N.paste(rgb(n), p)
    M.paste(rgb(np.stack((x * 0 + 255, r + noise(90) * 3, metal + x * 0), axis=2)), p)


grain = noise(512)
tile(
    0, tint([236, 232, 220], noise(8) * 2.3 + noise(42) * 1.6 + grain * 3.2 + noise(176) * 2), 224, k=0.022
)
# Folded zinc, long raised locks and staggered transverse joints.
a = (x + 4) % 64
c = (
    grain * 5
    + noise(64, 6) * 3
    + noise(7, 7) * 5
    + noise(169, 12) * 2
    + np.where(a < 2, -28, np.where(a == 2, 27, 0))
    - ((y + x // 64 * 75) % 172 < 1) * 9
)
tile(1, tint([64, 60, 57], c), 147 + noise(17) * 9, k=0.033, metal=82)
im = Image.new("RGB", (S, S), "#302d2b")
d = ImageDraw.Draw(im)
for j in range(-2, 32):
    for i in range(-1, 24):
        u = i * 22 + (j % 2) * 11
        v = j * 16
        w = u + 20
        b = v + 27 + R(-1.4, 1.3)
        g = int(R(83, 124))
        d.polygon([(u, v), (w, v), (w, b - 3), (w - 4, b), (u + 4, b), (u, b - 3)], (g + 5, g + 1, g - 4))
        d.line([(u, b - 3), (u + 4, b), (w - 4, b), (w, b - 3)], (65, 62, 57), width=2)
tile(2, np.asarray(im) + tint([0, 0, 0], grain * 8 + noise(265, 35) * 6 + noise(9) * 3), 216, k=0.017)
for i, t, col, con in [
    (3, "stone_wall", (159, 145, 123), 1.12),
    (4, "rock_wall_08", (101, 98, 94), 1.16),
    (5, "leafy_grass", (84, 118, 37), 1.03),
    (14, "grass_path_3", (99, 72, 50), 0.9),
]:
    a = ph(t)
    a = (a - a.mean((0, 1))) * con + col
    if i == 5:
        a += tint([0, 0, 0], noise(5) * 5 + noise(90) * 5)
    tile(i, a, n=ph(t, "nor"))
# Irregular mortared flagstones
from scipy.spatial import Voronoi

im = Image.new("RGB", (S, S), (96, 89, 79))
d = ImageDraw.Draw(im)
pts = rng.random((125, 2)) * 512
v = Voronoi(np.vstack([pts + [a, b] for a in [-512, 0, 512] for b in [-512, 0, 512]]))
for pt, idx in zip(v.points, v.point_region):
    ids = v.regions[idx]
    if -1 in ids or len(ids) < 3:
        continue
    poly = v.vertices[ids]
    poly = poly * 0.95 + 0.05 * pt
    p = []
    for j, s in enumerate(poly):
        e = poly[(j + 1) % len(poly)]
        p += [
            tuple(s * 0.89 + e * 0.11),
            tuple((s + e) * 0.5 + rng.normal(size=2) * 1.6),
            tuple(s * 0.08 + e * 0.92),
        ]
    g = int(R(145, 183))
    d.polygon(p, (g + 10, g + 3, g - 11), outline=(132, 121, 104))
tile(6, np.asarray(im) + tint([0, 0, 0], grain * 6 + noise(120) * 4 + noise(23) * 3), 220, k=0.022)
a = grain * 4 + noise(180, 9) * 5 + noise(31, 5) * 4
c = tint([130, 53, 36], a)
c[:, 128:256] = tint([86, 49, 31], a)[:, 128:256]
c[:, 256:384] = tint([154, 93, 50], a)[:, 256:384]
c[:, 384:] = tint([142, 64, 43], a + np.where(x % 16 < 2, -45, np.where(x % 16 == 2, 23, 0)))[:, 384:]
tile(7, c, 178, k=0.023)


# Original tiny Byzantine-style panels, with a coloured bole, haloes, drapery and gilt ornament.
def paint(style, j):
    w, h = 256, (256 if style == 0 else 512)
    im = Image.new("RGB", (w, h), ("#46271f" if style == 0 else "#74371f"))
    d = ImageDraw.Draw(im)
    azure = j == 3 and style
    gold = "#e9bc60"
    ink = "#49201c"

    def rec(m, c):
        d.rectangle([m, m, w - m - 1, h - m - 1], fill=c)

    for m, c in [
        (5, "#b08445"),
        (8, ink),
        (11, "#b68854"),
        (15, "#335568" if azure else ["#985834", "#996335", "#785745", "#af6632"][j]),
    ]:
        rec(m, c)
    for t in range(16, h - 12, 11):
        for u in [10, 245]:
            d.ellipse((u - 2, t - 2, u + 2, t + 2), gold)

    def fig(cx, cy, s, co, shawl, tilt):
        def p(u, v):
            return (cx + u * s, cy + v * s)

        def poly(c, *vs):
            d.polygon([p(*l) for l in vs], c)

        def oval(x, y, a, b, c, l=None):
            d.ellipse([p(x - a, y - b), p(x + a, y + b)], c, outline=l, width=max(1, int(1.2 * s)))

        oval(0, 0, 26, 27, "#dd9e3a", ink)
        oval(0, 0, 23, 24, "#efd079", "#fff2ac")
        poly(
            ink,
            (-18, 18),
            (12, 14),
            (25, 25),
            (32, 55),
            (24, 63),
            (22, 135),
            (-29, 134),
            (-24, 67),
            (-33, 53),
            (-27, 27),
        )
        poly(
            co,
            (-13, 17),
            (15, 17),
            (27, 40),
            (22, 65),
            (19, 129),
            (-25, 131),
            (-17, 52),
            (-29, 49),
            (-23, 26),
        )
        poly(shawl, (-14, 16), (5, 16), (18, 23), (-20, 73), (-26, 129), (-30, 55), (-27, 27))
        for u in range(-17, 18, 8):
            poly("#efa754", (u, 126), (u + 4, 84), (u + 1, 69), (u + 3, 125))
        for k in range(4):
            d.line([p(-25, 33 + 6 * k), p(-16, 42 + 6 * k), p(12, 20 + 3 * k)], gold, max(1, int(s)))
        oval(0, 0, 15, 19, "#412120")
        oval(tilt, 3, 11, 14, "#bb6633")
        oval(tilt, 5, 9, 12, "#e39c59")
        for u in [-5, 4]:
            oval(u + tilt, 2, 2, 1.5, ink)
            d.arc([p(tilt + u - 4, -3), p(tilt + u + 4, 3)], 190, 350, ink, width=max(1, int(s)))
        d.line([p(tilt, 2), p(tilt - 1, 8), p(tilt + 2, 8)], "#954627", 2)
        d.line([p(tilt - 3, 11), p(tilt + 3, 11)], ink, 2)
        poly(shawl, (20, 23), (29, 54), (10, 65), (-5, 52), (0, 44), (16, 48))
        oval(-3, 48, 6, 5, "#f3b56d", ink)
        oval(-10, 39, 4, 7, "#e4a563", ink)
        d.line([p(-25, 127), p(19, 126)], gold, 2)

    if style and not azure:
        for a in range(21):
            d.arc((20 + a * 2, 28 + a * 3, w - 20 - a * 2, 260 + a * 2), 185, 355, "#d49553")
        fig(128, 120, 2.52, ["#873324", "#526570", "#924922"][j], ["#bf753b", "#96362c", "#ded29b"][j], -2)
    else:
        if azure:
            im = im.resize((256, 320))
            d = ImageDraw.Draw(im)
        d.polygon([(16, 147), (60, 123), (156, 167), (240, 126), (240, 233), (16, 233)], "#665242")
        d.polygon([(18, 98), (18, 37), (49, 25), (53, 97), (87, 106), (87, 146), (17, 146)], "#d3904b")
        for u in range(26, 240, 19):
            d.ellipse((u, 22, u + 3, 25), gold)
        if j == 0:
            d.ellipse((54, 28, 202, 178), "#aa692d", outline=gold, width=6)
            for k in range(24):
                angle = k * math.pi / 12
                d.line((128, 104, 128 + 66 * math.cos(angle), 104 + 66 * math.sin(angle)), "#e3ae4e", 3)
            fig(128, 74, 1.18, "#a1442e", "#c09541", -1)
            for u in (45, 80, 178, 213):
                fig(u, 158 - abs(u - 128) * 0.15, 0.58, "#905145", "#3d6270", 2 if u < 128 else -2)
        elif j == 1:
            d.polygon(
                [(17, 128), (96, 45), (129, 121), (180, 46), (239, 103), (239, 188), (17, 188)], "#5c705b"
            )
            fig(82, 87, 1.07, "#c59044", "#853525", 2)
            fig(175, 78, 1.17, "#663829", "#3c5462", -2)
            fig(130, 134, 0.64, "#a86b2e", "#ead19a", -2)
        elif j == 2:
            for k in range(5):
                fig(47 + k * 40, 79 + abs(2 - k) * 17, 0.72, "#865741", "#516961", 2 - k)
            d.polygon(
                [(20, 158), (75, 173), (175, 139), (235, 161), (210, 191), (151, 209), (56, 201)],
                "#bf884d",
                outline=ink,
            )
            fig(128, 106, 0.95, "#594234", "#a5492f", -1)
            d.ellipse((40, 177, 84, 219), gold, outline=ink, width=3)
            d.polygon([(57, 195), (101, 173), (183, 191), (207, 209), (94, 215)], "#e3bb76", outline=ink)
        else:
            fig(128, 62 + j * 4, 1.19, "#532e2f", "#4b6472", 1)
            fig(63, 98, 0.94, "#395469", "#ab4931", 3)
            fig(190, 99, 0.96, "#94372a", "#527070", -3)
            d.polygon([(79, 148), (169, 148), (189, 181), (64, 181)], "#ebbc7b", outline=ink)
            d.ellipse((108, 151, 144, 166), "#9e4a22", outline=gold, width=2)
    return im.resize((w, h), 1)


for t in (8, 9):
    im = Image.new("RGB", (512, 512))
    for j in range(4):
        if t == 8:
            im.paste(paint(0, j), (j % 2 * 256, j // 2 * 256))
        else:
            im.paste(paint(1, j).resize((128, 512), 1), (j * 128, 0))
    c = np.asarray(im, dtype=float) + tint([0, 0, 0], grain * 10 + noise(78) * 9 + noise(18) * 8)
    tile(t, c * 0.91 + (17 if t == 8 else 10), 203, k=0.004)
# Carved oak gate, cell and drum glazing
im = rgb(tint([129, 78, 43], a))
d = ImageDraw.Draw(im)
for o, b in [(4, 304), (306, 507)]:
    for m in range(4, 24, 4):
        d.rectangle((m, o + m, 252 - m, b - m), outline=pick(["#63371c", "#d39958", "#442719"]), width=3)
    cy = (o + b) / 2
    for rad in [22, 41, 64, 70]:
        d.ellipse((128 - rad, cy - rad, 128 + rad, cy + rad), outline="#4e2c16", width=5)
        d.ellipse((128 - rad, cy - rad + 3, 128 + rad, cy + rad + 3), outline="#e0ad69", width=2)
    for j in range(12):
        a0 = j * math.pi / 6
        p = [
            (
                128 + (41 + 23 * math.cos(t)) * math.cos(a0) - 9 * math.sin(t) * math.sin(a0),
                cy + (41 + 23 * math.cos(t)) * math.sin(a0) + 9 * math.sin(t) * math.cos(a0),
            )
            for t in np.arange(0, 6.4, 0.14)
        ]
        d.line(p, "#482914", width=5)
        d.line([(u, v + 2) for u, v in p], "#d59252", width=2)
    for u in (38, 218):
        for v in range(o + 33, b - 25, 16):
            d.ellipse((u - 6, v - 6, u + 6, v + 6), "#6d3619", outline="#cf894b", width=2)
for u, w, cols, rows, col in [(256, 158, 3, 4, "#6d3220"), (414, 98, 2, 5, "#342c29")]:
    d.rectangle((u, 0, u + w, 512), col)
    for i in range(cols):
        for j in range(rows):
            l = u + 7 + i * (w - 14) / cols
            top = 12 + j * 486 / rows
            g = int(R(21, 43) + 9 * (rows - j) / rows)
            d.rectangle(
                (l, top, l + (w - 14) / cols - 4, top + 486 / rows - 7),
                (g - 6, g - 1, g + 1),
                outline="#161719",
                width=3,
            )
            d.line((l + 4, top + 6, l + 4, top + 486 / rows - 12), fill="#73685b", width=2)
tile(10, np.asarray(im) + grain[:, :, None] * 3, 159, k=0.021)


# Masked botanical paintings for clumps of flowers, conifer boughs and thuja skirts.
def leaf(d, u, v, l, w, ang, col):
    a = math.cos(ang)
    b = math.sin(ang)
    d.polygon(
        [
            (u, v),
            (u + l * a * 0.53 - w * b, v + l * b * 0.53 + w * a),
            (u + l * a, v + l * b),
            (u + l * a * 0.47 + w * b, v + l * b * 0.47 - w * a),
        ],
        col,
    )


def fill_edges(im):
    ar = np.array(im)
    mask = ar[:, :, 3] == 0
    ids = distance_transform_edt(mask, return_distances=False, return_indices=True)
    ar[mask, :3] = ar[tuple(ids[:, mask])][:, :3]
    return Image.fromarray(ar)


im = Image.new("RGBA", (512, 512))
d = ImageDraw.Draw(im)
for k in range(4):
    u0 = k % 2 * 256
    v0 = k // 2 * 256
    for j in range(39):
        u = R(46, 210)
        v = R(44, 204)
        u1 = u0 + u
        v1 = v0 + v
        u2 = u0 + 128 + R(-62, 62)
        v2 = v0 + 251
        d.line((u2, v2, u1, v1), (52, 90, 24), width=3)
        for _ in range(19):
            f = R(0.02, 1)
            g = int(R(46, 129))
            leaf(
                d,
                u2 + (u1 - u2) * f,
                v2 + (v1 - v2) * f,
                R(15, 42),
                R(3, 10),
                R(-3.3, 0.05),
                (int(g * 0.67), g, int(g * 0.33)),
            )
        if j < 14:
            continue
        for _ in range(5):
            m = u1 + R(-11, 11)
            n = v1 + R(-13, 13)
            c = pick(
                [
                    [(193, 12, 26), (240, 32, 41), (121, 8, 16)],
                    [(243, 183, 153), (253, 246, 214), (239, 100, 121)],
                    [(252, 162, 21), (255, 211, 64), (220, 75, 21)],
                    [(171, 35, 77), (230, 77, 156), (247, 138, 172)],
                ][k]
            )
            d.ellipse((m - 6, n - 5, m + 6, n + 6), c)
            d.ellipse((m - 2, n - 2, m + 2, n + 2), (255, 200, 98))
tile(11, fill_edges(im), 216, k=0.003)
im = Image.new("RGBA", (512, 512))
d = ImageDraw.Draw(im)
for i in range(1200):
    u = R(14, 496)
    v = R(97, 533)
    g = int(R(41, 128))
    ang = R(-2.18, -1)
    for j in range(19):
        t = 2.7 * j
        col = (int(g * 0.62 + j * 0.7), g + j, int(g * 0.4))
        leaf(d, u + math.cos(ang) * t, v + math.sin(ang) * t, R(7, 18), R(1, 4), ang + R(-1.1, 1.1), col)
tile(12, fill_edges(im), 220, k=0.01)
im = Image.new("RGBA", (512, 512))
d = ImageDraw.Draw(im)
# A single leader with an open herringbone pattern, for overlapping boughs.
for j in range(2):
    x0 = 251 + j * 9
    d.line([(x0, 511), (237 + j * 31, 60)], (77, 73, 50), width=4)
    for k in range(17):
        v = 480 - k * 26 + R(-9, 9)
        u = 256 + R(-13, 13)
        for side in (-1, 1):
            ang = -math.pi * 0.5 + side * R(0.59, 1.26)
            l = R(90, 211) * (v / 502) ** 0.53
            u1 = u + l * math.cos(ang)
            v1 = v + l * math.sin(ang)
            d.line((u, v, u1, v1), (73, 75, 50), width=3)
            for q in np.arange(0, l, 5):
                m = u + q * math.cos(ang)
                n = v + q * math.sin(ang)
                g = int(R(70, 149) + q * 0.088)
                for sign in [-1, 1]:
                    leaf(
                        d,
                        m,
                        n,
                        R(13, 37),
                        R(1.1, 2.75),
                        ang + sign * R(0.39, 1.44),
                        (int(g * 0.748), g, int(g * 0.892)),
                    )
tile(13, fill_edges(im), 211, k=0.005)
# Decorative pierced crosses and little quatrefoil verge trim
im = Image.new("RGBA", (512, 512))
d = ImageDraw.Draw(im)
for w, c in [(10, "#433625"), (5, "#ead496")]:
    for l in [
        (256, 496, 256, 26),
        (70, 185, 442, 185),
        (155, 86, 357, 86),
        (169, 278, 343, 278),
        (182, 114, 330, 256),
        (182, 256, 330, 114),
    ]:
        d.line(l, c, width=w)
    for u, v in [(256, 29), (67, 185), (445, 185), (155, 86), (357, 86), (170, 278), (342, 278)]:
        d.ellipse((u - 14, v - 14, u + 14, v + 14), outline=c, width=w)
    d.ellipse((122, 51, 390, 319), outline=c, width=w - 2)
tile(15, fill_edges(im), 133, k=0.002, metal=140)
# Soft soil contact in the unused half of the earth tile.
im = Image.new("RGBA", (256, 256), (21, 18, 12, 0))
yy, xx = np.mgrid[:256, :256]
r2 = ((xx - 128) ** 2 + (yy - 128) ** 2) / 128**2
im.putalpha(rgb(223 * np.clip(1 - np.sqrt(r2), 0, 1) ** 1.35))
A.paste(im, (1280, 1536))
N.paste((128, 128, 255), (1280, 1536, 1536, 1792))
A.save(work / "albedo.png")
N.save(work / "normal.jpg", quality=94, subsampling=0)
M.save(work / "roughness.jpg", quality=89, subsampling=0)
for im, name in [(A, "albedo.png"), (M, "roughness.jpg"), (N, "normal.jpg")]:
    im.resize((512, 512), 1).save(work / ("far_" + name), quality=88)
A.thumbnail((1024, 1024))
A.save(work / "sheet.png")
