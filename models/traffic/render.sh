#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OMP_NUM_THREADS=8
mkdir -p renders/scratch
export TMPDIR="$PWD/renders/scratch"
"${BLENDER:-blender}" -b -t 8 --python-exit-code 1 --python render.py -- "$@"
