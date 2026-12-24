"""Render exported meshes in Cycles. Usage blender -b --python render.py -- round views [names...]"""

import math
import os
import sys
from pathlib import Path

import bpy as b
import mathutils as mu

args = sys.argv[sys.argv.index("--") + 1 :]
folder, views = args[:2]
names = args[2:] or "sedan suv pickup estate hatch van truck logs cart".split()
dest = Path("renders") / folder
dest.mkdir(exist_ok=True, parents=True)
asset = Path(
    os.getenv(
        "ASSET_SRC",
        "render_inputs" if Path("render_inputs").is_dir() else "/mnt/data/projects/drive-lab/assets/src",
    )
)


def img(path):
    return b.data.images.load(str(asset / path), check_existing=True)


b.ops.wm.read_factory_settings(use_empty=True)
sc = b.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = int(os.getenv("SPP", "4"))
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 95
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.12
w = b.data.worlds.new("July")
sc.world = w
w.use_nodes = True
n = w.node_tree
env = n.nodes.new("ShaderNodeTexEnvironment")
env.image = img("kloofendal_48d_partly_cloudy_puresky.hdr")
n.links.new(env.outputs[0], n.nodes["Background"].inputs[0])
n.nodes["Background"].inputs[1].default_value = 0.667
b.ops.object.light_add(type="SUN", rotation=(-0.55, -0.56, -0.12))
sun = b.context.object
sun.data.energy = 3.19
sun.data.angle = 0.045
sun.data.color = (1, 0.918, 0.803)
b.ops.mesh.primitive_plane_add(size=300, location=(0, 0, -0.006))
floor = b.context.object
mat = b.data.materials.new("paving")
mat.use_nodes = True
floor.data.materials.append(mat)
nt = mat.node_tree
bs = nt.nodes.get("Principled BSDF")
uv = nt.nodes.new("ShaderNodeTexCoord")
mapping = nt.nodes.new("ShaderNodeMapping")
mapping.inputs["Scale"].default_value = (57, 57, 57)
nt.links.new(uv.outputs["UV"], mapping.inputs[0])
for mode in ["diff", "nor"]:
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img("asphalt_02_" + mode + ".jpg")
    nt.links.new(mapping.outputs[0], t.inputs[0])
    if mode == "diff":
        adj = nt.nodes.new("ShaderNodeHueSaturation")
        adj.inputs["Value"].default_value = 0.61
        adj.inputs["Saturation"].default_value = 0.64
        nt.links.new(t.outputs[0], adj.inputs["Color"])
        nt.links.new(adj.outputs[0], bs.inputs["Base Color"])
    else:
        t.image.colorspace_settings.name = "Non-Color"
        nn = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t.outputs[0], nn.inputs[1])
        nn.inputs[0].default_value = 0.62
        nt.links.new(nn.outputs[0], bs.inputs["Normal"])
bs.inputs["Roughness"].default_value = 0.86
# A loose, out-of-frame tree line for reflection and diffuse occlusion.
import random

rng = random.Random(11)
for i in range(68):
    a = rng.random() * 6.283
    d = rng.uniform(23, 39)
    b.ops.mesh.primitive_ico_sphere_add(
        subdivisions=1, radius=1, location=(math.sin(a) * d, math.cos(a) * d, rng.uniform(1, 5))
    )
    ob = b.context.object
    ob.scale = (rng.uniform(2, 5), rng.uniform(2, 5), rng.uniform(3, 7))
    ob.visible_camera = False
    ob.visible_shadow = False
    mm = b.data.materials.new("leaves")
    mm.diffuse_color = (0.036, 0.055, 0.024, 1)
    ob.data.materials.append(mm)
b.ops.object.camera_add()
cam = b.context.object
sc.camera = cam
for name in names:
    path = ("" if name == "cart" else "traffic_") + name + ".glb"
    before = set(b.data.objects)
    b.ops.import_scene.gltf(filepath=str(Path(path).absolute()), import_shading="NORMALS")
    things = list(set(b.data.objects) - before)
    b.context.view_layer.update()
    corners = [ob.matrix_world @ vert.co for ob in things if ob.type == "MESH" for vert in ob.data.vertices]
    for view in views:
        # glTF -Z comes into Blender as +Y
        vec = mu.Vector(
            {
                "f": (-0.907, 1.05, 0.313),
                "r": (0.991, -0.92, 0.314),
                "s": (-1, 0.001, 0.114),
                "a": (-0.63, 1, 0.163),
                "b": (0.72, -1, 0.19),
            }[view]
        )
        if name in ["truck", "cart", "logs"]:
            vec.x *= 1.54
        if name == "truck":
            vec.z *= 1.27
        if folder == "day":
            if name == "truck":
                vec = mu.Vector((-1.41, 1.08, 0.323) if view == "f" else (1.33, -1.02, 0.332))
            elif name == "cart":
                vec = mu.Vector((-1.29, 0.881, 0.321) if view == "f" else (1.357, -0.731, 0.369))
            elif name == "logs":
                vec = mu.Vector((-1.167, 1.01, 0.311) if view == "f" else (1.127, -0.98, 0.361))
            elif name == "van":
                vec = mu.Vector((-1.063, 1.029, 0.362) if view == "f" else (1.09, -1.01, 0.338))
            elif name in ["sedan", "estate", "suv"]:
                vec = mu.Vector((-0.847, 1, 0.286) if view == "f" else (0.947, -0.925, 0.312))
        sun.rotation_euler = (-0.56, -0.42, 0) if view in ("a", "f", "s") else (0.51, 0.355, 0.29)
        cam.data.lens = 55 if name != "truck" else 59
        rot = (-vec).to_track_quat("-Z", "Y")
        cam.rotation_euler = rot.to_euler()
        W = int(os.getenv("WIDTH", "790"))
        if folder == "day" and view == "f":
            W = {"truck": 1776, "logs": 1320, "cart": 1320}.get(name, 1000)
        if folder == "day" and view == "r":
            W = {"truck": 1140, "logs": 860, "cart": 860}.get(name, 760)
        H = int(W * (0.595 if name != "truck" else 0.416))
        sc.render.resolution_x = W
        sc.render.resolution_y = H
        import numpy as np

        pts = np.array([rot.inverted() @ p for p in corners])
        center = (pts.max(0) + pts.min(0)) * 0.5
        for _ in range(6):
            p = pts - center
            dist = max(
                (np.abs(p[:, :2]) * np.array([1, W / H]) * cam.data.lens / 18 * 1.11 + p[:, 2:]).max(), 2
            )
            uv = p[:, :2] / (dist - p[:, 2:])
            center[:2] += (uv.min(0) + uv.max(0)) * 0.5 * dist
        cam.location = rot @ mu.Vector(center + [0, 0, dist])
        sc.render.filepath = str((dest / (name + "_" + view + ".jpg")).absolute())
        if not os.getenv("RESUME") or not Path(sc.render.filepath).exists():
            b.ops.render.render(write_still=True)
    for ob in things:
        b.data.objects.remove(ob, do_unlink=True)
