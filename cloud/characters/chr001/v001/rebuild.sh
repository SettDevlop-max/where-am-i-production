#!/usr/bin/env bash
# Use the extracted CC0 data directory alongside src. Never run on approved assets.
set -eu
cd "$(dirname "$0")"
b="${BLENDER:-blender}"
"$b" --version | grep -q 'Blender 5.2.6' || { echo 'Use the tested Blender 5.2.6 executable.' >&2; exit 2; }
mkdir -p work out
if [ -e out/WAI_CHR-001_Leon_BaseMeshFK_v001.blend ]; then
  echo "Run in a clean copy. Existing output preserved." >&2
  exit 3
fi
run_blender() {
  "$b" -b -t 6 --factory-startup --disable-autoexec --python-exit-code 1 "$@"
}
run_blender -P src/checkmesh.py
run_blender -P src/build.py
project=out/WAI_CHR-001_Leon_BaseMeshFK_v001.blend
run_blender "$project" -P src/verify.py
if [ -f evidence/qc.json ]; then
  cmp evidence/qc.json out/qc.json || echo 'Inspect metrics and geometry hashes for platform differences.'
fi
if [ "${1:-}" = "--with-media" ]; then
  run_blender "$project" -P src/mobile.py
  run_blender "$project" -P src/render.py
fi
