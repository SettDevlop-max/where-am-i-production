"""Render the three native anchors from the immutable VDB playback file. No solver call."""
import bpy,sys,json,time,resource,hashlib
from pathlib import Path
src=Path(bpy.data.filepath)
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
out.mkdir(exist_ok=True,parents=True)
s=bpy.context.scene
cam=s.camera
vol=next(o for o in s.objects if o.type=='VOLUME')
assert s.render.engine=='CYCLES' and s.frame_end==192
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(1920,1080,100)
assert (cam.data.lens,cam.data.sensor_width,cam.data.sensor_fit)==(40.,36.,'HORIZONTAL')
assert abs(s.view_settings.exposure+.45)<.000001 and s.view_settings.view_transform=='AgX'
assert s.render.use_motion_blur and s.render.motion_blur_shutter==.5
assert not any(m.type=='FLUID' for o in s.objects for m in o.modifiers)
# Density is sampled at shutter centre in v001. Zero the dormant velocity scale
# so Cycles cannot inflate the volume bounds. Keep physical geometry shutter.
assert vol.cycles.use_motion_blur is False
assert vol.data.velocity_grid=="velocity"
vol.data.velocity_scale=0.0
print("Density only, rigid shutter",s.render.motion_blur_shutter,flush=True)
original=s.cycles.samples
s.cycles.device='CPU'
s.cycles.samples=48
s.cycles.use_adaptive_sampling=False
s.cycles.use_denoising=False
s.cycles.max_bounces=4
s.cycles.volume_bounces=1
s.cycles.volume_step_rate=1.0
s.render.use_persistent_data=True
s.render.image_settings.file_format='OPEN_EXR'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.color_depth='16'
s.render.image_settings.exr_codec='ZIP'
bpy.context.preferences.filepaths.save_version=0
def sig(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def state(f):
    s.frame_set(f); bpy.context.view_layer.update()
    gr=vol.data.grids
    assert gr.load() and gr.get("density")
    vdb=Path(bpy.path.abspath(gr.frame_filepath));assert vdb.name==f'fluid_data_{f:04}.vdb'
    h=hashlib.sha256()
    for obj in sorted(s.objects,key=lambda x:x.name):
        h.update(str((obj.name, obj.type, [list(row) for row in obj.matrix_world],obj.hide_render)).encode())
    return dict(frame=f, vdb_sha256=sig(vdb),vdb=vdb.name,camera=[list(x) for x in cam.matrix_world],scene_transforms_sha256=h.hexdigest(),object_count=len(s.objects),probe=bpy.data.objects['Motion | X in metres'].location.x,exposure=s.view_settings.exposure,look=s.view_settings.look,lens_mm=cam.data.lens,width_mm=cam.data.sensor_width,focus=cam.data.dof.focus_distance,aperture=cam.data.dof.aperture_fstop,spp=s.cycles.samples,seed=s.cycles.seed,volume_bounces=s.cycles.volume_bounces,step_rate=s.cycles.volume_step_rate)
manifest={str(f):state(f) for f in [78,89,132]}
(out/'locked.json').write_text(json.dumps(manifest,indent=2))
print('LOCK',sig(src),original,'->',s.cycles.samples,flush=True)
for f in (78,89,132):
    key='F%03d'%f; path=out/(key+'.exr')
    if path.exists() and (out/(key+'.json')).exists():
        assert sig(path)==json.loads((out/(key+'.json')).read_text())['sha256']
        continue
    assert manifest[str(f)]==state(f)
    s.render.filepath=str(path)
    t=time.monotonic()
    bpy.ops.render.render(write_still=True)
    elapsed=time.monotonic()-t
    img=bpy.data.images.load(str(path))
    assert tuple(img.size)==(1920,1080)
    s.render.image_settings.file_format='PNG'
    img.save_render(str(out/(key+'.png')),scene=s)
    s.render.image_settings.file_format='OPEN_EXR'
    s.render.image_settings.color_depth='16'
    bpy.data.images.remove(img)
    r=dict(frame=f,seconds=round(elapsed,3),sha256=sig(path),peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/(key+'.json')).write_text(json.dumps(r,indent=2))
    print('ANCHOR',r,flush=True)
