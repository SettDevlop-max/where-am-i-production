"""Measure maximum spatial error, including any reordering, on two converted text labels."""
import bpy,sys,json
from pathlib import Path
from mathutils.kdtree import KDTree
a,b,dest=map(Path,sys.argv[sys.argv.index('--')+1:])
def read(path):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    s.frame_set(1)
    dg=bpy.context.evaluated_depsgraph_get()
    result={}; faces={}
    for name in ['Legend | M   /   02','Legend | Spacetime Stabilization']:
        o=s.objects[name].evaluated_get(dg)
        me=o.to_mesh()
        result[name]=[o.matrix_world@v.co for v in me.vertices]
        faces[name]=sorted(tuple(sorted(tuple(result[name][i]) for i in p.vertices)) for p in me.polygons)
        o.to_mesh_clear()
    return result,faces
def gap(x,y):
    tree=KDTree(len(y))
    for i,p in enumerate(y):tree.insert(p,i)
    tree.balance()
    return max(tree.find(p)[2]for p in x)
(p,fp),(q,fq)=read(a),read(b)
metrics={}
for k,x in p.items():
    y=q[k]
    metrics[k]=dict(sorted_vertices_equal=sorted(map(tuple,x))==sorted(map(tuple,y)),sorted_faces_equal=fp[k]==fq[k],vertices=[len(x),len(y)],max_same_index_m=max((m-n).length for m,n in zip(x,y)),max_nearest_m=max(gap(x,y),gap(y,x)))
dest.write_text(json.dumps(metrics,indent=2))
print('TEXT_QC',metrics)
