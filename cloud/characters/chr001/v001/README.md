# WHERE AM I? • CHR-001.2
Dr. Leon Vale, technical base and FK deformation probe v001. Phase 06 remains open. No costume lock, identity sign-off, production renderer migration or HYB-001 execution.

## Inspect the asset
Open the editable BLEND in Blender 5.2.6 LTS. The scene is metric. At frame 1 the body cage measures 1.710 m excluding the groom. Select Leon.FK in the Outliner, enable In Front in armature display and use Pose Mode. Frame 13 is a relaxed fitting. At frame 25 the left forearm reaches while the right knee bends. The three keys give 25 evaluation samples at 24 fps. No gait, root travel, facial controls or shot camera path are supplied.

To inspect the fitted body cage use Edit Mode on Leon.Body. Coverage under the provisional uniform uses a reversible modifier. The separate 03 collection contains a single garment foundation with modular trim. Placeholder identification plate, temple contacts and hair are for scale. The F013 GLB has simplified materials, fewer strands and frozen transforms. It is intended for rotation in a model viewer.

## Reproduce
The source and QC archive in 04_ASSETS/WAI_CHR-001_Leon_BaseMeshFK_v001 contains the complete data directory. Copy data beside src if working from GitHub. The private artwork is not needed at runtime. There are no add-on scripts to enable. Use a clean directory and a Blender 5.2.6 Linux binary. The existing ENV-001 pipeline remains authoritative for a fresh runtime.

```bash
BLENDER=/absolute/path/to/blender bash rebuild.sh
# In a second clean directory, include 3 CPU Cycles review frames and a GLB
BLENDER=/absolute/path/to/blender bash rebuild.sh --with-media
```

Run the environment smoke test first on a new machine. The scripts do not access accounts or the network. Blender includes NumPy and its glTF exporter. Expect matching geometry and weight digests with the tested build. File timestamps, host paths, compression, sampling, denoiser and hardware may change binary output. The JSON audit is scoped to the underlying body and main garment cages. It excludes component-to-component collision and final surface quality. Diagnostic wireframe is generated from the evaluated pose in memory for the rig plate. Supplementary views never become duplicate actors in the saved scene.

## Provenance
MakeHuman Team HM08 base, morph deltas, fitting helper, joint definitions and weight data from [MPFB2](https://github.com/makehumancommunity/mpfb2/tree/232321450cb8f1090efb30dd70465c6749dc94d6), graphical assets released under CC0 1.0. Source paths and SHA-256 are in data/origin.json. Original license files accompany the source archive. No MPFB add-on code was executed or bundled. Character references from CHR-001 sheet A and the R012 study. A generic morph file label has no bearing on the character's biography.

## Technical limits
Cage tests require one consistently oriented closed body, positive volume, UV loop count, no degenerate polygons, no nonadjacent self-intersections, normalized skinning and no sole under the floor beyond 1 mm. Checks sample each of the 25 integer frames. The boot support test uses the lowest sole vertex on the Z=0 datum. It does not test balance or locomotion. The GLB exporter may emit an armature warning while traversing the original scene. Static geometry is evaluated before export and the result is imported into an empty scene to check bounds.
