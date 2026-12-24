"""A shaded verge for the daylight photograph. Only the car is exported."""

import bpy, math, random


def verge(src):
    rng = random.Random(707)

    def material(name, col, path=None):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        tr = mat.node_tree
        bs = tr.nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value = (*col, 1)
        bs.inputs["Roughness"].default_value = 0.92
        if path:
            tex = tr.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(str(src / path))
            coord = tr.nodes.new("ShaderNodeTexCoord")
            mul = tr.nodes.new("ShaderNodeVectorMath")
            mul.operation = "SCALE"
            mul.inputs["Scale"].default_value = 0.277
            tr.links.new(coord.outputs["Object"], mul.inputs[0])
            tr.links.new(mul.outputs[0], tex.inputs[0])
            mix = tr.nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1
            mix.inputs[2].default_value = (*col, 1)
            tr.links.new(tex.outputs[0], mix.inputs[1])
            tr.links.new(mix.outputs[0], bs.inputs[0])
        return mat

    def geom(name, pts, faces, mats, indices=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(pts, [], faces)
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        for mat in mats:
            ob.data.materials.append(mat)
        if indices:
            me.polygons.foreach_set("material_index", indices)
        return ob

    def slab(name, x, w, y, l, z, m):
        geom(
            name,
            [(x + u * w / 2, y + v * l / 2, z) for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]],
            [(0, 1, 2, 3)],
            [m],
        )

    paint = material("weathered white", (2.85, 2.73, 2.54), "asphalt_02_diff.jpg")
    slab("edge", 1.745, 0.102, 0, 76, 0.0004, paint)
    for i in range(-5, 5):
        slab("centre", -1.59, 0.112, i * 6 + 0.23, 2.6, 0.0005, paint)

    def ht(x, y):
        return (
            0.002
            + 0.04 * math.sin(y * 0.8 + x) * min(1, abs(x - 2.3))
            + 0.12 * max(0, x - 2.85)
            + 0.008 * max(0, x - 5)
        )

    grass = material("meadow", (0.30, 0.57, 0.28), "aerial_grass_rock_diff.jpg")
    gravel = material("shoulder", (0.68, 0.65, 0.62), "gravel_floor_diff.jpg")
    for i in range(2):
        vs = []
        fs = []
        for j in range(400):
            y = 9 - j * 0.124
            for k in range(13):
                x = (
                    1.97 + 0.05 * k + rng.uniform(-0.037, 0.037)
                    if i == 0
                    else 2.445 + 0.86 * k + 0.08 * math.sin(y * 2) + rng.uniform(-0.13, 0.13)
                )
                vs.append((x, y, ht(x, y) - (0.008 if k == 0 else 0) if i == 0 else ht(x, y) + 0.018))
                if k and j:
                    b = len(vs) - 1
                    fs.extend([(b - 14, b - 1, b), (b, b - 13, b - 14)])
        geom("bank", vs, fs, [gravel if i == 0 else grass])
    blades = []
    fs = []
    idx = []
    for j in range(19800):
        x = 2.33 + 4.7 * rng.random() ** 1.65
        y = rng.uniform(-17, 6)
        if x < 2.55 + 0.09 * math.sin(1.8 * y) + 0.044 * math.cos(6 * y) and rng.random() < 0.97:
            continue
        z = ht(x, y) + 0.003
        tall = rng.uniform(0.047, 0.21) * min(1, (x - 2.3) * 2)
        ci = rng.choices(range(5), [3, 5, 4, 2, 1])[0]
        for i in range(4):
            a = rng.random() * 6.28
            h = tall * rng.uniform(0.69, 1.31)
            dx, dy = math.sin(a), math.cos(a)
            bx, by = x + 0.027 * dy, y - 0.027 * dx
            w = rng.uniform(0.003, 0.009)
            b = len(blades)
            blades.extend(
                [
                    (bx + w * dx, by + w * dy, z),
                    (bx - w * dx, by - w * dy, z),
                    (bx + h * (0.5 * dy + 0.24), by - h * 0.64 * dx, z + h),
                ]
            )
            fs.append((b, b + 1, b + 2))
            idx.append(ci)
    geom(
        "verge",
        blades,
        fs,
        [
            material("grass", c)
            for c in [
                (0.044, 0.087, 0.013),
                (0.103, 0.156, 0.022),
                (0.182, 0.201, 0.034),
                (0.295, 0.272, 0.075),
                (0.42, 0.364, 0.13),
            ]
        ],
        idx,
    )
    # A line of distant markers, made here to catch the same sun as the car.
    chalk = material("white concrete", (0.53, 0.507, 0.43))
    tar = material("tar", (0.025, 0.022, 0.019))
    red = material("cat eye", (0.53, 0.026, 0.008))

    def cube(loc, size, m):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        o = bpy.context.object
        o.dimensions = size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        mod = o.modifiers.new("rolled edges", "BEVEL")
        mod.width = 0.008
        mod.segments = 2
        o.data.materials.append(m)

    for y in [-10.2, -25.2, 4.8]:
        x = 2.7
        z = ht(x, y)
        cube((x, y, z + 0.36), (0.122, 0.109, 0.798), chalk)
        cube((x, y, z + 0.589), (0.127, 0.113, 0.17), tar)
        cube((x, y + 0.06, z + 0.589), (0.076, 0.01, 0.059), red)

    # Instanced field-edge trees add branches to the glass reflections as well
    # as breaking up the hard line between the HDR and the local verge.
    def plants(asset, positions):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(src / asset / (asset + ".gltf")))
        templates = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
        templates.sort(key=lambda o: o.name)
        for o in templates:
            o.hide_render = True
        for x, y, z, sc in positions:
            item = rng.choice(templates).copy()
            item.hide_render = False
            bpy.context.collection.objects.link(item)
            item.parent = None
            item.location = x, y, z
            item.rotation_euler = (0, 0, rng.random() * 6.28)
            item.scale = (sc, sc, sc * rng.uniform(0.89, 1.14))

    ps = []
    for i in range(24):
        x = rng.uniform(5.8, 10.3)
        y = 6 - i * 1.33
        ps.append((x, y, ht(x, y) - 0.1, rng.uniform(0.76, 1.93)))
    ps.extend(
        [
            (-10.2, 6, 0, 2.3),
            (-6.7, 1, 0, 2.1),
            (-6.1, -5, 0, 2.5),
            (-6.9, -12, 0, 2.6),
            (4.5, 6.1, 0, 3.6),
            (2.8, 8, 0, 2.2),
        ]
    )
    plants("island_tree_02", ps)
    plants(
        "shrub_03",
        [
            (x, y, ht(x, y), rng.uniform(0.73, 2.07))
            for x, y in [(rng.uniform(2.6, 5.1), rng.uniform(-17, 5)) for _ in range(420)]
        ],
    )
