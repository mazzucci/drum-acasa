#!/bin/sh
set -eu
mkdir -p work
export TMPDIR="$PWD/work"
exec "${BLENDER:-blender}" -b --factory-startup --python-exit-code 1 --python render.py -- "$@"
