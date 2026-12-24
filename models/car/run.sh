#!/bin/bash
set -eu
cd "$(dirname "$0")"
export TMPDIR="$PWD/work" XDG_CACHE_HOME="$PWD/cache" PYTHONDONTWRITEBYTECODE=1
mkdir -p work cache
"${BLENDER:-blender}" -b --factory-startup --python-exit-code 1 --python render.py -- "$@"
