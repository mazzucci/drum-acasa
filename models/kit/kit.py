"""Build all parts at their placement origins. Run after atlas.py."""

from mesh import (
    A,
    beam,
    box,
    cos,
    face,
    lathe,
    loft,
    outline,
    pi,
    rand,
    rng,
    save,
    sin,
    start,
    tint,
    tube,
)


def strip(a, b, z, k, offset=0, drop=0):
    # pressed W section, including back skin and safety returns
    profile = [
        (-0.042, -0.158),
        (-0.012, -0.154),
        (0.034, -0.112),
        (0.036, -0.079),
        (-0.037, -0.014),
        (-0.037, 0.014),
        (0.036, 0.079),
        (0.034, 0.112),
        (-0.012, 0.154),
        (-0.042, 0.158),
    ]
    for back in [0, 0.006]:
        for (x, u), (y, v) in zip(profile, profile[1:]):
            p = [
                (x - back, a, z + u),
                (x - back + offset, b, z + u + drop),
                (y - back + offset, b, z + v + drop),
                (y - back, a, z + v),
            ]
            uv = [
                (0, 0.5 + u / 0.316),
                (1, 0.5 + u / 0.316),
                (1, 0.5 + v / 0.316),
                (0, 0.5 + v / 0.316),
            ]
            face(p, k, 0.77 if back else 1, uv, (-1 if back else 1, 0, 0))
    for x, h in [profile[0], profile[-1]]:
        face(
            [
                (x, a, z + h),
                (x + offset, b, z + h + drop),
                (x + offset - 0.006, b, z + h + drop),
                (x - 0.006, a, z + h),
            ],
            k,
            out=(0, 0, h),
        )
    for s, dx, dz, direction in [(a, 0, 0, -1), (b, offset, drop, 1)]:
        for (x, u), (y, v) in zip(profile, profile[1:]):
            face(
                [
                    (x + dx, s, z + u + dz),
                    (y + dx, s, z + v + dz),
                    (y + dx - 0.006, s, z + v + dz),
                    (x + dx - 0.006, s, z + u + dz),
                ],
                k,
                out=(0, direction, 0),
            )


def bolt(x, y, z, r=0.015):
    tube((x, y, z), (x + 0.013, y, z), r, "zinc", "988878", 6, 0.82, False, False)
    # close the visible end
    face(
        [(x + 0.013, y + r * 0.82 * cos(i * pi / 3), z + r * 0.82 * sin(i * pi / 3)) for i in range(6)],
        "zinc",
        0.89,
        out=(1, 0, 0),
    )


def guard(paint=False, bridge=False):
    z = 0.62 if bridge else 0.56
    spans = [(0, 2, "yellow"), (2, 4, "black")] if paint else [(0, 4, "zinc")]
    for a, b, k in spans:
        strip(a, b, z, k)
        if paint:
            box(-0.337, (a + b) / 2, z + 0.059, 0.014, b - a, 0.126, k, 0.81)
        for y in (a + 0.045, a + 0.115):
            for h in (-0.093, 0.093):
                tube(
                    (0.034, y, z + h),
                    (0.038, y, z + h),
                    0.021,
                    "paint",
                    "925d38" if paint else "878981",
                    8,
                )
                bolt(0.038, y, z + h, 0.014)
    for i in range(4 if paint or bridge else 2):
        y = (i + 0.5) * (1 if paint or bridge else 2)
        k = ("yellow" if y < 2 else "black") if paint else "zinc"
        for x in (-0.115, -0.217):
            box(x, y, z * 0.51, 0.014, 0.106, z * 1.02, k, 0.81, fade=[0.57, 1])
        box(-0.166, y, z * 0.51, 0.092, 0.013, z * 1.02, k, 0.72)
        box(-0.188 if paint else -0.082, y, z, 0.287 if paint else 0.076, 0.098, 0.143, k, 0.89)
        box(-0.167, y, 0.013, 0.218, 0.19, 0.026, "zinc", 0.79, 0.012)
        for j in [-1, 1]:
            tube((-0.089, y + j * 0.065, 0.025), (-0.089, y + j * 0.065, 0.047), 0.016, "zinc", 0.62, 6)
        bolt(-0.037, y, z, 0.019)
        if bridge:
            box(-0.423, y, 0.55, 0.066, 0.066, 1.1, "zinc", 1, 0.006)
            box(-0.423, y, 0.018, 0.152, 0.15, 0.036, "zinc", 0.82)
    if bridge:
        for h, r in [(0.79, 0.022), (1.094, 0.036)]:
            tube((-0.423, 0, h), (-0.423, 4, h), r, "zinc", 1, 10)


start("rail_yellow")
guard(True)
start("rail_steel")
guard()
start("rail_end")
strip(0, 0.28, 0.56, "zinc")
strip(0.28, 2.25, 0.56, "zinc", -0.32, -0.391)
for y, x, h in [(0.17, -0.114, 0.55), (1.58, -0.328, 0.286), (2.164, -0.42, 0.181)]:
    box(x, y, h / 2, 0.12, 0.095, h, "zinc", 0.75, 0.012, fade=[0.66, 1])
    box(x + 0.02, y, h, 0.12, 0.113, 0.11, "zinc")
    for dh in [-0.092, 0.092]:
        bolt(x + 0.15, y, h + dh)
for y in [0.04, 0.12]:
    for z in [0.47, 0.65]:
        bolt(0.036, y, z)


# Masonry: ring-cut coping slabs and chipped, proud individual fieldstones.
def slab(a, b, z, h, w, k, c, damage=0, x=0):
    y = (b + a) / 2
    q = outline(w / 2, (b - a) / 2, min(0.038, (b - a) / 6))
    rings = []
    for dz, inset in [(0, 0.94), (0.019, 1), (h - 0.014, 0.99), (h, 0.925)]:
        rings.append(
            [
                (
                    x + i * inset + rand(-1, 1) * damage * 0.5,
                    y + j * inset,
                    z + dz + rand(-1, 1) * damage * 0.6,
                )
                for i, j in q
            ]
        )
    loft(rings, k, c, fade=[0.71, 0.9, 1, 1])


def pier(a, b, h, w, broken=False):
    # core with rubble set in front and limestone coping
    box(
        -0.018,
        (a + b) * 0.5,
        (h - 0.074) / 2,
        w - 0.02,
        b - a,
        h - 0.074,
        "stone",
        0.88,
        0.018,
        fade=[0.64, 1],
    )
    for row in range(2):
        ys = (
            [a, a + (b - a) * rand(0.28, 0.69), b]
            if not broken or row == 0
            else [a, a + (b - a) * 0.61]
        )
        for l, r in zip(ys, ys[1:]):
            depth = w * 0.5
            y = (l + r) / 2
            sec = outline((r - l) * 0.5 - 0.006, (h - 0.09) / 4, rand(0.028, 0.063))
            ring = [(j + rand(-0.024, 0.024), d + rand(-0.032, 0.032)) for j, d in sec]
            cp = [
                [
                    (xx + rand(-0.009, 0.009), y + u * f, (row + 0.5) * (h - 0.081) / 2 + v * f)
                    for u, v in ring
                ]
                for xx, f in [(depth - 0.065, 1), (depth, 0.9), (depth + 0.024, 0.73)]
            ]
            loft(cp, "cast", rand(0.65, 0.91), fade=[0.67, 0.87, 1])
    if not broken:
        slab(a, b, h - 0.086, 0.086, w + 0.04, "cast", 0.86, 0.017)
    else:
        slab(a, a + (b - a) * 0.63, h - 0.09, 0.078, w - 0.025, "cast", 0.78, 0.02)


def parapet(broken):
    for i in range(2):
        a = 2 * i
        end = a + 0.69
        pier(a, end, 0.59 if i == 0 else (0.46 if broken else 0.56), 0.51, broken and i == 1)
        h = 0.295 if not broken else (0.245 if i == 0 else 0.188)
        box(0, (end + a + 2) / 2, h / 2, 0.385, a + 2 - end, h, "stone", 0.94, 0.014, fade=[0.62, 1])
        mid = end + rand(0.51, 0.77)
        for l, r in [(end, mid), (mid, a + 2)]:
            if broken and l == mid and i == 0:
                continue
            slab(l, r, h - 0.012, 0.068, 0.411, "cast", 0.82, 0.012)
        if broken:
            for j in range(3):
                y = end + 0.23 + j * 0.33
                if y < mid or i:
                    continue
                beam(
                    (0.05, y, h - 0.028),
                    (0.072, y + 0.027, h + rand(0.04, 0.096)),
                    0.206,
                    rand(0.17, 0.29),
                    "stone",
                    0.83,
                    0.045,
                    top=0.62,
                )


start("parapet_stone")
parapet(False)
start("parapet_stone_b")
parapet(True)
start("parapet_blocks")
for i in range(4):
    y = i + 0.5
    h = rand(0.425, 0.5)
    beam(
        (0, y, 0),
        (rand(-0.02, 0.02), y + rand(-0.023, 0.023), h - 0.065),
        0.34,
        0.379,
        "white",
        rand(0.78, 0.95),
        0.039,
        [0.48, 1],
        top=0.91,
    )
    slab(y - 0.178, y + 0.178, h - 0.074, 0.079, 0.321, "white", 0.82, 0.007)


def whitepost(y, h, w, l):
    dx = rand(-0.018, 0.018)
    dy = rand(-0.013, 0.013)
    q = outline(w / 2, l / 2, 0.011)
    loft(
        [
            [(x * f + dx * t, y + s * f + dy * t, h * t) for x, s in q]
            for t, f in [(0, 1), (0.17, 1), (0.986, 0.97), (1, 0.86)]
        ],
        "white",
        rand(0.89, 1),
        fade=[0.51, 0.86, 1, 0.94],
    )


start("posts_white")
for i in range(4):
    whitepost(i + 0.5, rand(0.805, 0.884), 0.115, 0.106)
start("barrier_concrete")
for y in [0.5, 1.5, 2.5, 3.5]:
    whitepost(y, 0.67, 0.196, 0.225)
beam((-0.088, 0, 0.26), (-0.088, 4, 0.26), 0.139, 0.191, "white", 0.89, 0.019)


def wall(H):
    h = H - 0.132
    # One uninterrupted tile on the battered face. UV boundaries meet on the repeat.
    for x, y in [(0, -0.105), (-0.48, -0.48)]:
        face(
            [(x, 0, 0), (x, 4, 0), (y, 4, h), (y, 0, h)],
            "wall",
            1,
            [(0, 0), (1, 0), (1, h / 2.368), (0, h / 2.368)],
            (1 if not x else -1, 0, 0),
        )
    for s in [0, 4]:
        face([(0, s, 0), (-0.48, s, 0), (-0.48, s, h), (-0.105, s, h)], "wall", out=(0, s - 2, 0))
    face([(0, 0, 0), (-0.48, 0, 0), (-0.48, 4, 0), (0, 4, 0)], "cast", out=(0, 0, -1))
    face([(-0.105, 0, h), (-0.48, 0, h), (-0.48, 4, h), (-0.105, 4, h)], "cast", out=(0, 0, 1))
    for i in range(4):
        slab(i, i + 1, h, 0.132, 0.495, "cast", rand(0.77, 0.93), x=-0.285)
    for y in [0.67, 2.67]:
        z = 0.346
        x = -0.105 * z / h
        tube((x - 0.02, y, z), (x + 0.017, y, z), 0.06, "cast", 0.61, 10)
        tube((x + 0.017, y, z), (x + 0.019, y, z), 0.045, "black", 0.23, 10)


start("retaining_wall")
wall(2.5)
start("retaining_wall_low")
wall(1.2)
start("bridge_rail_yellow")
for j, k in enumerate(["yellow", "black"]):
    a = 1.5 * j
    for h in (0.158, 1.052):
        tube((0, a, h), (0, a + 1.5, h), 0.032, k, 1, 10)
    for i in range(11):
        y = a + (i + 0.5) * 1.5 / 11
        if i == 0:
            box(0, y, 0.52, 0.054, 0.05, 1.04, k, 0.93, 0.004, fade=[0.61, 1])
            box(0, y, 0.016, 0.138, 0.129, 0.032, "zinc", 0.61)
        else:
            tube((0, y, 0.16), (0, y, 1.05), 0.0137, k, rand(0.89, 1), 6, cap=False)
start("bridge_rail_steel")
guard(bridge=True)
start("curb_concrete")
for i in range(8):
    beam(
        (0, i * 0.5 + 0.002, 0.104),
        (0, (i + 1) * 0.5 - 0.002, 0.104),
        0.233,
        0.208,
        "cast",
        rand(0.93, 1),
        0.018,
    )

# Village boundaries
oak = "ce9969"
walnut = "996446"
iron = "464446"


def footing(h):
    beam((-0.023, 0, h / 2), (-0.023, 3, h / 2), 0.178, h, "cast", 0.9, 0.012)


def spine(k, c, levels, depth=-0.055):
    for h in levels:
        box(depth, 1.5, h, 0.049, 3, 0.062, k, c)


for dark in [False, True]:
    start("fence_wood_brown" if dark else "fence_wood_pickets")
    count = 32 if dark else 26
    col = "935d41" if dark else "fff9eb"
    if dark:
        footing(0.247)
    for y in (0.069, 1.569):
        box(
            -0.121,
            y,
            0.718 if dark else 0.59,
            0.117,
            0.115,
            1.436 if dark else 1.18,
            "wood",
            col,
            0.009,
        )
    spine("wood", col, [0.436, 1.228] if dark else [0.272, 0.94])
    for i in range(count):
        y = (i + 0.5) * 3 / count
        h = rand(1.52, 1.545) if dark else 1.18 + rand(-0.056, 0.06) + 0.044 * sin(5 * y)
        lean = rand(-0.006, 0.006) if dark else rand(-0.033, 0.033)
        w = 3 / count * (0.932 if dark else rand(0.64, 0.77))
        beam(
            (0, y, 0.248 if dark else 0.049),
            (rand(-0.014, 0.018), y + lean, h),
            0.033,
            w,
            "wood",
            tint(col) * rand(0.78, 1),
            0.005,
            [0.57, 1],
        )
        for z in [0.436, 1.228] if dark else [0.272, 0.94]:
            if not dark or z > 1:
                face(
                    [
                        (0.027, y + lean * z / h + u, z + v)
                        for u, v in [(-0.005, 0), (0, -0.006), (0.005, 0), (0, 0.006)]
                    ],
                    "black",
                    out=(1, 0, 0),
                )
start("fence_wood_rails")
for i in (0, 1):
    y = 0.092 + i * 1.5
    tube(
        (-0.086, y, 0),
        (-0.074, y + 0.051, 1.13 + i * 0.081),
        0.076,
        "wood",
        walnut,
        8,
        0.77,
        fade=[0.61, 1],
    )
for i in range(3):
    h = 0.242 + i * 0.33
    beam((0, 0, h), (0.012, 1.49, h + 0.026), 0.063, 0.096, "wood", walnut, 0.009)
    beam((0.012, 1.49, h + 0.026), (0, 3, h), 0.063, 0.096, "wood", walnut, 0.009)
    for y in [0.12, 1.61]:
        bolt(0.041, y, h + 0.018, 0.012)
for green in (False, True):
    start("fence_metal_green" if green else "fence_metal_red")
    c = "528364" if green else "a14035"
    footing(0.185)
    for y in (0.065, 1.565):
        box(-0.068, y, 0.826, 0.098, 0.098, 1.652, "paint", c, 0.009)
        box(-0.068, y, 1.658, 0.121, 0.121, 0.031, "paint", c, 0.009)
    spine("paint", c, [0.32, 1.36])
    if green:
        for i in range(25):
            y = 0.06 + i * 0.12
            beam(
                (0, y, 0.197),
                (0, y, 1.542),
                0.036,
                0.119,
                "paint",
                tint(c) * rand(0.86, 1),
                0.01,
                [0.72, 1],
            )
    else:
        for i in range(24):
            y = 0.0625 + i * 0.125
            h = 1.486 + 0.115 * sin((y - 0.0625) * pi / 1.5) ** 2
            box(0, y, (h + 0.195) / 2, 0.028, 0.028, h - 0.195, "paint", c)
            beam((0, y, h), (0, y, h + 0.072), 0.052, 0.052, "paint", c, top=0.09)
        spine("paint", c, [0.476, 1.205], 0.006)
start("fence_wire")
for i in range(2):
    y = 0.071 + i * 1.5
    tube(
        (0, y, 0), (0.02, y + 0.028, 1.195 - i * 0.085), 0.054, "wood", "c4ac90", 8, 0.68, fade=[0.5, 1]
    )
for z in (0.248, 0.526, 0.811, 1.012):
    for j in range(2):
        a = (0.056, j * 1.5, z)
        m = (0.056, j * 1.5 + 0.806, z - rand(0.024, 0.063))
        b = (0.056, j * 1.5 + 1.5, z)
        for u, v in [(a, m), (m, b)]:
            tube(u, v, 0.0052, "zinc", 0.7, 5, cap=False)
start("fence_concrete_columns")
for y in (0.154, 1.654):
    for j in range(6):
        box(0, y, 0.125 + 0.25 * j, 0.28, 0.27, 0.25, "cast", rand(0.72, 1), 0.012, cap=False)
        if j in [1, 4]:
            box(0.143, y, 0.125 + 0.25 * j, 0.018, 0.154, 0.198, "white", 0.94, 0.008)
    slab(y - 0.154, y + 0.154, 1.49, 0.081, 0.34, "white", 0.96)
    beam((0, y, 1.57), (0, y, 1.628), 0.33, 0.302, "white", 0.93, top=0.36)
for j in range(2):
    for i in range(8):
        a = j * 1.5 + i * 1.5 / 8
        b = a + 1.5 / 8
        heights = [0.51 - 0.172 * sin((s - 0.154) * pi / 1.5) ** 2 for s in (a, b)]
        for top in [False, True]:
            rings = []
            for s, h in zip((a, b), heights):
                w = 0.115 if top else 0.094
                rings.append(
                    [
                        (x, s, z)
                        for x, z in [
                            (-w, h if top else 0),
                            (w, h if top else 0),
                            (w, h + 0.056 if top else h),
                            (-w, h + 0.056 if top else h),
                        ]
                    ]
                )
            loft(rings, "white" if top else "stone")
spine("paint", iron, [0.626, 1.358], 0)
for i in range(30):
    y = 0.05 + i * 0.1
    if abs(y % 1.5 - 0.154) < 0.113:
        continue
    box(0, y, 0.897, 0.026, 0.026, 1.111, "paint", iron)
    beam((0, y, 1.452), (0, y, 1.53), 0.042, 0.042, "paint", iron, top=0.085)


# Line hardware
def arm(H):
    box(0, 0, H - 0.598, 1.94, 0.091, 0.095, "zinc", 0.64, 0.009)
    for j in [-1, 1]:
        beam((0, 0, H - 1.03), (j * 0.72, 0, H - 0.617), 0.044, 0.045, "zinc", 0.72)
    for x, z in [(-0.839, H - 0.55), (0.839, H - 0.55), (0, H - 0.158)]:
        tube((x, 0, z), (x, 0, z + 0.153), 0.024, "zinc", 0.51, 6)
        lathe(
            x,
            0,
            [
                (z + 0.048, 0.036),
                (z + 0.055, 0.065),
                (z + 0.083, 0.04),
                (z + 0.09, 0.062),
                (z + 0.122, 0.039),
                (z + 0.144, 0.042),
                (z + 0.158, 0.028),
            ],
            "paint",
            "574637",
            8,
        )
    for z in [H - 0.992, H - 0.587]:
        box(0, 0, z, 0.243, 0.227, 0.043, "zinc", 0.58)


start("pole_concrete")


def width(z):
    return 0.412 - z * 0.024


def dep(z):
    return 0.27 - z * 0.011


# Tapered side stiles and transverse webs form actual through holes.
for s in [-1, 1]:
    rings = []
    for z in [0, 0.52, 8.842]:
        t = width(z)
        rings.append([(x, s * t * 0.36 + y, z) for x, y in outline(dep(z) / 2, t * 0.14, 0.013)])
    loft(rings, "white", 0.88, fade=[0.59, 0.94, 1])
for i in range(14):
    a = i * 0.612
    b = a + 0.126 if i < 13 else 8.842
    loft(
        [
            [(x, y, z) for x, y in outline(dep(z) * 0.486, width(z) * f, 0.009)]
            for z, f in [(a, 0.225), (a + 0.024, 0.235), (b - 0.024, 0.235), (b, 0.225)]
        ],
        "white",
        0.88,
    )
arm(9)
start("pole_wood")
lathe(
    0,
    0,
    [(0, 0.165), (0.385, 0.154), (2.4, 0.139), (4.51, 0.122), (6.3, 0.104), (7.842, 0.092)],
    "wood",
    "b39374",
    12,
)
for h in [0.08, 0.31]:
    lathe(0, 0, [(h, 0.167), (h + 0.052, 0.167)], "black", 0.86)
arm(8)
start("lattice_pylon")
levels = [
    (0, 1.99),
    (3.9, 1.696),
    (7.6, 1.42),
    (10.9, 1.17),
    (13.9, 0.962),
    (16.6, 0.75),
    (19, 0.592),
    (21.25, 0.508),
    (23.55, 0.432),
    (25.9, 0.32),
    (28, 0.142),
]


def strut(a, b, w=0.062, c=1):
    tube(a, b, w, "zinc", c, 3, cap=False, smooth=False)


for s, t in [(1, 1), (-1, 1), (-1, -1), (1, -1)]:
    box(1.99 * s, 1.99 * t, 0.213, 0.551, 0.55, 0.426, "cast", 0.86, 0.035)
    for i, ((z, r), (h, u)) in enumerate(zip(levels, levels[1:])):
        a = (s * r, t * r, z)
        b = (s * u, t * u, h)
        d = (-t * u, s * u, h)
        e = (-t * r, s * r, z)
        strut(a, b, 0.102 if i < 6 else 0.074)
        strut(a, d, 0.052)
        strut(e, b, 0.05, 0.9)
        if i % 2 == 0:
            strut(b, d, 0.052)
for i, z in enumerate([18.94, 22.19, 25.37]):
    for s in [-1, 1]:
        x = (3.32 if i != 1 else 3.98) * s
        for t in [1, -1]:
            strut((0, t * 0.49, z), (x, 0, z), 0.077)
            strut((0, t * 0.45, z + 1.45), (x, 0, z), 0.067)
        strut((x * 0.54, 0, z), (x * 0.54, 0, z + 0.68), 0.05)
        strut((x, 0, z), (x - 0.46 * s, 0, z - 0.91), 0.108, 0.41)
        strut((x - 0.46 * s, 0, z - 0.91), (x - 0.92 * s, 0, z), 0.108, 0.41)


def plate(k, w, h, z, shape="rect", mirror=False):
    if shape == "disc":
        q = [(0.5 * cos(i * pi / 20), 0.5 * sin(i * pi / 20)) for i in range(40)]
    elif shape == "triangle":
        q = [
            (-0.497, -0.446),
            (-0.476, -0.499),
            (0.476, -0.499),
            (0.497, -0.446),
            (0.028, 0.481),
            (0, 0.5),
            (-0.028, 0.481),
        ]
    else:
        q = [(x / w, y / h) for x, y in outline(w / 2, h / 2, 0.014)]
    p = [(0.071, y * w, z + v * h) for y, v in q]
    b = [(0.042, y * w, z + v * h) for y, v in q]
    face(p, k, 1, [(0.5 + (-y if mirror else y), 0.5 + v) for y, v in q], (1, 0, 0))
    face(b, "zinc", 0.95, out=(-1, 0, 0))
    for j in range(len(q)):
        face([b[j - 1], b[j], p[j], p[j - 1]], "zinc", 0.88, out=(0, q[j][0], q[j][1]))
    for t in [-1, 1]:
        zz = z + h * t * 0.246
        box(0.031, 0, zz, 0.021, w * (0.199 if shape == "triangle" else 0.78), 0.046, "zinc", 0.92)
        box(-0.012, 0, zz, 0.058, 0.093, 0.034, "zinc", 0.77, 0.006)
        for y in [-0.057, 0.057]:
            tube((0.02, y, zz), (0.004, y, zz), 0.011, "zinc", 0.64, 5)


for name, k in [
    ("chevron_right", "chev"),
    ("chevron_left", "chev"),
    ("curve", "curve"),
    ("speed_40", "40"),
    ("speed_50", "50"),
    ("no_overtaking", "pass"),
    ("end", "end"),
    ("village", "village"),
    ("bus_stop", "bus"),
]:
    start("sign_" + name if k != "bus" else "bus_stop")
    w, h, z = {
        "chev": (0.661, 0.661, 1.71),
        "curve": (0.91, 0.79, 1.965),
        "village": (1.8, 0.5, 1.895),
        "bus": (0.58, 0.698, 2.32),
    }.get(k, (0.703, 0.703, 1.962))
    plate(
        k,
        w,
        h,
        z,
        "disc" if k in ("40", "50", "pass", "end") else "triangle" if k == "curve" else "rect",
        name == "chevron_left",
    )
    for y in [-0.61, 0.61] if k == "village" else [0]:
        tube((0, y, 0), (0, y, z + h * 0.381), 0.033, "zinc", 0.96, 12, fade=[0.58, 1])
        tube((0, y, 0), (0, y, 0.222), 0.035, "black", 0.98, 10)
        if k == "village":
            for v in [-0.121, 0.121]:
                box(0, y, z + v, 0.081, 0.095, 0.032, "zinc", 0.84)
    if name == "chevron_left":
        # The lower counter-facing plate at km 11.52 shows its grey back to the road.
        box(-0.052, 0, 1.052, 0.026, 0.602, 0.612, "zinc", 0.92, 0.008)
        for z0 in [0.88, 1.229]:
            box(-0.027, 0, z0, 0.027, 0.52, 0.032, "zinc", 0.82)
        face(
            [(-0.066, y, z0) for y, z0 in [(-0.3, 0.748), (0.3, 0.748), (0.3, 1.356), (-0.3, 1.356)]],
            "chev",
            1,
            [(1, 0), (0, 0), (0, 1), (1, 1)],
            (-1, 0, 0),
        )
    if k == "bus":
        box(0.04, 0, 1.391, 0.116, 0.428, 0.553, "paint", "30569a", 0.018)
        box(0.101, 0, 1.391, 0.012, 0.385, 0.502, "white", 1)
        box(0.121, 0, 1.654, 0.105, 0.444, 0.028, "zinc")
        for y in (-0.181, 0.181):
            for z in [1.154, 1.625]:
                bolt(0.107, y, z, 0.006)
start("km_stone")
q = outline(0.127, 0.213, 0.038)
for a, b, k, c in [(0, 0.095, "paint", "b23a26"), (0.095, 0.599, "white", 1)]:
    loft([[(x, y, z) for x, y in q] for z in [a, b]], k, c, fade=[0.74, 1])
rings = []
for j in range(11):
    angle = j * 1.49 / 10
    rings.append(
        [(x * (1 - 0.23 * sin(angle)), y * cos(angle), 0.599 + 0.155 * sin(angle)) for x, y in q]
    )
loft(rings, "paint", "d63622")
start("bench_shelter")
# Four footings, braced timber frame, three-board seat and pitched shingle roof
for x in (-0.723, 0.618):
    for y in (0.286, 2.714):
        box(x, y, 0.102, 0.232, 0.232, 0.204, "cast", 0.91, 0.019)
        box(x, y, 1.098, 0.135, 0.135, 1.907, "wood", oak, 0.012, fade=[0.64, 1])
        s = 1 if y < 1 else -1
        beam((x, y, 1.58), (x, y + s * 0.496, 2.029), 0.082, 0.091, "wood", oak)
    box(x, 1.5, 2.027, 0.16, 2.714, 0.153, "wood", walnut)
    for s in (1, -1):
        beam((x, 1.5, 2.812), (x, 1.5 + 1.46 * s, 2.04), 0.134, 0.127, "wood", oak)
    box(x, 1.5, 2.408, 0.124, 0.129, 0.719, "wood", oak)
for y in [0.281, 2.719, 1.5]:
    z = 2.801 if y == 1.5 else 2.067
    box(-0.055, y, z, 1.985, 0.117, 0.123, "wood", walnut)
for y in [0.332, 2.668]:
    for z in [0.55, 0.79, 1.047]:
        box(-0.037, y, z, 1.329, 0.058, 0.182, "wood", oak)
for j in range(9):
    box(-0.74, 1.5, 0.42 + 0.174 * j, 0.056, 2.32, 0.173, "wood", tint(oak) * rand(0.81, 1))
for y in [0.557, 2.443]:
    box(-0.292, y, 0.22, 0.347, 0.131, 0.44, "wood", walnut, 0.012)
    beam((-0.47, y, 0.372), (-0.592, y, 1.163), 0.072, 0.085, "wood", walnut)
for j in range(3):
    box(-0.133 - 0.16 * j, 1.5, 0.474, 0.15, 2.23, 0.078, "wood", oak, 0.009)
    box(-0.499 - j * 0.031, 1.5, 0.724 + j * 0.171, 0.06, 2.23, 0.159, "wood", oak, 0.009)
for s in [-1, 1]:
    p = [
        (-1.06, 1.5, 2.954),
        (1.06, 1.5, 2.954),
        (1.06, 1.5 + 1.5 * s, 2.157),
        (-1.06, 1.5 + 1.5 * s, 2.157),
    ]
    face(p, "roof", 1, [(0, 1), (1, 1), (1, 0), (0, 0)], (0, s, 1))
    b = [(x, y, z - 0.088) for x, y, z in p]
    face(b, "wood", walnut, out=(0, -s, -1))
    for i in range(4):
        face(
            [p[i - 1], p[i], b[i], b[i - 1]],
            "wood",
            oak,
            out=[(-1, 0, 0), (0, -s, 0), (1, 0, 0), (0, s, 0)][i],
        )
    for j in range(1, 6):
        y = 1.5 + s * 0.244 * j
        box(-0.036, y, 2.823 - j * 0.129, 1.919, 0.064, 0.061, "wood", walnut)
tube((-1.067, 1.5, 2.937), (1.067, 1.5, 2.937), 0.071, "black", 1, 8)
start("haystack")
tube((0, 0, 0), (0.112, 0.051, 4.319), 0.079, "wood", oak, 10, 0.54)
profile = [
    (0, 1.018),
    (0.184, 1.301),
    (0.616, 1.404),
    (1.203, 1.398),
    (1.786, 1.25),
    (2.3, 1.019),
    (2.859, 0.72),
    (3.319, 0.402),
    (3.572, 0.242),
    (3.762, 0.094),
]
N = 22
rings = []
shifts = [rand(-0.08, 0.08) for i in range(N)]
for j, (z, r) in enumerate(profile):
    ring = []
    for i in range(N):
        a = i * 2 * pi / N + 0.044 * sin(z * 3 + i)
        b = r * (1 + shifts[i] + rand(-0.048, 0.048))
        ring.append(
            (
                b * cos(a) + 0.029 * z,
                b * sin(a) + 0.041 * sin(z * 2),
                z + (rand(-0.082, 0.082) if j else 0),
            )
        )
    rings.append(ring)


def hayuv(i, j):
    u = i % 11 / 11
    v = profile[j][0] / 3.762
    t = profile[j + 1][0] / 3.762
    return [(u, v), (u + 1 / 11, v), (u + 1 / 11, t), (u, t)]


loft(
    rings, "hay", 1, fade=[0.58, 0.82, 0.95, 0.91, 1, 0.94, 1, 0.92, 0.96, 0.84], smooth=True, uv=hayuv
)
# Tapered overlapping tufts break the silhouette without alpha cards.
for i in range(314):
    j = rng.randrange(1, 9)
    a = rand(0, 2 * pi)
    z, r = profile[j]
    b, h = profile[j - 1]
    radius = (r + h) * 0.5 + rand(-0.046, 0.123)
    along = A([cos(a), sin(a), 0])
    across = A([-sin(a), cos(a), 0])
    p = A([0.029 * z, 0.041 * sin(z * 2), z + rand(-0.112, 0.093)]) + along * (r - 0.046)
    m = p + along * (radius - r + 0.046) - [0, 0, (z - b) * 0.53]
    end = m + along * rand(0.014, 0.086) - [0, 0, rand(0.138, 0.352)]
    end[2] = max(0.012, end[2])
    w = rand(0.021, 0.098)
    q = [p, m - across * w, end, m + across * w]
    face(
        q,
        "hay",
        rand(0.77, 1),
        [(0.5, 1), (0.45, 0.71), (0.5, 0.38), (0.55, 0.71)],
        along,
        norm=[along] * 4,
    )
save()
