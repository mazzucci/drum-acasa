"""Procedural PBR materials and seeded PNG maps. No external image or font inputs."""

from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageDraw

from mesh import V, init, material, texture

# Original grid alphabet for the enamel plate, dial numerals and radio.
glyphs = {
    "0": "0e11111111110e",
    "1": "040c040404040e",
    "2": "0e11010204081f",
    "3": "1e01010e01011e",
    "4": "02060a121f0202",
    "5": "1f10101e01011e",
    "6": "0608101e11110e",
    "7": "1f010204080808",
    "8": "0e11110e11110e",
    "9": "0e11110f01020c",
    "P": "1e11111e101010",
    "H": "1111111f111111",
    "D": "1e11111111111e",
    "O": "0e11111111110e",
    "R": "1e11111e141211",
    "K": "11121418141211",
    "M": "111b1515111111",
    "F": "1f10101e101010",
    "A": "0e11111f111111",
    "L": "1010101010101f",
    "C": "0f10101010100f",
}


def lettering(d, label, center, w, h, color, gap=1.4):
    x = center[0] - (sum(3 if c == " " else 5 for c in label) + (len(label) - 1) * gap) * w / 2
    for c in label:
        if c == " ":
            x += w * (3 + gap)
            continue
        for j, b in enumerate(bytes.fromhex(glyphs[c])):
            for i in range(5):
                if b & (16 >> i):
                    a = x + i * w
                    y = center[1] + (j - 3.5) * h
                    d.rectangle((a, y, a + w, y + h), fill=color)
        x += w * (5 + gap)


def plate():
    img = Image.new("RGB", (1024, 224), "#eee9d9")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 8, 1015, 215), 22, outline="#242728", width=8)
    strokes = {
        "P": [[(0, 130), (0, 0), (51, 0), (66, 12), (66, 49), (51, 63), (0, 63)]],
        "H": [[(0, 0), (0, 130)], [(66, 0), (66, 130)], [(0, 62), (66, 62)]],
        "0": [
            [
                (14, 0),
                (52, 0),
                (66, 15),
                (66, 114),
                (52, 130),
                (14, 130),
                (0, 114),
                (0, 15),
                (14, 0),
                (30, 0),
            ]
        ],
        "6": [
            [
                (55, 0),
                (41, 0),
                (0, 54),
                (0, 115),
                (15, 130),
                (51, 130),
                (66, 116),
                (66, 73),
                (51, 58),
                (0, 58),
            ]
        ],
        "D": [[(0, 0), (45, 0), (66, 21), (66, 109), (45, 130), (0, 130), (0, 0), (20, 0)]],
        "R": [
            [(0, 130), (0, 0), (51, 0), (66, 12), (66, 49), (51, 63), (0, 63)],
            [(25, 63), (68, 130)],
        ],
    }
    strokes["O"] = strokes["0"]
    for x, c in zip([94, 202, 370, 478, 644, 752, 860], "PH06DOR"):
        for line in strokes[c]:
            d.line([(x + a, 47 + b) for a, b in line], fill="#14181b", width=19, joint="curve")
    for x in (41, 982):
        d.ellipse((x - 8, 103, x + 8, 119), "#515352")
    return texture("enamel", img)


def gauge(rpm=False):
    img = Image.new("RGB", (512, 512), "#151a1c")
    d = ImageDraw.Draw(img)

    def p(a, r):
        return (256 - sin(a) * r, 256 + cos(a) * r)

    def line(a, r, s, c, w):
        d.line((p(a, r), p(a, s)), fill=c, width=w)

    ivory = "#ede6cd"
    for j in range(3):
        d.ellipse((10 + j * 7, 10 + j * 7, 502 - j * 7, 502 - j * 7), outline="#666966", width=2)
    for i in range(41):
        a = pi * (0.28 + 1.44 * i / 40)
        line(
            a, 197 if i % 5 else 181, 219, "#d25431" if rpm and i >= 31 else ivory, 4 if i % 5 else 7
        )
        if not i % 5:
            lettering(d, str(i // 5 if rpm else i * 4), p(a, 148), 3.95, 4.79, ivory)
    lettering(d, "A M" if rpm else "KM H", (256, 180), 3, 3, "#ded5b9")
    if not rpm:
        d.rectangle((154, 304, 358, 352), "#383731")
        lettering(d, "084372", (256, 328), 4, 4, ivory)
    else:
        for i in range(3):
            d.rounded_rectangle(
                (188 + i * 50, 309, 225 + i * 50, 332), 5, fill=["#9e3526", "#31584f", "#c89238"][i]
            )
    a = pi * (0.88 if rpm else 0.80)
    line(a, -48, 191, "#fc5e2c", 9)
    d.ellipse((225, 225, 287, 287), fill="#282823", outline="#898474", width=5)
    return texture("tach" if rpm else "speed", img)


def plaid():
    t = np.arange(512) % 256
    v = np.select(
        [
            t < 15,
            t < 25,
            t < 32,
            t < 90,
            t < 94,
            t < 104,
            t < 110,
            t < 180,
            t < 193,
            t < 213,
            t < 224,
        ],
        [0, 1, 0, 2, 3, 2, 3, 2, 0, 4, 0],
        1,
    )
    c = V([[37, 54, 59], [25, 83, 78], [174, 49, 30], [231, 160, 57], [242, 212, 152]])[v]
    y, x = np.indices((512, 512))
    mix = np.where((x - y) % 8 < 4, 0.74, 0.26)[..., None]
    a = (c[:, None] * mix + c[None, :] * (1 - mix)) * np.random.default_rng(23).normal(
        1, 0.06, (512, 512, 1)
    )
    return texture("woven", Image.fromarray(np.clip(np.round(a / 4) * 4, 0, 255).astype("uint8")))


def finishes(color, hero=False):
    init()
    material("paint", color, 0.31, 0.24, coat=0.85)
    material("brightwork", "cbd0cf", 0.175, 0.93)
    material("alloy", "9b9fa0", 0.36, 0.69)
    material("seal", "171b1e", 0.56)
    material("tyre", "222427", 0.81)
    material("cavity", "0e1114", 0.72)
    material(
        "window",
        "9db7be" if hero else "243845",
        0.14,
        0.61 if hero else 0.48,
        0.276 if hero else 1,
        coat=0.85,
    )
    material("ruby", "b7161a", 0.22, 0.27, coat=0.95, emit=0.12)
    material("amber", "f07816", 0.26, 0.23, coat=0.8, emit=0.11)
    material("porcelain", "e7e4d6", 0.32, 0.23)
    material("reflector", "dce3db", 0.21, 0.54, tex=None, coat=0.8, emit=0.075)
    if not hero:
        return
    material("enamel", "ffffff", 0.37, 0.12, tex=plate())
    material("vinyl", "704934", 0.44, coat=0.18)
    material("saddle", "583024", 0.46)
    material("walnut", "784229", 0.34)
    material("cloth", "ffffff", 0.94, tex=plaid())
    material("honey", "c88848", 0.71)
    material("strap", "c99d63", 0.67)
    material("bottle", "234037", 0.18, 0.3, coat=0.8)
    material("dash", "302c2a", 0.62)
    material("speed", "ffffff", 0.51, tex=scale_map())
    material("tach", "ffffff", 0.65, tex=gauge(True))
    material("mirror", "c6d3d6", 0.077, 0.99)


def scale_map():
    im = Image.new("RGB", (1024, 300), "#21211f")
    d = ImageDraw.Draw(im)
    iv = "#f2ebcd"
    d.rounded_rectangle((4, 5, 1019, 294), 34, outline="#98958b", width=8)
    for i in range(81):
        x = 70 + 11 * i
        d.line((x, 122, x, 85 if i % 5 == 0 else 101), fill=iv, width=4 if i % 5 == 0 else 2)
        if i % 5 == 0:
            lettering(d, str(i * 2), (x, 59), 2.62, 4.1, iv)
    d.rectangle((57, 128, 963, 177), fill="#918b71")
    d.rectangle((69, 142, 948, 166), fill="#181b1c")
    d.rectangle((69, 144, 254, 164), fill="#e05a33")
    d.rectangle((367, 200, 651, 274), fill="#0e1213", outline="#aca18c", width=3)
    lettering(d, "084372", (508, 237), 5.4, 6.7, iv)
    lettering(d, "KM H", (194, 230), 4.5, 4.6, iv)
    for i, c in enumerate(["#a4522e", "#4a633b", "#713326"]):
        d.rounded_rectangle((738 + 62 * i, 212, 782 + 62 * i, 254), 10, fill=c)
    return texture("horizontal scale", im)


def surface_maps():
    """Small-scale finish maps and local weathering in the side elevation chart."""
    import mesh
    from scipy.ndimage import gaussian_filter

    rng = np.random.default_rng(1981)

    def png(name, array):
        texture(name, Image.fromarray(np.uint8(np.clip(array, 0, 255))))
        return dict(index=len(mesh.images) - 1)

    def grey(a):
        return np.repeat(a[..., None], 3, axis=-1)

    def normal(a):
        v, u = np.gradient(a)
        return (
            np.stack([-u, v, np.ones_like(v)], -1) / np.sqrt(1 + v * v + u * u)[..., None] * 127
            + 127.5
        )

    def bump(m, t, scale):
        mesh.mat[m]["normalTexture"] = dict(**t, scale=scale)

    def pbr(m, slot, t):
        mesh.mat[m]["pbrMetallicRoughness"][slot + "Texture"] = t

    # Paint keeps its albedo multiplier as a single runtime colour control.
    j, i = np.indices((640, 2048))
    y = i * (4.6 / 2048) - 2.3
    z = 1.6 - j * 1.6 / 640
    spray = np.exp(-np.maximum(0, z - 0.298) * 12) * 0.68
    for yc in [0.82, -1.61]:
        spray += 0.85 * np.exp(
            -(((y - yc + 0.18 + 0.5 * (z - 0.3)) / 0.24) ** 2) - ((z - 0.316) / 0.12) ** 2
        )
    dust = spray * (
        0.41 + 0.37 * rng.random(y.shape) + 0.26 * gaussian_filter(rng.normal(size=y.shape), 2)
    )
    dust += np.minimum(spray, 0.68) * (rng.random(y.shape) > 0.97) * 0.54
    dust *= np.clip((0.697 - z) * 4, 0, 1)
    albedo = 255 - np.round(np.maximum(0, dust[..., None]) * [16, 73, 115] / 3) * 3
    pbr("paint", "baseColor", png("dry verge dust", albedo))
    # Low amplitude clearcoat ripple. Scale is deliberately small at car size.
    peel = gaussian_filter(rng.normal(size=(352, 1024)), 0.84)
    bump("paint", png("enamel ripple", np.round(normal(peel) / 6) * 6), 0.027)
    pg = mesh.mat["paint"]["pbrMetallicRoughness"]
    pg.update(roughnessFactor=0.326, metallicFactor=0.095)
    mesh.mat["paint"]["extensions"]["KHR_materials_clearcoat"]["clearcoatRoughnessFactor"] = 0.118
    q = gaussian_filter(rng.normal(size=(256, 256)), 0.66)
    pit = gaussian_filter((rng.random(q.shape) > 0.991).astype(float), 0.72)
    pbr("brightwork", "baseColor", png("nickel bloom", grey(249 + 4 * q - 315 * pit)))
    bump("brightwork", png("pinholes", normal(0.07 * q - 3 * pit)), 0.26)
    # The tread and embossed shoulder ribs share an unrolled meridional chart.
    j, i = np.indices((360, 2048))
    f = i / 2048
    a = abs(j / 360 - 0.5)
    groove = (abs(a - 0.045) < 0.006) | (abs(a - 0.124) < 0.006)
    zz = (f * 82 + 0.33 * np.sin(a * 84) + 0.12 * (a > 0.08)) % 1
    groove |= (zz < 0.16) & (a < 0.174)
    groove |= ((f * 82 + 0.27) % 1 < 0.10) & (a >= 0.165) & (a < 0.223)
    ribs = (abs(a - 0.254) < 0.003) | (abs(a - 0.409) < 0.004) | (abs(a - 0.373) < 0.002)
    ribbed = (a > 0.271) & (a < 0.297)
    emboss = Image.new("L", (2048, 360), 0)
    d = ImageDraw.Draw(emboss)
    glyphs["S"] = "0f10100e01011e"
    glyphs["I"] = "0e04040404040e"
    for x in [225, 1249]:
        lettering(d, "155 SR 13", (x, 299), 2.55, 1.94, 197)
        lettering(d, "RADIAL", (x + 460, 299), 2, 1.65, 140)
    typeface = np.array(emboss) / 255
    surface = -1.7 * groove + 0.42 * ribs + 0.11 * ribbed * np.sin(f * 6283) + 0.43 * typeface
    val = 219 + surface * 53 + 3.7 * rng.normal(size=f.shape) + 12 * (a < 0.17)
    pbr("rubber", "baseColor", png("siped carcass", grey(np.round(val / 5) * 5)))
    bump("rubber", png("mould relief", normal(gaussian_filter(surface, 0.59))), 0.93)
    # Fluted headlamp reflector, diffusing lenticules and amber/red prisms
    j, i = np.indices((192, 320))
    x = (i - 160) / 160
    z = (j - 96) / 96
    flutes = np.sin(0.81 * i + 0.17 * np.sin(j * 0.12)) * 0.44
    flutes += 0.21 * np.cos(0.88 * j) * (z > 0)
    ring = np.hypot(x, z)
    image = (
        142
        + 49 * (z > 0.02)
        + 91 * np.exp(-(((z + 0.37 + 0.53 * x) / 0.17) ** 2))
        + 44 * flutes
        + 30 * np.sin(ring * 55) * np.maximum(0, 1 - ring)
    )
    image -= 53 * np.maximum(0, ring - 0.78) + 61 * np.exp(-(((z + 0.04 + 0.24 * x) / 0.13) ** 2))
    pbr("reflector", "baseColor", png("silvered bowl", grey(image)))
    bump("reflector", png("pressed flutes", normal(flutes + 0.32 * np.sin(j * 0.088))), 0.46)
    q = 0.285 * np.sin(i * 0.73) + 0.17 * np.sin(j * 0.68) + 0.03 * np.sin(i * 0.21)
    amp = png("catadioptric lens", normal(q))
    lens = png("prism cells", grey(219 + q * 85 + 14 * np.sin(j * 0.38)))
    for k in ["ruby", "garnet", "amber", "clear"]:
        bump(k, amp, 0.83)
        pbr(k, "baseColor", lens)
