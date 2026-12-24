# DN1A player car · Măneciu to Cheia

Early 1970s Dacia 1300, pale blue, left-hand drive. Both plates read **PH 06 DOR**. The grille, boot, steering boss, wheels, tyres and luggage carry no maker identification.

## Delivery

| Model | Bytes | Triangles | Mesh primitives | Embedded PNGs |
| --- | ---: | ---: | ---: | ---: |
| [car.glb](car.glb) | 5,750,960 | 106,752 | 80 | 14 |
| [car_lod.glb](car_lod.glb) | 796,688 | 12,052 | 41 | 2 |

| Render | Pixels | Bytes | Contents |
| --- | ---: | ---: | --- |
| [preview.jpg](preview.jpg) | 2442 × 1394 | 739,179 | Loaded rear and front, orthographic side without rack, driver's view |
| [beauty.jpg](beauty.jpg) | 1920 × 1181 | 822,207 | Afternoon sun on asphalt, with roadside trees and shadows |
| [reflections.jpg](reflections.jpg) | 2004 × 636 | 212,843 | Two stripe tests with a temporarily more reflective finish |
| [match_quarter.jpg](match_quarter.jpg) | 2166 × 800 | 361,436 | Passenger-side front three-quarter |
| [match_blue.jpg](match_blue.jpg) | 2006 × 889 | 461,707 | Driver-side front three-quarter |
| [match_front.jpg](match_front.jpg) | 2024 × 913 | 529,814 | Front |
| [match_side.jpg](match_side.jpg) | 2602 × 758 | 443,807 | Side, shared Renault 12 body |
| [match_quarter_rear.jpg](match_quarter_rear.jpg) | 2408 × 903 | 531,966 | Rear three-quarter |
| [match_rear.jpg](match_rear.jpg) | 1648 × 829 | 316,783 | Rear, viewed from above and slightly to one side |

## In Three.js

- One unit is one metre. The ground origin is halfway between axles. glTF uses +Y up, −Z forward, left at negative X. The frontmost point is Z −2.090 and the tail is Z +2.250. Body width is 1.636 m, roof height 1.435 m and nominal ground clearance 0.140 m. Allow 1.761 m across the full model including the single round mirror, and 1.836 m height with luggage.
- Wheelbase is 2.441 m. I used the specified **1.312 m track on both axles**. The rear arches sit lower over the tyres to give the tucked rear stance. Hub positions are X ±0.656, Y 0.289, Z ±1.2205. Front Z is negative. Tyre section is 155 mm, rolling radius 0.289 m, nominal rim diameter 13 inches.
- Both files expose `body`, `glass`, `chrome`, `lights_head`, `lights_brake`, `wheel_fl`, `wheel_fr`, `wheel_rl`, `wheel_rr`, `steering_wheel`, `interior` and `rack`. Roll each road wheel about local X. Apply steering-wheel rotation around local Z relative to its tilted rest quaternion. Hiding `rack` removes the feet, rails and load together. The circular fuel cover sits beside the rear plate.
- Traverse the named nodes to reach their individual material groups. Recolour material `paint` (sRGB `#72c2e9`) while keeping its maps and clearcoat. Clone shared materials before changing a single car or switching a lens to a brighter emissive state. The glass uses alpha blending. Paint, chrome and mirrors need environment lighting.
- The cockpit preview camera is at (−0.365, 1.176, 0.218) in glTF coordinates, aimed at (−0.166, 0.770, −0.840). A wide lens and a small fill light show the wheel and passenger side together.
- Both GLBs use float attributes and 16-bit indices, with no geometry compression or external files. The sole extension is `KHR_materials_clearcoat`. The largest image is 2048 × 640. The distance model keeps the plate and plaid maps and resamples the same body curves with simpler trim, wheels, load and cabin.

## How the shape was checked

I reviewed all 20 supplied photographs before building the body. The new geometry uses longitudinal splines for the shoulder, sills and taper, lofted cross-sections for the wings, separate bowed glass and roof surfaces, and a dished rear deck. The door openings and shut lines use trimmed surfaces, recessed edges and dark returns. The creased bonnet, raked front panel, grille, lamps and bumpers are separate surfaces.

1. The first front, rear, profile and camera renders exposed the wheel-well intrusions, flat wheel faces and abrupt front wing transition. I corrected the inner panels and rim sections, adjusted ride height and reshaped the wing.
2. The next exterior, cabin and reflection passes showed a pinch in the rear quarter and hard changes at the valances. I revised the surface transitions, closed the rear wheel housing and refined the seals and seams.
3. The third pass included head-on and striped views. I refined the shoulder rise, bonnet stamping, bumper returns, lamp surrounds, wipers, vents and tyre shoulders. Later checks used daylight, both levels of detail and a WebGL2 render. I closed the distance model's exposed rear door card and pillar edges and retained the rim slots and mudflaps.

### Camera fit

On each comparison sheet the **teal line** is the render silhouette over the photograph. The **orange line and dots** are the hand-traced photo boundary over the render. Both halves use the same crop and scale. All views use one rigid car with the luggage rack hidden.

`survey.py` records visible hub faces, lamp centres, screen and roof corners, handles and other landmarks at 1280 px image width. A robust least-squares fit estimates orientation, translation and focal length for a centred pinhole camera. Blender uses that camera directly. No image stretching or per-view changes to the body are used. RMS below measures the two-dimensional landmark reprojection error.

`traces.py` stores a separate set of hand-picked outline samples. `proof.py` measures the shortest distance from each sample to the render's outer boundary at 50% alpha. It converts distances to a percentage of 4.34 m projected at the camera depth of the car centre, using focal length in pixels × 4.34 / depth. This gives the front and rear views the same physical reference as the side view.

| View | Landmarks | RMS px | Within 2% | Median | 90th percentile | 95th percentile | Largest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Front three-quarter | 27 | 9.73 | 63 / 67 | 0.67% | 1.45% | 1.97% | 2.27% |
| Blue front three-quarter | 29 | 9.53 | 60 / 60 | 0.51% | 1.40% | 1.60% | 1.79% |
| Front | 19 | 9.06 | 63 / 63 | 0.49% | 1.36% | 1.72% | 1.98% |
| Side | 23 | 9.90 | 64 / 67 | 0.44% | 1.39% | 1.77% | 2.58% |
| Rear three-quarter | 25 | 12.03 | 57 / 64 | 0.47% | 2.00% | 2.19% | 2.98% |
| Rear | 18 | 9.99 | 47 / 50 | 0.63% | 1.56% | 2.14% | 3.02% |

**354 of 371 samples (95.4%)** fall within 2%. This is a sampled, one-way contour check. It does not establish a maximum error between samples or validate hidden surfaces. The largest rear-view error is at the photographed passenger-side mirror. The model has one driver-side mirror. Other misses include the mudflaps, lower valance, tyre contact areas, exhaust and bumper ends. The source cars vary in trim, load and ride height. Lens distortion and original camera crops are unknown.

## Build and verification

Run `./build.sh` to generate both GLBs and run offline validation. No photos, previous meshes, Blender installation or network connection are needed for this step. The default Python is `/mnt/data/projects/drive-lab/venv/bin/python`. Override `PYTHON` to use another interpreter with the packages in [requirements.txt](requirements.txt).

Run `./build.sh preview` to include the six camera fits, Blender Cycles renders and all JPEGs. It defaults to Blender 5.3.1 at `blender` and the read-only Poly Haven library at `/mnt/data/projects/drive-lab/assets/src`. Override `BLENDER` and `ASSETS` as needed. The local scenery files are `asphalt_02_diff.jpg`, `asphalt_02_nor.jpg`, `gravel_floor_diff.jpg`, `aerial_grass_rock_diff.jpg` and the complete `island_tree_02` and `shrub_03` glTF folders. Sheet labels use the system Liberation Sans regular and bold fonts.

`sources.py` uses the supplied two matching photos when present. It retrieves missing comparisons and the HDRI one file at a time with curl, waits between Commons requests and checks SHA-256. Intermediates go to `work/` and `cache/`. Inspect `work/cameras.json`, `work/fit.json` and `work/results.json` for camera poses, residuals, counts, texture sizes and bounds.

| Source | Purpose |
| --- | --- |
| `build.py`, `mesh.py`, `finishes.py` | Assembly, ride height, tangent frames, texture generation and binary glTF output |
| `panels.py`, `fittings.py`, `wheels.py` | Shell, windows, shut lines, lamps, brightwork and running gear |
| `cabin.py`, `lod.py` | Cockpit, rack, luggage and separate distance mesh |
| `sources.py`, `survey.py`, `traces.py`, `proof.py` | Review inputs, calibrated cameras and annotated comparisons |
| `run.sh`, `render.py`, `scenery.py`, `sheet.py` | Reimport exported GLBs, light them and assemble review images |
| `validate.py`, `check.mjs`, `webgl.mjs` | Binary and image checks, Khronos validation, loader and browser tests |

Run `python package.py` after the preview build to create and verify `work/dn1a-player-car.zip` with both GLBs, review images, source scripts, notes and three JSON reports. Source photographs and rendering dependencies stay outside the archive.

Optional checks on Linux with Node 22 follow. They keep the test dependencies separate from the game.

```sh
mkdir -p work cache
npm --cache "$PWD/cache/npm" install --prefix "$PWD/work" --no-audit --no-fund --ignore-scripts \
  gltf-validator@2.0.0-dev.3.10 three@0.188.0 playwright-core@1.56.1 @sparticuz/chromium@141.0.0
node check.mjs
node webgl.mjs
```

The two files rebuilt byte-for-byte in a clean directory. The Python check decodes every PNG, reads back geometry, tests normals, tangents and indices, and checks the dimensions, node names and wheel pivots. The Khronos validator returned zero errors and zero warnings. Its informational messages concern non-power-of-two textures, supported in WebGL2. The Node loader check substitutes image headers for browser decoding. The separate Chromium test actually decodes the textures and renders both ends of both cars using Three.js r188 and WebGL2 via SwiftShader. All four frames reported zero GL errors. The test scene used 81 draw calls for the player car and 42 for the LOD, including the second pass for double-sided blended glass.

## Art sources and licensing

**Vehicle.** The included scripts generate the vehicle surfaces, light patterns, lettering, plate, tyre markings, gauges, fabrics, dust and normal maps. The project-supplied `previous/` scripts provided the original cabin, rack, luggage, material routines and GLB writer, adapted here. No external vehicle assets or reference-photo pixels are embedded in either GLB. Project code and models retain the project's licensing terms. No separate licence for the supplied code was stated.

**Lighting and scenery.** All external art in the studio and roadside renders is [Poly Haven CC0](https://polyhaven.com/license). Sources are Alexander Scholten's [Rural Asphalt Road](https://polyhaven.com/a/rural_asphalt_road), [Asphalt 02](https://polyhaven.com/a/asphalt_02), [Gravel Floor](https://polyhaven.com/a/gravel_floor), [Aerial Grass Rock](https://polyhaven.com/a/aerial_grass_rock), [Island Tree 02](https://polyhaven.com/a/island_tree_02) and [Shrub 03](https://polyhaven.com/a/shrub_03). The verge, grass blades, paint lines and roadside posts are generated for the beauty shot. The setting illustrates summer lighting and is not a surveyed location on the DN1A.

**Comparison photographs.** The supplied `refs/credits.json` identifies Wikimedia Commons sources with individual licences. That manifest takes precedence here over the general KartaView description. The photographs appear only on the comparison sheets, cropped, masked, resized and annotated. The annotated photographs retain their respective licences, including ShareAlike where applicable. Keep these credits and the linked licences with redistributed comparisons.

| Comparison | Wikimedia Commons source | Author | Licence |
| --- | --- | --- | --- |
| Front three-quarter | [Buzau Dacia 1300 2](https://commons.wikimedia.org/wiki/File:Buzau_Dacia_1300_2.jpg) | Andrzej Otrębski | [CC BY-SA 4.0][sa4] |
| Blue front three-quarter | [Dacia (7907504152)](https://commons.wikimedia.org/wiki/File:Dacia_(7907504152).jpg) | Torsten Maue | [CC BY 2.0][by2] |
| Front | [Dacia-1300-20150503-aa-unreg-alx](https://commons.wikimedia.org/wiki/File:Dacia-1300-20150503-aa-unreg-alx.jpg) | Abrimaal | [CC BY-SA 4.0][sa4] |
| Rear three-quarter | [Dacia-1300-20150503-da-unreg-alx](https://commons.wikimedia.org/wiki/File:Dacia-1300-20150503-da-unreg-alx.jpg) | Abrimaal | [CC BY-SA 4.0][sa4] |
| Rear | [Dacia 1300 – Rear View](https://commons.wikimedia.org/wiki/File:Dacia_1300_-_Rear_View.jpg) | (G)jabz | [CC BY 4.0][by4] |
| Side | [Renault 12 profil](https://commons.wikimedia.org/wiki/File:Renault_12_profil.jpg) | A1AA1A | [CC BY-SA 4.0][sa4] |

Additional visual references, consulted only for proportions and details, include the supplied [1967 Renault 10 dashboard](https://commons.wikimedia.org/wiki/File:1967_Renault_10_UXT143-Dashboard.jpg) by ZidaneHartono, [CC BY-SA 4.0][sa4], and these Commons works.

- Simiprof, [Renault 12 dimensions](https://commons.wikimedia.org/wiki/File:Renault_12_dimensions.jpg), [CC0](https://creativecommons.org/publicdomain/zero/1.0/).
- (G)jabz, Dacia 1300 [front](https://commons.wikimedia.org/wiki/File:Dacia_1300_-_Front_View.jpg), [second front](https://commons.wikimedia.org/wiki/File:Dacia_1300_-_Front_View_(2).jpg), [second rear](https://commons.wikimedia.org/wiki/File:Dacia_1300_-_Rear_View_(2).jpg) and [wheel](https://commons.wikimedia.org/wiki/File:Dacia_1300_-_Wheel_View.jpg), [CC BY 4.0][by4].
- Orlovic, [Dacia 1300 1](https://commons.wikimedia.org/wiki/File:Dacia_1300_1.jpg), [CC BY-SA 3.0][sa3].
- Gabriel-Auras Products, Dacia 1300 [10](https://commons.wikimedia.org/wiki/File:Dacia_1300_10.jpg), [11](https://commons.wikimedia.org/wiki/File:Dacia_1300_11.jpg), [12](https://commons.wikimedia.org/wiki/File:Dacia_1300_12.jpg) and [13](https://commons.wikimedia.org/wiki/File:Dacia_1300_13.jpg), [CC BY-SA 2.0][sa2].
- Abrimaal, [Dacia-1300-20150503-bb-unreg-alx-crop](https://commons.wikimedia.org/wiki/File:Dacia-1300-20150503-bb-unreg-alx-crop.jpg), [CC BY-SA 4.0][sa4].
- Vauxford, 1971 Renault 12 TL [front](https://commons.wikimedia.org/wiki/File:1971_Renault_12_TL_Front.jpg) and [rear](https://commons.wikimedia.org/wiki/File:1971_Renault_12_TL_Rear.jpg), [CC BY-SA 4.0][sa4].
- Lebubu93, [Renault 12 TS ar](https://commons.wikimedia.org/wiki/File:Renault_12_TS_ar.jpg), [CC BY-SA 3.0][sa3].

## Remaining limitations

The large panels and glasshouse are photo-fitted approximations. The lower front corners, bumper returns and rear wheel openings are the least certain areas. Stripes still tighten abruptly at some panel junctions. The lamp optics use textured relief, the wheel slots use recessed-looking dark faces, and the underside and suspension are simplified. The dashboard borrows the supplied `int-02` cues from a different period car. The instruments are static, the mirrors sample the environment and the doors are fixed.

The LOD simplifies window corners, seams, wheel relief and the interior. Use it at distance. The isolated software WebGL2 test does not establish frame rate, transparency sorting, thin-trim aliasing, reflection quality or the best transition distance in the actual driving scene.

[sa4]: https://creativecommons.org/licenses/by-sa/4.0/
[sa3]: https://creativecommons.org/licenses/by-sa/3.0/
[sa2]: https://creativecommons.org/licenses/by-sa/2.0/
[by4]: https://creativecommons.org/licenses/by/4.0/
[by2]: https://creativecommons.org/licenses/by/2.0/
