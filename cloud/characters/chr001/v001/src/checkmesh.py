"""Base topology metrics. Intersection test excludes adjoining triangles."""
import bpy, bmesh, math, hashlib
from mathutils.bvhtree import BVHTree
import numpy as np
def inspect(mesh):
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    xyz=np.array([a.co[:] for a in bm.verts]); assert np.isfinite(xyz).all()
    seen=set(); islands=0
    for e in bm.verts:
        if e.index in seen: continue
        islands+=1
        q=[e]
        while q:
            a=q.pop()
            if a.index in seen:continue
            seen.add(a.index)
            q.extend(e.other_vert(a) for e in a.link_edges)
    mesh.calc_loop_triangles()
    t=[tuple(x.vertices) for x in mesh.loop_triangles]
    tree=BVHTree.FromPolygons(xyz.tolist(),t,all_triangles=True,epsilon=0.0)
    overlaps=[(t[i],t[j]) for i,j in tree.overlap(tree) if i<j and not set(t[i]).intersection(t[j])]
    stats=dict(vertices=len(xyz),edges=len(bm.edges),faces=len(bm.faces),quads=sum(len(f.verts)==4 for f in bm.faces),
        nonmanifold_edges=sum(not e.is_manifold for e in bm.edges),nonmanifold_vertices=sum(not v.is_manifold for v in bm.verts),
        winding_conflicts=sum(not e.is_contiguous for e in bm.edges),components=islands,
        zero_area=sum(f.calc_area()<1e-12 for f in bm.faces),signed_volume_m3=bm.calc_volume(signed=True),
        intersections=len(overlaps),examples=overlaps[:6],height_m=np.ptp(xyz[:,2]).item(),floor_m=xyz[:,2].min().item(),
        crown_m=xyz[:,2].max().item(),UV_loops=len(mesh.uv_layers[0].data) if mesh.uv_layers else 0,
        xyz_sha256=hashlib.sha256(xyz.astype('<f4').tobytes()).hexdigest())
    bm.free()
    return stats
def require(stats):
    for k in ['nonmanifold_edges','nonmanifold_vertices','winding_conflicts','zero_area','intersections']:
        assert stats[k]==0,(k,stats[k])
    assert stats['components']==1 and stats['faces']==stats['quads'] and stats['signed_volume_m3']>0
    assert stats['UV_loops']==4*stats['faces']
def new_base(v,n,body,uv):
    m=bpy.data.meshes.new('Leon • HM08 | fitted cage')
    m.from_pydata(v[:n].tolist(),[],body)
    m.update()
    layer=m.uv_layers.new(name='Body UV')
    layer.data.foreach_set('uv',np.asarray(uv,np.float32).ravel())
    return m
if __name__=='__main__':
    import sys, json
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from fit import v,N,body,bodyuv,root
    m=new_base(v,N,body,bodyuv)
    s=inspect(m)
    print(json.dumps(s))
    for pair in s['examples']: print(v[list(pair[0])].mean(0))
    (root/'work'/'base_metrics.json').write_text(json.dumps(s,indent=2))
    require(s)
    assert abs(s['height_m']-1.71)<.0001 and abs(s['floor_m'])<.0001
