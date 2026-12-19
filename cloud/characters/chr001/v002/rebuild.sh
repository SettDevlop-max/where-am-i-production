#!/bin/sh
# Run in the extracted v002 folder. Use a fresh output directory.
set -eu
: "${BLENDER:=blender}"
: "${THREADS:=6}"
a="$1"
o="$2"
mkdir "$o"
b="$o/WAI_CHR-001_Leon_Face_v002.blend"
run_blender() {
    "$BLENDER" -b -t "$THREADS" --factory-startup --disable-autoexec --python-exit-code 1 "$@"
}
run_blender "$a" -P src/refine.py -- "$o"
run_blender "$b" -P src/verify.py
run_blender "$b" -P qa/fingerprint.py
run_blender -P qa/regression.py -- "$a" "$b" "$o/regression.json"
run_blender -P qa/contact.py -- "$a" "$b" "$o/contact.json"
run_blender -P qa/widths.py -- "$a" "$b" "$o/widths.json"
echo "6199aac01df8b8610f125557114bfbd894dd6657688564235ad920529da0e38f  $o/qc.json" | sha256sum -c -
echo "a05bd519d5f0825d349d6f0e4d4f2f45935444d7220fde7109fef58e505d6970  $o/fingerprint.json" | sha256sum -c -
if [ "${3:-}" = plates ]; then
    for x in Portrait Angles Close; do
        run_blender "$b" -P src/plates.py -- "$x"
        mv "$o/Leon_${x}_F013_v002.png" "$o/WAI_CHR-001_Leon_${x}_F013_v002.png"
    done
    run_blender "$b" -P src/mobile.py
fi
