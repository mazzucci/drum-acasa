#!/usr/bin/env bash
# Everything except the artwork used for review can be generated offline.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p work cache
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR="$PWD/work" XDG_CACHE_HOME="$PWD/cache"
PYTHON=${PYTHON:-/mnt/data/projects/drive-lab/venv/bin/python}
"$PYTHON" build.py
"$PYTHON" validate.py
if [[ ${1:-} = preview ]]; then
    "$PYTHON" sources.py
    "$PYTHON" survey.py
    SPP=6 SCALE=.8125 ./run.sh match_quarter_rear match_front match_blue
    SPP=6 SCALE=.8125 ./run.sh match_quarter match_rear match_side
    "$PYTHON" proof.py
    SPP=9 SCALE=.92 ./run.sh back front
    SPP=9 SCALE=.92 ./run.sh bareside inside
    SPP=5 SCALE=.75 ./run.sh stripe stripe2
    SPP=18 SCALE=.9375 ROT=3.23 PREFIX=final ./run.sh beauty
    "$PYTHON" sheet.py
fi
