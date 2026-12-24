# Mănăstirea Cheia · DN1A

An exterior reconstruction for a July afternoon in Cheia, Prahova. All eight nodes share the finish point on the road as their origin. One unit is one metre. In glTF, east is +X, up is +Y and north is −Z. Leave the root transform at identity to use the supplied coordinates. The bell tower and west porch share the line Z = −72.68 m. Ground is flat at Y = 0.

## Deliverables

| File | Bytes | Triangles | Indexed vertices | Material primitives |
| --- | ---: | ---: | ---: | ---: |
| `monastery.glb` | 15,183,908 | 50,207 | 100,729 | 89 |
| `monastery_far.glb` | 898,640 | 2,962 | 5,906 | 12 |

| Node | Main triangles | Distant triangles | Main height including crosses |
| --- | ---: | ---: | ---: |
| church | 9,922 | 1,414 | 26.41 m |
| belltower | 5,472 | 166 | 14.72 m |
| cells_south | 4,978 | 220 | 9.66 m |
| cells_north | 4,732 | 438 | 15.44 m including the paraclis |
| wing_east | 3,808 | 215 | 10.12 m |
| small_buildings | 1,223 | 121 | 8.11 m |
| wall | 392 | 96 | 2.31 m |
| garden | 19,680 | 292 | 4.44 m |

Each GLB contains one atlas set. The main set has three 2048 × 2048 images. The distant mesh uses a 512 × 512 reduction. Albedo is an sRGB PNG with cutout alpha. Normal and packed roughness/metalness are linear-data JPEGs. Roughness is in green, metalness in blue. Vertex colours control local shading. Each file includes normals, tangent frames, UVs and 16-bit indices. No geometry compression, external resources, lights, cameras, animations or runtime extensions are required.

The distant mesh retains the plan, major openings, roof profiles and tower heights. It drops most planting, relief and trim and groups opaque materials by building type. Both files occupy exactly the same coordinate system. Draw one level at a time.

* `preview.jpg` (1,560 × 3,099 px, 1,489,735 bytes) shows the view from the road, the church from the courtyard side of the gate and the complex from above.
* `compare.jpg` (1,680 × 4,512 px, 2,133,104 bytes) pairs six photographs with renders from estimated camera positions. There is no matching aerial or road photograph in the supplied set. The mountain ridges, distant firs, meadow, approach road, sky and light are render context only. The enclosed lawn, paths, beds and garden plants are in the model.

## Scale and evidence

The layout uses the supplied OpenStreetMap footprints. The geometry follows the mapped centres, long axes and dimensions. For the church, the irregular survey outline is interpreted as a symmetrical arcade and three curved apses. The porch starts near X = 16.7 m and the altar ends near X = 51.4 m. The north range ends in the small chapel. The change in width of the east range is modelled as two adjoining sections.

These are perspective-based estimates. Heights in the table are mesh bounds, with greater numerical precision than the photographic evidence supports.

* In 00 and 21 an adult of roughly 1.65–1.80 m reaches partway up the porch pedestal and column assembly. The main doorway is about one and a half adult heights. I used a 2.68 m doorway above a 0.48 m landing. In 03, 23–27 and 29 the facade below the roof is a little over half its width. Five bays on 2.83 m centres give a 15.18 m facade. The stone course ends at 1.22 m, columns start above square bases at 2.35 m, arches spring at 5.58 m and the projecting eaves start at 8.65 m. The entrance interrupts the high stone course.
* The V-shaped west hip rises to 12.36 m. In 23 and 27 the two cylindrical drums are about 1.5 to 1.8 diameters tall above their base roof. I used 2.73 m diameters and 4.79 m shafts. The front turrets sit on the ends of the transverse ridge. Their smaller rear counterparts are inferred. In 01, 14 and 35 the eastern drum is close to twice as wide as a western drum. The model uses 5.10 m across and 7.05 m of white shaft above the square base. The stepped metal cap, bulb and cross take the total to 26.41 m.
* The mapped gate is about 6.9 m across. In 22, 28, 39–41 the arch occupies just under half the width, and the timber leaves reach the springing line. I used a 3.34 m clear span, a 2.15 m spring and a 3.54 m crown. The lower cornice falls near 4.9 m, the narrower louvred stage runs from about 6.4 to 11.2 m, and the swept roof and cross reach 14.72 m.
* In 08, 10, 11, 15, 17, 19, 20, 27, 31 and 37, veranda rails reach roughly two fifths of a door. The cell doors are 2.28 m, rails about 0.95 m, and the storey about 3.04 m. Stone bases vary from 0.68 to 1.68 m. The south refectory sits highest. A roof rise of about 4.3 m on a 10.2 m deep range matches the steep shingled pitches. Photo 32 places the chapel eave above its door at about 4.9 m. Its short octagonal drum and cap reach 15.44 m including the cross. The wall is about door height with a shingle cap, using 38–40.
* 12 and 41 establish the straight flagged walk and paired borders. 03, 08–11, 14, 31 and 32 inform the mix of red, pink and yellow flowers, clipped thuja and young blue spruce. Their sizes and positions vary by date. I used a summer arrangement.

## Sources and licences

* Plan data supplied in the brief, © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), distributed under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Retain map attribution in the game credits.
* The local [Poly Haven](https://polyhaven.com/license) sources are CC0. The model uses diffuse and normal maps from [Stone Wall](https://polyhaven.com/a/stone_wall), [Rock Wall 08](https://polyhaven.com/a/rock_wall_08), [Leafy Grass](https://polyhaven.com/a/leafy_grass) and [Grass Path 3](https://polyhaven.com/a/grass_path_3). The scripts rescale and tint these maps. Preview-only sources are [Kloofendal 48d Partly Cloudy Puresky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky), [Gravel Floor](https://polyhaven.com/a/gravel_floor) and [Asphalt 02](https://polyhaven.com/a/asphalt_02).
* The remaining imagery and geometry are generated locally by the included scripts. This includes the paintings, haloes, gate ornament, shingle courses, sheet metal, roughcast, flagstones, joinery, foliage, flowers and crosses. No reference photograph contributes pixels to a game texture. There are no pedestrian models, vehicles, plates or commercial signs.
* I reviewed all 35 supplied JPEGs. The full titles, contributors, links and individual licences are recorded in [refs/credits.json](refs/credits.json). The manifest also lists seven absent photos. Although 33–36 share a Suzana title, the three-lobed church and eave paintings in 35 match 01 and 14, and the gate leaves, icon and sightline in 36 match 22, 39 and 40. I used those details and excluded 33 and 34 as uncertain.

The photographs appear only on the reference side of the comparison sheet, resized proportionally. Each retains its own licence. Keep the sheet with the credits and these source links.

* [03 · Cheia Monastery, Prahova, Romania 01.jpg](https://commons.wikimedia.org/wiki/File:Cheia_Monastery,_Prahova,_Romania_01.jpg) by Nenea hartia, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
* [12 · Flickr - fusion-of-horizons - Mănăstirea Cheia (1).jpg](https://commons.wikimedia.org/wiki/File:Flickr_-_fusion-of-horizons_-_M%C4%83n%C4%83stirea_Cheia_(1).jpg) by fusion-of-horizons, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/)
* [39 · Cheia Monastery, Prahova, Romania 08.jpg](https://commons.wikimedia.org/wiki/File:Cheia_Monastery,_Prahova,_Romania_08.jpg) by Nenea hartia, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
* [35 · Suzana monastery in Cheia - panoramio (2).jpg](https://commons.wikimedia.org/wiki/File:Suzana_monastery_in_Cheia_-_panoramio_(2).jpg) by Ralph van Roosmalen, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)
* [08 · Cheia Monastery, Prahova, Romania 06.jpg](https://commons.wikimedia.org/wiki/File:Cheia_Monastery,_Prahova,_Romania_06.jpg) by Nenea hartia, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
* [32 · Paraclisul „Adormirea Maicii Domnului” din Mănăstirea Cheia.JPG](https://commons.wikimedia.org/wiki/File:Paraclisul_%E2%80%9EAdormirea_Maicii_Domnului%E2%80%9D_din_M%C4%83n%C4%83stirea_Cheia.JPG) by Strainu, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

## Rebuilding

Run `./rebuild.sh` from this folder. Use `./rebuild.sh --models-only` to skip the camera renders. The models-only path needs no reference photos. The defaults use the Python environment, Blender and asset directory in the brief. Set `PYTHON`, `BLENDER`, `PH_ASSETS` and `FONT_DIR` to relocate them. Dependencies are NumPy, Pillow and SciPy, Blender 5.3 for Cycles, and Liberation Sans Regular and Bold for the sheet labels. The Python scripts write intermediate images under `work/`.

1. `atlas.py` paints the maps with fixed seeds.
2. `build.py` and `geometry.py` construct both meshes in east, north, up coordinates and write glTF positions as east, up, minus north.
3. `check.py` reads the actual binary buffers and checks names, images, index bounds, normals, tangents, finite values, triangle area and budgets.
4. `scenery.py` prepares distant fir cutouts. `render.sh` runs Blender in the background with `render.py` to import the GLBs and render the views.
5. `boards.py` assembles the two sheets. It is the only build stage that opens the reference photos.

The triangle counts come from the stored index arrays. The two final GLBs rebuilt byte for byte in a clean subdirectory. Khronos glTF Validator 2.0.0-dev.3.10 reported zero errors and zero warnings on each. Both levels were imported into Blender. The checks do not measure frame rate in the driving game.

## Review and remaining weaknesses

The first renders exposed open roof strips, duplicate porch columns and a floating vent. The second pass corrected the roof ridges and exposed a gap at the eastern apse. The third closed the apse, reshaped the greenery and added the glazed oriel. Subsequent checks improved the gate reveals, timberwork, wire crosses, drum windows and individual icon compositions. Road-distance tests caught hidden cell windows and stretched wall texture on the distant mesh.

The strongest matches are the axial gate view, the five white arches and the tower grouping. The east wing, far outbuilding, rear turrets, outside elevations and exact enclosure returns have less photographic coverage. Door and window spacing there is inferred. The roof intersections use overlapping exterior shells. The bell chamber, church and cells have no accessible interiors. The gate carving and fresco subjects are simplified original artwork. Shingles, glazing and vegetation show repetition close up. The flat site loses the changing cellar exposure visible in 37. The nearest conifers use intersecting cutouts, and slender crosses can shimmer or lose detail at a distance. There are no survey-grade elevations or calibrated camera poses.
