"""Render the actual glTF, with a studio ground and outdoor lighting for review only."""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1 :]
folder, size, spp = argv[:3]
size = int(size)
out = Path("build") / folder
out.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = int(spp)
scene.cycles.max_bounces = 3
scene.render.use_persistent_data = True
scene.cycles.use_denoising = True
scene.render.resolution_x = size
scene.render.resolution_y = int(size * 0.77)
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
bpy.ops.import_scene.gltf(filepath=str(Path("houses.glb").resolve()))
objs = list(scene.objects)
for ob in objs:
    ob.hide_render = True
bpy.ops.object.camera_add()
camera = bpy.context.object
scene.camera = camera
camera.data.lens = 55
camera.data.sensor_fit = "HORIZONTAL"
camera.data.clip_end = 650
bpy.ops.object.light_add(type="SUN", location=(-15, -12, 18))
sun = bpy.context.object
sun.rotation_euler = Vector((0.78, 0.53, -1.04)).to_track_quat("-Z", "Y").to_euler()
sun.data.energy = 5.3
sun.data.angle = 0.07
sun.data.color = (1, 0.89, 0.73)
scene.world = bpy.data.worlds.new("July")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.59, 0.76, 1, 1)
bg.inputs[1].default_value = 0.72
bpy.ops.mesh.primitive_plane_add(size=2400, location=(0, 0, -0.014))
ground = bpy.context.object
surf = bpy.data.materials.new("Ground")
surf.use_nodes = True
surf.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.325, 0.357, 0.32, 1)
ground.data.materials.append(surf)
for ob in objs:
    if argv[3:] and ob.name not in argv[3:]:
        continue
    ob.hide_render = False
    pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
    h = max(p.z for p in pts)
    road = folder.startswith("road")
    angle = {
        "block_a": 28,
        "church_a": 56,
        "chalet_b": 53,
        "chalet_a": 45,
        "house_old_b": -29,
        "house_80s_b": -36,
        "house_new_b": 31,
        "shop_a": -28,
        "shed_b": -37,
    }.get(ob.name, 32)
    if road:
        angle = {
            "house_old_a": -29,
            "house_old_b": 39,
            "block_a": -51,
            "house_new_b": 54,
            "chalet_a": 54,
            "chalet_b": 51,
            "house_new_a": -24,
            "shop_a": 27,
        }.get(ob.name, 44)
    if folder == "rear":
        angle += 180
    if folder == "final" and ob.name == "gas_station":
        angle = 24
    if folder == "final" and ob.name == "block_a":
        angle = 16
    aspect = 0.77
    if folder == "final":
        if ob.name == "church_a":
            aspect = 1.55
        if ob.name == "block_a":
            aspect = 0.43
    scene.render.resolution_x = round(size * (1.68 if aspect < 0.5 else 1.0))
    scene.render.resolution_y = round(scene.render.resolution_x * aspect)
    a = math.radians(angle)
    elev = math.radians((11 if ob.name in ("gas_station", "block_a", "church_a") else 15) if not road else 0)
    direction = Vector((math.sin(a) * math.cos(elev), -math.cos(a) * math.cos(elev), math.sin(elev)))
    camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    inv = camera.rotation_euler.to_matrix().transposed()
    center = Vector((0, 0, h * 0.45))

    def limits(dist):
        loc = center + direction * dist
        pp = [inv @ (p - loc) for p in pts]
        x = [-q.x / q.z for q in pp]
        y = [-q.y / q.z for q in pp]
        return min(x), max(x), min(y), max(y)

    dist = max(ob.dimensions) * 2.4
    for j in range(4):
        if road:
            center.z = 1.65
        x, X, y, Y = limits(dist)
        dist *= max(X - x, (Y - y) / aspect) / (0.86 * 36 / camera.data.lens)
    camera.location = center + direction * dist
    x, X, y, Y = limits(dist)
    camera.data.shift_x = (X + x) * 0.5 * camera.data.lens / 36
    camera.data.shift_y = (Y + y) * 0.5 * camera.data.lens / 36
    scene.render.filepath = str((out / (ob.name + ".png")).resolve())
    bpy.ops.render.render(write_still=True)
    ob.hide_render = True
