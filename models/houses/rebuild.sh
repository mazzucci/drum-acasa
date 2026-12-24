#!/usr/bin/env bash
# Run from the houses folder. Only build/ and the documented deliverables are written.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
PYTHON="${PYTHON:-/mnt/data/projects/drive-lab/venv/bin/python}"
BLENDER="${BLENDER:-blender}"
mkdir -p build
"$PYTHON" atlas.py
"$PYTHON" houses.py
"$PYTHON" verify.py
if [[ "${1:-}" == "--model-only" ]]; then exit 0; fi
"$BLENDER" -b --factory-startup --python-exit-code 1 --python render.py -- final 760 7
"$BLENDER" -b --factory-startup --python-exit-code 1 --python render.py -- road 540 4 \
    house_old_a house_old_b block_a shed_a chalet_a chalet_b house_new_a house_new_b
"$PYTHON" sheets.py
