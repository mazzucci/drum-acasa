"""Render exported meshes in Cycles. Usage blender -b --python render.py -- round views [names...]"""

import math
import os
import sys
from pathlib import Path

import bpy as b
import mathutils as mu

args = sys.argv[sys.argv.index("--") + 1 :]
folder, views = args[:2]
names = args[2:] or "sedan suv hatch".split()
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
sc.view_settings.exposure = 0.16
w = b.data.worlds.new("July")
sc.world = w
w.use_nodes = True
n = w.node_tree
env = n.nodes.new("ShaderNodeTexEnvironment")
env.image = img("kloofendal_48d_partly_cloudy_puresky.hdr")
n.links.new(env.outputs[0], n.nodes["Background"].inputs[0])
n.nodes["Background"].inputs[1].default_value = 0.75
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
    d = rng.uniform(15, 28)
    b.ops.mesh.primitive_ico_sphere_add(
        subdivisions=1, radius=1, location=(math.sin(a) * d, math.cos(a) * d, rng.uniform(2, 6))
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
import json

import numpy as np

cameras = json.loads(Path("cameras.json").read_text()) if "m" in views else {}
cam.data.sensor_fit = "HORIZONTAL"
cam.data.sensor_width = 36


def write(file):
    sc.render.filepath = str((dest / file).absolute())
    if not os.getenv("RESUME") or not Path(sc.render.filepath).exists():
        b.ops.render.render(write_still=True)


for name in names:
    before = set(b.data.objects)
    b.ops.import_scene.gltf(
        filepath=str(Path("traffic_" + name + ".glb").absolute()), import_shading="NORMALS"
    )
    things = list(set(b.data.objects) - before)
    b.context.view_layer.update()
    corners = [
        ob.matrix_world @ vert.co for ob in things if ob.type == "MESH" for vert in ob.data.vertices
    ]
    # Symmetric framing uses actual projected extrema, including the mirrors.
    for view in views:
        floor.visible_camera = view != "m"
        sc.render.film_transparent = view == "m"
        sc.render.image_settings.file_format = "PNG" if view == "m" else "JPEG"
        sc.render.image_settings.color_mode = "RGBA" if view == "m" else "RGB"
        if view == "m":
            sc.cycles.samples = int(os.getenv("MATCH_SPP", "5"))
            for key, shot in cameras.items():
                if not key.startswith(name + "_"):
                    continue
                mat = np.diag([-1.0, -1.0, 1.0])
                wb = next(o for o in things if o.name.startswith("wheel_L0")).location.y * 2
                R = np.array(shot["R"])
                eye = mat @ (np.array(shot["C"]) - [0, wb * 0.5, 0])
                cam.matrix_world = mu.Matrix.Translation(eye) @ mu.Matrix(mat @ R.T).to_4x4()
                W, H = shot["size"]
                cam.data.lens = 36 * shot["f"] / W
                sc.render.resolution_x = W
                sc.render.resolution_y = H
                sun.rotation_euler = (-0.56 if eye[1] > 0 else 0.56, -0.52 if eye[0] < 0 else 0.52, 0.09)
                write(key + ".png")
            continue
        sc.cycles.samples = int(os.getenv("SPP", "10"))
        vec = mu.Vector(
            dict(
                f=(-0.947, 1, 0.294),
                r=(1.023, -1, 0.292),
                s=(-1, 0, 0.082),
                a=(-0.37, 1, 0.194),
                b=(0.46, -1, 0.17),
            )[view]
        )
        sun.rotation_euler = (-0.54, -0.42, 0) if view in "afs" else (0.53, 0.38, 0.23)
        cam.data.lens = 57
        rot = (-vec).to_track_quat("-Z", "Y")
        W = int(os.getenv("WIDTH", "1152"))
        H = round(W * 0.595)
        sc.render.resolution_x = W
        sc.render.resolution_y = H
        pts = np.array([rot.inverted() @ p for p in corners])
        center = (pts.max(0) + pts.min(0)) * 0.5
        for _ in range(7):
            p = pts - center
            dist = max(
                (np.abs(p[:, :2]) * np.array([1, W / H]) * cam.data.lens / 18 * 1.124 + p[:, 2:]).max(),
                2,
            )
            uv = p[:, :2] / (dist - p[:, 2:])
            center[:2] += (uv.min(0) + uv.max(0)) * 0.5 * dist
        cam.matrix_world = (
            mu.Matrix.Translation(rot @ mu.Vector(center + [0, 0, dist])) @ rot.to_matrix().to_4x4()
        )
        write(name + "_" + view + ".jpg")
    for ob in things:
        b.data.objects.remove(ob, do_unlink=True)
