"""Separate object, evaluated geometry, animation and node fingerprints for the Fit comparisons."""
import bpy,sys,json,hashlib
from mathutils import Vector
from pathlib import Path
s=bpy.context.scene
s.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
def small(v):return [round(i,6) or 0 for i in v]
def digest(x):return hashlib.sha256(json.dumps(x,separators=(',',':')).encode()).hexdigest()
def val(a):
    v=getattr(a,'default_value',None)
    if isinstance(v,(float,str,int)) or v is None:return v
    try:return small(v)
    except:return getattr(v,'name',None)
def shader(m):
    n=m.node_tree
    nodes={a.name:[a.type,[[i.name,val(i)] for i in a.inputs]]for a in n.nodes}
    links=sorted((a.from_node.name,a.from_socket.name,a.to_node.name,a.to_socket.name)for a in n.links)
    return dict(nodes=nodes,links=links)
mats={m.name:shader(m) for m in bpy.data.materials}
mats['world']=shader(s.world)
t={};g={};ls={};b={};slots={}
for o in sorted(s.objects,key=lambda o:o.name):
    t[o.name]=digest([small(row)for row in o.matrix_world])
    if o.type=='LIGHT':ls[o.name]=[o.data.type,o.data.energy,small(o.data.color),getattr(o.data,'size',None),getattr(o.data,'spread',None)]
    if o.type not in ('MESH','FONT','CURVE'):continue
    eo=o.evaluated_get(dg)
    me=eo.to_mesh()
    xyz=[small(eo.matrix_world@v.co)for v in me.vertices]
    b[o.name]=[small(row)for row in eo.bound_box]
    g[o.name]=[len(me.vertices),len(me.polygons),digest(xyz)]
    slots[o.name]=o.active_material.name if o.active_material else ''
    eo.to_mesh_clear()
rig=next(c for c in s.collection.children if c.name.startswith('09 '))
motion={o.name:[]for o in [*rig.objects,s.camera]}
for f in range(1,193):
    s.frame_set(f)
    for name in motion:motion[name].append([small(row)for row in s.objects[name].matrix_world])
data=dict(transform=t,geometry=g,materials=mats,materials_by_object=slots,lights=ls,bounds=b,motion={k:digest(v)for k,v in motion.items()})
Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(data,sort_keys=True))
