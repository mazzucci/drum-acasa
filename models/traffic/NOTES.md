# DN1A traffic · Măneciu to Cheia

[Daylight on asphalt](preview.jpg) · [Rear views](rear.jpg) · [Three.js render](webgl.jpg) · [Three modelling passes](iterations.jpg) · [Photo credits](CREDITS.md)

The runtime set contains nine independent glTF 2.0 binaries, **13,745,692 bytes and 202,046 triangles** in total. Each carries one embedded 1024 × 1024 JPEG, indexed geometry and normalized RGBA vertex colors. All are in meters. There are no external buffers, decoder extensions, badges, readable registrations, lettering, people or photographic cutouts. The road vehicles have blank light-colored plates with blue end strips.

## Inventory

Lengths and heights are measured from the exported geometry in the rest pose. Widths include the mirrors or load. Heights include aerials. Each row links to the solved photo views of that vehicle. Calls are the observed Three.js render calls for a single instance, including transparent passes.

| File | Photo study | Bytes | Triangles | Length × width × height, m | Calls |
|---|---|---:|---:|---|---:|
| [traffic_sedan.glb](traffic_sedan.glb) | [Logan I](match_sedan.jpg) | 1,391,248 | 23,522 | 4.247 × 2.055 × 1.706 | 22 |
| [traffic_suv.glb](traffic_suv.glb) | [Duster I](match_suv.jpg) | 1,445,924 | 24,944 | 4.315 × 2.072 × 1.806 | 22 |
| [traffic_pickup.glb](traffic_pickup.glb) | [1304 Papuc](match_pickup.jpg) | 1,362,636 | 20,964 | 4.674 × 1.930 × 1.591 | 21 |
| [traffic_estate.glb](traffic_estate.glb) | [1310 Break](match_estate.jpg) | 1,381,380 | 21,774 | 4.404 × 1.930 × 1.455 | 20 |
| [traffic_hatch.glb](traffic_hatch.glb) | [Golf IV](match_hatch.jpg) | 1,388,808 | 23,210 | 4.149 × 2.062 × 1.620 | 21 |
| [traffic_van.glb](traffic_van.glb) | [Sprinter W906](match_van.jpg) | 1,372,244 | 21,736 | 6.945 × 2.581 × 2.720 | 21 |
| [traffic_truck.glb](traffic_truck.glb) | [XF105 with curtainsider](match_truck.jpg) | 1,762,296 | 24,280 | 16.500 × 3.068 × 3.994 | 33 |
| [traffic_logs.glb](traffic_logs.glb) | [F2000 timber rigid](match_logs.jpg) | 1,945,068 | 22,108 | 9.360 × 3.068 × 3.699 | 24 |
| [cart.glb](cart.glb) | [Căruță with hay](match_cart.jpg) | 1,696,088 | 19,508 | 5.885 × 2.312 × 2.545 | 24 |

## In the game

- The root node is `body`. Forward is **−Z**, up is **+Y**, and the driver's left is **−X**. The origin is on the ground midway between axle centers. On the articulated vehicle the reference is the tractor. On the rigid timber truck it is the midpoint between the steer axle and the center of the drive tandem. The cart uses the two wagon axles.
- Hub nodes use `wheel_L` or `wheel_R` followed by millimeters aft of the front axle. Both front hubs end in `0`. Roll around local X. Twin tires share a hub. The trailer wheels turn independently, but the trailer body is fixed to the tractor in this export.
- Change the base color on material `paint` and keep its map and vertex colors enabled. Clone the material before changing one instance. On the wagon this recolors the green slats. The trailer stays white.
- `lights_head` and `lights_brake` hold geometry. There are no glTF punctual lights or built-in switching logic. For illuminated lenses, clone the relevant child materials before changing emissive properties. The cart has passive white and red reflectors.
- `horse` is a child of `body`. Swing `leg_front_L`, `leg_front_R`, `leg_hind_L` and `leg_hind_R` around their shoulder or hip pivots. Each has a corresponding `cannon_*` child at the carpus or hock. The rest pose is mid-stride. No animation clip is included. Keep rotations small, as the harness and shafts are rigid.

## Dimensions and choices

The following are modelling targets in meters. Nominal body widths exclude mirrors. The comparisons use photographs of several vehicle trims and working bodies.

| Vehicle | Wheelbase | Basis for the body and running gear |
|---|---:|---|
| Logan | 2.630 | [2004 handbook, dimensions](https://autotrip.cz/wp-content/uploads/2019/08/Dacia-Logan-n%C3%A1vod-k-obsluze-2004.pdf#page=130) and [2005 technical data](https://id.scribd.com/document/334401861/Dacia-Logan-press-release-Sept2005-EN-pdf). Length 4.247, body 1.742 wide, overhang 0.774 ahead of the axle. The roof is 1.525, about 9 mm below the 1.534 handbook figure. |
| Duster | 2.673 | [2011 specification](https://daciast.ams3.cdn.digitaloceanspaces.com/downloads/germany/de-pricelist-dacia-duster-2011-08.pdf#page=4) and [2012 4×4 data](https://daciast.ams3.cdn.digitaloceanspaces.com/downloads/switzerland/ch-pricelist-fr-dacia-duster-4x4-2012-03.pdf#page=4). Body 4.315 × 1.822, roof 1.625, rails roughly 1.695. |
| Papuc | 2.675 | [Dacia pick-up workshop manual, 07-1](https://www.manualshelf.com/manual/dacia/dacia-pick-up/repair-manual-english/page-19.html). Single cab 4.674 × 1.636 × 1.550, front track 1.334. Red paint, later lamps, bed guard and tied cover follow the supplied red pickup. |
| 1310 | 2.441 | [1984 TX Combi data](https://auta5p.eu/lang/en/katalog/auto.php?idf=Dacia-1310-TX-Combi-3529). Body 4.404 × 1.636 × 1.455, track 1.312. Early grille with four individual round optical bowls. |
| Golf | 2.511 | [Volkswagen vehicle data](https://www.volkswagen-newsroom.com/en/vehicle-data-golf-4-profile-19478) and [wheelbase table](https://www.vwmanual.net/news/vw-golf-dimensions-and-weight/). Five-door body 4.149 × 1.735 × 1.439. |
| Sprinter | 4.325 | [2010 body builder guide](https://www.sprinter-rv.com/wp-content/uploads/2010/09/Sprinter-BBIB-01-11-2010-part-1-of-3.pdf#page=18) and [wheelbase drawings](https://manuals.plus/m/326251e165273d7497eaf5b2582203c4e9d86dd74c359155bb18e0870fc508b9.pdf#page=194). Long, high-roof panel configuration. Overall length 6.945, nominal width 1.993 and selected roof height 2.720. |
| XF105 | 3.800 | [FT 105 SC 4×2 data](https://www.bastrucks.com/files/pdf/Specs_DAF_FT%20105_SC_4x2.pdf#page=5), [S.CS curtain body](https://www.cargobull.com/uk/-/media/project/scb-sites/scb-global-site/media-center-en/brief-information-scs-universal--kp.pdf#page=2) and [13.62 m load space](https://d1d8ii8cvb88ki.cloudfront.net/van-vliet/product-specsheets/vdv1232-schmitz-cargobull-scs-24-l-3-axle-closed-cargo-trailer-spec.pdf#page=1). 2.550 roof width, three trailer axles at 1.310 spacing. Set to exactly 16.500 overall including bumpers. |
| Timber truck | 4.500 + 1.350 | The [F2000 26.414 example](https://ats.no/en/item/9312) informed cab width and tandem spacing. The longer wheelbase comes from a [later MAN 6×4 chassis option](https://www.man-bodybuilder.co.uk/specs/pdf/2022/TGX/6x4-Rigid.pdf#page=2). The [timber configuration](https://www.man.eu/ntg_media/media/en/content_medien/doc/bw_germany_1/bcc_1/_TRS_2023_SKS_Katalog.pdf#page=15) and photos informed the load. The 9.360 length is an estimate for this assembly. |
| Horse cart | 1.647 | [Traditional wooden wagon](https://secbcm.gov.md/rom/etnografie/caruta-din-lemn) and [horse size reference](https://chevauxdumonde.com/en/horse/romanian-draft-horse). Local carts vary. Estimated 1.496 track, 2.390 lower board length and roughly 1.53 at the withers. The horse and load count toward the overall envelope. |

## Photo matching and inspection

The 21 camera fits in [cameras.json](cameras.json) use hand-marked hub centers, contact points, roof corners, glass edges and body features. Each seven-parameter perspective fit solves yaw from side-on, elevation, roll, distance, focal length and two image offsets. Angles in the JSON are radians. Distance is in meters. Focal length, offsets, landmarks and residuals are in the 600-pixel-wide study coordinate system. The left/right flag accounts for which side faces the camera. Hubs receive extra weight. Soft priors stabilize nearly side-on views.

The cyan edge is the projected silhouette of the exported GLB. Gold marks the visible-side wheels, pale blue traces glass and yellow dots show picked landmarks. View medians span **3.22–11.41 pixels**. These residuals describe the picked points only. The cyan contours show larger local discrepancies. Both oblique XF105 fits reach the focal-length limit, so the precise lens remains uncertain.

- The Logan profile uses a rebadged version of the same body. The Papuc studies show an earlier nose and a covered commercial body. The estate and Golf side views are about 20° and 21° off broadside respectively. The van side view is a passenger conversion.
- The truck side photo has a different trailer. The older MAN cab and tandem were checked against tippers, with a separate timber vehicle for the load. The cart studies show other wagons, riders and different poses. The hay silhouette comes from separate observations. No rider was modeled.
- The first render inspection exposed blunt bumper ends, overly similar windows and a stiff horse profile. The next pass changed the cabin openings, rooflines, arches, van panels and the horse's stance. The third addressed wheel shading, optical depth, surface dirt and the cargo. Full-size inspection then led to revised grille sections, lower bumper returns, rear quarter windows and wraparound lamps. [Iterations](iterations.jpg) preserves the earlier checkpoints. The final front and rear sheets use independent framing for each vehicle.
- The hardest remaining areas are the rear shoulder transitions, door and bumper joins, simplified lamp internals, high-roof van corners and the older truck cab. The horse can show joint seams. Hay and mane strands read best at traffic distance. Underbodies and cabins have limited detail. The fit has not been reviewed by a local driver.

## Rebuild and checks

Run from this directory on Linux. The tested environment used Python 3.13, the packages pinned in [requirements.txt](requirements.txt), a C++17 compiler, Blender 5.3.1 and Node 22. The photo annotations and iteration sheet use Liberation Sans. The shell commands use the supplied machine paths by default. Set `PYTHON`, `BLENDER` and `ASSET_SRC` to override them.

```bash
./build.sh
./studies.sh
./daily.sh
./test.sh
"${PYTHON:-/mnt/data/projects/drive-lab/venv/bin/python}" iterations.py
"${PYTHON:-/mnt/data/projects/drive-lab/venv/bin/python}" deliver.py
```

1. `build.sh` compiles the local visibility baker, generates all meshes, UVs, seeded texture atlases and vertex shading, writes the GLBs and runs `verify.py`. It works offline without any study photos. The nine binaries and [inventory.json](inventory.json) matched byte for byte on a second build in an empty working directory. Inventory columns give filename, bytes, triangles, width, length, height and primitive count.
2. `studies.sh` restores any missing calibration photos one at a time with a delay, solves the cameras and writes the comparison sheets and credits. It uses the supplied files in `refs/` when present. Additional references are cached in `study/`. The URLs and attributions are in `commons.json`, `reference_urls.json` and `refs/credits.json`. Only this step needs the photos.
3. `daily.sh` imports the GLBs into Blender, renders both views in Cycles with warm sun, sky and asphalt, and assembles the sheets. Set `RESUME=1` only to reuse frames after an interruption. `iterations.py` assembles the saved earlier renders in `renders/1`, `renders/2b` and `renders/3`. The modelling code reflects the final revision.
4. `test.sh` installs its pinned test tools locally under `renders/` on the first run. [Khronos glTF Validator](validation.json) returned zero errors, warnings or information messages. [Three.js r179](browser.json) loaded and drew all nine through GLTFLoader in Chromium 131 with WebGL2 and SwiftShader. The test checked the model hierarchy, triangle counts, materials, wheel groups and GL errors. It does not measure game frame rate. The 20–33 calls per instance and transparent layers deserve attention in dense traffic.
5. `deliver.py` separates the nine runtime files in `traffic.zip`, sources and CC0 preview inputs in `traffic-source.zip`, and rendered evidence and photo credits in `traffic-studies.zip`. Extract the three in the same directory to follow all relative links. The source archive also carries the historical render frames.

## Sources and licenses

The meshes, procedural textures, vertex shading, hay, bark, optics and curtain patterns were created here from scratch. The original vehicle art is supplied under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Model names in the documentation identify the visual references. The generators do not sample photos or import third-party vehicle models.

The preview environment uses Poly Haven [Asphalt 02](https://polyhaven.com/a/asphalt_02) diffuse and normal maps and [Kloofendal 48d Partly Cloudy Pure Sky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) under [CC0](https://polyhaven.com/license). The build reads them from the supplied texture directory or the source archive's `render_inputs/`. None is embedded in a vehicle.

The supplied photo manifest identifies individual Wikimedia Commons contributors and differing licenses, in conflict with the blanket KartaView label in the brief. [CREDITS.md](CREDITS.md) follows that file and records the additional Commons studies. The annotated photo panels retain their respective source terms. Keep the credits with the comparisons and keep those images out of the game assets.
