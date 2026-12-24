"""Fit a pinhole view to hand-marked features. Read ONLY the exported GLBs for the outlines."""

import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.optimize import least_squares

from landmarks import get
from roadcars import spec

V = np.asarray


def load(name):
    b = Path(("" if name == "cart" else "traffic_") + name + ".glb").read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20 : 20 + n])
    data = b[28 + n :]

    def access(i):
        e = j["accessors"][i]
        v = j["bufferViews"][e["bufferView"]]
        a = np.frombuffer(
            data,
            dtype={5126: "<f4", 5123: "<u2"}[e["componentType"]],
            count=e["count"] * (3 if e["type"] == "VEC3" else 1),
            offset=v["byteOffset"],
        )
        return a.reshape(-1, 3)

    out = []

    def rec(i, T):
        nd = j["nodes"][i]
        origin = V(nd["translation"]) + T
        for p in j["meshes"][nd["mesh"]]["primitives"]:
            xyz = access(p["attributes"]["POSITION"]) + origin
            out.append(
                (
                    nd["name"],
                    j["materials"][p["material"]]["name"],
                    xyz[:, [0, 2, 1]] * [-1, 1, 1],
                    access(p["indices"]),
                )
            )
        for child in nd.get("children", []):
            rec(child, origin)

    rec(0, 0)
    return out


def wheelmarks(track, wb, r):
    return dict(
        f=(track, 0, r),
        b=(track, wb, r),
        ft=(track, 0, 0),
        bt=(track, wb, 0),
        fu=(track, 0, 2 * r),
        bu=(track, wb, 2 * r),
    )


def points(k):
    if k in spec:
        wb, L, W, H, fo, r, tw, tr, A, B, C, D, rw, Z, *_ = spec[k]
        F = -fo
        E = L + F
        p = wheelmarks((tw + tr) * 0.5, wb, r)
        p.update(
            n=(W * 0.445, F + 0.19, 0.51),
            nose=(0, F, 0.49),
            boot=(0, E, 0.53),
            tail=(W * 0.436, E - 0.125, 0.52),
            top=(0, (B + C) * 0.5, H),
            a=(W * 0.46, A, Z),
            b1=(rw, B, H - (0.413 if k == "van" else 0.11)),
            c=(rw, C, H - (0.413 if k == "van" else 0.11)),
            d=(W * 0.46, D, Z),
            h=(W * 0.44, F + 0.217, 0.892 if k == "suv" else 0.731 if k != "van" else 0.99),
            r=(W * 0.441, E - 0.095, 1.135 if k == "suv" else 0.97),
            gate=(0, E, 0.908),
            roof=(rw - 0.07, B + 0.17, H - 0.046),
            end=(rw - 0.07, C - 0.05, H - 0.035),
            ff=(-W * 0.43, F + 0.136, 0.56),
            ffu=(-rw, B, H - 0.105),
        )
    elif k == "cart":
        wb = 1.647
        p = wheelmarks(0.829, wb, 0.334)
        p.update(
            a=(0.73, -0.379, 1.085),
            d=(0.73, 2.016, 1.086),
            nose=(0, -3.411, 1.261),
            head=(0, -2.974, 1.82),
            hip=(0.1, -1.36, 1.47),
            st=(0.05, -2.36, 1.52),
            heel=(0.16, -1.08, 0.02),
            foot=(0.16, -2.87, 0.01),
            back=(-0.736, 1.647, 0.334),
        )
    elif k == "truck":
        wb = 3.8
        p = wheelmarks(1.19, wb, 0.509)
        p.update(
            nose=(0, -1.42, 0.37),
            n=(1.151, -1.299, 0.42),
            ff=(-1.151, -1.299, 0.42),
            a=(1.145, -1.222, 1.96),
            b1=(1.109, -1.117, 2.899),
            top=(1.05, -0.825, 3.734),
            d=(1.216, 1.435, 3.97),
            end=(1.216, 15.01, 3.963),
            tail=(1.251, 15.02, 1.136),
            r=(1.24, 1.456, 1.167),
            u=(1.183, 10.094, 0.49),
            v=(1.183, 11.404, 0.49),
            w=(1.183, 12.714, 0.49),
            q=(-1.05, -0.86, 3.727),
        )
    else:
        wb = 5.175
        p = wheelmarks(1.185, 4.5, 0.507)
        p.update(
            g=(1.185, 5.85, 0.507),
            nose=(0, -1.39, 0.93),
            n=(1.157, -1.268, 0.45),
            a=(1.135, -1.202, 1.89),
            b1=(1.109, -1.091, 2.748),
            top=(1.069, -0.973, 2.985),
            d=(1.18, 0.693, 2.949),
            r=(1.121, 1.07, 1.11),
            tail=(1.13, 7.811, 1.107),
            ff=(-1.142, -1.27, 0.521),
            q=(-1.106, -1.003, 2.899),
        )
    return wb, {k: V(v) - [0, wb * 0.5, 0] for k, v in p.items()}


# image id, nose direction (+1 points left), starting yaw in degrees, measured pairs in 600px study space
sets = {
    "sedan": [
        (
            "logan-00",
            1,
            -51,
            "f 304 241 b 525 207 ft 301 292 bt 525 249 nose 102 209 n 248 212 h 244 160 a 345 119 b1 390 42 c 465 43 d 528 93 ff 41 197 ffu 220 47",
        ),
        (
            "ls",
            1,
            -3,
            "f 101 194 b 491 198 ft 101 231 bt 491 239 n 17 161 tail 590 158 a 165 84 b1 266 23 c 432 23 d 529 82 top 346 15",
        ),
    ],
    "suv": [
        (
            "df",
            1,
            -51,
            "f 353 326 b 543 224 ft 335 391 bt 535 268 nose 91 275 n 245 308 h 259 222 a 396 157 b1 445 64 c 526 63 d 551 126 ff 41 209 ffu 274 66",
        ),
        (
            "sd99",
            -1,
            -3,
            "f 494 267 b 112 267 ft 494 313 bt 112 313 n 574 227 tail 25 218 a 438 148 b1 344 91 c 81 88 d 35 141 h 561 173 r 31 146",
        ),
        (
            "duster-04",
            -1,
            32,
            "f 541 211 b 232 253 ft 534 251 bt 231 310 tail 121 224 a 482 114 b1 407 50 c 178 48 d 136 110 boot 50 205 r 124 113 n 580 194",
        ),
    ],
    "pickup": [
        (
            "p2",
            1,
            -31,
            "f 235 231 b 501 222 ft 230 273 bt 503 257 n 157 194 nose 72 189 a 295 137 b1 337 70 c 401 68 d 404 130 r 582 123 tail 585 186 ff 30 186",
        ),
        (
            "p1",
            -1,
            -5,
            "f 434 215 b 212 217 ft 430 240 bt 211 241 n 484 193 a 395 156 h 480 170 b1 355 120 c 309 120 d 303 154",
        ),
    ],
    "estate": [
        (
            "e4",
            -1,
            -45,
            "f 276 331 b 81 243 bt 84 281 ft 277 390 nose 482 281 n 353 300 h 355 247 a 214 172 b1 173 89 c 56 77 d 39 134 tail 30 192 ff 581 228 ffu 352 67",
        ),
        (
            "es",
            1,
            -13,
            "f 151 262 b 423 234 ft 150 300 bt 420 265 n 51 237 tail 506 200 a 213 172 b1 267 120 c 435 113 d 489 151 h 47 203 top 332 105",
        ),
    ],
    "hatch": [
        (
            "g3",
            -1,
            -44,
            "f 297 213 b 61 193 ft 300 257 bt 67 241 nose 501 187 n 366 188 h 385 143 a 262 101 b1 219 30 c 85 29 d 42 97 tail 21 152 ff 577 175 ffu 379 23",
        ),
        (
            "gw142",
            1,
            18,
            "f 89 182 b 409 195 ft 91 221 bt 407 238 a 156 98 b1 251 42 c 442 42 d 519 103 tail 526 164 boot 551 169 h 28 132 n 22 163",
        ),
    ],
    "van": [
        (
            "v1",
            1,
            -46,
            "f 246 383 b 520 357 ft 242 429 bt 522 390 nose 73 376 n 189 357 a 247 259 b1 290 173 roof 323 135 end 543 174 tail 566 333 ff 40 344",
        ),
        (
            "vs1",
            -1,
            -7,
            "f 478 322 b 145 305 ft 474 352 bt 145 329 n 561 299 tail 31 278 a 477 231 b1 415 164 roof 382 134 end 55 139 d 33 227",
        ),
    ],
    "truck": [
        (
            "t2",
            -1,
            -53,
            "f 378 351 b 285 339 ft 381 378 bt 285 362 nose 483 364 n 404 360 ff 540 352 a 409 257 b1 407 199 top 409 148 d 344 134 r 342 301 end 48 100 tail 47 256 u 164 308 v 135 305 w 108 302",
        ),
        (
            "td143",
            -1,
            0,
            "f 537 325 b 430 324 ft 537 341 bt 430 341 n 575 323 a 571 279 b1 568 249 top 561 232 d 476 231 r 476 301 end 45 250 tail 45 313 u 189 335 v 143 335 w 98 335",
        ),
        (
            "t3",
            1,
            -29,
            "f 225 300 b 302 297 ft 224 325 nose 135 307 ff 92 306 n 195 306 a 191 224 b1 184 178 top 191 137 d 262 125 r 263 261 end 587 137 tail 588 258 u 465 287 v 496 285 w 525 284",
        ),
    ],
    "logs": [
        (
            "m1",
            1,
            -33,
            "f 246 255 b 447 243 g 489 236 ft 247 298 bt 450 271 nose 106 233 n 186 274 ff 62 253 a 184 153 b1 186 102 top 196 76 q 81 86 r 286 196 tail 542 183",
        ),
        (
            "m5",
            1,
            -4,
            "f 130 288 b 405 274 g 482 269 ft 129 319 bt 406 305 n 53 288 a 52 210 b1 61 160 top 71 151 d 142 150 tail 561 214",
        ),
        (
            "mt1",
            1,
            -13,
            "f 169 226 b 270 220 g 302 219 ft 168 242 bt 270 235 n 132 220 a 128 185 b1 131 151 top 137 144 d 188 144 r 203 201 tail 332 192",
        ),
    ],
    "cart": [
        (
            "c4",
            -1,
            -27,
            "f 108 282 b 13 245 ft 107 328 bt 13 281 a 211 222 d 26 202 nose 514 199 head 485 103 hip 278 157 st 386 148 foot 435 397",
        ),
        (
            "c8",
            -1,
            9,
            "f 325 276 b 174 279 ft 324 303 bt 173 310 a 324 205 d 125 201 nose 515 180 head 488 110 hip 389 135 st 464 141 heel 410 290",
        ),
    ],
}


def cam(p, xyz, lr):
    yaw, elev, roll, dist, f, u, v = p
    X, Y, Z = xyz.T
    q = X * np.cos(yaw) + Y * np.sin(yaw)
    x = lr * (-X * np.sin(yaw) + Y * np.cos(yaw))
    y = np.sin(elev) * q - np.cos(elev) * Z
    c, s = np.cos(roll), np.sin(roll)
    return np.column_stack((x * c - y * s, y * c + x * s)) * (
        f / (dist - np.cos(elev) * q - np.sin(elev) * Z)
    )[:, None] + [u, v]


def fit(name, item):
    fid, lr, yaw, txt = item
    wb, pts = points(name)
    bits = txt.split()
    tags = bits[::3]
    marks = V([[float(x), float(y)] for x, y in zip(bits[1::3], bits[2::3])])
    xyz = V([pts[k] for k in tags])
    scale = wb if name != "truck" else 11
    d = 3.6 * scale
    prior = 1200 if name in ("truck", "logs") else 795
    # Side-on profiles show little foreshortening. Use a weak directional prior
    # to resolve bilateral ambiguity when both tire faces are almost circular.
    sector = {
        "mt1": (-28, 2),
        "p1": (-3, 3),
        "c8": (6, 1.2),
        "es": (-12, 2),
        "td143": (3, 3),
        "sd99": (-4, 3),
        "m5": (-5, 2),
        "ls": (-3, 3),
        "gw142": (18, 3),
    }
    initial, spread = sector.get(fid, (yaw, 28))

    def diff(p):
        return np.r_[
            ((cam(p, xyz, lr) - marks) * V([2.25 if k in ["f", "b"] else 1 for k in tags])[:, None]).ravel(),
            p[2] * 60,
            (p[4] - prior) / 247,
            (np.rad2deg(p[0]) - initial) * 5 / spread,
        ]

    sol = least_squares(
        diff,
        [np.radians(yaw), 0.126, 0, d, prior, 300, 285],
        bounds=(
            [-1.53, -0.34, -0.27, scale * 0.88, 255, -1200, -1200],
            [1.53, 0.91, 0.27, scale * 25, 4500, 1800, 1500],
        ),
        loss="soft_l1",
        f_scale=6,
    )
    err = np.linalg.norm(cam(sol.x, xyz, lr) - marks, axis=1)
    return dict(
        file=fid,
        lr=lr,
        parameters=sol.x.tolist(),
        median_px=round(float(np.median(err)), 2),
        landmarks=dict(zip(tags, marks.tolist())),
    )


def outline(obj, cal, W, H):
    masks = [Image.new("L", (W, H)) for _ in range(3)]
    draw = [ImageDraw.Draw(im) for im in masks]
    for node, kind, xyz, faces in obj:
        xy = cam(cal["parameters"], xyz, cal["lr"]) * W / 600
        flags = [0]
        if node.startswith("wheel") and xyz[:, 0].mean() > 0:
            flags.append(1)
        if kind == "glass":
            flags.append(2)
        for k in flags:
            ts = xy[faces]
            if k == 2:
                a, b, c = ts.transpose(1, 0, 2)
                cross = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
                ts = ts[cross * cal["lr"] < 0]
            for p in np.rint(ts).astype(int).reshape(-1, 6).tolist():
                draw[k].polygon(p, 255)
    return masks


def drawmatch(name, dest):
    obj = load(name)
    res = []
    ims = []
    for item in sets[name]:
        cal = fit(name, item)
        res.append(cal)
        fid = cal["file"]
        im = get(fid)
        W = 1200
        H = im.height * 2
        im = im.resize((W, H)).convert("RGBA")
        im = Image.alpha_composite(im, Image.new("RGBA", im.size, (4, 16, 27, 48)))
        for mask, rgb in zip(outline(obj, cal, W, H), [(42, 255, 215), (255, 185, 43), (146, 208, 255)]):
            edge = V(mask.filter(ImageFilter.MaxFilter(5))) - V(mask.filter(ImageFilter.MinFilter(3)))
            im.paste(rgb, (0, 0, W, H), Image.fromarray(edge))
        d = ImageDraw.Draw(im)
        for x, y in cal["landmarks"].values():
            d.ellipse((2 * x - 4, 2 * y - 4, 2 * x + 4, 2 * y + 4), "#fff2a3", outline="black")
        cr = (
            json.loads(Path("study/" + fid + ".json").read_text())
            if "-" not in fid
            else next(
                i for i in json.loads(Path("refs/credits.json").read_text()) if i["file"] == fid + ".jpg"
            )
        )
        ims.append((im, cr, cal))
    output = Image.new("RGB", (1200, sum(im.height + 92 for im, _, _ in ims)), "#111b23")
    d = ImageDraw.Draw(output)
    y = 0
    font = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", n)
    for im, cr, c in ims:
        output.paste(im, (0, y))
        y += im.height
        d.text(
            (24, y + 10),
            f"{name.upper()}   /   {c['file']}     •     yaw {math.degrees(c['parameters'][0]):+.1f}°     •     f {c['parameters'][4]:.0f} px     •     median {c['median_px']:.1f} px at 600 px width",
            font=font(23),
            fill="#80f5dc",
        )
        d.text(
            (24, y + 48),
            f"Photo © {cr['author'][:58]}   /   {cr['license']}   /   Commons   •   mesh overlay   •   see CREDITS.md",
            font=font(19),
            fill="#e5e9ea",
        )
        y += 92
    output.save(dest / ("match_" + name + ".jpg"), quality=93)
    return res


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    dest.mkdir(exist_ok=True, parents=True)
    data = {}
    for k in sets:
        data[k] = drawmatch(k, dest)
        print(
            k,
            [
                (
                    f["file"],
                    round(math.degrees(f["parameters"][0])),
                    round(f["parameters"][4]),
                    f["median_px"],
                )
                for f in data[k]
            ],
            flush=True,
        )
    (dest / "cameras.json").write_text(json.dumps(data, indent=2))
