#!/bin/bash
# Install dev tools locally. Browser, package cache and temporary profile stay in renders/.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p renders/scratch
export TMPDIR="$PWD/renders/scratch" NODE_COMPILE_CACHE="$PWD/renders/scratch/node"
if [[ ! -f renders/validator/node_modules/three/build/three.module.js ]]; then
  npm --cache "$PWD/renders/npmcache" --prefix "$PWD/renders/validator" install \
    --no-fund --no-audit --ignore-scripts --save-exact gltf-validator@2.0.0-dev.3.10 \
    @sparticuz/chromium@131.0.1 puppeteer-core@23.11.1 three@0.179.1
fi
node validate.cjs
node browser.cjs
