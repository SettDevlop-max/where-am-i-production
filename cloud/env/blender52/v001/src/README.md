# WHERE AM I? • Blender 5.2.6 LTS on Linux x86-64

This is a separate compatibility runtime. The production default remains Blender 4.3.2. No full migration, animation, rigging or BENCH-001. The launcher isolates Blender configuration and disables script auto-execution. All tests are optional when restoring a verified installation.

## Restore only

Use a new writable directory containing src/. Installation uses the official archive from download.blender.org and a pinned SHA-256. It needs curl, tar, xz, sha256sum and enough space for the download and extracted program. The binary is not part of this repository. A scratch environment may be reclaimed.

```sh
bash src/setup52.sh .
bash src/blender52 --version
bash src/blender52 -b -t 4 --factory-startup --python-exit-code 1 -P src/preflight.py -- scratch/env52
```

The installer accepts an existing blender-5.2.6-linux-x64.tar.xz in that directory. With a previously installed copy the installer checks the version. Do not save a 5.2 copy over older project data or change system PATH. Keep each new job's output in its own folder.

## Evidence and optional revalidation

Source inputs are preserved under 05_CGI_VFX_TESTS in Drive. Use a fresh directory, verified WAI_ENV-R03-R04_Fit_v001.blend and WAI_ENV-R03-R04_SourceQC_v001.zip in base/. Extract only src/build.py, src/fit.py, base/WAI_VFX-002_Probe_v002.blend and logs/fit.json from that archive to base/QC/. The pinned input is the R010 generator. preflight.py is the project CPU diagnostic, validate_fit.py is R010's validator pinned to version 5.2.6. No frame from the film set is rendered.

```sh
mkdir -p sandbox result
python3 src/adapt.py base/QC/src/build.py sandbox/port.py
bash src/blender52 -b -t 4 --factory-startup --python-exit-code 1 -P sandbox/port.py -- base/QC/base/WAI_VFX-002_Probe_v002.blend sandbox/PortSet.blend
bash src/blender52 -b sandbox/PortSet.blend -t 4 --python-exit-code 1 -P base/QC/src/fit.py -- sandbox/PortFit.blend
bash src/blender52 -b base/WAI_ENV-R03-R04_Fit_v001.blend -t 4 --python-exit-code 1 -P src/validate_fit.py -- result/fit52.json
bash src/blender52 -b sandbox/PortFit.blend -t 4 --python-exit-code 1 -P src/validate_fit.py -- result/port52.json
bash src/blender52 -b --factory-startup --python-exit-code 1 -P src/text_qc.py -- base/WAI_ENV-R03-R04_Fit_v001.blend sandbox/PortFit.blend result/lettering.json
bash src/blender52 -b -t 4 --factory-startup --python-exit-code 1 -P src/gas_check.py -- result/manta
```

For vdb_check.py, extract only B/cache/data/fluid_data_0001.vdb and B/cache/data/fluid_data_0089.vdb from WAI_VFX-002_CacheB_001-112_v001.zip into base/QC/base/ and open the probe in that directory. Pass result/legacy_vdb.json after --. The test reads grid metadata on two frames. No production bake.

For inspect_fit.py and pbr_test.py, launch each with the saved input, four threads and --disable-autoexec. Pass result/data43.json, result/data52.json or result/dataPort.json to inspect_fit.py. Pass result plus the tag pbr43, pbr52 or pbrPort to pbr_test.py. The first two cases open original Fit on the respective runtimes. Port uses PortFit under 5.2.6. The witness uses a separate temporary scene and six materials. Do not extrapolate timing to production shots. Run report.py on the unpacked evidence directory with Python, Pillow and NumPy. It includes the initial uncontrolled trials and intermediate adaptation as historical diagnostic inputs. The two labels have equal vertex positions but different polygon connectivity in the rebuilt variant. Do not infer full equivalence.
