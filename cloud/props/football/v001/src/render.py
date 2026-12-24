"""python render.py BLEND CAMERA OUT.png [PERCENT] [SAMPLES]"""
import sys

import bpy

blend, cam, out, *rest = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=blend)
s = bpy.context.scene
s.camera = bpy.data.objects[cam]
s.render.filepath = out
if rest:
    s.render.resolution_percentage = int(rest[0])
if len(rest) > 1:
    s.cycles.samples = int(rest[1])
assert bpy.ops.render.render(write_still=True) == {"FINISHED"}
