# WHERE AM I? • Phase 06 • R03/R04 v001

Engineering test only. A single Z02 research route through an open staff door. No approval of costume, signage, physical safety, G1/G2/G3 or a finished shot. CHR-001 is a viewport-only scale guide. The only rendered anchors are F001, F096 and F192. Full animation and vendor testing are out of scope.

## Verification without generating frames

Use Blender 4.3.2, Python 3 with NumPy and Pillow, FFmpeg/FFprobe and DejaVu Sans. In a clean directory, put the downloaded plates, track and scene in out/. Use the following from the parent of src/. The first check needs only the blend and the reference JSON. For a linear-to-display check use the original saved AgX settings. qcColor/ is a scratch directory. color_check.py performs image decoding and a color conversion only.

```sh
mkdir -p scratch
blender -b --disable-autoexec out/WAI_ENV-R03-R04_Set_v001.blend --python-exit-code 1 -P src/validate.py -- scratch/reopen.json
cmp out/WAI_ENV-R03-R04_Track_v001.json scratch/reopen.json
blender -b --disable-autoexec out/WAI_ENV-R03-R04_Set_v001.blend --python-exit-code 1 -P src/color_check.py -- out qcColor
python3 src/measure.py out
```

A fresh build additionally uses the read-only Z06 donor WAI_VFX-002_Probe_v002.blend, Drive ID 1UWDY1lz-sHto_Q9zzTVVeYRuLs3nnoln in base/. Its SHA-256 is pinned in build.py. Import only numbered materials and localize them. Do not load the fluid scene, caches or bake. Scene uses built-in type. No input files are needed to open the delivered blend.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P src/build.py -- base/WAI_VFX-002_Probe_v002.blend scratch/test.blend
blender -b --disable-autoexec scratch/test.blend --python-exit-code 1 -P src/validate.py -- scratch/rebuild.json
cmp out/WAI_ENV-R03-R04_Track_v001.json scratch/rebuild.json
```

Compare track JSON and semantic digest on the reference build. Binary .blend identity is not expected on fresh creation. SHA-256 of the published files verifies transfer. The geometric digest covers evaluated world vertices, counts, material connections and input values, lights and guide transforms. It is a regression check, not a hash of every Blender property. Tests use sampled frames, evaluated world bounds against a 0.50 m actor radius and 0.25 m camera radius, a 0.08 m minimum remaining margin, ground and visual rays. Door leaves stay open. No continuous-time physics or skin/cloth validation.

## Reproduction boundaries

still.py is the archived single-frame renderer, invoked during the authorized run with Blender in background on the saved set and arguments after -- of out followed by one frame number. It writes PNG and EXR from the same render result and refuses existing plate names. No rerender needed or authorized. board.py takes the output folder and assembles the review diagram from existing display PNGs using the measured path. Keep overlays separate from plates. No external calls in these scripts.

## Fit revision for subsequent blocking

The three reference images and board belong to Set_v001. A supplemental static fit test found eight overlaps between the left rear worktop and parts of two racks outside the staff route. Preserve that source. Fit_v001 moves the rear workstation 0.34 m toward the door. The trajectory stays unchanged. This geometry correction has no new render. Do not label Set images as Fit renders.

```sh
blender -b --disable-autoexec scratch/test.blend --python-exit-code 1 -P src/fit.py -- scratch/fit.blend
blender -b --disable-autoexec scratch/fit.blend --python-exit-code 1 -P src/validate.py -- scratch/fit.json
```

Compare scratch/fit.json with logs/fit.json in SourceQC. The tests cover the designated furniture pairs and trajectory, not all possible intersections in a complete building.
