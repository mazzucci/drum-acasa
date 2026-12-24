"""Driver-height plates for compare.jpg. The scenery here never enters the GLB."""

import random

random.seed(41)
P = Path(os.getenv("PH_SRC", "/mnt/data/projects/drive-lab/assets/src"))
for obj in props.values():
    obj.hide_render = True


def copy(ob, loc, rot=0, scale=1):
    obj = ob.copy()
    scene.collection.objects.link(obj)
    obj.hide_render = False
    obj.location = loc
    obj.rotation_mode = "XYZ"
    obj.rotation_euler[2] = rot
    obj.scale = (scale,) * 3
    return obj


def plane(x1, x2, z, img, span=4, tint=None):
    mesh = bpy.data.meshes.new(img)
    mesh.from_pydata([(x1, -61, z), (x2, -61, z), (x2, 61, z), (x1, 61, z)], [], [[0, 1, 2, 3]])
    o = bpy.data.objects.new(img, mesh)
    scene.collection.objects.link(o)
    uvs = mesh.uv_layers.new()
    for l in mesh.loops:
        v = mesh.vertices[l.vertex_index].co
        uvs.data[l.index].uv = (v.x / span, v.y / span)
    mat = bpy.data.materials.new(img)
    mat.use_nodes = True
    nt = mat.node_tree
    bs = nt.nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value = 0.88
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(P / (img + "_diff.jpg")), check_existing=True)
    a = tex.outputs[0]
    if tint:
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1
        mix.inputs[2].default_value = (*tint, 1)
        nt.links.new(a, mix.inputs[1])
        a = mix.outputs[0]
    nt.links.new(a, bs.inputs[0])
    o.data.materials.append(mat)
    return o


plane(-65, 1.1, -0.021, "leafy_grass", 2.61, (0.47, 0.835, 0.24))
plane(0.389, 1.075, -0.013, "gravel_floor", 2.22, (0.61, 0.68, 0.695))
plane(0.972, 11, -0.005, "asphalt_02", 3.12)
plane(
    1.29,
    1.403,
    -0.002,
    "dirty_concrete" if (P / "dirty_concrete_diff.jpg").exists() else "gravel_floor",
    2.89,
    (2.4, 2.4, 2.26),
)
sidewalk = plane(-0.83, 1.07, -0.001, "gravel_floor", 5.41, (1.4, 1.32, 1.19))


def collection(k):
    old = set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(P / k / (k + ".gltf")))
    obs = sorted([o for o in scene.objects if o not in old and o.type == "MESH"], key=lambda o: o.name)
    for o in obs:
        o.hide_render = True
    return obs


shrubs = collection("shrub_03")
grasses = collection("grass_medium_01")
trees = collection("island_tree_02")
near = []
for j in range(690):
    x = random.uniform(-0.55, 0.566)
    y = random.uniform(-4, 8)
    near.append(
        copy(random.choice(grasses), (x, y, -0.036), random.random() * 6.28, random.uniform(0.47, 1.17))
    )
for j in range(160):
    x = random.uniform(-11, -2.7)
    y = random.uniform(-12, 28)
    copy(random.choice(shrubs), (x, y, -0.098), random.random() * 6.28, random.uniform(1.1, 3.8))
for j in range(41):
    copy(
        random.choice(trees),
        (random.uniform(-14, -6), random.uniform(-12, 30), random.uniform(-3.9, -1.7)),
        random.random() * 6.28,
        random.uniform(1.45, 2.55),
    )
for j in range(20):
    copy(
        random.choice(trees),
        (random.uniform(-7, -3.7), random.uniform(-6, 20), random.uniform(-1.8, -0.8)),
        random.random() * 6.28,
        random.uniform(0.73, 1.3),
    )
for j in range(25):
    copy(
        random.choice(shrubs),
        (random.uniform(6, 10), random.uniform(-10, 15), 0),
        random.random() * 6.28,
        random.uniform(7, 16),
    )
# A wooded bend closes the background behind the receding panels.
for j in range(15):
    copy(
        random.choice(trees),
        (random.uniform(-5, 9), random.choice([-1, 1]) * random.uniform(24, 36), -1.9),
        random.random() * 6.28,
        random.uniform(2, 3.5),
    )
cam.data.type = "PERSP"
cam.data.dof.use_dof = True
cam.data.dof.aperture_fstop = 4.8
scene.render.use_persistent_data = True
seq = [
    ("rail_yellow", 4, (2.22, -3.65, 1.43), (0, 0.21, 0.43), 48),
    ("parapet_stone", 4, (1.884, -3.21, 1.357), (0, 0.39, 0.26), 51),
    ("posts_white", 4, (3.02, -5.9, 1.317), (0, 1.06, 0.92), 43),
    ("bridge_rail_yellow", 3, (2.14, -3.766, 1.423), (0, 0.46, 0.588), 41),
    ("bridge_rail_steel", 4, (2.216, -3.52, 1.56), (0, 0.34, 0.56), 40),
    ("fence_concrete_columns", 3, (2.959, -4.14, 1.516), (0, 0.868, 0.858), 44),
    ("pole_concrete", 3, (3.829, -3.25, 1.59), (0, 0.433, 1.19), 36),
    ("sign_chevron_left", 4, (5.83, -1.88, 1.396), (0, 0.189, 1.21), 42),
    ("km_stone", 4, (2.522, -1.911, 1.16), (0, 0.14, 0.418), 52),
    ("fence_wood_pickets", 3, (2.22, -3.81, 1.42), (0, 0.31, 0.665), 47),
    ("parapet_blocks", 4, (2.28, -3.88, 1.217), (0, 0.26, 0.344), 46),
    ("fence_wood_brown", 3, (2.15, -3.8, 1.396), (0, 0.36, 0.792), 44),
]
width = int(os.getenv("SHOT", "640"))
for i, (k, step, pos, aim, lens) in enumerate(seq):
    if os.getenv("TAKE") and str(i) not in os.getenv("TAKE").split(","):
        continue
    objs = []
    bridge = "bridge" in k
    sidewalk.hide_render = not bridge
    for q in near:
        q.hide_render = bridge

    def add(k, x, y, z=0, r=0):
        objs.append(copy(props[k], (x, y, z), r))

    if i == 6:
        add(k, 0.141, 0)
        for j in range(-3, 9):
            add("fence_wood_pickets" if j < 0 else "fence_wood_rails", -0.57, j * 3)
    elif i in [7, 8]:
        add(k, 0, 0, 0, -0.27 if i == 7 else -0.51)
        if i == 8:
            for j in range(5):
                add("parapet_stone_b", -0.5, 3.8 + j * 4)
    else:
        for j in range(-3, 10):
            name = "parapet_stone_b" if i == 1 and j % 2 == 1 else k
            add(name, 0, j * step)
        if i == 2:
            add("sign_chevron_right", -0.286, 1.21, 0, -0.775)
        if bridge:
            for j in range(-2, 6):
                add("curb_concrete", 0.91, j * 4, -0.132)
    if i in (0, 1, 3, 4, 5, 6, 9, 11):
        pos = (pos[0], 2 * aim[1] - pos[1], pos[2])
    cam.location = pos
    cam.data.lens = lens
    cam.data.dof.focus_distance = (Vector(aim) - Vector(pos)).length
    cam.rotation_euler = (Vector(aim) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    render("shot%02d.png" % i, width, width // 2)
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
