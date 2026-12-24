#!/usr/bin/env bash
# Recreate all runtime images, metadata and both proof sheets from this directory.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
blender="${BLENDER:-blender}"
python="${PYTHON:-/mnt/data/projects/drive-lab/venv/bin/python}"

"$blender" -b --python-exit-code 1 --python bake.py
"$python" finish.py
"$python" review.py
