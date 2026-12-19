"""Exactly one selected still in two encodings, stop if its output exists."""
import bpy, sys, json, time, resource
from pathlib import Path
out,frame=sys.argv[sys.argv.index('--')+1:]
out=Path(out).resolve()
f=int(frame)
assert f in [1,96,192]
track=json.loads((out/'WAI_ENV-R03-R04_Track_v001.json').read_text())
assert track['status']=='PASS' and not track['issues']
s=bpy.context.scene
s.frame_set(f)
r=s.render
assert (r.engine,r.resolution_x,r.resolution_y,r.resolution_percentage)==('CYCLES',1920,1080,100)
assert all(abs(p-q)<.00001 for p,q in zip(s.camera.location,track['path'][f-1]['cam']))
plate=out/f'WAI_ENV-R03-R04_F{f:03}_v001'
assert not plate.with_suffix('.png').exists() and not plate.with_suffix('.exr').exists()
start=time.monotonic()
r.filepath=str(plate.with_suffix('.png'))
bpy.ops.render.render(write_still=True)
r.image_settings.file_format='OPEN_EXR'
r.image_settings.exr_codec='ZIP'
r.image_settings.color_depth='16'
r.image_settings.color_mode='RGB'
bpy.data.images["Render Result"].save_render(str(plate.with_suffix('.exr')),scene=s)
u=resource.getrusage(resource.RUSAGE_SELF)
print('COST',json.dumps(dict(frame=f,elapsed=time.monotonic()-start,linux_peak_RSS_KiB=u.ru_maxrss,user_s=u.ru_utime,system_s=u.ru_stime)))
