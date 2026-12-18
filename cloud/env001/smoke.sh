#!/bin/bash
set -euo pipefail
export PATH=/usr/bin:/bin
umask 077
here=$(cd -- "$(dirname -- "$0")" && pwd)
out=$(mktemp -d "${ENV001_ROOT:-/workspace}/ENV-001.XXXXXXXX")
echo "ENV-001 evidence: $out"
trap 'echo "FAIL: retained evidence in $out" >&2' ERR
cd "$out"
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 \
    -P "$here/smoke.py" -- "$out" 2>&1 | tee run.log
test -s result.json
cat result.json
