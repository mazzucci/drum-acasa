#!/bin/sh
# Run from this directory. Override PYTHON, PH_ASSETS, FONT_DIR or BLENDER if needed.
set -eu
cd "$(dirname "$0")"
mkdir -p work
export TMPDIR="$PWD/work"
export PYTHONDONTWRITEBYTECODE=1
py=${PYTHON:-/mnt/data/projects/drive-lab/venv/bin/python}
"$py" atlas.py
"$py" build.py
"$py" check.py
if [ "${1:-}" = "--models-only" ]; then exit 0; fi
"$py" scenery.py
./render.sh far 700 3 road above
./render.sh review 1480 8 porch road above
./render.sh review 910 7 side arcade gate cells chapel
"$py" boards.py
