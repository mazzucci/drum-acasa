#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR="$PWD/build"
mkdir -p build
P=${PYTHON:-/mnt/data/projects/drive-lab/venv/bin/python}
B=${BLENDER:-blender}
if [[ "${1:-}" != "test" ]]; then "$P" atlas.py; fi
"$P" kit.py
"$P" verify.py
if [[ "${1:-}" == "game" ]]; then exit 0; fi
WIDTH=${WIDTH:-400} SAMPLES=${SAMPLES:-4} "$B" -b --factory-startup -t 8 --python-exit-code 1 --python render.py > build/render.log 2>&1
if [[ "${1:-}" != "test" ]]; then
    MODE=compare SHOT=${SHOT:-600} SAMPLES=${SAMPLES:-4} "$B" -b --factory-startup -t 8 --python-exit-code 1 --python render.py > build/scenes.log 2>&1
    "$P" sheets.py
fi
