"""Isolated material witness. Load existing asset with --disable-autoexec. No film frame or asset writes."""
import bpy,sys,math,resource,time,json
from statistics import median
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve()
label=args[1]
assert not (out/(label+'.png')).exists()
source=bpy.context.scene
s=bpy.data.scenes.new("Material witness")
bpy.context.window.scene=s
mats={int(m.name[:2]):m for m in bpy.data.materials if m.name[:2].isdigit()}
assert len(mats)==26
s.render.engine='CYCLES'
s.render.resolution_x=512
s.render.resolution_y=288
s.render.resolution_percentage=100
s.render.threads_mode='FIXED'
s.render.threads=4
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.cycles.device='CPU'
s.cycles.use_denoising=False
s.cycles.samples=16
s.cycles.use_adaptive_sampling=False
s.cycles.max_bounces=4
s.cycles.seed=2185
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=-.35
s.world=bpy.data.worlds.new('Neutral')
s.world.color=(.25,.25,.25)
print('WORLD DEFAULT',s.world.use_nodes,s.world.node_tree and tuple(s.world.node_tree.nodes['Background'].inputs[0].default_value))
if bpy.app.version < (5,0,0):
    s.world.use_nodes=True
bg=s.world.node_tree.nodes['Background']
bg.inputs[0].default_value=(.25,.25,.25,1)
bg.inputs[1].default_value=1.0
print('LOCKED WORLD',tuple(bg.inputs[0].default_value),bg.inputs[1].default_value)
bpy.ops.mesh.primitive_plane_add(size=20)
bpy.context.object.data.materials.append(mats[18])
for i,n in enumerate([17,3,9,16,19]):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=.48,location=((i-2)*1.085,0,.48))
    ob=bpy.context.object
    ob.data.materials.append(mats[n])
    for poly in ob.data.polygons: poly.use_smooth=True
bpy.ops.object.camera_add(location=(0,-8,3.15))
cam=s.camera=bpy.context.object
cam.data.lens=48
cam.data.sensor_width=36
def aim(o):o.rotation_euler=(Vector((0,0,.44))-o.location).to_track_quat('-Z','Y').to_euler()
aim(cam)
for p,w,size in [((-3,-2,5),550,3),((2.5,2,2.6),350,2)]:
    bpy.ops.object.light_add(type='AREA',location=p)
    light=bpy.context.object
    light.data.energy=w
    light.data.size=size
    aim(light)
def render():
    start=time.perf_counter()
    bpy.ops.render.render(write_still=False)
    return time.perf_counter()-start
warm=render()
timings=[render() for _ in range(3)]
bpy.data.images['Render Result'].save_render(str(out/(label+'.png')),scene=s)
data=dict(version=bpy.app.version_string,source=Path(bpy.data.filepath).name,materials=[mats[n].name for n in (17,3,9,16,19,18)],cycles='CPU',threads=4,resolution=[512,288],samples=16,seed=2185,warmup_s=warm,trials_s=timings,median_s=median(timings),RSS_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(out/(label+'.json')).write_text(json.dumps(data,indent=2))
print('WITNESS',json.dumps(data))
