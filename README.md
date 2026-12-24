# Drum acasă (The road home)

Drive the real DN1A, from the northern roundabout in Ploiești to Cheia Monastery, 61.5 km, in the browser.

The promise is fidelity: somebody who grew up along this road should recognize it. So nothing about the road is invented where open data can answer.

![Four places on the road: on the left the real photo, on the right the game](docs/compare.jpg)

*Left: street photos from July 2016, by KartaView contributors, CC BY-SA 4.0. Right: the game, from the same spots.*

## What is real

- **The road:** its line, its climb, the bends, and the markings, noted from 1,415 street photos.
- **The roadside:** guardrails, stone parapets, concrete posts, walls, fences, poles and signs stand about where the photos show them.
- **The trees:** about 625,000, placed from a map of tree heights with one-meter detail. A leafless satellite scene tells the spruce from the beech.
- **The buildings:** 5,264 real footprints. The type and the colors come from the photos where a house is visible in them.
- **The monastery:** modeled on its real floor plan and on openly licensed photos.

## What isn't, yet

- Most houses are close in size, kind and color, and aren't copies.
- The photos are from 2016 and 2017, so newer things are missing.
- The first 5 km out of Ploiești have few open photos and rely on the map alone.
- Elevation comes from satellites with 30 m detail, so small dips and exact slopes beside the road are estimates.
- It was developed on a machine without a graphics card. The speed on real phones and laptops still has to be measured.

## Run it

```sh
npm install
npm run dev
```

Arrows or WASD to drive, Space for the handbrake, C for the camera, R to return to the road. Phones get a steering pad and pedals. Gamepads work.

`?km=44.6` starts at a place, and `?photo=45404,1.6` puts the camera where a street photo was taken, 45,404 m along the road and 1.6 m right of the middle.

## Rebuild the road, or build another

The steps in `tools/` work for any two places. Change `START` and `END` in `tools/route.py`, then:

```sh
pip install numpy scipy shapely pyproj rasterio mercantile pillow
export LAB=/some/folder/            # downloads go here, about 2 GB
python tools/collect.py             # the route, street photos and map data
python tools/rasters.py             # elevation, tree heights, satellite scenes
python tools/rasters.py farcolor
GEMINI_ENV=~/key.env python tools/label.py   # notes from the photos (needs a Gemini key)
python tools/build.py               # writes public/route/
```

`tools/compare.cjs` lays the game next to the real photos. That is how the road is checked. The tree map tiles, the satellite scenes and the grid's origin are chosen for this valley in `tools/rasters.py`, so another region needs those lines changed as well.

The models are built by scripts too: see `models/`.

## Licenses

Code: MIT. Data and pictures: see [CREDITS.md](CREDITS.md).
