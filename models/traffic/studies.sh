#!/bin/bash
# Use the local calibration cache if available. Fetch missing studies serially.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-/mnt/data/projects/drive-lab/venv/bin/python}
"$PY" fetch_studies.py
"$PY" match.py
"$PY" credits.py
