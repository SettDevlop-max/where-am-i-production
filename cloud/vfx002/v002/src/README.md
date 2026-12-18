# VFX-002 v002 | Volumetric rendering refinement

This is a non-story lighting review. Google Drive remains authoritative. Use a fresh directory with this src directory immediately inside it. All commands below use that directory as working directory. Keep the verified v001 payload and approved sources unchanged.

## Dependencies

Use Linux, Blender 4.3.2 with Cycles, OpenVDB and Mantaflow, GCC and G++ with OpenMP, FFmpeg and FFprobe, Python 3 with NumPy, SciPy and Pillow, DejaVu Sans. Check the active environment with ENV-001 before a new production run. Put the following unmodified v001 files from 05_CGI_VFX_TESTS/WAI_VFX-002_Interaction_v001 in base/.

- WAI_VFX-002_Manifest_v001.json
- WAI_VFX-002_Probe_v001.blend
- WAI_VFX-002_CacheB_001-112_v001.zip
- WAI_VFX-002_CacheB_113-156_v001.zip
- WAI_VFX-002_CacheB_157-192_v001.zip
- WAI_VFX-002_SourceQC_v001.zip
- WAI_VFX-002_CyclesEXR_v001.zip
- WAI_VFX-002_LosslessRGB_v001.mkv

The seven inputs are checked against a pinned SHA-256 manifest. Do not call bake.py. The input called B/bake.blend supplies the saved domain reader for the existing modular cache only. The playback blend reads VDB directly. The optional compatibility library is restricted to the extraction process on the affected Debian build. Inspect its source before use. Other installations should leave that switch off.

## Execution

1. Run `bash src/run.sh prepare`. On the recorded Debian / Python 3.13 build use `MANTA_DEBIAN_313=1 bash src/run.sh prepare`. Verify 192 VDBs, all 88 plates, the original RGB samples and an exact grid CSV comparison.
2. To audit with the delivered native output, extract WAI_VFX-002_NativeCycles_v002.zip into the working directory and run `sha256sum -c native/sha256.txt`. For an independent native re-render leave native/ empty. Run `bash src/run.sh anchors`. It also saves and reopens the derivative scene. Native uses the same seven emitters, a 48-sample budget, step rate 1.0 and one volume bounce. The unused velocity scale is zero with volume motion blur already disabled. Shutter for moving geometry is unchanged.
3. Inspect deliver/WAI_VFX-002_Comparison_v002.jpg, log/gate.json, the raw images and the candidate frames. Read protocol.md. Reject obvious halos, clipping or shifted framing. Record findings separately. Only after the numerical and visual checks pass, bind the review to the actual result with `sha256sum log/gate.json | cut -d ' ' -f1 > log/visual.ok`.
4. Run `bash src/run.sh sequence`. It reuses the evaluated anchors. The MKV is lossless RGB with no audio. The MP4 carries the original synthetic stereo track. Check log/movie_qc.json and log/Decoded_contact.jpg. Keep the deliverable scene beside the original extracted B directory when copying it elsewhere.

The review computes single scattering and shadow transmittance over the same 4 cm cells. The source is trilinearly interpolated. The camera step is 2 cm, with a 7.2 cm shadow step. The diffuse floor and upper contribution in config.json are a single F078 calibration for every frame. The other two anchors are validation frames. No procedural detail or estimated fluid motion is added. Filtered images are for inspection only. The measured errors in display-space luma compare both review methods to the same lighting reference. No claim of physical convergence or feature approval follows. Slightly different floating-point results across processors are possible. Reproduce the direct images from the archived EXRs for exact comparison.

For independent QC use `python3 src/verify.py --grid --rgb` and `python3 src/qc.py final_frames`. The sequence requires a successful gate and unchanged file hashes. The build and checks are CPU-only and require no external generation provider.
