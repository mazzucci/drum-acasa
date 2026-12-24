# DN1A · July roadside vegetation

The set contains 14 plant variants and 112 straight-alpha sRGB PNGs. Each variant has eight views of a single procedural Blender model. All measurements are in metres.

## Using the images

- Load `out/NAME_0.png` through `out/NAME_7.png`. The suffix is the camera position around the trunk, clockwise from north. The order is N, NE, E, SE, S, SW, W, NW.
- Read `out/sizes.json` for the actual plant height (`height`) and the full orthographic image height (`frame`). Place the bottom midpoint of the image at the planting point. A tree or shrub uses a quad of width `frame / 2` and height `frame`. Each grass clump uses a square of side `frame`. The transparent headroom is part of the scale.
- The 88 tree and shrub images are 256 × 512. The 24 meadow images are 256 × 256. The three meadow patches fit within a 1.50 m diameter. The measured grass spans across all 24 headings range from 1.48 to 1.51 m at the exported resolution.
- Use the PNGs as sRGB color with straight alpha. Lighting is baked. Avoid applying a second directional light. A plain billboard costs two triangles. No 3D mesh is needed at runtime.
- `preview.jpg` pairs a southwest camera view on sky blue with an east view on forest green. `angles.jpg` shows each of the 112 images twice, filtered to half size on both backgrounds. The panels show detail at different scales.

## Inventory

The source triangle column counts faces in the temporary, fully triangulated Blender model, once per variant. File sizes are in bytes. The range is for individual views and the last column covers all eight PNGs.

| Name | Height | Frame | Source triangles | PNG range | Eight PNGs |
| --- | ---: | ---: | ---: | ---: | ---: |
| `beech_a` | 22.6 | 31.74 | 1,738,841 | 142,918–161,987 | 1,210,591 |
| `beech_b` | 20.9 | 25.96 | 1,736,941 | 156,847–175,719 | 1,347,830 |
| `birch_a` | 18 | 22.32 | 972,529 | 134,975–159,681 | 1,153,017 |
| `spruce_open_a` | 20 | 20.4 | 3,969,294 | 152,948–171,901 | 1,286,919 |
| `alder_a` | 14.6 | 25.47 | 1,015,763 | 122,577–138,954 | 1,030,708 |
| `alder_b` | 12.7 | 22.84 | 1,681,274 | 125,868–138,111 | 1,048,811 |
| `walnut_a` | 11 | 23.58 | 2,614,642 | 84,592–99,192 | 725,580 |
| `spruce_open_b` | 20 | 23.07 | 4,691,574 | 144,435–163,659 | 1,219,036 |
| `plum_a` | 5 | 10.17 | 678,607 | 79,451–93,108 | 690,009 |
| `bush_a` | 2.7 | 7.86 | 1,110,521 | 73,616–86,558 | 639,860 |
| `bush_b` | 2.25 | 6.78 | 1,277,565 | 67,825–83,858 | 603,086 |
| `weeds_a` | 0.76 | 1.58 | 82,917 | 73,990–81,840 | 626,454 |
| `weeds_b` | 0.89 | 1.58 | 73,379 | 87,094–90,005 | 709,883 |
| `weeds_c` | 0.64 | 1.58 | 57,395 | 63,380–65,692 | 515,345 |

The runtime PNGs occupy 12,807,129 bytes (12.21 MiB). The source models total 21,701,242 triangles. `out/sizes.json` is 831 bytes, `preview.jpg` is 1,540,553 bytes and `angles.jpg` is 2,426,780 bytes.

## Rebuild

Run `./rebuild.sh` here. It defaults to the supplied Blender and Python paths. Override `BLENDER` and `PYTHON` for another installation. This bake used Blender 5.3.1 on CPU, NumPy, Pillow and SciPy. The preview labels use the installed Liberation Sans family with a Pillow fallback. No font file is distributed. The scripts make no network requests and require no reference images.

1. `bake.py` seeds each plant independently. It builds tapering stem rings, curved scaffold branches, individual folded leaf meshes, hanging shoots, spruce whorls, grass ribbons, seed heads and flower petals. It writes 16-bit intermediate renders and mesh statistics to `work/raw/`.
2. `finish.py` adjusts contrast by local foliage brightness, extends the nearest reliable RGB into every transparent texel, and exports 8-bit RGBA with the original coverage. It writes the size manifest and overview, and prints the inventory table.
3. `review.py` reopens all PNGs and checks the filename set, dimensions, ground contact, frame clearance, projected height, partial coverage, RGB bleed and mirrored silhouettes of opposite views. It produces the heading sheet with separate RGB and alpha box filtering.

For a quick look at one model, run the following in this directory. Draft views have their own destination so they cannot replace production samples.

```sh
"${BLENDER:-blender}" -b --python-exit-code 1 --python bake.py -- --names birch_a --views 5 2 --samples 8 --dir work/draft
```

The camera and illumination follow the supplied `imp.py`. East is +X, north is +Y and up is +Z. Each camera is 50 m away, level at half frame height. The sun stays at azimuth 225° and elevation 42°, with energy 3.4, RGB (1, 0.94, 0.84) and angle 0.02 rad. The sky uses (0.55, 0.7, 1) at strength 0.75. Frames include the widest of the eight projections and are rounded up to centimetres. Cycles uses Standard color management, 40 samples, one indirect bounce and no denoising to keep the smallest foliage gaps.

## Sources and visual checks

All plant geometry, surface colors and bark patterns are original procedural work in this folder. There are no imported plant meshes, photographs, twig cutouts or other third-party assets in the sprites. No Poly Haven or ambientCG files were needed.

All 15 supplied KartaView photographs in `refs/` are visual references by their respective contributors under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). No pixels from them enter the generator or the deliverables. The local `imp.py` supplied the game camera and lighting convention.

Four rounds of preview renders targeted the low forest edge at km 9.27 and 12.69, silver bark and pale seed heads at km 9.71, the dark spruce skirts at km 17.11 and 17.26, and village crowns at km 2.17 and 20.52. Adjustments included lower side limbs, a more domed walnut, hanging spruce branchlets, low shrub shoots, a lighter birch crown and warmer sunlit foliage.

## Limits

- The models represent local growth habits. They do not identify individual trees at surveyed positions. `alder_b` has the more pendulous, willow-like habit.
- The spruce needles and fine meadow flowers are grouped or enlarged for legibility. Up close the spruce whorls can look regular and fine twigs can shimmer. The white birch leader is fairly straight.
- The eight level views do not supply overhead coverage, parallax within a crown or moving shadows. Adjacent headings can pop on a hard switch. Ground shadows and planting into sloping terrain belong to the game.
