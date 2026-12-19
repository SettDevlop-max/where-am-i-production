"""WHERE AM I? / ENV-001. Non-canon Blender environment smoke test.
Run: blender -b -t 4 --python-exit-code 1 --python WAI_ENV001_preflight.py -- /path/to/output
Creates a diagnostic .blend, tiny CPU Cycles render and JSON report.
"""
import bpy
import json
import os
import platform
import sys
import time
import traceback
from pathlib import Path

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = Path(args[0] if args else './WAI_ENV001_output').resolve()
out.mkdir(parents=True, exist_ok=True)
report = {'test': 'ENV-001', 'scope': 'non-canon diagnostic only',
          'blender_version': bpy.app.version_string, 'binary': bpy.app.binary_path,
          'platform': platform.platform(), 'logical_cpus': os.cpu_count(),
          'cycles_cpu': 'NOT_RUN', 'save_reopen': 'NOT_RUN', 'gpu_render': 'NOT_RUN'}
try:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 4
    scene.cycles.use_denoising = False  # Cycles CPU on builds without OpenImageDenoise
    scene.render.resolution_x = 64
    scene.render.resolution_y = 64
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        if hasattr(prefs, 'refresh_devices'):
            prefs.refresh_devices()
        report['detected_cycles_devices'] = [{'name': d.name, 'type': d.type} for d in prefs.devices]
    except Exception as err:
        report['device_query_error'] = str(err)
    bpy.ops.mesh.primitive_plane_add(size=10)
    bpy.context.object.name = 'ENV001_Ground'
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
    bpy.context.object.name = 'ENV001_Cube'
    bpy.ops.object.camera_add(location=(3, -4, 2.6))
    cam = bpy.context.object
    from mathutils import Vector
    cam.rotation_euler = (Vector((0, 0, 0.5))-cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    bpy.ops.object.light_add(type='AREA', location=(1, -2, 4))
    lamp = bpy.context.object
    lamp.data.energy = 500
    lamp.data.shape = 'DISK'
    lamp.data.size = 3
    lamp.rotation_euler = (Vector((0, 0, 0))-lamp.location).to_track_quat('-Z', 'Y').to_euler()
    blend = out / 'ENV001_diagnostic.blend'
    png = out / 'ENV001_cpu.png'
    scene.render.filepath = str(png)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    scene = bpy.context.scene
    assert bpy.data.objects.get('ENV001_Cube') is not None
    assert scene.camera is not None and scene.render.engine == 'CYCLES'
    report['save_reopen'] = 'PASS'
    start = time.monotonic()
    bpy.ops.render.render(write_still=True)
    assert png.exists() and png.stat().st_size > 0
    report['cycles_cpu'] = 'PASS'
    report['render_seconds'] = round(time.monotonic() - start, 3)
    report['status'] = 'PASS_CPU_SMOKE_TEST'
    report['outputs'] = [str(blend), str(png)]
except Exception:
    report['status'] = 'FAIL'
    report['error'] = traceback.format_exc()
finally:
    (out / 'ENV001_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
if report['status'] == 'FAIL':
    raise RuntimeError('ENV-001 failed; see report')
