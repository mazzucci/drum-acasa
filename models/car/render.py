"""Render exactly the exported GLBs. Pass one or more view names after --."""

import bpy, sys, os, math, json

sys.path.insert(0, os.getcwd())
from mathutils import Vector, Matrix
from pathlib import Path


def arg(k, default):
    return os.environ.get(k, default)


root = Path.cwd()
args = sys.argv[sys.argv.index("--") + 1 :]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = int(arg("SPP", 8))
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.cycles.transparent_max_bounces = 8
scene.cycles.glossy_bounces = 3
scene.cycles.sample_clamp_indirect = 4
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = float(arg("EV", 0))
scene.world = bpy.data.worlds.new("Afternoon")
scene.world.use_nodes = True
nt = scene.world.node_tree


def link(n, i, q, j):
    nt.links.new(n.outputs[i], q.inputs[j])


def tex(path, raw=False):
    im = bpy.data.images.load(str(path))
    if raw:
        im.colorspace_settings.name = "Non-Color"
    return im


env = nt.nodes.new("ShaderNodeTexEnvironment")
env.image = tex(root / "cache/rural_asphalt_road_4k.hdr")
bg = nt.nodes.get("Background")
vec = nt.nodes.new("ShaderNodeTexCoord")
mapping = nt.nodes.new("ShaderNodeMapping")
link(vec, "Generated", mapping, 0)
mapping.inputs["Rotation"].default_value[2] = float(arg("ROT", 0.43))
link(mapping, 0, env, 0)
link(env, 0, bg, 0)
bg.inputs[1].default_value = 0.85
bpy.ops.import_scene.gltf(filepath=str(root / (arg("MODEL", "car") + ".glb")))
rack = bpy.data.objects["rack"]
# No changes to material parameters of the imported car.
bpy.ops.object.camera_add()
cam = bpy.context.object
scene.camera = cam
cam.data.sensor_width = 36
cam.data.clip_start = 0.025
cam.data.clip_end = 350
bpy.ops.mesh.primitive_plane_add(size=210, location=(0, 0, -0.001))
ground = bpy.context.object
m = bpy.data.materials.new("Studio floor")
m.use_nodes = True
bs = m.node_tree.nodes.get("Principled BSDF")
bs.inputs["Base Color"].default_value = (0.265, 0.261, 0.255, 1)
bs.inputs["Roughness"].default_value = 0.83
ground.data.materials.append(m)


def pose(loc, target, focal, w, h):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = focal
    return (w, h)


def striped():
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 2.0
    mapping.inputs["Rotation"].default_value = (0.23, 0.36, 0.32)
    link(mapping, 0, wave, 0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.79
    ramp.color_ramp.elements[0].color = (0.026, 0.026, 0.026, 1)
    ramp.color_ramp.elements[1].position = 0.819
    ramp.color_ramp.elements[1].color = (3, 3, 3, 1)
    link(wave, 0, ramp, 0)
    link(ramp, 0, bg, 0)
    ground.hide_render = True
    scene.render.film_transparent = True
    paint = bpy.data.materials.get("paint").node_tree.nodes.get("Principled BSDF")
    paint.inputs["Metallic"].default_value = 0.94
    paint.inputs["Roughness"].default_value = 0.13


def light(loc, target, energy, size, color):
    bpy.ops.object.light_add(type="AREA", location=loc)
    ob = bpy.context.object
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    ob.data.energy = energy
    ob.data.color = color
    ob.data.shape = "DISK"
    ob.data.size = size
    return ob


fill = light((-0.27, -0.24, 1.225), (-0.05, 0.48, 0.68), 10, 0.65, (1, 0.89, 0.79))


def road():
    src = Path(arg("ASSETS", "/mnt/data/projects/drive-lab/assets/src"))
    tree = m.node_tree
    uv = tree.nodes.new("ShaderNodeTexCoord")
    mult = tree.nodes.new("ShaderNodeVectorMath")
    mult.operation = "SCALE"
    mult.inputs["Scale"].default_value = 48
    tree.links.new(uv.outputs["UV"], mult.inputs[0])
    for kind in ["diff", "nor"]:
        n = tree.nodes.new("ShaderNodeTexImage")
        n.image = tex(src / ("asphalt_02_" + kind + ".jpg"), kind == "nor")
        tree.links.new(mult.outputs[0], n.inputs[0])
        if kind == "diff":
            tree.links.new(n.outputs[0], bs.inputs["Base Color"])
        else:
            bump = tree.nodes.new("ShaderNodeNormalMap")
            bump.inputs["Strength"].default_value = 0.73
            tree.links.new(n.outputs[0], bump.inputs["Color"])
            tree.links.new(bump.outputs[0], bs.inputs["Normal"])
    bs.inputs["Roughness"].default_value = 0.78


def render(view):
    bare = view.startswith("bare")
    name = view.replace("bare", "")
    fit = name.startswith("match_")
    rack.hide_render = bare or fit or name in ("stripe", "stripe2")
    cam.data.type = "PERSP"
    scene.render.film_transparent = fit
    ground.hide_render = fit or name == "inside"
    if bpy.data.objects.get("Backdrop"):
        bpy.data.objects.get("Backdrop").hide_render = name != "side"
    fill.hide_render = name != "inside"
    if fit:
        mapping.inputs["Rotation"].default_value[2] = {
            "match_front": 4.72,
            "match_quarter": 5.35,
            "match_blue": 3.70,
            "match_quarter_rear": 0.69,
            "match_rear": 0.88,
            "match_side": 3.85,
        }[name]
        scene.view_settings.exposure = 0.28
    if name in ("front", "back", "side"):
        mapping.inputs["Rotation"].default_value[2] = {"front": 2.80, "back": 0.70, "side": 3.45}[
            name
        ]
    if name == "side":
        bpy.ops.mesh.primitive_plane_add(size=62, location=(8, 0, 2), rotation=(0, math.pi / 2, 0))
        wall = bpy.context.object
        wall.name = "Backdrop"
        wall.data.materials.append(m)
        wall.visible_shadow = False
    if name == "inside":
        mapping.inputs["Rotation"].default_value[2] = float(arg("IROT", 2.3))
        scene.view_settings.exposure = 0.68
    if name == "beauty":
        road()
        from scenery import verge

        verge(Path(arg("ASSETS", "/mnt/data/projects/drive-lab/assets/src")))
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = 6.56
        cam.data.dof.aperture_fstop = 4.2
    if name in ("stripe", "stripe2"):
        striped()
    if name in ("front", "stripe"):
        size = pose(
            (-4.54, 6.32, 2.37), (0, 0.02, 0.81 if not rack.hide_render else 0.66), 59, 1320, 828
        )
    elif name in ("back", "stripe2"):
        size = pose(
            (4.45, -6.5, 2.42), (0, -0.28, 0.836 if not rack.hide_render else 0.71), 58, 1320, 828
        )
    elif name == "side":
        size = pose((-10, -0.08, 1.49), (0, -0.08, 0.769), 60, 1450, 690)
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 4.85
    elif name == "nose":
        size = pose((0, 6.8, 1.35), (0, 0, 0.773), 77, 1080, 920)
    elif name == "tail":
        size = pose((0, -6.8, 1.35), (0, -0.22, 0.77), 77, 1080, 920)
    elif name == "inside":
        size = pose((-0.365, -0.218, 1.176), (-0.166, 0.84, 0.77), 14.1, 1320, 794)
    elif fit:
        info = json.load(open(root / "work/cameras.json"))[name[6:]]
        size = info["size"]
        cam.matrix_world = (
            Matrix.Translation(Vector(info["eye"])) @ Matrix(info["R"]).transposed().to_4x4()
        )
        cam.data.lens = 36 * info["f"] / size[0]
    elif name == "beauty":
        size = pose((-5.21, 6.38, 1.58), (0, 0.04, 0.855), 62, 2048, 1260)
    else:
        raise ValueError(name)
    scale = float(arg("SCALE", 1))
    scene.render.resolution_x, scene.render.resolution_y = [round(a * scale) for a in size]
    scene.render.filepath = str(root / "work" / (arg("PREFIX", "") + view + ".png"))
    bpy.ops.render.render(write_still=True)


for v in args:
    render(v)
