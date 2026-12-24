"""Archive the two vehicles, public sources and review sheets, excluding build caches."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

inputs = [
    ".gitignore",
    "NOTES.md",
    "requirements.txt",
    "build.sh",
    "run.sh",
    "build.py",
    "mesh.py",
    "panels.py",
    "fittings.py",
    "wheels.py",
    "finishes.py",
    "cabin.py",
    "lod.py",
    "validate.py",
    "check.mjs",
    "webgl.mjs",
    "sources.py",
    "survey.py",
    "traces.py",
    "proof.py",
    "render.py",
    "scenery.py",
    "sheet.py",
    "package.py",
    "car.glb",
    "car_lod.glb",
    "preview.jpg",
    "beauty.jpg",
    "reflections.jpg",
    "match_quarter.jpg",
    "match_blue.jpg",
    "match_front.jpg",
    "match_side.jpg",
    "match_quarter_rear.jpg",
    "match_rear.jpg",
    "work/fit.json",
    "work/cameras.json",
    "work/results.json",
]
if __name__ == "__main__":
    dest = Path("work/dn1a-player-car.zip")
    with ZipFile(dest, "w", compression=ZIP_DEFLATED, compresslevel=7) as archive:
        for path in inputs:
            archive.write(path, arcname="dn1a-player-car/" + path)
    with ZipFile(dest) as archive:
        assert len(archive.namelist()) == len(inputs)
        assert archive.testzip() is None
        for path in inputs:
            assert archive.read("dn1a-player-car/" + path) == Path(path).read_bytes()
    print(dest, dest.stat().st_size, "bytes", len(inputs), "files")
