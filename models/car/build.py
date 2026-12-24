"""Build the road and distance meshes in vehicle space."""

import mesh as M
from mesh import material
import panels as p, cabin, fittings as f, wheels, finishes
import numpy as np


def palette(hero=True):
    finishes.finishes("72c2e9", True)
    material("clear", "cfd5d4", 0.27, 0.41, coat=0.6)
    material("garnet", "96131a", 0.21, 0.35, coat=0.8)
    material("grille", "292c2e", 0.35, 0.46)
    material("steel", "b8b9b6", 0.35, 0.59)
    material("underbody", "383536", 0.61, 0.51)
    material("rubber", "31302e", 0.73)
    if hero:
        finishes.surface_maps()


def model():
    palette()
    for s in p.both:
        p.side(s)
        p.hood(s)
        f.valance(s)
        f.bumper(s)
        f.plate(s)
        for h in p.both:
            wheels.wheel(s, h)
    p.greenhouse()
    f.front_lights()
    f.tail_lights()
    f.hardware()
    cabin.interior()
    cabin.luggage()
    ride_height()
    M.save("car")


def ride_height():
    # Unladen ride height with a slight rise to the rear. Keep hubs and
    # roof datum fixed. Include the change of slope in the surface normals.
    for key, groups in M.parts.items():
        if key.startswith("wheel") or key == "rack":
            continue
        for chunks in groups.values():
            for v, t, n, uv in chunks:
                y, z = v[:, 1], v[:, 2]
                amount = 0.034 - 0.003 * y
                blend = np.clip((1.418 - z) / 0.41, 0, 1)
                blend = np.minimum(blend, np.clip((z - 0.14) / 0.14, 0, 1))
                slope = np.where(
                    (z > 0.14) & (z < 0.28),
                    amount / 0.14,
                    np.where((z > 1.008) & (z < 1.418), -amount / 0.41, 0),
                )
                n[:, 2] /= 1 + slope
                n[:, 1] += 0.003 * blend * n[:, 2]
                n /= np.linalg.norm(n, axis=1)[:, None]
                v[:, 2] += amount * blend
        if key == "steering_wheel":
            M.origins[key][2] += 0.034 - 0.003 * M.origins[key][1]
    skin = M.parts["body"]["paint"]
    w = max(abs(v[:, 0]).max() for v, *_ in skin)
    top = max(v[:, 2].max() for v, *_ in skin)
    for key in ["body", "glass", "chrome"]:
        for chunks in M.parts[key].values():
            for v, *_ in chunks:
                v[:, 0] *= 0.818 / w
                v[:, 2] -= (top - 1.435) * np.clip((v[:, 2] - 1.3) / 0.13, 0, 1)


if __name__ == "__main__":
    model()
    import lod

    lod.distance_model()
