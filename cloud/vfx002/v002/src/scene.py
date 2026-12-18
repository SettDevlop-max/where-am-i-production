"""Create one portable derivative, then run the same script on that file to audit it."""
import bpy,sys,json,hashlib
from pathlib import Path
src=Path(bpy.data.filepath);dst=Path('deliver/WAI_VFX-002_Probe_v002.blend').resolve()
s=bpy.context.scene
v=next(o for o in s.objects if o.type=='VOLUME')
assert v.data.filepath=='//B/cache/data/fluid_data_0001.vdb'
def signature():
    summary=[]
    for obj in sorted(s.objects,key=lambda x:x.name):
        h=hashlib.sha256()
        if obj.type=='MESH':
            for pt in obj.data.vertices:h.update(str(tuple(pt.co)).encode())
            for face in obj.data.polygons:h.update(str(tuple(face.vertices)).encode())
        if obj.type=='LIGHT':
            a=obj.data;h.update(str((a.type,a.energy,tuple(a.color),a.size,a.size_y)).encode())
        summary.append([obj.name,obj.type,h.hexdigest()])
    digest=hashlib.sha256(json.dumps(summary).encode()).hexdigest()
    return dict(geometry_lights=digest,objects=len(summary),lights=len(s.collection.all_objects) and sum(x.type=='LIGHT' for x in s.objects),
        camera=s.camera.name,projection=[s.camera.data.lens,s.camera.data.sensor_width,s.camera.data.sensor_fit,s.camera.data.dof.aperture_fstop,s.camera.data.dof.focus_distance],
        color=[s.view_settings.exposure,s.view_settings.look,s.view_settings.view_transform],shutter=[s.render.use_motion_blur,s.render.motion_blur_shutter],fps=s.render.fps,frame_count=s.frame_end)
before=Path('log/scene_v001.json')
if src.name=='WAI_VFX-002_Probe_v001.blend':
    before.write_text(json.dumps(signature(),indent=2))
    # Reuse the render setup and field validation without entering the render loop.
    native=Path(__file__).with_name('native.py').read_text().split('for f in (78,89,132):')[0]
    sys.argv=['blender','--','io/scene_config']
    exec(compile(native,'native.py','exec'),globals())
    assert manifest==json.loads(Path('native/locked.json').read_text())
    s.render.filepath='//renders/F'
    s.frame_set(89)
    info=bpy.data.texts.get('READ ME') or bpy.data.texts.new('READ ME')
    info.clear();info.write("""WHERE AM I? | VFX-002 v002 | RECALL Z06 test, no story change.
Native Cycles, 48 samples at 1080p. Use F078, F089 and F132 for reference.
Extract the three v001 CacheB archives beside this file. Keep B/cache/data/fluid_data_0001.vdb through 0192.vdb.
No simulator or script is needed. Existing v001 volume blur is off. The velocity grid remains linked at zero render scale.
The review movie uses the same evaluated B density and original EXR plates with deterministic lighting.
See the v002 audit and technical archive for the distinct render paths.
""")
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True,relative_remap=False)
    print('DERIVATIVE',dst.name)
else:
    assert src.name==dst.name
    now=signature();Path('log/scene_v002.json').write_text(json.dumps(now,indent=2))
    assert json.loads(before.read_text())==now
    assert not v.cycles.use_motion_blur and v.data.velocity_grid=="velocity" and v.data.velocity_scale==0
    assert s.cycles.samples==48 and not s.cycles.use_adaptive_sampling and s.cycles.volume_bounces==1
    assert s.cycles.volume_step_rate==1 and not s.cycles.use_denoising
    assert s.render.resolution_percentage==100 and s.render.resolution_x==1920 and s.render.resolution_y==1080
    for lock in json.loads(Path('native/locked.json').read_text()).values():
        s.frame_set(lock['frame']);bpy.context.view_layer.update()
        h=hashlib.sha256()
        for obj in sorted(s.objects,key=lambda x:x.name):
            h.update(str((obj.name, obj.type, [list(row) for row in obj.matrix_world],obj.hide_render)).encode())
        assert h.hexdigest()==lock['scene_transforms_sha256']
    print('PASS original mesh, light, camera, exposure and anchor transforms',now)
    sys.path.insert(0,str(Path('base/src').resolve()))
    exec(compile(Path('base/src/check_scene_data.py').read_text(),'check_scene_data.py','exec'),globals())
