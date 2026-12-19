# CHR-001.3 · v002

A non-destructive derivative of the v001 FK study. Only technical sources are tracked here. Supply the authorized v001 Blender file separately. The baseline SHA-256 is checked on entry. The original CC0 HM08 graphical data is documented in the v001 source package. The character, artwork and costume design remain with the project.

## Rebuild

On Linux use Blender 5.2.6 LTS, Cycles CPU, a clean output directory and the same architecture for strict digest comparisons.

```sh
BLENDER=/path/to/blender THREADS=6 sh rebuild.sh /path/to/v001.blend rebuild
```

The output directory must not yet exist. To recreate three review images and the mobile GLB, append `plates` to that command. Read the numerical regression and contact reports before any other use. A separate invocation of Blender for each diagnostic keeps the fingerprint on F013. The QC scan itself ends on F025. The reference digests cover cage motion and object transforms, vertex coordinates, UVs, vertex colors and curve control data. Blender file bytes, complete shader graphs and render pixels are outside the identity guarantee.

## Review

Portrait uses the original 52 mm camera and lighting. Angles groups three linked views for silhouette review. Close uses a different 103 mm camera and reduced fill. Only Portrait is the matched comparison. For a lossless side-by-side crop, supply the two full portraits to FFmpeg with DejaVu Sans installed.

```sh
sh compare.sh old.png new.png comparison.png
```

The mobile GLB is a static approximation. Do not infer gait, garment clearance, eyelid closure, identity approval, animation readiness or production migration from these tests. See the separate production audit for decision criteria and residual issues.
