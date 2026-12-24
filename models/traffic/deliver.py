"""Pack runtime, build sources and comparison photos separately for redistribution."""

import json
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

root = Path(__file__).resolve().parent
os.chdir(root)
assets = Path(
    os.environ.get(
        "ASSET_SRC",
        "render_inputs" if Path("render_inputs").is_dir() else "/mnt/data/projects/drive-lab/assets/src",
    )
)
inventory = json.loads(Path("inventory.json").read_text())
assert len(inventory) == 9
with ZipFile("traffic.zip", "w", compression=ZIP_STORED) as archive:
    for name, size, *_ in inventory:
        assert Path(name).stat().st_size == size
        archive.write(name)

with ZipFile("traffic-source.zip", "w", compression=ZIP_DEFLATED) as archive:
    for name in """
        build.sh test.sh daily.sh render.sh studies.sh requirements.txt
        assemble.py bake.cpp browser.cjs cart.py credits.py deliver.py details.py
        fetch_studies.py freight.py iterations.py landmarks.py match.py meshlib.py
        render.py roadcars.py shade.py validate.cjs verify.py
        NOTES.md CREDITS.md commons.json reference_urls.json refs/credits.json
        inventory.json validation.json browser.json cameras.json
    """.split():
        archive.write(name)
    for n in ["asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "kloofendal_48d_partly_cloudy_puresky.hdr"]:
        archive.write(assets / n, "render_inputs/" + n)
    for folder in ["1", "2b", "3"]:
        for frame in sorted((Path("renders") / folder).glob("*.jpg")):
            archive.write(frame)

with ZipFile("traffic-studies.zip", "w", compression=ZIP_DEFLATED) as archive:
    for name in (
        "NOTES.md",
        "CREDITS.md",
        "cameras.json",
        "iterations.jpg",
        "webgl.jpg",
        "preview.jpg",
        "rear.jpg",
    ):
        archive.write(name)
    for name in json.loads(Path("cameras.json").read_text()):
        archive.write("match_" + name + ".jpg")

for file in ("traffic.zip", "traffic-source.zip", "traffic-studies.zip"):
    with ZipFile(file) as archive:
        assert archive.testzip() is None
        print(file, Path(file).stat().st_size, "bytes", len(archive.filelist), "files")
