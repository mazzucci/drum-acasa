# DN1A traffic cars · Măneciu to Cheia

[July afternoon preview](preview.jpg) · [Three.js render](webgl.jpg) · [Modelling passes](iterations.jpg) · [Photo credits](CREDITS.md)

The three unbranded traffic cars total **4,718,180 bytes and 84,484 triangles**. Each glTF 2.0 binary contains a single 1024 × 1024 JPEG atlas, indexed triangle meshes, UVs, normals and normalized RGBA vertex colours. No external files, geometry compression, decoder extensions or animation clips are required. The front and rear mounting pads are empty. There are no registrations, maker marks, letters, people or photographic cutouts in the models.

## Runtime files

The comparison links open four matched pairs per vehicle. Dimensions are measured from the exports in the rest pose, including mirrors and roof rails. Calls count all draws of a single instance in the Three.js test.

| File | Comparison | Bytes | Triangles | Length × width × height in metres | Wheelbase in metres | Calls |
|---|---|---:|---:|---|---:|---:|
| [traffic_sedan.glb](traffic_sedan.glb) | [Logan I](match_sedan.jpg) | 1,512,960 | 27,537 | 4.247 × 2.033 × 1.534 | 2.630 | 24 |
| [traffic_suv.glb](traffic_suv.glb) | [Duster I](match_suv.jpg) | 1,636,292 | 28,829 | 4.315 × 2.029 × 1.707 | 2.673 | 25 |
| [traffic_hatch.glb](traffic_hatch.glb) | [Golf IV](match_hatch.jpg) | 1,568,928 | 28,118 | 4.149 × 2.033 × 1.439 | 2.511 | 23 |

- Each root is `body` at ground level midway between axle centres. One unit is one metre. Up is +Y, forward is −Z and the driver's left is −X.
- Roll the wheels about local X. The front pivots are `wheel_L0` and `wheel_R0`. Both rear pivots use the same naming convention with suffix 2630, 2673 or 2511, in millimetres aft of the front axle.
- Clone `paint` per instance before changing the base colour. Keep the texture and vertex colours enabled. The three defaults are silver, olive green and blue.
- `lights_head` and `lights_brake` are separate mesh nodes. Clone the appropriate materials there for emissive control. There are no embedded light sources or switching scripts.

## Render files

| Image | Pixels | Bytes | Contents |
|---|---:|---:|---|
| [preview.jpg](preview.jpg) | 2314 × 2075 | 1,493,260 | Front and rear three-quarter views in July light |
| [match_sedan.jpg](match_sedan.jpg) | 1962 × 2494 | 1,443,385 | Logan photo comparisons |
| [match_suv.jpg](match_suv.jpg) | 1962 × 2777 | 1,371,226 | Duster photo comparisons |
| [match_hatch.jpg](match_hatch.jpg) | 1962 × 2269 | 1,236,931 | Golf photo comparisons |
| [iterations.jpg](iterations.jpg) | 2270 × 2086 | 1,760,565 | Three work passes and the final renders |
| [webgl.jpg](webgl.jpg) | 1440 × 288 | 72,630 | Three.js draw test |

## Shape and trim

The Dacias use early first-generation styling. The Logan has a steep boot face, high deck, dark bumper mouldings, a tapered grille and broad headlamps wrapping onto both wings. The Duster has two upper grille bars, paired reflector bowls, high sills, a rising rear beltline, three side openings, flared arches and raised rails. The Golf is the five-door version with a broad C pillar, black B pillar, fixed rear quarter lights and two reflectors under each curved headlamp cover.

The wheelbases, track targets, overhangs and basic envelopes follow the supplied first-round dimension table. Nominal body widths without mirrors are 1.742, 1.822 and 1.735 m. The earlier dimensional references include the [Logan handbook](https://autotrip.cz/wp-content/uploads/2019/08/Dacia-Logan-n%C3%A1vod-k-obsluze-2004.pdf#page=130), [Duster data sheet](https://daciast.ams3.cdn.digitaloceanspaces.com/downloads/germany/de-pricelist-dacia-duster-2011-08.pdf#page=4) and [Golf IV vehicle data](https://www.volkswagen-newsroom.com/en/vehicle-data-golf-4-profile-19478). These links document the inherited measurements.

The body is lofted from measured sections in metres. The generator trims the side skins at the wheel openings and cuts the lamps, windscreens and side glass out of curved panels. The opening boundaries drive both the seals and the survey traces. The lamps use shaped covers, recessed inserts, geometric reflector details and procedural fluting. One atlas holds road film above and the optical inserts below. A deterministic depth pass bakes ambient shading into the vertex colours.

## Comparison method and results

Each car has four separately credited Commons views. The left image shows the photograph with the GLB silhouette in teal and the designed lamp and window edges in cyan. On the right the same camera renders the GLB in Cycles. Orange traces the photographed outline and dots locate the measured points. Both panels use the same scale and crop. The geometry stays fixed across views.

| Vehicle | Silhouette samples | Maximum offset | Lamp samples | Maximum offset | Glass samples | Maximum offset |
|---|---:|---:|---:|---:|---:|---:|
| Logan | 228 | 1.81% | 47 | 1.45% | 90 | 1.43% |
| Duster | 230 | 1.89% | 57 | 1.54% | 103 | 1.63% |
| Golf | 213 | 1.55% | 57 | 1.47% | 93 | 1.68% |

All **1,118 sampled offsets** are within 2% of nominal projected length. The largest silhouette discrepancy is at the Duster's front tyre and rocker in profile. The largest glass discrepancy is on the Golf's rear door glass in the front three-quarter view.

[Manual measurements](picks.py) use a 960 px image width. The initial camera uses hub centres, contact patches, roof, handles, lamp and opening landmarks. A robust least-squares fit estimates yaw, elevation, roll, distance, lateral and vertical offsets and focal length. The pose is refined against the visible outline, including a penalty on large contour errors. [Cameras and raw offsets](cameras.json) give angles in radians, distances and camera translations in metres, and focal lengths and image residuals in pixels. The separate landmark RMS describes point correspondence and includes uncertain landmarks.

For each silhouette sample, the distance is measured to the nearest boundary of a filled double-resolution raster of the exported triangles. Each lamp or glass point is measured to the nearest segment on the corresponding projected opening. The denominator follows the player-car comparison method, focal length in pixels multiplied by car length in metres and divided by camera depth at the car centre. [Per-view results](fit.json) give counts, medians, 95th percentiles and peaks, in percent. The samples also constrain the camera fit. These one-way measurements cannot establish a continuous 2% bound between samples or accuracy in unseen views.

## Visual review and remaining weaknesses

1. The first renders showed a short rear roof on the sedan, disconnected bumper trim, low Duster lamp tops and a missing side return on the hatch lamp. The next pass revised those sections against the projected photographs.
2. The second review included WebGL2. Reversing the windscreens' inward normals, refining the cowl, adding optical facets and rolling the arches improved the glazed areas and side highlights.
3. The third review showed the arch lips cutting through the Logan bumper trim. The final geometry follows those flares more closely. The Duster's lower rear glass and windscreen reveal were adjusted in the fitted views. A further inspection of the Golf's inner rear light edge led to narrower lamps, a wider hatch cut and two extra measurements.

The front views of the Logan and Golf are about 20° and 18° off head-on. Their side views are roughly 17° and 22° off broadside. The Duster views are much closer to square. Trims, wheels, tyre loading, reflections and lens distortion vary across the photos. Glare makes the Golf's front lamp boundaries less certain. The survey omits incidental accessories such as aerials and the red sedan's add-on roof rack. There is no aerial on the models.

At close range, the mirrors, handles, bumper corners and simplified seat backs give away the triangle budget. Some highlights ripple at the wheel arches and shoulder joins. The rear optical texture approximates the light chambers. Glass uses alpha blending, so overlapping panes can sort differently across engines. The browser result is a load and draw check, and gives no frame-rate guarantee for dense traffic.

## Rebuilding

The tested environment uses Python 3.13 with [these dependencies](requirements.txt), a C++17 compiler, Blender 5.3.1, Node and npm. Run in this directory. Set `PYTHON`, `BLENDER` or `ASSET_SRC` to override the project defaults.

```bash
./build.sh
./build.sh preview
./test.sh
"${PYTHON:-/mnt/data/projects/drive-lab/venv/bin/python}" deliver.py
```

- The first command builds all three GLBs offline from code and runs the contract checks. It needs no photographs, previous model files or Blender installation. [Inventory](inventory.json) columns are filename, bytes, triangles, width, length, height and primitive count. A fresh directory build reproduced all three binaries byte for byte.
- The preview option includes the build. It restores missing photographs in sequence with at least six seconds between requests, solves the cameras, imports the actual GLBs in Blender and creates the daylight preview and comparison sheets. The render script reads the supplied sky and asphalt or the archive's `render_inputs/`. The iteration sheet uses saved frames from the three earlier passes. The source code builds the final revision.
- The test installs pinned development dependencies locally under `renders/`. [Khronos validation](validation.json) reported zero errors, warnings and information messages. [Three.js r179](browser.json) loaded all three models through GLTFLoader and drew them under WebGL2 in Chromium with SwiftShader, with four wheel groups each and no GL errors.
- The last command creates [runtime files](traffic.zip), [source and CC0 preview inputs](traffic-source.zip) and [review images, measurements and credits](traffic-studies.zip). Extract into the same folder for relative links. No raw Commons images are packaged.

## Sources and licenses

The new vehicle geometry and procedural textures are supplied under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The project-supplied first-round wheel sections, cabin furniture, visibility baker, exporter and browser test were adapted here. The player's panel and survey scripts informed the construction method. No third-party vehicle mesh or photo texture was imported.

The daylight renders use Poly Haven [Asphalt 02](https://polyhaven.com/a/asphalt_02) diffuse and normal maps and [Kloofendal 48d Partly Cloudy Pure Sky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) under [CC0](https://polyhaven.com/license). These inputs are confined to the preview scene.

The supplied `refs/credits.json` lists Wikimedia Commons contributors and several licenses, which differ from the general KartaView description. [CREDITS.md](CREDITS.md) records the individual terms, authors and file histories for the twelve survey photos, the other supplied references and the selection studies. The annotated photographic panels retain their source licenses. Keep those sheets with the credits and separate from the game files. [Source manifest](sources.json) records the exact reference URLs and thumbnail checksums.
