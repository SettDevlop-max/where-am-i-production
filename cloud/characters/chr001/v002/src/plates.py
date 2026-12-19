"""Render one F013 QC plate per invocation in a fresh process after testing the saved file."""
from mathutils import Vector
import bpy,sys,time,resource,json,math
from pathlib import Path
s=bpy.context.scene
out=Path(bpy.data.filepath).parent
def read(k):return json.loads((out/(k+'.json')).read_text())
assert read('qc')['distinct']==25 and not any(read('qc')['max_self_pairs'].values())
assert read('regression')['status']=='PASS' and read('contact')['status'] in ('PASS','CONDITIONAL PASS')
s.frame_set(13)
obj=bpy.data.objects
cam=s.camera=obj['Study | portrait']
label=sys.argv[-1]
s.cycles.samples=16
if label in ['Angles','Draft']:
    cam.data.type='ORTHO';cam.data.ortho_scale=.842
    cam.location=(0,-4,1.546)
    cam.rotation_euler=(math.pi/2,0,0)
    for o in s.objects:
        if o.instance_type=='COLLECTION':
            sign=-1 if o.location.x<0 else 1
            angle=math.pi/2 if sign<0 else -math.pi/4
            o.hide_render=False;o.rotation_euler.z=angle
            o.location=(sign*.278-.073*math.sin(angle),.16,0)
    if label=='Draft':s.cycles.samples=5;s.render.resolution_percentage=62
elif label=='Close':
    cam.location=(-.32,-1.595,1.617)
    cam.rotation_euler=(Vector((0,-.078,1.585))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=103
    s.cycles.samples=32
    s.cycles.adaptive_threshold=.025
    obj['02 • bounce'].data.energy=28
    obj['01 • key'].location=(-2.6,-1.5,2.95)
    obj['01 • key'].rotation_euler=(Vector((0,-.12,1.60))-obj['01 • key'].location).to_track_quat('-Z','Y').to_euler()
    obj['01 • key'].data.energy=191
    obj['03 • edge'].data.energy=107
    s.world.node_tree.nodes.get('Background').inputs[1].default_value=.11
    bg=obj['Infinity cove'].data.materials[0]
    bg.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.021,.027,.034,1)
else:assert label=='Portrait'
assert s.render.engine=='CYCLES' and s.cycles.device=='CPU'
name='Leon_'+label+'_F013_v002'
s.render.filepath=str(out/(name+'.png'))
t=time.monotonic()
bpy.ops.render.render(write_still=True)
report=dict(plate=label,frame=s.frame_current,cpu_seconds_wall=round(time.monotonic()-t,3),peak_rss_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024,
   spp=s.cycles.samples,render_percent=s.render.resolution_percentage,denoise=s.cycles.use_denoising,threshold=s.cycles.adaptive_threshold,seed=s.cycles.seed,projection=cam.data.type,
   lens_mm=cam.data.lens,ortho_scale=cam.data.ortho_scale,position=list(cam.location),rotation=list(cam.rotation_euler),exposure=s.view_settings.exposure)
(out/(name+'.json')).write_text(json.dumps(report,indent=2))
print(report)
