"""Read-only post-save validation. Run in a fresh blender process."""
import sys,json,hashlib,bpy,os
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from checkmesh import inspect,require
scene=bpy.context.scene
base=bpy.data.objects['Leon.Body'];ctrl=bpy.data.objects['Leon.FK']
shell=bpy.data.objects['A.01 • jacket and trousers']
out=Path(bpy.data.filepath).parent
def meshdata(m):
    p=np.zeros(len(m.vertices)*3,np.float32)
    m.vertices.foreach_get('co',p);p=p.reshape((-1,3))
    assert np.isfinite(p).all()
    m.calc_loop_triangles()
    f=[tuple(t.vertices) for t in m.loop_triangles]
    tree=BVHTree.FromPolygons(p.tolist(),f,all_triangles=True)
    count=sum(1 for i,j in tree.overlap(tree) if i<j and not set(f[i]).intersection(f[j]))
    return p,count
def sha(v):return hashlib.sha256(v.tobytes()).hexdigest()
def weights(o):
    names={g.index:g.name for g in o.vertex_groups if g.name in ctrl.data.bones}
    rows=[[(names[g.group],g.weight) for g in p.groups if g.group in names and g.weight>0] for p in o.data.vertices]
    return dict(unweighted=sum(not row for row in rows),max_error=max(abs(sum(x[1] for x in row)-1.) for row in rows),
                total=len(rows),used=len(set(b for row in rows for b,w in row)),weight_digest=hashlib.sha256(json.dumps(rows).encode()).hexdigest())
s=inspect(base.data);require(s)
assert abs(s['height_m']-1.71)<1e-5 and abs(s['floor_m'])<1e-5
assert ctrl.type=='ARMATURE' and ctrl.animation_data.action
assert scene.render.fps==24 and scene.frame_start==1 and scene.frame_end==25
assert not [p for p in bpy.utils.blend_paths(absolute=True,packed=False) if p and not os.path.exists(p)]
bones=ctrl.data.bones
assert all(b.length>.003 for b in bones)
assert all(bones.get(f'{nm}_0{n}_{sd}') for nm in ['thumb','index','middle','ring','pinky'] for sd in ['l','r'] for n in [1,2,3])
assert all(b.parent for b in bones if b.name!='Root')
report=dict(blender=bpy.app.version_string,base=s,rig_bones=len(bones),deform_bones=sum(b.use_deform for b in bones),
    finger_bones=30,skin=weights(base),garment_skin=weights(shell),missing=0,
    all_armatures=len(bpy.data.armatures),objects=len(scene.objects),poses=[],scope='Deformed cages before mask, Catmull-Clark, texture and thickness. Garment test is main shell only, not collisions between objects.')
for key in ['skin','garment_skin']:
    assert report[key]['unweighted']==0 and report[key]['max_error']<1e-5
for obj in [base,shell]:
    assert obj.modifiers[0].type=='ARMATURE' and obj.modifiers[0].object==ctrl
    for mod in obj.modifiers:mod.show_viewport=mod.type=='ARMATURE'
def vec(q):return [round(float(c),6) for c in q]
rest=np.array([p.co[:] for p in base.data.vertices])
for f in range(1,26):
    scene.frame_set(f);deps=bpy.context.evaluated_depsgraph_get()
    row={'frame':f}
    for tag,obj in [('anatomy',base),('cloth',shell)]:
        eo=obj.evaluated_get(deps)
        d=eo.to_mesh();p,c=meshdata(d);eo.to_mesh_clear()
        row[tag]=dict(self_pairs=c,digest=sha(p))
        if tag=='anatomy':
            row['max_delta_m']=round(float(np.linalg.norm(p-rest,axis=1).max()),7)
            row['min_z_m']=float(p[:,2].min())
    for sd in ('l','r'):
        shoe=bpy.data.objects['A.09 • sole.'+sd].evaluated_get(deps)
        row[sd+'_z_m']=round(min((shoe.matrix_world@p.co).z for p in shoe.data.vertices),6)
        for limb in ('hand','calf'):
            row[sd+'_'+limb]=vec(ctrl.pose.bones[limb+'_'+sd].head)
    report['poses'].append(row)
report['distinct']=len(set(p['anatomy']['digest'] for p in report['poses']))
report['max_self_pairs']={k:max(p[k]['self_pairs'] for p in report['poses']) for k in ['anatomy','cloth']}
report['sole_min_z']=min(min(p['l_z_m'],p['r_z_m']) for p in report['poses'])
report['support_max_gap']=max(abs(p['l_z_m']) for p in report['poses'])
report['control_wrist_travel_m']=float(np.linalg.norm(np.array(report['poses'][-1]['l_hand'])-report['poses'][12]['l_hand']))
print('QC',json.dumps({k:v for k,v in report.items() if k!='poses'}))
(out/'qc.json').write_text(json.dumps(report,indent=2))
assert report['distinct']==25 and report['poses'][0]['max_delta_m']<.00005
assert report['control_wrist_travel_m']>.12 and report['poses'][-1]['max_delta_m']>.24
assert max(report['max_self_pairs'].values())==0
assert min(q['min_z_m'] for q in report['poses'])>=-.001 and report['sole_min_z']>=-.001 and report['support_max_gap']<=.001
print('PASS cage / FK / floor / weight checks')

