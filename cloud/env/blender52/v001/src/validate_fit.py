"""Read-only gate on the reopened set, no rendering."""
import bpy,sys,json,hashlib,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view as project
out=Path(sys.argv[sys.argv.index('--')+1])
s=bpy.context.scene
r=s.render
cam=s.camera
root=s.objects['Leon | pelvis']
soles=[s.objects['Sole '+str(i)] for i in [-1,1]]
guide=next(c for c in s.collection.children if c.name.startswith('09 '))
assert (bpy.app.version[:3],r.engine,s.cycles.device)==((5,2,6),'CYCLES','CPU')
assert (s.unit_settings.system,s.unit_settings.scale_length)==('METRIC',1)
assert (s.frame_start,s.frame_end,r.fps,r.fps_base)==(1,192,24,1)
assert (r.resolution_x,r.resolution_y,r.resolution_percentage)==(1920,1080,100)
assert (cam.data.sensor_width,cam.data.sensor_fit,r.motion_blur_shutter,r.use_motion_blur)==(36,'HORIZONTAL',.5,True)
assert guide.hide_render and not bpy.data.libraries and not bpy.utils.blend_paths(absolute=True,packed=False)
bpy.context.view_layer.update()
s.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
obs=[]; verts=[]; polys=[]; issues=[]
sig=hashlib.sha256()
def short(v):return [round(float(i),6) for i in v]
def digest(x):sig.update(json.dumps(x,sort_keys=True).encode())
def bounds(o):
    pts=[o.matrix_world@Vector(v) for v in o.bound_box]
    return tuple([op(p[i] for p in pts) for i in range(3)] for op in [min,max])
def default(i):
    if not hasattr(i,'default_value'):return None
    a=i.default_value
    if type(a) in (bool,int,str,float):return a
    try:return short(a)
    except:return getattr(a,'name',None)
for m in sorted(bpy.data.materials,key=lambda x:x.name):
    digest([m.name,[[n.type,[default(i) for i in n.inputs]] for n in m.node_tree.nodes],sorted([l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name] for l in m.node_tree.links)])
for o in sorted(s.objects,key=lambda ob:ob.name):
    digest([o.name,o.type,o.users_collection[0].name,short(o.matrix_world.to_4x4().translation),short(o.rotation_euler),short(o.dimensions)])
    if o.type=='LIGHT':
        digest([o.data.energy,short(o.data.color),o.data.type,getattr(o.data,'size',None)])
    if o.name in guide.objects or o.type not in {'MESH','CURVE','FONT'}:continue
    eo=o.evaluated_get(dg)
    me=eo.to_mesh()
    if not me.vertices or not me.polygons:issues.append(o.name)
    vv=[eo.matrix_world@v.co for v in me.vertices]
    lo,hi=tuple([op(p[i] for p in vv) for i in range(3)] for op in [min,max])
    if hi[2]>.006 and lo[2]<1.79 and hi[1]>-9 and lo[1]<6.5 and hi[0]>-2.5 and lo[0]<2.5:obs.append((o.name,*lo,*hi))
    start=len(verts)
    verts.extend(vv)
    polys.extend([tuple(start+i for i in p.vertices) for p in me.polygons])
    digest([o.active_material.name if o.active_material else None,len(me.polygons),[short(v) for v in vv]])
    eo.to_mesh_clear()
bvh=BVHTree.FromPolygons(verts,polys)
gate=[bounds(s.objects['Seal datum '+str(i)]) for i in [-1,1]]
width=gate[1][0][0]-gate[0][1][0]
height=bounds(s.objects['Clear soffit'])[0][2]-.002
def ray(a,b):
    d=b-a
    return bvh.ray_cast(a,d.normalized(),d.length)[0]
def margin(p,rad,z0,z1):
    m=999
    for name,x,y,z,X,Y,Z in obs:
        if z>=z1 or Z<=z0:continue
        val=math.hypot(max(x-p.x,0,p.x-X),max(y-p.y,0,p.y-Y))-rad
        if val<m:m=val
    return m
path=[]; footDrift=[]; floors=[]; bbox=[]; heights=[]
def shoeCorners(o):
    return [(o.matrix_world@Vector((x,y,0))).xy for x,y in [(-.052,-.128),(.052,-.128),(.052,.128),(-.052,.128)]]
def overlap(a,b):
    for pts in [a,b]:
        for i in range(2):
            n=(pts[i+1]-pts[i]).orthogonal()
            if min(p.dot(n) for p in a)>=max(p.dot(n) for p in b) or max(p.dot(n) for p in a)<=min(p.dot(n) for p in b):return False
    return True
for f in range(1,193):
    s.frame_set(f)
    eye=cam.matrix_world.translation
    hp=root.matrix_world.translation
    head=s.objects['Head'].matrix_world.translation
    top=head+Vector((0,0,.115))
    heights.append(top.z)
    targets=[top,head,hp,*(x.matrix_world.translation for x in soles)]
    for side in (-1,1):targets.append(hp+Vector((.285*side,0,.46)))
    p2=[project(s,cam,p) for p in targets]
    hits=sum(ray(eye,p) is not None for p in targets)
    if hits:issues.append(['occluded',f,hits])
    b=[min(p.x for p in p2),min(p.y for p in p2),max(p.x for p in p2),max(p.y for p in p2)]
    bbox.append(b)
    if min(b[:2])<.02 or max(b[2:])>.98:issues.append(['framing',f,b])
    for obj in [cam,root,s.objects['Head'],*soles]:
        digest([short(row) for row in obj.matrix_world])
    feet=[]
    for k,ob in enumerate(soles):
        p=ob.matrix_world.translation
        z=p.z-.0435
        ground=ray(p+Vector((0,0,.25)),Vector((p.x,p.y,-.2)))
        if not ground:issues.append(['floor',f,k]);continue
        floors.append(ground.z)
        if z-ground.z<-.003 or ground.z<-.004:issues.append(['contact',f,k,z-ground.z])
        feet.append(short([*p.xy,z,ob.rotation_euler.z]))
        if path and abs(z)<.00001 and abs(path[-1]['soles'][k][2])<.00001:
            footDrift.append((p.xy-Vector(path[-1]['soles'][k][:2])).length)
    if min(p[2] for p in feet)>.001:issues.append(['airborne',f])
    if overlap(*(shoeCorners(o) for o in soles)) and abs(feet[0][2]-feet[1][2])<.087:issues.append(['shoe overlap',f])
    for ob in guide.objects:
        if ob.type=='MESH':digest([short(row) for row in ob.matrix_world])
    m1=margin(hp,.50,.006,1.79)
    m2=margin(eye,.25,eye.z-.25,eye.z+.25)
    if min(m1,m2)<.08:issues.append(['collision',f,m1,m2])
    path.append(dict(f=f,cam=short(eye),rotation_xyz_rad=short(cam.rotation_euler),focus_m=round(cam.data.dof.focus_distance,6),root=short(hp),yaw_rad=round(root.rotation_euler.z,6),soles=feet,head=short(head),bbox_uv=short(b),min_clearance_m=short([m1,m2])))
data=dict(status='FAIL' if issues else 'PASS',issues=issues,objects=len(s.objects),lights=len([o for o in s.objects if o.type=='LIGHT']),materials=len(bpy.data.materials),geometry_vertices=len(verts),polygons=len(polys),doors_m=short([width,height]),guide_height_range_m=short([min(heights),max(heights)]),floor_range_m=short([min(floors),max(floors)]),max_planted_drift_m=round(max(footDrift),7),min_margin_m=[min(j['min_clearance_m'][i] for j in path) for i in [0,1]],rays=7*len(path),bounds_uv=short([op(p[i] for p in bbox) for i,op in enumerate([min,min,max,max])]),semantic_sha256=sig.hexdigest(),settings=dict(version=bpy.app.version_string,device=s.cycles.device,engine=r.engine,adaptive=s.cycles.adaptive_threshold,samples=s.cycles.samples,seed=s.cycles.seed,threads=r.threads,look=s.view_settings.look,exposure=s.view_settings.exposure,transform=s.view_settings.view_transform,lens_mm=cam.data.lens,sensor_mm=cam.data.sensor_width,shutter=r.motion_blur_shutter,frames=192,fps=24,resolution=[1920,1080]))
print(json.dumps(data)[:1400])
data['path']=path
out.write_text(json.dumps(data,indent=1)+'\n')
assert not issues and width>=2.49 and height>=2.54 and max(footDrift)<.0001 and abs(max(heights)-1.71)<.001
