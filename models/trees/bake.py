"""Blender 5.3 background bake. All plant material is synthesized here, in metres."""

import argparse
import json
import math
import random
import sys
import time
from math import cos, pi, sin, sqrt, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector as V

ROOT = Path(__file__).resolve().parent
GOLD = pi * (3 - sqrt(5))
UP = V((0, 0, 1))
O = V((0, 0, 0))
U = random.uniform
R = random.random
I = random.randint
plants = {
    "beech_a": (22.6, 54),
    "beech_b": (20.9, 219),
    "birch_a": (18.0, 109),
    "alder_a": (14.6, 28),
    "alder_b": (12.7, 93),
    "walnut_a": (11.0, 50),
    "plum_a": (5.0, 190),
    "spruce_open_a": (20.0, 239),
    "spruce_open_b": (20.0, 39),
    "bush_a": (2.7, 293),
    "bush_b": (2.25, 314),
    "weeds_a": (0.76, 44),
    "weeds_b": (0.89, 59),
    "weeds_c": (0.64, 163),
}


def radial(a):
    return V((cos(a), sin(a), 0))


def jitter(n=1):
    return V((U(-n, n), U(-n, n), U(-n, n)))


def rgb(c):
    x = np.array(c, dtype=float) / 255
    return ((x + 0.055) / 1.055) ** 2.4


def shader(label, transmission, floor):
    mat = bpy.data.materials.new(label)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    def node(name):
        return nt.nodes.new("ShaderNode" + name)

    def link(x, y, i):
        nt.links.new(x.outputs[0], y.inputs[i])

    color = node("VertexColor")
    color.layer_name = "pigment"
    if label == "Bark":
        # Break up the larger stems with longitudinal striations. The finer
        # flecks on birch run across the grain, like horizontal lenticels.
        tex = node("TexCoord")
        stretch = node("VectorMath")
        stretch.operation = "MULTIPLY"
        nt.links.new(tex.outputs["Object"], stretch.inputs[0])
        stretch.inputs[1].default_value = (0.43, 0.43, 2.0) if kind == "birch" else (2.0, 2.0, 0.45)
        n = node("TexNoise")
        link(stretch, n, 0)
        n.inputs["Scale"].default_value = 7.5 if kind in ("plum", "bush") else 3.7
        n.inputs["Detail"].default_value = 3
        ramp = node("ValToRGB")
        link(n, ramp, 0)
        lo, hi = ramp.color_ramp.elements
        lo.position = 0.34
        lo.color = (0.25, 0.24, 0.21, 1)
        hi.position = 0.61
        hi.color = (1.46, 1.45, 1.37, 1)
        mult = node("MixRGB")
        mult.blend_type = "MULTIPLY"
        mult.inputs[0].default_value = 0.47 if kind == "beech" else 0.74
        link(color, mult, 1)
        link(ramp, mult, 2)
        color = mult
    d = node("BsdfDiffuse")
    link(color, d, 0)
    if transmission:
        t = node("BsdfTranslucent")
        link(color, t, 0)
        mix = node("MixShader")
        mix.inputs[0].default_value = transmission
        link(d, mix, 1)
        link(t, mix, 2)
        d = mix
    # Unresolved multiple scattering in dense canopy interiors
    e = node("Emission")
    link(color, e, 0)
    e.inputs[1].default_value = floor
    s = node("AddShader")
    link(d, s, 0)
    link(e, s, 1)
    link(s, node("OutputMaterial"), 0)
    return mat


def mesh(name, v, f, c, mat, smooth=False):
    v = np.ascontiguousarray(v, np.float32).reshape(-1, 3)
    f = np.ascontiguousarray(f, np.int32).reshape(-1, 3)
    c = np.asarray(c, np.float32).reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.ravel())
    me.loops.add(f.size)
    me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, f.size, 3, dtype=np.int32))
    me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    att = me.color_attributes.new(name="pigment", type="FLOAT_COLOR", domain="POINT")
    att.data.foreach_set("color", np.column_stack([c, np.ones(len(c), np.float32)]).ravel())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    return ob


def tube(path, radii, col, steps=5, silver=False):
    k = len(wood)
    prev = None
    for i, (p, r) in enumerate(zip(path, radii)):
        axis = (path[min(len(path) - 1, i + 1)] - path[max(0, i - 1)]).normalized()
        if prev is None:
            prev = axis.orthogonal()
        side = axis.cross(prev).normalized()
        prev = side.cross(axis).normalized()
        for j in range(steps):
            a = tau * j / steps
            wood.append(tuple(p + (prev * cos(a) + side * sin(a)) * r * U(0.93, 1.07)))
            shade = U(0.66, 1.28)
            if silver and (R() < 0.08 or (p.z < 1.15 and R() < 0.53)):
                shade *= 0.09
            bark.append(col * shade)
            if i:
                b = k + i * steps + j
                t = k + i * steps + (j + 1) % steps
                faces.extend(((b - steps, t - steps, b), (t - steps, t, b)))
    for j in range(2, steps):
        faces.append((k, k + j, k + j - 1))


def at(path, t):
    u = t * (len(path) - 1)
    i = min(len(path) - 2, int(u))
    return path[i].lerp(path[i + 1], u - i)


def limb(start, delta, r, col, arch=0, wiggle=0.035, segments=6, steps=5, end=0.075, silver=False):
    # Curved taper, with both long bends and shorter changes of direction.
    bend = jitter(wiggle * delta.length * 1.45) + arch * UP
    path = [start]
    drift = O.copy()
    for i in range(1, segments + 1):
        t = i / segments
        drift = drift * 0.62 + jitter(wiggle * delta.length * min(1, 7 / segments) * 0.64)
        path.append(start + delta * t + bend * (4 * t * (1 - t)) + drift)
    radii = [r * (end + (1 - end) * (1 - i / segments) ** 0.82) for i in range(segments + 1)]
    if start.z < 0.05:
        radii[0] *= 1.34
    tube(path, radii, col, steps, silver)
    return path


def spray(p, d, n, length, width, color, sag=0):
    # One terminal shoot. Alternating leaves attach along its curved axis.
    shoots.append((*p, *d, n, length, width, *color, sag))


def norm(v):
    return v / np.maximum(1.0e-8, np.linalg.norm(v, axis=-1, keepdims=True))


def leafmesh():
    s = np.array(shoots, np.float32)
    if kind != "spruce":
        # Tapering connectors for the very small terminal twigs.
        ns = len(s)
        u = np.linspace(0, 1, 5, dtype=np.float32)[None, :, None]
        spine = s[:, None, :3] + s[:, None, 3:6] * u
        spine[:, :, 2] -= s[:, 12:13] * u[0, :, 0] ** 2
        w = norm(np.cross(s[:, 3:6], np.array([0, 0, 1], np.float32)))[:, None, :]
        w = w * (1 - u * 0.8) * s[:, None, 7:8] * 0.034
        vertices = np.stack((spine - w, spine + w), axis=2)
        indices = np.arange(ns * 5, dtype=np.int32).reshape(ns, 5, 1, 1)[:, :4] * 2
        indices = indices + np.array([[0, 1, 2], [2, 1, 3]], np.int32)
        color = np.repeat(s[:, 9:12], 10, axis=0) * [0.39, 0.24, 0.25]
        mesh("Shoot axes", vertices, indices, color, shader("Twigs", 0, 0.06))
    count = s[:, 6].astype(int)
    q = np.repeat(s, count, axis=0)
    N = len(q)

    def rand(lo=0, hi=1):
        return rng.uniform(lo, hi, (N, 1)).astype(np.float32)

    idx = (np.arange(N) - np.repeat(np.cumsum(count) - count, count))[:, None]
    u = ((idx + rand(0.27, 1)) / q[:, 6:7]).astype(np.float32)
    z = np.array([0, 0, 1], np.float32)
    tip = q[:, 3:6]
    p = q[:, :3] + tip * u - z * (q[:, 12:13] * u * u)
    along = norm(tip - z * (2 * q[:, 12:13] * u))
    side = norm(np.cross(along, z))
    side = side * np.where(idx % 2 == 0, 1.0, -1.0).astype(np.float32)
    # Each blade has individual roll, growth angle, and length.
    direction = norm(along * rand(0.18, 1.2) + side * rand(0.44, 1.25) + z * rand(-0.78, 0.72))
    across = norm(np.cross(direction, z) + z * rand(-1.1, 1.1))
    L = q[:, 7:8] * rand(0.64, 1.31)
    a = direction * L
    w = across * L * q[:, 8:9] * rand(0.4, 0.62)
    m = p + a * rand(0.36, 0.58)
    c = q[:, 9:12] * rand(0.68, 1.25)
    if kind == "spruce":
        pts = np.stack([p, m - w, p + a, m + w], axis=1)
        inds = [[0, 1, 2], [0, 2, 3]]
        scale = [0.61, 0.97, 1.36, 0.94]
    else:
        pts = np.stack([p, m - w, p + a, m + w, m + z * (L * 0.082)], axis=1)
        inds = [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]]
        scale = [0.74, 0.91, 1.22, 0.97, 1.15]
    tris = np.array(inds, np.int32) + np.arange(N, dtype=np.int32)[:, None, None] * len(scale)
    colors = c[:, None, :] * np.array(scale, np.float32)[None, :, None]
    mesh(
        "Leaf blades",
        pts,
        tris,
        colors,
        shader("Leaf mesophyll", 0.26 if kind != "spruce" else 0.14, 0.059),
    )


def scaffold():
    # Height, radius, and shoot lengths generated in characteristic local units.
    global base, green, scl, leaflen, leafwidth, density, hanging
    #                   wood sRGB      foliage sRGB   unit  blade width  sprays  pendulous
    config = {
        "beech_a": ((108, 100, 82), (132, 159, 77), 1.0, 0.176, 0.72, 13, False),
        "beech_b": ((124, 117, 98), (139, 165, 79), 0.955, 0.17, 0.72, 13, False),
        "birch_a": ((221, 211, 185), (157, 177, 97), 0.79, 0.104, 0.69, 8, True),
        "alder_a": ((92, 79, 65), (121, 154, 78), 0.72, 0.147, 0.78, 11, False),
        "alder_b": ((100, 92, 72), (145, 167, 93), 0.695, 0.159, 0.48, 11, True),
        "walnut_a": ((99, 86, 70), (131, 160, 77), 0.71, 0.169, 0.67, 16, False),
        "plum_a": ((91, 74, 61), (123, 150, 68), 0.326, 0.076, 0.59, 8, False),
        "bush_a": ((108, 84, 57), (139, 167, 73), 0.202, 0.071, 0.71, 9, False),
        "bush_b": ((105, 91, 59), (150, 170, 78), 0.18, 0.063, 0.51, 9, False),
    }
    b, g, scl, leaflen, leafwidth, density, hanging = config[name]
    base, green = rgb(b), rgb(g)
    if kind in ("beech", "birch"):
        birch = kind == "birch"
        h = 16.1 if birch else 19.3
        trunk = limb(
            O,
            V((U(-0.82, 0.82), U(-0.83, 0.83), h)),
            0.164 if birch else 0.338,
            base,
            0,
            0.015,
            108 if birch else 30,
            11,
            0.12,
            birch,
        )
        # The low branches seek the open verge. Upper forks compete for the leader.
        start = 5.45 if birch else 3.58
        angle = U(0, tau)
        n = 26 if birch else 38
        for i in range(n):
            t = (i + R() * 0.55) / n
            p = at(trunk, (start + (h - start) * t) / h)
            a = angle + i * GOLD + U(-0.35, 0.35)
            if i < 4 and not birch:
                a = U(-1.32, 1.32)
            width = (2.12 if birch else 3.78) * (1 - 0.65 * t**4) * U(0.65, 1.22)
            if name == "beech_b":
                width *= 0.87
            rise = U(-0.37, 2.47) + t * 1.42
            if i < 3 and not birch:
                rise = U(-0.67, 0.28)
            branch(p, a, width, rise, 0.092 if birch else 0.135, 1.0 - 0.25 * t)
        for j in range(3 if birch else 5):
            a = GOLD * j + angle
            p = at(trunk, U(0.32, 0.62))
            fork = limb(
                p,
                radial(a) * U(1.1, 2.5) + UP * (h - p.z - U(0.5, 4.3)),
                0.105 if birch else 0.184,
                base,
                0.3,
                0.036,
                12,
                7,
                0.13,
                birch,
            )
            for i in range(7):
                b = a + U(-1.72, 1.72)
                branch(at(fork, 0.22 + 0.127 * i), b, U(0.73, 2.3) * scl, U(0.7, 2.5) * scl, 0.084, 0.8)
    else:
        # Coppice stools and garden trees have a spreading vase of leaders.
        garden = kind in ("walnut", "plum")
        short = kind == "bush"
        root = O
        if garden:
            root = limb(
                O,
                V((0.13, -0.15, 2.05 if kind == "walnut" else 0.91)),
                0.325 if kind == "walnut" else 0.126,
                base,
                0,
                0.028,
                9,
                11,
                0.68,
            )[-1]
        stems = {"alder_a": 5, "alder_b": 6, "walnut_a": 9, "plum_a": 5, "bush_a": 11, "bush_b": 13}[
            name
        ]
        angle = U(0, tau)
        for j in range(stems):
            a = angle + GOLD * j + U(-0.44, 0.44)
            spread = U(1.8, 3.68) * scl if j else 0.5 * scl
            if garden:
                spread *= 1.31
            if short:
                spread *= 1.14
            rise = (H - root.z) * U(0.45, 0.79) if j else (H - root.z) * 0.845
            if short:
                rise *= 1 if j < 3 else 0.63
                spread *= 1.64 if j >= 3 else 0.52
            if kind == "walnut":
                rise = H * (0.66 if not j else 0.52 + 0.10 * R()) - 0.39 * spread
            if not garden:
                root = radial(a) * U(0.15, 0.55) * scl
            r = U(0.14, 0.255) * scl if not short else U(0.065, 0.118) * scl
            fork = limb(root, radial(a) * spread + UP * rise, r, base, 0.71 * scl, 0.055, 10, 7)
            n = 5 if short else (9 if garden else 10)
            for i in range(n):
                t = (i + R() * 0.5) / n
                p = at(fork, (0.01 if short else 0.17) + (0.99 if short else 0.83) * t)
                b = a + U(-1.8, 1.8) if j else a + GOLD * i
                width = U(1.0, 3.1) * scl * (1 - 0.55 * t**3)
                up = U(-0.52, 2.15) + t * 1.32
                if kind == "plum":
                    up += 0.44
                if short:
                    up += 0.23 if i else -0.34
                branch(p, b, width, up * scl, r * 0.53, U(0.77, 1.12) if not short else U(0.59, 0.92))

        if short:
            for j in range(11):
                a = j * GOLD
                p = radial(a) * scl * U(0.9, 2.2)
                branch(p, a, U(2.8, 5.1) * scl, U(0.37, 2.67) * scl, 0.046 * scl, 0.45)
        if kind == "walnut":
            for j in range(9):
                a = j * GOLD
                path = limb(
                    root, UP * U(4.3, 6.5) + radial(a) * U(0.8, 1.74), 0.105, base, 0.15, 0.042, 10, 6
                )
                branch(path[-1], a, U(0.55, 1.49), U(0.7, 1.68), 0.059, 1.04)


def branch(p, a, width, rise, r, factor):
    d = radial(a)
    span = scl * factor
    path = limb(
        p,
        d * width + UP * rise,
        r * factor,
        base if kind != "birch" else rgb((120, 103, 83)),
        U(0.22, 0.89) * span,
        0.07,
        7,
        6,
    )
    tint = green * U(0.76, 1.24) * np.array([U(0.86, 1.15), 1, U(0.84, 1.15)])
    for i in range(7):
        t = 0.23 + 0.77 * i / 6
        turn = (-1) ** i * U(0.55, 1.46) if i < 6 else U(-0.44, 0.44)
        vec = radial(a + turn) * U(1.05, 2.34) * span + UP * U(-0.8, 1.57) * span
        if hanging:
            vec.z += 0.31 * span
        if kind == "beech" and p.z < 6:
            vec.z -= 0.52 * span
        tw = limb(
            at(path, t),
            vec,
            0.028 * span,
            base * 0.65 if kind != "birch" else rgb((87, 69, 51)),
            U(0.12, 0.6) * span,
            0.095,
            5,
            4,
        )
        for j in range(5):
            f = 0.21 + j * 0.195
            turn2 = a + turn + (-1) ** j * U(0.34, 1.35)
            side = radial(turn2)
            v = (side * U(0.45, 1.28) + UP * U(-0.45, 0.88)) * span
            twig = limb(at(tw, f), v, 0.012 * span, rgb((83, 74, 48)), 0.1 * span, 0.088, 3, 3)
            c = tint * U(0.74, 1.24)
            for k in range(density):
                u = (k + R()) / density
                angle = turn2 + U(-2.27, 2.27)
                b = radial(angle)
                size = span * U(0.39, 0.97)
                vec = (b * U(0.42, 1.03) + UP * U(-0.45, 0.87)) * size
                sag = size * U(0.025, 0.38)
                if hanging:
                    vec *= 0.7
                    sag = size * U(0.83, 2.51)
                spray(
                    at(twig, u),
                    vec,
                    I(8, 13) if not hanging else I(12, 19),
                    leaflen,
                    leafwidth,
                    c * U(0.79, 1.18),
                    sag,
                )


def spruce():
    # Annual whorls carry flattened fans of secondary branches. Older, heavier
    # laterals sag under the bough, while the tips turn back toward the sky.
    broad = name.endswith("b")
    stem = rgb((93, 72, 51))
    green = rgb((107, 131, 72) if broad else (97, 121, 71))
    trunk = limb(O, V((0.13, -0.18, 20.11)), 0.323, stem, 0, 0.005, 48, 11, 0.032)
    z = 1.37
    offset = U(0, tau)
    while z < 19.57:
        t = z / 20
        pitch = U(0.41, 0.69) if broad else U(0.48, 0.78)
        whorl = I(5, 8) if t < 0.78 else I(4, 6)
        whorl_size = (5.15 if broad else 4.38) * (1 - t) ** 0.86 * min(1, 0.81 + 1.37 * t)
        offset += U(0.39, 1.38)
        for i in range(whorl + 3):
            fill = i >= whorl
            a = offset + i * tau / whorl + U(-0.19, 0.19) + (1.6 if fill else 0)
            pos = z + (U(0.14, 0.43) if fill else U(-0.13, 0.13))
            p = at(trunk, min(1, pos / 20.11))
            d = radial(a)
            width = whorl_size * U(0.77, 1.13) * (0.66 if fill else 1.0)
            rise = (U(-0.26, 0.055) + 0.37 * t**2) * width
            bend = width * U(0.02, 0.119)
            if z < 2:
                rise = max(rise, 1.46 - z)
            path = limb(p, d * width + UP * rise, 0.014 * width + 0.005, stem, -bend, 0.033, 9, 5)
            color = green * U(0.79, 1.27) * (1 + 0.29 * t)
            n = int(8 + 5.1 * width)
            for j in range(n):
                f = 0.115 + 0.885 * (j + R() * 0.66) / n
                origin = at(path, f)
                a1 = a + (-1) ** j * U(0.48, 1.34)
                length = (0.24 + 0.215 * width) * (1.21 - 0.83 * f) * U(0.64, 1.29) * min(1, width * 2)
                dip = U(0.14, 0.94) * (1 - t) ** 0.6
                delta = radial(a1) * length + UP * (length * (0.36 * f**4 + 0.37 * t - dip))
                limb2 = limb(origin, delta, 0.008 + 0.004 * length, stem, -length * 0.15, 0.042, 4, 3)
                for k in range(7):
                    start = at(limb2, (k + R() * 0.8) / 7)
                    a2 = a1 + (-1) ** k * U(0.44, 1.51)
                    size = U(0.15, 0.32) * (0.68 + 0.35 * length) * min(1, width * 1.7)
                    drop = U(0.4, 2.45) * (1 - t) ** 0.41
                    if broad:
                        drop *= 1.35
                    v = radial(a2) * size + UP * size * (U(-0.34, 0.34) + 0.72 * t - drop)
                    # A short backbone with staggered, needle-bearing spurs.
                    c = color * U(0.76, 1.19)
                    spray(start, v, 13, 0.093, 0.34, c, -size * 0.16)
                    # Hanging combs on older whorls, with small lateral spurs.
                    if k in (2, 5) and j % 3 and t < 0.78:
                        fall = (1 - t) ** 0.81 * (0.34 + 0.31 * (j % 5) / 4 + (0.19 if broad else 0))
                        tail = radial(a2) * 0.08 - UP * fall
                        spray(start, tail, 32, 0.089, 0.38, c * 0.89, -0.052)
                        for m in range(5):
                            u = (m + 0.5) / 5
                            shoot = radial(a2 + (-1) ** m) * 0.074 - UP * (fall * 0.3)
                            spray(
                                start + u * tail + UP * (0.052 * u * u),
                                shoot,
                                11,
                                0.068,
                                0.36,
                                c,
                                -0.04,
                            )
                    for spur in range(3):
                        u = U(0.12, 0.96)
                        b = start + v * u + UP * (size * 0.16 * u * u)
                        dv = radial(a2 + (-1) ** spur * U(0.4, 1.4)) * size * 0.53 + UP * size * U(
                            -1.1, 0.23
                        )
                        spray(b, dv, 9, 0.078, 0.32, c * U(0.9, 1.29), -0.033)
        z += pitch * min(1, 0.56 + (1 - t) * 2)
    for i in range(62):
        v = radial(i * GOLD) * U(0.028, 0.117) + UP * U(0.05, 0.235)
        spray(at(trunk, 0.96 + 0.04 * i / 62), v, 12, 0.063, 0.3, green * 1.32)


def meadow():
    # Several overlapping tussocks. Root density, wind bend, and flowering
    # heights vary in patches, including the back side of the clump.
    variety = "abc".index(name[-1])
    vv, ff, cc = [], [], []

    def blade(p, a, h, reach, bend, width, col, twist=0.5):
        side = radial(a + pi / 2)
        d = radial(a)
        n = len(vv)
        for j in range(6):
            t = j / 5
            centre = p + UP * (h * t - bend * t * t) + d * reach * (0.23 * t + 0.77 * t * t)
            w = (side * cos(t * twist) + d * sin(t * twist)) * width * (1 - t**1.7) * 0.5
            vv.extend([tuple(centre + w), tuple(centre - w)])
            cc.extend([col * (0.46 + 0.87 * t), col * (0.53 + 0.73 * t)])
            if j:
                k = n + j * 2
                ff.extend([(k - 2, k - 1, k), (k, k - 1, k + 1)])
        return centre

    def petal(p, v, across, c):
        k = len(vv)
        vv.extend([tuple(p), tuple(p + 0.64 * v - across), tuple(p + v), tuple(p + 0.64 * v + across)])
        ff.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])
        cc.extend([c * 0.74, c * 1.09, c * 1.12, c])

    def flower(p, r, col, disc):
        normal = (UP + jitter(0.89)).normalized()
        x = normal.orthogonal().normalized()
        y = normal.cross(x)
        for j in range(11):
            angle = j * tau / 11
            v = x * cos(angle) + y * sin(angle)
            petal(
                p, (v + normal * U(-0.19, 0.39)) * r, normal.cross(v) * (0.23 * r), col * U(0.84, 1.19)
            )
        for j in range(6):
            v = x * cos(j * pi / 3) + y * sin(j * pi / 3)
            petal(p + normal * r * 0.1, v * r * 0.38, normal.cross(v) * r * 0.19, disc)

    warm = rgb((191, 169, 93))
    straw = rgb((214, 195, 128))
    white = rgb((251, 246, 218))
    yellow = rgb((255, 194, 28))
    colors = [(131, 162, 65), (153, 167, 77), (110, 149, 58)]
    for i in range([88, 72, 107][variety]):
        a = GOLD * i
        r = 0.59 * sqrt(R())
        origin = radial(a) * r
        height = H * U(0.29, 0.86) * (1 - 0.67 * (r / 0.59) ** 2) * (1 + 0.21 * cos(a * 2 + variety))
        c = rgb(colors[variety]) * U(0.57, 1.32)
        if R() < [0.09, 0.27, 0.06][variety]:
            c = warm * 0.84
        for j in range(I(24, 48)):
            p = origin + radial(U(0, tau)) * U(0.003, 0.066)
            d = U(0, tau)
            h = height * U(0.41, 1.33)
            bend = U(0.13, 0.85)
            blade(
                p, d, h, h * U(0.25, 1.04), h * bend, U(0.005, 0.016), c * U(0.6, 1.25), U(-1.95, 1.95)
            )
        if i % 3 == 0:
            # Dock-like broad leaves among the grasses
            for j in range(9):
                blade(
                    origin,
                    U(0, tau),
                    height * 0.63,
                    U(0.08, 0.23),
                    height * U(0.14, 0.48),
                    U(0.027, 0.061),
                    rgb((95, 133, 48)) * U(0.69, 1.38),
                    U(-1.5, 1.5),
                )
    for i in range([87, 151, 54][variety]):
        a = U(0, tau)
        p = radial(a) * (0.55 * sqrt(R()))
        h = H * U(0.43, 0.92) * (1 - 0.52 * (p.length / 0.56) ** 2) + 0.063 * cos(3 * a + variety)
        d = radial(U(0, tau)) * U(0.015, 0.26)
        c = warm * U(0.68, 1.24) if R() < 0.54 else rgb((147, 159, 65))
        axis = limb(p, d + UP * h, 0.0023, c, 0, 0.012, 5, 3, 0.46)
        for j in range(3):
            blade(at(axis, U(0.07, 0.58)), U(0, tau), h * 0.33, U(0.07, 0.16), h * 0.24, 0.008, c)
        length = U(0.072, 0.17)
        for j in range(13):
            v = d * 0.4 + UP * length
            s = axis[-1] + v * (j / 13)
            side = radial(j * GOLD)
            w = (side * U(0.008, 0.042) + v * 0.29) * (1 - 0.61 * j / 13)
            petal(s, w, radial(j * GOLD + pi / 2) * 0.0032, straw * U(0.54, 1.25))
            petal(s, v * 0.17, side * 0.0024, c)
    for i in range([39, 21, 32][variety]):
        a = U(0, tau)
        p = radial(a) * (0.49 * sqrt(R()))
        h = H * U(0.48, 1.03) * (1 - 0.32 * (p.length / 0.49) ** 2)
        d = radial(U(0, tau)) * U(0.03, 0.18)
        c = rgb((101, 140, 49)) * U(0.75, 1.24)
        axis = limb(p, d + UP * h, 0.0036, c, 0, 0.025, 7, 4, 0.39)
        for j in range(9):
            t = U(0.04, 0.77)
            blade(
                at(axis, t),
                U(0, tau),
                U(0.053, 0.145),
                U(0.05, 0.117),
                U(0.024, 0.098),
                U(0.015, 0.043),
                c,
                U(-1.5, 1.5),
            )
        if (i % 3 == 0 and variety == 0) or (variety == 1 and i % 2):
            # Roughly flat, compound white umbels
            for j in range(16):
                side = radial(j * GOLD)
                v = side * U(0.006, 0.064) + UP * U(0.022, 0.048)
                tip = axis[-1] + v
                petal(axis[-1], v, radial(j * GOLD + pi / 2) * 0.0017, c)
                for m in range(4):
                    flower(tip + jitter(0.009), U(0.005, 0.011), white, white * 0.8)
        else:
            col = [white, rgb((172, 148, 237)), yellow][variety]
            for j in range(I(2, 4)):
                t = U(0.67, 1)
                v = radial(j * GOLD + a) * U(0.026, 0.093) + UP * U(0.038, 0.124)
                tip = limb(at(axis, t), v, 0.00169, c, 0, 0.048, 3, 3, 0.68)[-1]
                flower(tip, U(0.017, 0.029), col, yellow * 0.72)
    mesh("Meadow", vv, ff, cc, shader("Grass and corollas", 0.32, 0.069))


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = args.samples
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = False
    sc.cycles.device = "CPU"
    sc.cycles.max_bounces = 1
    sc.cycles.transparent_max_bounces = 24
    sc.render.use_persistent_data = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = 256
    sc.render.resolution_y = 256 if kind == "weeds" else 512
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "16"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.55, 0.7, 1, 1)
    bg.inputs[1].default_value = 0.75
    light = bpy.data.lights.new("s", "SUN")
    light.energy = 3.4
    light.color = (1, 0.94, 0.84)
    light.angle = 0.02
    lo = bpy.data.objects.new("s", light)
    sc.collection.objects.link(lo)
    az, el = math.radians(225), math.radians(42)
    fr = V((sin(az) * cos(el), cos(az) * cos(el), sin(el)))
    lo.rotation_euler = (-fr).to_track_quat("-Z", "Y").to_euler()
    cd = bpy.data.cameras.new("c")
    cd.type = "ORTHO"
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def fit(sc):
    obs = [o for o in sc.objects if o.type == "MESH"]
    verts = []
    for ob in obs:
        v = np.empty((len(ob.data.vertices), 3), np.float32)
        ob.data.vertices.foreach_get("co", v.ravel())
        verts.append(v)
    if kind == "weeds":
        # Let the outer blades bend along the rim of the patch. A lone
        # projecting seed head shouldn't set the width for every heading.
        for ob, v in zip(obs, verts):
            r = np.hypot(v[:, 0], v[:, 1])
            v[:, :2] /= (1 + (r[:, None] / 0.57) ** 14) ** (1 / 14)
            ob.data.vertices.foreach_set("co", v.ravel())
            ob.data.update()
    if kind == "walnut":
        # Train the outer scaffolds into a broad dome, retaining local lobes.
        for ob, v in zip(obs, verts):
            r2 = v[:, 0] ** 2 + v[:, 1] ** 2
            v[:, 2] += np.clip((v[:, 2] - 3.5) * 0.23, 0, 1) * (0.41 - 0.071 * r2)
            ob.data.vertices.foreach_set("co", v.ravel())
            ob.data.update()
    top = max(float(v[:, 2].max()) for v in verts)
    scale = H / top
    radius = max(float(np.hypot(v[:, 0], v[:, 1]).max()) for v in verts)
    xy = 0.75 / radius if kind == "weeds" else scale
    for ob in obs:
        ob.scale = (xy, xy, scale)
    # Use the largest actual projection including diagonal views.
    extent = max(
        float(np.abs(v[:, 0] * cos(i * pi / 4) - v[:, 1] * sin(i * pi / 4)).max())
        for v in verts
        for i in range(4)
    )
    frame = 1.58 if kind == "weeds" else max(H * 1.02, 4 * extent * xy * 1.05)
    frame = math.ceil(frame * 100) / 100
    stats = {"height": H, "frame": frame, "triangles": sum(len(o.data.polygons) for o in obs)}
    print("SIZE", name, stats, flush=True)
    (folder / (name + ".json")).write_text(json.dumps(stats))
    return frame


def bake():
    global name, kind, H, rng, wood, faces, bark, shoots
    for name, (H, seed) in plants.items():
        if args.names and name not in args.names:
            continue
        start = time.time()
        kind = name.split("_")[0]
        random.seed(seed)
        rng = np.random.default_rng(seed)
        sc, cam = setup()
        wood, faces, bark, shoots = [], [], [], []
        if kind == "spruce":
            spruce()
        elif kind == "weeds":
            meadow()
        else:
            scaffold()
        if wood:
            mesh("Framework", wood, faces, bark, shader("Bark", 0, 0.045), True)
        if shoots:
            leafmesh()
        frame = fit(sc)
        cam.data.ortho_scale = frame
        print("BUILT", name, time.time() - start, flush=True)
        for i in args.views:
            a = i * pi / 4
            d = V((sin(a), cos(a), 0))
            cam.location = d * 50 + UP * (frame / 2)
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = str(folder / f"{name}_{i}.png")
            bpy.ops.render.render(write_still=True)
            print("BAKED", name, i, time.time() - start, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--names", nargs="+", choices=list(plants))
    parser.add_argument("--views", type=int, nargs="+", default=range(8))
    parser.add_argument("--samples", type=int, default=40)
    parser.add_argument("--dir", default="work/raw")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    folder = ROOT / args.dir
    folder.mkdir(exist_ok=True, parents=True)
    bake()
