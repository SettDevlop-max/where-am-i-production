"""Independent miniature Mantaflow smoke diagnostic. No project grids or assets."""
import bpy,json,sys,time,math,hashlib
from pathlib import Path
from array import array
args=sys.argv[sys.argv.index('--')+1:]
folder=Path(args[0]).resolve()
assert bpy.app.version[:3]==(5,2,6) and bpy.app.build_options.fluid
folder.mkdir(exist_ok=False,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.frame_start,s.frame_end=1,6
s.render.fps=24
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,1))
o=bpy.context.object
o.name='DiagnosticDomain'
m=o.modifiers.new('Domain','FLUID')
m.fluid_type='DOMAIN'
bpy.context.view_layer.update()
d=m.domain_settings
d.domain_type='GAS'
d.resolution_max=24
d.use_adaptive_domain=False
d.cache_type='MODULAR'
d.cache_directory='//gas'
d.cache_data_format='OPENVDB'
d.cache_frame_start=1
d.cache_frame_end=6
bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.225,location=(0,0,.54))
flow=bpy.context.object
flow.name='DiagnosticFlow'
fl=flow.modifiers.new('Flow','FLUID')
fl.fluid_type='FLOW'
bpy.context.view_layer.update()
f=fl.flow_settings
f.flow_type='SMOKE'
f.flow_behavior='INFLOW'
f.flow_source='MESH'
f.density=1
f.temperature=1
f.use_initial_velocity=True
f.velocity_coord=(0,0,1.3)
flow.select_set(False)
o.select_set(True)
bpy.context.view_layer.objects.active=o
s.frame_set(1)
file=folder/'gas.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
t=time.monotonic()
res=bpy.ops.fluid.bake_data()
elapsed=time.monotonic()-t
assert 'FINISHED' in res
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'readback.blend'),relative_remap=False)
bpy.ops.wm.open_mainfile(filepath=str(folder/'readback.blend'))
s=bpy.context.scene
o=s.objects['DiagnosticDomain']
stats=[]
for n in [1,3,6]:
    s.frame_set(n)
    dg=bpy.context.evaluated_depsgraph_get()
    dh=o.evaluated_get(dg).modifiers['Domain'].domain_settings
    a=array('f',dh.density_grid)
    assert len(a)>0 and min(a)>=0 and max(a)>0 and math.isfinite(sum(a))
    stats.append(dict(frame=n,cells=len(a),sum=sum(a),peak=max(a),sha256=hashlib.sha256(a.tobytes()).hexdigest()))
files=sorted((folder/'gas'/'data').glob('*.vdb'))
assert len(files)==6 and all(p.stat().st_size>0 for p in files) and len(set(r['sha256'] for r in stats))==3
report=dict(version=bpy.app.version_string,scope='Independent smoke, no production cache',resolution=24,seconds=elapsed,readback=stats,files={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in files},status='PASS')
(folder/'report.json').write_text(json.dumps(report,indent=2))
print('GAS',json.dumps(report))
