#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p renders/scratch work
export TMPDIR="$PWD/renders/scratch"
PY=${PYTHON:-/mnt/data/projects/drive-lab/venv/bin/python}
g++ -O3 -std=c++17 -shared -fPIC bake.cpp -o renders/visibility.so
"$PY" build.py
"$PY" verify.py
if [ "${1:-}" = preview ]; then
  "$PY" fetch.py
  "$PY" credits.py
  "$PY" calibrate.py
  ./render.sh final frm
  "$PY" compare.py
fi
