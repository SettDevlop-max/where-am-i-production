#!/usr/bin/env bash
# From the root of a clean unpacked evidence package.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
out="${1:-recheck}"
test ! -e "$out" || { echo "Choose a fresh output directory" >&2; exit 2; }
mkdir -p "$out"
(cd intake && sha256sum -c inputs.sha256)
python3 src/verify_lensing.py intake "$out" > "$out/verify.log"
python3 src/inspection.py intake "$out" > "$out/detail.log"
python3 src/sheet.py "$out" "$out/inspection.jpg"
python3 src/check.py "$out"
