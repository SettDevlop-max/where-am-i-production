"""Independent, read-only CHR-001.3 body and FK regression for Blender 5.2.6.
blender52 -b --factory-startup --python-exit-code 1 -P qa/regression.py -- A.blend B.blend report.json
The same path twice runs a repeatability control. No .blend is saved.
"""
from collections import Counter
from pathlib import Path
import hashlib
import json
import sys
import traceback

import bpy
import bmesh
from mathutils.bvhtree import BVHTree
import numpy as np

BASE_Z = 1.470  # v001 anatomical cage height in world metres
EPS = 1e-6
HEIGHT_TOL = 1e-5
FLOOR_TOL = .001
DEFORM = 'Leon.FK'
BODY = 'Leon.Body'
FRAMES = range(1, 26)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def sha(data):
    return digest(json.dumps(data, separators=(',', ':'), sort_keys=True).encode())


def xyz(mesh, matrix):
    points = np.empty(len(mesh.vertices)*3, dtype=np.float32)
    mesh.vertices.foreach_get('co', points)
    mat = np.asarray(matrix, dtype=np.float64)
    return points.reshape((-1, 3)) @ mat[:3, :3].T + mat[:3, 3]


def topology(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bad = sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
    bad_v = sum(not v.is_manifold for v in bm.verts)
    area0 = sum(f.calc_area() < 1e-12 for f in bm.faces)
    vol = bm.calc_volume(signed=True)
    bm.free()
    edge = sorted(sorted(e.vertices) for e in mesh.edges)
    faces = [list(f.vertices) for f in mesh.polygons]
    uv = {u.name: sha([tuple(p.uv) for p in u.data]) for u in mesh.uv_layers}
    return dict(V=len(mesh.vertices), E=len(edge), F=len(faces), quads=sum(len(f)==4 for f in faces),
                bad_edges=bad, bad_vertices=bad_v, zero_area=area0, signed_volume_m3=vol,
                connectivity=sha([edge, faces]), uv=uv)


def weights(obj, deform):
    code = {g.index:g.name for g in obj.vertex_groups if g.name in deform}
    rows = [sorted((code[g.group],g.weight) for g in p.groups if g.group in code and g.weight!=0.)
            for p in obj.data.vertices]
    return dict(sha256=sha(rows), unweighted=sum(not row for row in rows),
                used_bones=len(set(k for row in rows for k,w in row)),
                max_sum_error=max(abs(sum(w for k,w in row)-1) for row in rows))


def bones(rig, keys, pose):
    obj = rig.pose.bones if pose else rig.data.bones
    pts, mats = [], []
    for name in keys:
        b = obj[name]
        head, tail, matrix = (b.head, b.tail, b.matrix) if pose else (b.head_local, b.tail_local, b.matrix_local)
        pts.extend([tuple(rig.matrix_world @ x) for x in (head,tail)])
        mats.append(np.asarray(rig.matrix_world @ matrix))
    return np.asarray(pts), np.asarray(mats)


def intersections(mesh, points):
    mesh.calc_loop_triangles()
    triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
    tree = BVHTree.FromPolygons(points.tolist(), triangles, all_triangles=True, epsilon=0.0)
    overlaps = [(triangles[i], triangles[j]) for i,j in tree.overlap(tree)
                if i<j and set(triangles[i]).isdisjoint(triangles[j])]
    ijk = np.asarray(triangles)
    a,b,c = (points[ijk[:,i]] for i in range(3))
    areas = np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
    return dict(self_pairs=len(overlaps), examples=overlaps[:4], zero_area_triangles=int(np.sum(areas<1e-12)))


def snapshot(path):
    ret = bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    if 'FINISHED' not in ret:
        raise RuntimeError('File could not be loaded')
    scene = bpy.context.scene
    body, rig = bpy.data.objects[BODY], bpy.data.objects[DEFORM]
    names = sorted(rig.data.bones.keys())
    deform = [k for k in names if rig.data.bones[k].use_deform]
    hier = [(k,rig.data.bones[k].parent.name if rig.data.bones[k].parent else '',
             rig.data.bones[k].use_connect,rig.data.bones[k].use_deform) for k in names]
    scene.frame_set(1)
    base = xyz(body.data, body.matrix_world)
    topo = topology(body.data)
    arm = [m for m in body.modifiers if m.type=='ARMATURE']
    rig_ok = (len(arm)==1 and arm[0].object == rig and arm[0].show_viewport and arm[0].show_render)
    # Only change the in-memory modifier visibility. Compare complete pre-mask vertex IDs.
    for m in body.modifiers:
        m.show_viewport = m.type=='ARMATURE'
    rest = bones(rig, names, False)
    meta = dict(file=path.name, binary_sha256=digest(path.read_bytes()),
        topology=topo, metric_scale=scene.unit_settings.scale_length, rig_ok=rig_ok,
        body_cage_height_m=float(np.ptp(base[:,2])), min_z_m=float(np.min(base[:,2])),
        fps=scene.render.fps/scene.render.fps_base, range=[scene.frame_start,scene.frame_end],
        bone_names=names, hierarchy_sha256=sha(hier), deform_count=len(deform),
        preserve_volume=bool(arm[0].use_deform_preserve_volume) if arm else False,
        skin=weights(body,deform), frames=[])
    samples=[]
    for f in FRAMES:
        scene.frame_set(f)
        graph=bpy.context.evaluated_depsgraph_get()
        ev=body.evaluated_get(graph)
        d=ev.to_mesh()
        p=xyz(d,ev.matrix_world)
        if p.shape!=base.shape or not np.isfinite(p).all():
            raise RuntimeError('Invalid cage at frame '+str(f))
        record=intersections(d,p)
        ev.to_mesh_clear()
        bp,bm=bones(rig.evaluated_get(graph),names,True)
        row=dict(frame=f, body_sha256=digest(p.astype('<f8').tobytes()), min_z_m=float(p[:,2].min()),
                 bone_positions_sha256=digest(bp.astype('<f8').tobytes()), **record)
        for side in ('l','r'):
            sole=bpy.data.objects['A.09 • sole.'+side].evaluated_get(graph)
            row['sole_'+side+'_z_m']=float(xyz(sole.data,sole.matrix_world)[:,2].min())
        meta['frames'].append(row)
        samples.append((p,bp,bm))
    meta['distinct_poses']=len({q['body_sha256'] for q in meta['frames']})
    meta['bind_evaluated_height_m']=float(np.ptp(samples[0][0][:,2]))
    return meta,[(base,*rest)]+samples


def compare(a,b,report):
    failures=[]
    def check(condition,name):
        if not condition:failures.append(name)
    ma,va=a
    mb,vb=b
    for tag,m in [('A',ma),('B',mb)]:
        t=m['topology']
        check((t['V'],t['E'],t['F'],t['quads'])==(13380,26756,13378,13378),tag+' HM08 cage')
        check(not any(t[k] for k in ('bad_edges','bad_vertices','zero_area')) and t['signed_volume_m3']>0,tag+' manifold')
        check(m['fps']==24 and m['range']==[1,25] and m['distinct_poses']==25,tag+' pose sampling')
        check(m['metric_scale']==1 and abs(m['min_z_m'])<HEIGHT_TOL and
              all(abs(m[k]-1.710)<HEIGHT_TOL for k in ('body_cage_height_m','bind_evaluated_height_m')),tag+' scale')
        check(m['rig_ok'] and m['preserve_volume'] and len(m['bone_names'])==53 and m['deform_count']==52,tag+' armature')
        w=m['skin']
        check(w['unweighted']==0 and w['max_sum_error']<1e-5 and w['used_bones']==52,tag+' skin weights')
        for row in m['frames']:
            label=tag+' F%03d '%row['frame']
            check(row['self_pairs']==row['zero_area_triangles']==0,label+' cage triangle audit')
            check(min(row['min_z_m'],row['sole_r_z_m'])>=-FLOOR_TOL and abs(row['sole_l_z_m'])<=FLOOR_TOL,label+' floor')
    for key in ('bone_names','hierarchy_sha256','skin'):
        check(ma[key]==mb[key],key+' changed')
    for key in ('connectivity','uv'):
        check(ma['topology'][key]==mb['topology'][key],key+' changed')
    report['failures']=failures
    if va[0][0].shape!=vb[0][0].shape or ma['bone_names']!=mb['bone_names']:
        return
    protected=va[0][0][:,2]<BASE_Z
    report['protected_vertices']=int(protected.sum())
    report['editable_vertices']=int((~protected).sum())
    report['comparison']=[]
    for i,((x,head,mat),(y,newhead,newmat)) in enumerate(zip(va,vb)):
        tag='bind' if i==0 else 'F%03d'%i
        delta=np.linalg.norm(x-y,axis=1)
        bones_mm=np.linalg.norm(head-newhead,axis=1)*1000.
        mat_err=float(np.max(np.abs(mat-newmat)))
        pk=float(delta[protected].max())
        moved=delta>EPS
        report['comparison'].append(dict(sample=tag,max_protected_delta_mm=pk*1000,
            protected_moved=int(np.sum(moved&protected)), upper_moved=int(np.sum(moved&~protected)),
            max_upper_delta_mm=float(delta[~protected].max()*1000),max_bone_endpoint_delta_mm=float(bones_mm.max()),
            max_bone_matrix_error=mat_err,changed_bones=[ma['bone_names'][j] for j,w in
            enumerate(bones_mm.reshape(-1,2).max(axis=1)) if w>EPS*1000]))
        check(pk<=EPS,tag+' protected anatomy changed')
        check(bones_mm.max()<=EPS*1000 and mat_err<=EPS,tag+' FK changed')
    if report['mode']=='A_vs_B':
        check(report['comparison'][1]['upper_moved']>0,'No evaluated facial geometry change detected')
    report['summary']={k:max(row[k] for row in report['comparison']) for k in
        ('max_protected_delta_mm','max_bone_endpoint_delta_mm','max_bone_matrix_error','upper_moved','max_upper_delta_mm')}
    report['summary']['bone_endpoints_sampled_per_file']=len(ma['bone_names'])*2*len(FRAMES)


def main():
    a,b,path=[Path(s).resolve() for s in sys.argv[sys.argv.index('--')+1:]]
    if path in (a,b) or path.suffix.lower()!='.json':raise ValueError('Choose a separate JSON report destination')
    report=dict(mode='A_vs_B' if a!=b else 'A_repeat_control',blender=bpy.app.version_string,
        thresholds=dict(editable_from_z_m=BASE_Z,point_delta_m=EPS,matrix_abs=EPS,height_tolerance_m=HEIGHT_TOL,
                        floor_tolerance_m=FLOOR_TOL),
        scope='Body cage before coverage and subdivision. World rest coordinates define protected IDs. Rigid and deform bones checked each integer frame. No facial likeness judgement, visual approval, garment-layer or eyelid-to-eye collision claim.')
    try:
        av=snapshot(a)
        report['A']=av[0]
        bv=snapshot(b)
        report['B']=bv[0]
        compare(av,bv,report)
        report['status']='FAIL' if report['failures'] else 'PASS'
    except Exception:
        report['status']='ERROR'
        report['exception']=traceback.format_exc()
        raise
    finally:
        path.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
        print('LEON_QC',report['mode'],report.get('status'),report.get('summary'),report.get('failures'))
    if report['status']!='PASS':
        raise RuntimeError('See QA JSON for detailed failures')


if __name__=='__main__':main()
