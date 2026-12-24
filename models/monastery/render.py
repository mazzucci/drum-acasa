"""Blender 5.3, run in background. Preview-only landscape is kept out of the GLBs."""

import bpy, sys, os, random
from mathutils import Vector
from math import pi, sin, cos
from pathlib import Path

args = sys.argv[sys.argv.index("--") + 1 :]
run = args[0]
width = int(args[1])
samples = int(args[2])
W = Path("work").absolute()
src = Path(os.getenv("PH_ASSETS", "/mnt/data/projects/drive-lab/assets/src"))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(
    filepath=str(Path("monastery_far.glb" if "far" in run else "monastery.glb").absolute()),
    import_shading="NORMALS",
)
print("Imported", [(o.name, len(o.data.polygons)) for o in sc.objects if o.type == "MESH"])
sc.render.engine = "CYCLES"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.cycles.transparent_max_bounces = 12
sc.cycles.diffuse_bounces = 2
sc.cycles.sample_clamp_indirect = 4
sc.render.use_persistent_data = True
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.085
sc.render.image_settings.file_format = "PNG"
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.12
sc.world = bpy.data.worlds.new("July")
sc.world.use_nodes = True
nodes = sc.world.node_tree.nodes
env = nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(str(src / "kloofendal_48d_partly_cloudy_puresky.hdr"))
sc.world.node_tree.links.new(env.outputs[0], nodes["Background"].inputs[0])
nodes["Background"].inputs[1].default_value = 0.78
sun = bpy.data.lights.new("July afternoon", "SUN")
sun.energy = 4.13
sun.angle = 0.037
sun.color = (1, 0.97, 0.913)
o = bpy.data.objects.new("Sun", sun)
sc.collection.objects.link(o)
o.rotation_euler = Vector((0.79, 0.43, -1.19)).to_track_quat("-Z", "Y").to_euler()


def material(name, color, tex=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs[0].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = 0.96
    if tex:
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(str(src / (tex + "_diff.jpg")))
        tc = nt.nodes.new("ShaderNodeTexCoord")
        s = nt.nodes.new("ShaderNodeVectorMath")
        s.operation = "SCALE"
        s.inputs[3].default_value = 0.126
        nt.links.new(tc.outputs["Object"], s.inputs[0])
        nt.links.new(s.outputs[0], im.inputs[0])
        a = nt.nodes.new("ShaderNodeMixRGB")
        a.blend_type = "MULTIPLY"
        a.inputs[0].default_value = 1
        a.inputs[2].default_value = (*color, 1)
        nt.links.new(im.outputs[0], a.inputs[1])
        nt.links.new(a.outputs[0], bs.inputs[0])
    return m


def obj(name, p, f, mt):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(p, [], f)
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    sc.collection.objects.link(o)
    mesh.materials.append(mt)
    return o


def ground(name, x, y, z, w, h, m):
    obj(
        name,
        [(x - w, y - h, z), (x + w, y - h, z), (x + w, y + h, z), (x - w, y + h, z)],
        [(0, 1, 2, 3)],
        m,
    )


ground("Meadow", 0, 0, -0.025, 800, 800, material("Summer pasture", (0.38, 0.73, 0.19), "leafy_grass"))
ground("Road", 0, 0, -0.003, 410, 3.7, material("Tarmac", (0.61, 0.63, 0.65), "asphalt_02"))
ground("Shoulder", 0, 0, -0.011, 410, 4.44, material("Gravel", (0.8, 0.78, 0.76), "gravel_floor"))
ground("West approach", -15.62, 44, -0.008, 3.19, 40, material("Track", (0.85, 0.85, 0.8), "gravel_floor"))
# Rough atmospheric context to read the skyline.
random.seed(164)
rnd = random.uniform
for j in range(3):
    p = []
    f = []
    for i in range(1201):
        a = i * 2 * pi / 1200
        r = 190 + 120 * j
        h = r * (0.08 + 0.047 * j + 0.05 * sin(7 * a + j) ** 2 + 0.057 * sin(5 * a + j) + rnd(0, 0.004))
        for z in [-3, h]:
            p.append((31 + r * cos(a), 70 + r * sin(a), z))
        if i:
            f.append((2 * i - 2, 2 * i, 2 * i + 1, 2 * i - 1))
    obj("Ridge", p, f, material("Haze", (0.034 + j * 0.031, 0.085 + j * 0.049, 0.088 + j * 0.071)))
for j in range(4):
    p = []
    f = []
    uv = []
    for i in range(80):
        a = rnd(0, 2 * pi)
        r = rnd(65, 117)
        x = 35 + cos(a) * r
        y = 70 + sin(a) * r
        h = rnd(11, 26)
        if y < 31 or x < -8 and y < 99 or x > 92 and y < 75:
            continue
        for t in (a, a + pi / 2):
            u, v = -sin(t) * h * 0.211, cos(t) * h * 0.211
            k = len(p)
            p.extend([(x - u, y - v, 0), (x + u, y + v, 0), (x + u, y + v, h), (x - u, y - v, h)])
            uv.extend([(0, 0), (1, 0), (1, 1), (0, 1)])
            f.append((k, k + 1, k + 2, k + 3))
    m = material("Forest", (0.1, 0.2, 0.11))
    nt = m.node_tree
    im = nt.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(str(W / ("fir%d.png" % j)))
    bs = nt.nodes["Principled BSDF"]
    nt.links.new(im.outputs[0], bs.inputs[0])
    nt.links.new(im.outputs[1], bs.inputs["Alpha"])
    bs.inputs["Emission Strength"].default_value = 0.18
    nt.links.new(im.outputs[0], bs.inputs["Emission Color"])
    o = obj("Distant firs", p, f, m)
    layer = o.data.uv_layers.new()
    for loop in o.data.loops:
        layer.data[loop.index].uv = uv[loop.vertex_index]
cam = bpy.data.cameras.new("Camera")
camera = bpy.data.objects.new("Camera", cam)
sc.collection.objects.link(camera)
sc.camera = camera
cam.clip_end = 1500
cam.sensor_fit = "HORIZONTAL"
views = {
    "porch": ((-4.76, 73.36, 1.54), (17.3, 73.81, 7.93), 24.5, 4 / 3),
    "road": ((-39, 0, 1.72), (14, 64, 6.82), 37, 2.19),
    "above": ((-60, -51, 112), (46, 68, 0.4), 46, 1.64),
    "gate": ((-25.46, 70.45, 1.57), (-11.1, 72.46, 6.06), 41, 0.8),
    "side": ((52.16, 46.84, 1.84), (33.35, 69.5, 9.86), 24.75, 4 / 3),
    "arcade": ((-8.59, 72.68, 1.26), (15, 72.68, 5.48), 15.15, 1.54),
    "cells": ((9.1, 60.16, 1.68), (25.03, 44.2, 3.97), 26, 1.5),
    "north": ((8, 76.8, 1.55), (27, 96.5, 3.61), 30, 1.5),
    "chapel": ((48.09, 77.81, 1.59), (65.69, 102.81, 4.08), 28, 1.5),
}
for name in args[3:] or views:
    pos, target, lens, aspect = views[name]
    camera.location = pos
    camera.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam.lens = lens
    sc.render.resolution_x = width
    sc.render.resolution_y = round(width / aspect)
    sc.render.filepath = str(W / (run + "_" + name + ".png"))
    bpy.ops.render.render(write_still=True)
