"""Assemble the runtime, source and review archives. Run from this directory."""

import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

CARS = ["sedan", "suv", "hatch"]
SOURCE = """build.sh build.py dimensions.py geom.py coach.py ends.py lamps.py details.py meshlib.py
bake.cpp shade.py requirements.txt readglb.py verify.py fetch.py sources.json other_sources.json
credits.py calibrate.py optics.py picks.py render.sh render.py compare.py test.sh browser.cjs
validate.cjs deliver.py""".split()
REVIEW = """NOTES.md CREDITS.md inventory.json browser.json validation.json cameras.json fit.json
webgl.jpg preview.jpg iterations.jpg match_sedan.jpg match_suv.jpg match_hatch.jpg""".split()
SKY = ["asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "kloofendal_48d_partly_cloudy_puresky.hdr"]


def put(name, paths, extra=()):
    with ZipFile(name, "w", compression=ZIP_DEFLATED, compresslevel=6) as z:
        for path in paths:
            z.write(path)
        for path, arc in extra:
            z.write(path, arc)
    with ZipFile(name) as z:
        assert z.testzip() is None
        print(name, len(z.namelist()), "files", Path(name).stat().st_size, "bytes")


if __name__ == "__main__":
    src = Path(
        os.environ.get(
            "ASSET_SRC",
            "render_inputs"
            if Path("render_inputs").exists()
            else "/mnt/data/projects/drive-lab/assets/src",
        )
    )
    history = [
        Path("renders") / r / (k + "_" + v + ".jpg") for r in ("1", "2", "3") for k in CARS for v in "fr"
    ]
    put("traffic.zip", ["traffic_" + k + ".glb" for k in CARS])
    put(
        "traffic-source.zip",
        SOURCE + ["NOTES.md", "CREDITS.md"] + history,
        [(src / n, "render_inputs/" + n) for n in SKY],
    )
    put("traffic-studies.zip", REVIEW)
