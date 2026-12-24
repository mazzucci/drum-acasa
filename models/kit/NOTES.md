# DN1A · Măneciu to Cheia

Roadside furniture for a July afternoon. The 35 names below match the top-level glTF nodes. Each mesh uses one indexed primitive and one shared opaque PBR material. The full library contains **21,158 triangles and 38,362 indexed vertices**. No external resources, mesh compression, extensions, or animation are required.

## Deliverables

| File | Bytes | Contents |
| :--- | ---: | :--- |
| [kit.glb](kit.glb) | 7,704,268 | 35 independent meshes |
| [preview.jpg](preview.jpg) | 1,469,093 | 2720 × 3218 px |
| [compare.jpg](compare.jpg) | 2,538,017 | 2676 × 2599 px |

The atlas comprises three embedded 2,048 × 2,048 JPEGs with identical UV layouts. The sRGB albedo is 2,138,103 bytes, the tangent-space normal is 2,467,442 bytes and the linear packed map is 937,179 bytes. The packed map has white in red, roughness in green and metalness in blue. The material also uses linear vertex colors for pigment, dirt at ground contact and variation between boards. Keep those colors when instancing.

## Placement

All transforms are identity. Units are meters. **+Y is up, −Z is forward along the section and +X faces the roadway.** Each section starts at the ground datum at station zero. For a straight run, place copy *i* at (0, 0, −i × pitch). The transverse datum follows the rail, wall face or fence line. Some hardware extends behind and in front of that datum. Posts and blocks have half-gaps at the module boundaries, so use pitch instead of the occupied bounding box. The curb includes a 4 mm joint.

Freestanding poles, pylon, signs, marker and haystack stand on their central ground axes. The shelter starts at the near gable-roof edge of its 3 m bay. Load the GLB as a library, then select meshes by name. All 35 overlap at the origin if you add the entire scene. In Three.js, reuse each selected mesh’s geometry and material in an InstancedMesh. One shared material still means one draw per visible mesh type per pass with instancing.

The 1.8 × 0.5 m village plate is blank. Its front is at local X = 0.071 m and its center at Y = 1.895 m, Z = 0. Leave a little clearance in +X for the game’s lettering. The kilometer marker also has no lettering. The 40 panel uses the yellow field visible at km 14.42. The 50 panel uses white. The left chevron carries the lower, reverse-facing panel seen at km 11.52.

## Mesh inventory

Bounds are in **X × Y × Z** order, including hardware. Pitch is the placement interval in meters. The preview scales each item to its own frame.

| Node | Triangles | Vertices | Bounds (m) | Pitch (m) |
| :--- | ---: | ---: | :--- | ---: |
| `rail_yellow` | 1,056 | 1,960 | 0.395 × 0.718 × 4.000 | 4 |
| `rail_steel` | 516 | 956 | 0.327 × 0.718 × 4.000 | 4 |
| `rail_end` | 432 | 820 | 0.529 × 0.718 × 2.250 | 2.25 |
| `bridge_rail_yellow` | 464 | 864 | 0.138 × 1.084 × 3.000 | 3 |
| `bridge_rail_steel` | 1,012 | 1,856 | 0.550 × 1.130 × 4.000 | 4 |
| `parapet_stone` | 824 | 1,504 | 0.571 × 0.596 × 4.000 | 4 |
| `parapet_stone_b` | 748 | 1,360 | 0.563 × 0.599 × 4.000 | 4 |
| `parapet_blocks` | 352 | 640 | 0.342 × 0.506 × 3.379 | 4 |
| `posts_white` | 240 | 448 | 0.133 × 0.877 × 3.106 | 4 |
| `barrier_concrete` | 268 | 496 | 0.270 × 0.670 × 4.000 | 4 |
| `retaining_wall` | 396 | 712 | 0.536 × 2.500 × 4.000 | 4 |
| `retaining_wall_low` | 396 | 712 | 0.532 × 1.200 × 4.000 | 4 |
| `curb_concrete` | 224 | 384 | 0.233 × 0.208 × 3.996 | 4 |
| `fence_wire` | 216 | 416 | 0.115 × 1.196 × 3.000 | 3 |
| `fence_wood_rails` | 320 | 564 | 0.216 × 1.213 × 3.000 | 3 |
| `fence_wood_pickets` | 912 | 1,600 | 0.213 × 1.272 × 3.000 | 3 |
| `fence_wood_brown` | 1,068 | 1,856 | 0.245 × 1.545 × 3.000 | 3 |
| `fence_metal_red` | 764 | 1,488 | 0.195 × 1.673 × 3.000 | 3 |
| `fence_metal_green` | 864 | 1,488 | 0.195 × 1.673 × 3.000 | 3 |
| `fence_concrete_columns` | 1,432 | 2,816 | 0.340 × 1.628 × 3.000 | 3 |
| `pole_concrete` | 1,388 | 2,604 | 1.940 × 9.000 × 0.412 | — |
| `pole_wood` | 656 | 1,236 | 1.940 × 8.000 × 0.334 | — |
| `lattice_pylon` | 1,204 | 2,376 | 8.127 × 28.000 × 4.530 | — |
| `bench_shelter` | 1,004 | 1,872 | 2.134 × 3.008 × 3.000 | — |
| `haystack` | 1,100 | 1,600 | 3.040 × 4.320 × 3.166 | — |
| `sign_chevron_right` | 252 | 444 | 0.112 × 2.041 × 0.661 | — |
| `sign_chevron_left` | 306 | 544 | 0.137 × 2.041 × 0.661 | — |
| `sign_curve` | 248 | 438 | 0.112 × 2.360 × 0.905 | — |
| `sign_speed_40` | 380 | 636 | 0.112 × 2.313 × 0.703 | — |
| `sign_speed_50` | 380 | 636 | 0.112 × 2.313 × 0.703 | — |
| `sign_no_overtaking` | 380 | 636 | 0.112 × 2.313 × 0.703 | — |
| `sign_end` | 380 | 636 | 0.112 × 2.313 × 0.703 | — |
| `sign_village` | 380 | 672 | 0.112 × 2.145 × 1.800 | — |
| `km_stone` | 228 | 432 | 0.254 × 0.753 × 0.426 | — |
| `bus_stop` | 368 | 660 | 0.214 × 2.669 × 0.580 | — |

## Rebuild

Run from this directory. The supplied Python environment has NumPy, Pillow and SciPy. Blender 5.3.1 runs headlessly with Cycles. Bash and curl are used for orchestration and fetching CC0 sources. The sheets use installed Liberation Sans and Mono fonts for labels. No font files are embedded in the GLB. The traffic symbols and numerals are drawn from paths in the atlas script.

```sh
./run.sh game   # regenerate the atlas and binary, then check the binary
./run.sh        # also render both JPEGs
```

The default paths are in [run.sh](run.sh). Override PYTHON, BLENDER and PH_SRC as needed. PH_SRC defaults to /mnt/data/projects/drive-lab/assets/src. Missing atlas JPEGs are downloaded from Poly Haven into build/. The comparison requires refs/km*.jpg and the supplied Poly Haven scenery library. For scenery, the three ground images use the name pattern asset_diff.jpg and the plant folders each contain asset.gltf, its binary and its textures. SAMPLES, WIDTH (catalog cell width) and SHOT (comparison render width) control render cost.

- [atlas.py](atlas.py) combines the CC0 textures, noise, wear masks and sign artwork. It never opens refs/.
- [kit.py](kit.py) defines each component. [mesh.py](mesh.py) builds flat and smooth surfaces, UVs, normals, tangents and a binary glTF 2.0 file. Intermediate maps, source caches and exact node bounds go in build/.
- [verify.py](verify.py) parses the GLB independently and checks budgets, dimensions, winding, normals, tangents and embedded maps.
- [render.py](render.py) imports the actual GLB in Blender. [scenes.py](scenes.py) stages the repeated road sections for comparison. [sheets.py](sheets.py) labels the renders and places the reference crops alongside them. Only this final comparison step reads street photographs.

## Sources and licensing

All mesh geometry, silhouettes, traffic symbols, wear masks and material assembly were created for this kit. The project’s license governs the original work. No third-party meshes are in kit.glb.

**Poly Haven** supplies the photo-based material inputs under [CC0 1.0](https://polyhaven.com/license). The local library supplied [Rock Wall 08](https://polyhaven.com/a/rock_wall_08) and [Stone Wall](https://polyhaven.com/a/stone_wall). The atlas builder also uses [Dirty Concrete](https://polyhaven.com/a/dirty_concrete), [Concrete Moss](https://polyhaven.com/a/concrete_moss), [Rough Wood](https://polyhaven.com/a/rough_wood), [Thatch Roof Angled](https://polyhaven.com/a/thatch_roof_angled) and [Grey Roof Tiles](https://polyhaven.com/a/grey_roof_tiles). The hay surface uses recolored thatch. Painted steel and zinc are procedural.

**Comparison scenery only**, also Poly Haven CC0, uses [Asphalt 02](https://polyhaven.com/a/asphalt_02), [Gravel Floor](https://polyhaven.com/a/gravel_floor), [Leafy Grass](https://polyhaven.com/a/leafy_grass), [Grass Medium 01](https://polyhaven.com/a/grass_medium_01), [Shrub 03](https://polyhaven.com/a/shrub_03) and [Island Tree 02](https://polyhaven.com/a/island_tree_02).

**Street photography** © [KartaView contributors](https://kartaview.org/), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). All 29 supplied photos were reviewed. compare.jpg includes cropped and resized portions of the supplied files identified by kilometer in the sheet. Each label maps to refs/kmNN.NN.jpg. The supplied names do not identify individual uploaders or sequence URLs. Keep this credit and license with the comparison, distributed under CC BY-SA 4.0. No street-photo pixels were used in the atlas, kit.glb or preview.jpg.

## Review and limitations

- The first catalog pass showed a floating picket support, poorly exposed crossarms and a curve arrow touching its border. The second pass exposed stretched masonry and uniform pier faces. The roadside pass led to changes in the broken coping, bolt washers, chevron backing and vegetation. The last geometry check corrected triangle winding on irregular rubble and straw.
- The yellow and dark W-beams draw on km 04.49, 05.22, 05.41, 05.57 and 13.41. A 4 m repeat contains two 2 m paint spans. The real repaint intervals vary. The 3 m yellow bridge takes its slender alternating panels from km 10.09 and 14.21. The steel bridge combines the W-beam in both views with the two round upper rails at km 12.52. The broad rectangular top rail at km 06.40 is not a separate variant.
- The stepped parapets use km 04.15, 04.22, 13.33 and 14.42. Separate blocks follow km 12.69. Slim posts use km 05.22 and 07.11. Mix the two old parapets on long runs. The cap and masonry repeats are visible on perfectly straight runs. The wall tiles horizontally on a 4 m pitch.
- The slotted pole follows km 09.71 and 20.60. Crossarms, pylon joints and insulators are simplified. The pylon follows the taper and staggered arm lengths at km 05.41, 07.39 and 13.41. No overhead wires are baked into the poles.
- Fence details draw on km 00.08, 01.98, 03.17, 09.71, 18.19, 20.60 and 21.16. The red ironwork, recesses and small masonry patterns are estimates. The wooden shelter, haystack and bus stop have no clear close-up in this set. The bus stop is a blue pictogram pole with an empty timetable case. The shelter is a separate open-front structure. The end treatment, warning symbol and several regulatory signs are also inferred.
- Surfaces are intended for a moving viewpoint. Close views reveal flat stone relief, a few angular straw clumps and repeated grime. Thin wire and railing bars can alias in the distance. Road crossfall, terrain fit and foliage placement remain scene-level work. The comparison renders are staged, without survey alignment or a reconstruction of each background.

## Validation

A clean rebuild reproduced the GLB byte for byte. Khronos glTF Validator 2.0.0-dev.3.10 reported zero errors and zero warnings. A Node smoke test with Three.js r188 GLTFLoader parsed 35 meshes sharing one material and constructed instances. This test stubbed browser bitmap creation. Pillow verified the embedded images and Blender rendered them. Browser GPU performance was not measured.

SHA-256 of kit.glb is `e482d3f833f0b77118c6e8621fa2d43be5fb609a98e83aba823fcde08423a4d2`.
