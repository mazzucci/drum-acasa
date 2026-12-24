"""Blender 5.3 • render the delivered GLB, including embedded maps and vertex tints."""

import bpy, os, json
from mathutils import Vector
from math import sin, cos
from pathlib import Path

D = Path("build").resolve()
scene = bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(Path("kit.glb").resolve()))
props = {o.name: o for o in scene.objects}
scene.render.engine = "CYCLES"
scene.cycles.samples = int(os.getenv("SAMPLES", "4"))
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 2
scene.cycles.diffuse_bounces = 1
scene.render.image_settings.file_format = "PNG"
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -0.22
scene.world = bpy.data.worlds.new("Afternoon")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.68, 0.805, 1, 1)
bg.inputs[1].default_value = 0.84


def sun():
    bpy.ops.object.light_add(type="SUN", location=(5, -6, 10))
    o = bpy.context.object
    o.rotation_euler = Vector((-5, 2.45, -8)).to_track_quat("-Z", "Y").to_euler()
    o.data.energy = 3.8
    o.data.color = (1, 0.917, 0.775)
    o.data.angle = 0.119


sun()
bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object


def ground():
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, -0.003))
    o = bpy.context.object
    mat = bpy.data.materials.new("Ground")
    mat.diffuse_color = (0.322, 0.329, 0.315, 1)
    o.data.materials.append(mat)
    return o


def render(path, W, H):
    scene.render.resolution_x = W
    scene.render.resolution_y = H
    scene.render.filepath = str(D / path)
    bpy.ops.render.render(write_still=True)


def board():
    order = list(props)
    order = """rail_yellow rail_steel rail_end bridge_rail_yellow bridge_rail_steel
    parapet_stone parapet_stone_b parapet_blocks posts_white barrier_concrete
    retaining_wall retaining_wall_low curb_concrete fence_wire fence_wood_rails
    fence_wood_pickets fence_wood_brown fence_metal_red fence_metal_green fence_concrete_columns
    pole_concrete pole_wood lattice_pylon bench_shelter haystack
    sign_chevron_right sign_chevron_left sign_curve sign_speed_40 sign_speed_50
    sign_no_overtaking sign_end sign_village km_stone bus_stop""".split()
    (D / "order.json").write_text(json.dumps(order))
    ground()
    e = 0.317
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 25
    cam.location = (90 * cos(e), 0, 90 * sin(e))
    cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
    width = int(os.getenv("WIDTH", "520"))
    height = round(width * 0.70)
    for i, k in enumerate(order):
        o = props[k]
        a = 0.47
        if k.startswith("sign") or k == "bus_stop":
            a = 0.105
        if k in ["pole_concrete", "pole_wood", "lattice_pylon"]:
            a = 0.65 if k == "pole_concrete" else 1.08
        if k == "bench_shelter":
            a = 0.395
        if k == "fence_wire":
            a = 0.152
        o.rotation_mode = "XYZ"
        o.rotation_euler[2] = a
        R = o.rotation_euler.to_matrix()
        bounds = [R @ v.co for v in o.data.vertices]
        U = [v.y for v in bounds]
        V = [v.z * cos(e) - v.x * sin(e) for v in bounds]
        sc = min(4.28 / (max(U) - min(U)), 2.918 / (max(V) - min(V)))
        o.scale = (sc,) * 3
        u = (i % 5 - 2) * 5 - 0.5 * sc * (max(U) + min(U))
        v = (3 - i // 5) * 3.5 - 0.5 * sc * (max(V) + min(V))
        o.location = (-v / sin(e), u, 0)
    render("board.png", width * 5, height * 7)


if os.getenv("MODE") != "compare":
    board()
else:
    exec(Path("scenes.py").read_text())
