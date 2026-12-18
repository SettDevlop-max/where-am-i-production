# WHERE AM I? / VFX-001 / retrospective audit

This is the audit of the existing 14 December 2026 hybrid lensing study. These scripts were written on 18 December. They analyze source pixels and create an inspection sheet. No historical rendering code or Blender scene is inferred. The separately archived upload is a possible background source. It has its own effects, so it is not a control for the entire shot.

## Reproduction

Download the versioned SourceQC ZIP from the private 05_CGI_VFX_TESTS/WAI_VFX-001_Recovery_v001 folder. Preserve the originals. Extract into an empty directory. This repository stores only text. To use a checkout, place its src directory next to the extracted intake and audit directories.

1. Check the package against the Drive manifest. In the unpacked directory, run `sha256sum -c checksums.sha256`.
2. Use FFmpeg and FFprobe, Python 3 with NumPy, SciPy and Pillow, Open Sans and DejaVu Sans Mono. See audit/runtime.txt for the tested versions. Run `bash src/run.sh recheck` from the unpacked directory. Each rerun needs a new output directory.
3. Read recheck/results.json, frames.csv, spot.json and inspection.jpg. All frame numbers are one-based. Time is the presentation timestamp of the start of each frame, in seconds from F001. The earlier upload has audio beyond its final video frame. Only its video stream is compared.
4. Compare video RGB hashes with audit/qc/frames.csv. The test checks all 192 frames and numeric columns. Use the recorded software versions for exact decoding. Color conversions, numerical optimizers and fonts can differ across builds.

The gray8 registration is a two-dimensional control. The original lensing, movement, atmosphere, camera and rendering software cannot be uniquely identified from an encoded MP4. The spot measurement is exploratory. No new scene, change in canon, production render or benchmark is part of the audit. The original and the similarly named duplicate preview are retained separately in intake for chain of custody.
