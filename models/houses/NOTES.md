# DN1A • Măneciu – Cheia

Fourteen exterior models for a July-afternoon drive. The buildings interpret the roadside photographs as a family of local types. They are intended to fit surveyed footprints. They are not surveyed reconstructions of specific addresses.

## Files

| File | Size in bytes | Contents |
| --- | ---: | --- |
| `houses.glb` | 11,146,844 | glTF 2.0, 14 root nodes, 33,970 triangles |
| `preview.jpg` | 1,688,671 | All 14 assets labeled, each fitted to its own frame |
| `compare.jpg` | 1,460,428 | Eight reference crops beside road-height views |
| Embedded albedo | 1,777,938 | 2048 × 2048 JPEG, sRGB |
| Embedded tangent normal | 3,646,304 | 2048 × 2048 PNG, linear, OpenGL +Y |
| Embedded roughness | 1,336,795 | 2048 × 2048 PNG, linear, roughness in G, metalness zero |

There is just one copy of each image. No external image URIs, mesh compression, compressed texture extensions, cameras, lights or ground plane are in the GLB. All seven materials use the same maps. The PNG roughness channel follows glTF metallic-roughness packing. Metals are painted, oxidised or dull zinc and use a dielectric approximation.

## Placement

| Node | Footprint X × Z (m) | Top Y (m) | Triangles |
| --- | ---: | ---: | ---: |
| `house_old_a` | 9 × 7 | 6.96 | 3,396 |
| `house_old_b` | 9 × 7 | 6.59 | 1,694 |
| `house_80s_a` | 10 × 9 | 10.30 | 2,292 |
| `house_80s_b` | 10 × 9 | 10.30 | 1,822 |
| `house_new_a` | 12 × 10 | 12.19 | 2,471 |
| `house_new_b` | 12 × 10 | 15.43 | 3,709 |
| `chalet_a` | 9 × 8 | 10.46 | 2,701 |
| `chalet_b` | 9 × 8 | 10.46 | 2,734 |
| `block_a` | 24 × 11 | 14.84 | 3,904 |
| `shed_a` | 8 × 6 | 6.17 | 1,271 |
| `shed_b` | 5.5 × 4 | 3.70 | 1,070 |
| `shop_a` | 8.6 × 6 | 6.03 | 1,426 |
| `gas_station` | 14 × 14 | 5.31 | 2,236 |
| `church_a` | 9 × 20 | 22.00 | 3,244 |

One unit is one metre. All nodes overlap intentionally at the origin. Select one named node at a time. Local Y is up, +Z points out of the main entrance and X follows the principal ridge. The station has a level canopy. The church uses a transverse hip over its long nave. Its height includes the cross.

Each identity-transform root is centred on its nominal ground footprint. Read `extras.footprint_m` in glTF or `userData.footprint_m` in Three.js for width and depth. Plinths, eaves, gutters, steps, galleries and railings can overhang it. Use the table for placement scaling instead of the full mesh bounding box. Shed, shop and station dimensions are estimates. The station footprint covers the canopy and shop together.

The seven material names are `wall`, `roof`, `wood`, `stone`, `window`, `metal` and `trim`. Preserve the vertex colours for the painted finishes and shading. Clone the wall and roof materials on a placed instance before changing its tint, as the library shares them. Multiplicative tint keeps the underlying clay, sheet metal and plaster colours. Roof-edge flashings, joinery and stone stay independent. In Three.js traverse the named root, since one mesh with several primitives may load as a group of meshes.

## Rebuild

Run `./rebuild.sh` here, or `./rebuild.sh --model-only` to omit rendering and reference sheets. Set `PYTHON` and `BLENDER` to override the supplied environment paths. Tested with Blender 5.3.1 in background mode, Python 3.13, NumPy, Pillow, curl and the system Liberation Sans fonts. The ignored `build/` directory contains disposable downloads and intermediates. Remove it for a cold build. Only the sheets step needs `refs/`.

1. `atlas.py` gets the seven CC0 surfaces, processes their colours and relief, draws the glass, fabric, panels, seams and wear, and pads each atlas island. It prefers the supplied local Stone Wall diffuse and normal maps, falling back to the Poly Haven downloads.
2. `houses.py` generates the geometry. `mesh.py` clips polygons to repeating UV islands, computes flat normals and signed tangents, and writes standard indexed glTF primitives. Geometry is authored in metres with axes right, street, height and converted to glTF order when emitted. No source scene file is required.
3. `verify.py` parses the finished bytes and checks node names, transforms, ground height, triangle ranges, attribute and index bounds, winding, tangent frames, atlas dimensions, texture links and the church height. `build/counts.json` records the mesh bounds rounded to millimetres.
4. `render.py` imports the actual GLB into Blender and renders Cycles views with an afternoon sun. `sheets.py` lays out the review images. The camera is 1.65 m high for the comparisons. Tonemapping, the neutral ground and shadows belong to the previews only.

## Sources and licensing

All external material sources are [Poly Haven CC0](https://polyhaven.com/license). Downloaded 1K source channels use the original asset slugs in `atlas.py`.

- [Roof Tiles](https://polyhaven.com/a/roof_tiles) by Stephan Seeliger and [Roof Tiles 14](https://polyhaven.com/a/roof_tiles_14) by Rob Tuytel
- [Painted Plaster Wall](https://polyhaven.com/a/painted_plaster_wall) and [Rusty Metal Sheet](https://polyhaven.com/a/rusty_metal_sheet) by Amal Kumar
- [Weathered Plank Siding](https://polyhaven.com/a/weathered_plank_siding) by Dimitrios Savva and [Brown Planks 08](https://polyhaven.com/a/brown_planks_08) by Rob Tuytel
- [Stone Wall](https://polyhaven.com/a/stone_wall) by Charlotte Baglioni and Dario Barresi

Geometry, window elevations, curtains, hardware details, display cases and the processing scripts are original work for this repository. No third-party building meshes or reference photograph pixels are in the atlas or GLB. No separate licence has been assigned here to the original code or geometry.

The 25 supplied street views are © KartaView contributors, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The comparison sheet contains cropped and resized excerpts from `refs/km02.87.jpg`, `km01.98.jpg`, `km02.34.jpg`, `km01.89.jpg`, `km09.71.jpg`, `km21.49.jpg`, `km20.72.jpg` and `km21.25.jpg`. Distribute `compare.jpg` under CC BY-SA 4.0 with that attribution. Source frame IDs and more specific contributor credits were not supplied. Neither photographs nor labels are loaded by the game.

## Visual review and remaining limits

- First review, elevated views. Corrected squashed plinth stones, broad orange rust, a loft hatch missing its dormer and a façade strip crossing a window. Added a third full level and stacked galleries to the mansard guesthouse.
- Second review, street level. Compared the roof seam wear at km 1.98, block repairs at 2.34 and chalet galleries at 9.71 and 21.49. Added folded sills, pale painted timber, rail supports, service boxes, vents and planters. Closed a gap beside the hayloft.
- Third review, oblique views. Adjusted the barn hood toward the peaked loft at 1.89, muted the older chalet tiles, secured the porch downpipe, corrected the ground-floor block opening, and detailed the canopy edge. Rechecked the model's normals and tangents before the delivery renders.
- The references often show just one corner behind vegetation or a fence. Sides, rear elevations, heights and many openings are inferred. The church and filling station have no clear matching frame and are designs based on the brief. The 1980s houses combine several village cues. The comparison sheet pairs features and does not claim identical buildings.
- Ground-level openings have jambs, heads and recessed panels. Some attic openings and church arches use applied frames. Glass, interiors, curtains, shop stock and metal seams are opaque texture detail. At close range repeated panes, flat reflections, simple arch profiles and straight roof edges are visible. The models are exterior shells with intersecting parts, unsuitable for interior walkthroughs or solid collision.
- The atlas uses nine-pixel gutters. Very distant mip levels can mix neighbours. Nonuniform placement scaling also changes rail thickness and tile proportions. The GLB has been reimported and rendered in Blender. Final colour, scale under placement, shadows and mip behaviour still need checking in the game's actual Three.js scene.
