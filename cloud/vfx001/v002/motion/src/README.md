# WHERE AM I? · Optical distortion v002

These scripts extend the earlier three stills. The 720p prototype stays in its historical folder. For this scene the camera rotates around one point. The landscape, light and cloud field are stationary. Translation or animated weather requires a new bake or a different renderer. The ray mapping is artistic. No field equation or scientific validation is implied.

## Restore the delivered scene

Use an empty working directory. Place this entire src directory under it. Use Blender 4.3.2 CPU on Linux, NumPy, Pillow, FFmpeg with libx264 and FFprobe. Run all commands from the working directory. The primary scene already packs the directional EXR. Download WAI_VFX-001_Optical_v002.blend to build/ and the Anchors zip to the working directory. No automatic execution is required. F12 shows the candidate. The clean RGB AOV is saved by the compositor. The angle and amplitude are keyed. In the material “Optics” the Value node “Pulse amplitude” controls the envelope.

```bash
set -e
mkdir -p build audit
unzip -q WAI_VFX-001_Anchors_v002.zip
sha256sum -c SHA256SUMS
blender -b --disable-autoexec build/WAI_VFX-001_Optical_v002.blend -t 8 --python-exit-code 1 -P src/render.py -- restore
python src/reproduce.py
```

Restore renders F048, F112 and F192 to restore/. Compare RGB, since filenames, dates and rendering times change the PNG metadata. The prior gate covers the supplied scene and paired PNGs only. For exact reruns in that directory the following commands keep all nine verified pairs. Do not rerun as part of ordinary handoff.

```bash
blender -b --disable-autoexec build/WAI_VFX-001_Optical_v002.blend -t 8 --python-exit-code 1 -P src/render.py -- sequence
OPENBLAS_NUM_THREADS=1 python src/check.py full
python src/review.py
bash src/encode.sh
OPENBLAS_NUM_THREADS=1 python src/media_qc.py deliver
bash src/tag.sh
python src/tag_qc.py tagged
```

Publish the three movies in tagged/. FFmpeg 7.1.6 left primaries and transfer unspecified in the first encode. The final stream copy writes Rec.709 primaries and matrix with sRGB transfer matching the AgX display output. tag_qc.py checks timestamps, the final tags and all RGB hashes against the initial compressed decode. Run it on a retrieved folder for a second byte and pixel check.

Review typography uses Inter Regular and Bold and Space Grotesk Bold in the paths in review.py, plus DejaVu Sans Mono. Adjust those paths locally for a different Linux font installation. They do not affect the two clean movies. Reproducibility checks in this release cover the restored RGB anchors on the recorded runtime and complete downloaded film decodes. No cross-platform identity guarantee.

## Reconstruct the source if needed

Use the static WAI_VFX-001_SourceQC_v002.zip in intake/. The delivered Terrain scene preserves the four revised meshes. The Linear archive includes the independent foreground RGBA, Z pass and finished directional radiance. For an optional new build start in a fresh directory. Use g++ with OpenMP. The volume model uses seeded 3D noise, directional extinction and approximate airlight. It is separate from the project fluid simulations.

```bash
set -e
mkdir -p build audit frames deliver
blender -b --disable-autoexec intake/out/WAI_VFX-001_Plate_v002.blend -t 8 --python-exit-code 1 -P src/terrain.py
blender -b --disable-autoexec build/terrain.blend -t 8 --python-exit-code 1 -f 1
blender -b -t 6 --python-exit-code 1 -P src/convert.py -- unpack
g++ -std=c++17 -O3 -ffp-contract=off -fopenmp src/atmosphere.cpp -o build/cloud
OMP_NUM_THREADS=8 build/cloud
blender -b -t 6 --python-exit-code 1 -P src/convert.py -- pack
blender -b --factory-startup -t 6 --python-exit-code 1 -P src/rig.py
blender -b --disable-autoexec build/WAI_VFX-001_Optical_v002.blend -t 8 --python-exit-code 1 -P src/render.py -- anchors
OPENBLAS_NUM_THREADS=1 python src/check.py anchors
```

Re-evaluate the inspected anchor set according to protocol.md for any changed scene. A new audit/gate.json must describe the actual visual decision with result PASS, inspected [48,112,192], input_png from audit/anchor_metrics.json and blend_sha256 from the new scene. Never transplant the prior approval to a changed scene. The stored sequence script rejects a missing gate, changed input hashes, wrong resolution or broken dependencies.

## Interpretation

The clean and effect outputs share one Cycles evaluation per frame. The full-size emission and the clean color AOV reference the same linear environment through the calibrated nodal projection. The 2304 × 1296 reserve permits a pan at higher than delivery pixel density. There is no crop from the v001 movie. Camera shutter is 0.5 frames. The scalar field is sampled once per frame. Its strength uses a time-warped quintic rise to F112 and a quintic return to zero at F192. Pixel coordinates refer to a 48 mm, 36 mm horizontal camera at the reference angle. The hard comparison in check.py is synthetic, normalized to the same maximum. Each nonzero strength scales the same field. The repeated percentage is consequently a property of the field, not a set of independent measurements.
