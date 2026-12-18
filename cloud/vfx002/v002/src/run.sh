#!/usr/bin/env bash
# Run from a clean v002 directory containing src/ and downloaded base/ payloads.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-8}"
mkdir -p io/B native log cmp deliver final_frames
bl=(blender -b --disable-autoexec)
bpy=(-t "$OMP_NUM_THREADS" --python-exit-code 1 -P)
case "${1:-}" in
  prepare)
    python3 src/verify.py --extract
    if [[ ! -d io/B/cache ]]; then cp -a base/B/cache io/B/; fi
    cp -n base/B/bake.blend io/B/
    if [[ ! -e deliver/B ]]; then ln -s ../base/B deliver/B; fi
    # Only enable on the recorded Python 3.13 Debian build, for cache reading.
    if [[ "${MANTA_DEBIAN_313:-0}" == 1 ]]; then
        gcc -shared -fPIC -O2 base/src/manta_compat.c -ldl -o io/manta_compat.so
        LD_PRELOAD="$PWD/io/manta_compat.so" "${bl[@]}" io/B/bake.blend "${bpy[@]}" base/src/extract.py
    else
        "${bl[@]}" io/B/bake.blend "${bpy[@]}" base/src/extract.py
    fi
    ffmpeg -v error -nostdin -n -i base/WAI_VFX-002_LosslessRGB_v001.mkv -vf "select='eq(n,77)+eq(n,88)+eq(n,131)'" -fps_mode passthrough -threads 2 -start_number 1 cmp/control_%d.png
    mv cmp/control_1.png cmp/v001_078.png
    mv cmp/control_2.png cmp/v001_089.png
    mv cmp/control_3.png cmp/v001_132.png
    python3 src/verify.py --rgb --grid
    g++ -std=c++17 -O3 -march=native -shared -fPIC -ffast-math -fopenmp -o io/refine.so src/transport.cpp
    g++ -std=c++17 -O3 -march=native -shared -fPIC -ffast-math -fopenmp -o io/pass.so base/src/pass.cpp
    ;;
  anchors)
    # Existing EXRs with matching receipts are read back, never re-rendered.
    "${bl[@]}" base/WAI_VFX-002_Probe_v001.blend "${bpy[@]}" src/native.py -- native
    "${bl[@]}" base/WAI_VFX-002_Probe_v001.blend "${bpy[@]}" src/scene.py
    "${bl[@]}" deliver/WAI_VFX-002_Probe_v002.blend "${bpy[@]}" src/scene.py
    "${bl[@]}" base/Stage.blend "${bpy[@]}" src/filter.py -- 78 89 132
    "${bl[@]}" base/Stage.blend "${bpy[@]}" src/review.py -- io/refine.so final_frames 78 89 132
    python3 src/measure.py
    python3 src/sheet.py
    ;;
  sequence)
    test -f log/visual.ok
    "${bl[@]}" base/Stage.blend "${bpy[@]}" src/review.py -- io/refine.so final_frames
    bash src/encode.sh final_frames
    python3 src/qc.py final_frames
    ;;
  *) echo "Use prepare, anchors, or sequence. Read src/README.md first." >&2; exit 2 ;;
esac
