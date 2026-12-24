#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
PY=${PYTHON:-/mnt/data/projects/drive-lab/venv/bin/python}
mkdir -p renders/scratch
export TMPDIR="$PWD/renders/scratch"
g++ -std=c++17 -O3 -fPIC -shared bake.cpp -o renders/visibility.so
"$PY" roadcars.py
"$PY" freight.py
"$PY" cart.py
"$PY" verify.py
