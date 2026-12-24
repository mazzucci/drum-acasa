#!/bin/bash
# RESUME=1 reuses existing frames after an interruption.
set -euo pipefail
cd "$(dirname "$0")"
names=(sedan suv pickup estate hatch van logs cart truck)
SPP=7 ./render.sh day f "${names[@]}"
SPP=4 ./render.sh day r "${names[@]}"
"${PYTHON:-/mnt/data/projects/drive-lab/venv/bin/python}" assemble.py
