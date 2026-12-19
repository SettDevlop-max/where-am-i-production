"""Measure identical orthographic slices at F013. Units in mm. No shading or camera tilt."""
from pathlib import Path
import sys,json,bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def measure(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.frame_set(13)
    dg=bpy.context.evaluated_depsgraph_get()
    body=s.objects['Leon.Body']
    sub=next(m for m in body.modifiers if m.type=='SUBSURF')
    sub.levels=sub.render_levels
    bpy.context.view_layer.update()
    obj=body.evaluated_get(dg)
    tree=BVHTree.FromPolygons([(obj.matrix_world@v.co)*1000 for v in obj.data.vertices],[p.vertices[:] for p in obj.data.polygons])
    centers=[o.matrix_world@o.data.vertices[0].co*1000 for o in [s.objects['Eye.L'],s.objects['Eye.R']]]
    origin=sum(centers,Vector())/2
    d=abs(centers[0].x-centers[1].x)
    data={}
    for frac in (.85,1.15,1.45,1.65):
        z=origin.z-frac*d
        def edge(sign):
            lo,hi=0,85
            for _ in range(16):
                m=(lo+hi)*.5
                pt=tree.ray_cast((origin.x+m*sign,-245,z),(0,1,0),240)[0]
                if pt is None:hi=m
                else:lo=m
            return lo
        width=edge(1)+edge(-1)
        data[str(frac)]=dict(z_mm=z,width_mm=width,ratio=width/d)
    return dict(D_mm=d,origin_mm=list(origin),slices=data)
a,b,out=[Path(k).resolve() for k in sys.argv[sys.argv.index('--')+1:]]
assert out.suffix=='.json'
data={'A':measure(a),'B':measure(b)}
assert abs(data['A']['D_mm']-data['B']['D_mm'])<.001
out.write_text(json.dumps(data,indent=2))
print(data)
