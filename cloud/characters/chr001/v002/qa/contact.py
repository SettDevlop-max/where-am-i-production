"""CHR-001.3 / F013. Read-only geometry diagnostics for Blender 5.2.6.
blender52 -b -t 3 --factory-startup --disable-autoexec --python-exit-code 1 -P qa/contact.py -- v001.blend [v002.blend] output.json
Without B this only records calibration, never an approval of a candidate.
"""
from pathlib import Path
import hashlib
import json
import sys
import traceback

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

FRAME = 13
STEP = .25               # mm, orthographic frontal sampling
REVIEW_MM = .25          # diagnostic tolerance, one sample spacing
RADIUS = 15.
BODY = 'Leon.Body'
STUD = 'Temple | '
PARTS = ('flush back','contact','inset')
EYES = ('Eye.R','Eye.L')


def checksum(path):
    h=hashlib.sha256()
    with path.open('rb') as fh:
        for data in iter(lambda:fh.read(1<<20), b''):
            h.update(data)
    return h.hexdigest()


def surface(o, graph):
    """Convert evaluated world coordinates to mm for all distances."""
    obj=o.evaluated_get(graph)
    data=obj.to_mesh()
    try:
        xyz=[(obj.matrix_world@p.co)*1000. for p in data.vertices]
        data.calc_loop_triangles()
        tri=[t.vertices[:] for t in data.loop_triangles]
        tree=BVHTree.FromPolygons(xyz,tri,all_triangles=True,epsilon=0.)
        verts=np.asarray(xyz)
        if not np.isfinite(verts).all() or not len(tri):
            raise ValueError('Invalid mesh '+o.name)
        center=(verts.max(axis=0)+verts.min(axis=0))/2
        return xyz,tree,center
    finally:
        obj.to_mesh_clear()


def signed_distance(tree,p):
    """Signed nearest-surface distance. Positive is along outward normal."""
    q,n,_,d=tree.find_nearest(p)
    return float(d if (Vector(p)-q).dot(n)>=0 else -d)


def stud(scene,graph,skin,suffix):
    parts={}
    for part in PARTS:
        obj=scene.objects[STUD+part+suffix]
        verts,tree,c=surface(obj,graph)
        dist=[signed_distance(skin,v) for v in verts]
        parts[part]=dict(name=obj.name,center_xyz_mm=c.tolist(),standoff_mm=signed_distance(skin,c),
            min_mm=min(dist),max_mm=max(dist),skin_crossing_triangle_pairs=len(tree.overlap(skin)),
            follows_head=bool(obj.parent and obj.parent.name=='Leon.FK' and obj.parent_type=='BONE'
                and obj.parent_bone=='head'),hidden_render=bool(obj.hide_render))
    return parts


def probe_eye(obj,graph,skin):
    _,eye,c=surface(obj,graph)
    # The shell is built with a corneal bulge and an open polar seam.
    # Use each evaluated bounding box midpoint to locate the local ray grid.
    # Offset by half a sample so we do not shoot through the almost-zero polar hole.
    xs=np.arange(-RADIUS+STEP/2,RADIUS,STEP)
    zs=np.arange(-10+STEP/2,10,STEP)
    visible=np.zeros((len(xs),len(zs)),bool)
    socket=np.zeros_like(visible)
    core=np.zeros_like(visible)
    skin_y=np.full(visible.shape,np.nan)
    depth=np.full(visible.shape,np.nan)
    for i,dx in enumerate(xs):
        for j,dz in enumerate(zs):
            ray=(float(c[0]+dx),-300.,float(c[2]+dz))
            p=skin.ray_cast(ray,(0,1,0))[0]
            e=eye.ray_cast(ray,(0,1,0))[0]
            core[i,j]=dx*dx+dz*dz<1.5**2
            if p is None:
                raise ValueError(obj.name+' missing head on frontal probe grid')
            skin_y[i,j]=p.y
            # Deep first skin hit = inside of socket. Do not count the cavity
            # behind the globe as either skin penetration or a contact gap.
            socket[i,j]=p.y>c[1]
            if e is not None:
                depth[i,j]=p.y-e.y
                visible[i,j]=depth[i,j]>0.
    front=(~socket)&np.isfinite(depth)
    rim=[]
    for i,dx in enumerate(xs):
        if abs(dx)>9.:
            continue
        # One closest outer-lid sample above and below the deep opening.
        ids=np.flatnonzero(socket[i])
        if len(ids)<2:
            continue
        for j in (ids[0]-1,ids[-1]+1):
            if 0<=j<len(zs) and front[i,j]:
                rim.append(signed_distance(eye,(float(c[0]+dx),skin_y[i,j],float(c[2]+zs[j]))))
    exposed=front & visible
    return dict(center_xyz_mm=c.tolist(),rays=visible.size,
        aperture_mm2=float(socket.sum()*STEP**2),visible_mm2=float(visible.sum()*STEP**2),
        uncovered_socket_mm2=float((socket & ~visible).sum()*STEP**2),
        core_visible_fraction=float(visible[core].mean()),
        front_breakthrough_mm2=float(exposed.sum()*STEP**2),
        peak_front_breakthrough_mm=float(depth[exposed].max()) if exposed.any() else 0.,
        rim_n=len(rim),rim_signed_p05_median_p95_mm=np.percentile(rim,[5,50,95]).tolist() if rim else None,
        skin_crossing_triangle_pairs=len(eye.overlap(skin)),hidden_render=bool(obj.hide_render),
        follows_head=bool(obj.parent and obj.parent.name=='Leon.FK' and obj.parent_type=='BONE'
                   and obj.parent_bone=='head'))


def inspect(path):
    if 'FINISHED' not in bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False):
        raise RuntimeError('Cannot open input')
    scene=bpy.context.scene
    if scene.unit_settings.scale_length!=1.0 or not scene.frame_start<=FRAME<=scene.frame_end:
        raise ValueError('Expected metric scale 1 and F013')
    suffixes=sorted(o.name[len(STUD+'contact'):] for o in scene.objects if o.name.startswith(STUD+'contact'))
    if len(suffixes)!=4:
        raise ValueError('Expected 4 Temple | contact meshes')
    objects=[scene.objects[k] for k in (BODY,*EYES)]
    objects += [scene.objects[STUD+p+s] for p in PARTS for s in suffixes]
    # In memory only. Match render-time Catmull-Clark levels, no actual render.
    for o in objects:
        for m in o.modifiers:
            m.show_viewport=m.show_render
            if m.type=='SUBSURF':
                m.levels=m.render_levels
    scene.frame_set(FRAME)
    graph=bpy.context.evaluated_depsgraph_get()
    _,skin,_=surface(objects[0],graph)
    return dict(file=path.name,sha256=checksum(path),
        skin_subdivisions=[m.levels for m in objects[0].modifiers if m.type=='SUBSURF' and m.show_viewport],
        studs={'contact'+s:stud(scene,graph,skin,s) for s in suffixes},
        eyes={name:probe_eye(scene.objects[name],graph,skin) for name in EYES})


def compare(a,b):
    fail,review=[],[]
    result=dict(failures=fail,review=review,stud_deltas={},eye_deltas={})
    for name,parts in b['studs'].items():
        delta={}
        for part,q in parts.items():
            ref=a['studs'][name][part]
            d=delta[part]={k:q[k]-ref[k] for k in ('standoff_mm','min_mm','max_mm')}
            d['center_shift_mm']=float(np.linalg.norm(np.subtract(q['center_xyz_mm'],ref['center_xyz_mm'])))
            if q['hidden_render'] or not q['follows_head']:
                fail.append(name+' '+part+' visibility/parent')
            if q['max_mm']<=0:
                fail.append(name+' '+part+' fully buried')
            if part=='flush back' and (q['min_mm']>=0 or not q['skin_crossing_triangle_pairs']):
                fail.append(name+' backing no longer intersects skin')
            if max(abs(d[k]) for k in ('standoff_mm','min_mm','max_mm'))>REVIEW_MM:
                review.append(name+' '+part+' skin distance drift')
            if d['center_shift_mm']>1.:
                review.append(name+' '+part+' center moved >1 mm')
        result['stud_deltas'][name]=delta
    for name,q in b['eyes'].items():
        ref=a['eyes'][name]
        fields=('aperture_mm2','visible_mm2','uncovered_socket_mm2','core_visible_fraction',
                'front_breakthrough_mm2','peak_front_breakthrough_mm')
        d=result['eye_deltas'][name]={k:q[k]-ref[k] for k in fields}
        d['center_shift_mm']=float(np.linalg.norm(np.subtract(q['center_xyz_mm'],ref['center_xyz_mm'])))
        if q['hidden_render'] or not q['follows_head'] or not q['rim_n'] or q['core_visible_fraction']==0:
            fail.append(name+' globe hidden or missing lid aperture/attachment')
        if d['uncovered_socket_mm2']>STEP**2:
            review.append(name+' more open socket lacking globe coverage')
        if d['core_visible_fraction']<-.05 or abs(d['visible_mm2'])>.2*ref['visible_mm2']:
            review.append(name+' central visibility or aperture change')
        if d['peak_front_breakthrough_mm']>REVIEW_MM or d['front_breakthrough_mm2']>1.:
            review.append(name+' more globe visible in front of outer lid')
        if q['rim_n'] and ref['rim_n']:
            d['rim_signed_p05_median_p95_mm']=np.subtract(q['rim_signed_p05_median_p95_mm'],
                                                    ref['rim_signed_p05_median_p95_mm']).tolist()
            if max(abs(v) for v in d['rim_signed_p05_median_p95_mm'])>REVIEW_MM:
                review.append(name+' lid rim distance drift')
    return result


def main():
    argv=sys.argv[sys.argv.index('--')+1:]
    paths=[Path(k).resolve() for k in argv]
    if len(paths) not in (2,3) or len(set(paths))!=len(paths) or paths[-1].suffix.lower()!='.json':
        raise ValueError('Pass A.blend [B.blend] distinct_report.json')
    report=dict(frame=FRAME,blender=bpy.app.version_string,step_mm=STEP,review_mm=REVIEW_MM,
        scope='Evaluated meshes with render modifier visibility/subdivision. Signed stud distances along nearest skin normals. Frontal +Y rays sampled every 0.25 mm. Socket if first skin hit behind eye bbox midpoint. Positive rim distances = outer-lid samples outside eyeball. Negative = inset within globe. Triangle-pair counts include designed socket overlap, not defects. F013 only. No shader displacement, hair, perspective, blink or likeness test. Review thresholds are working diagnostics, not canon.')
    try:
        report['A']=inspect(paths[0])
        report['status']='CALIBRATION_ONLY'
        if len(paths)==3:
            report['B']=inspect(paths[1])
            change=report['comparison']=compare(report['A'],report['B'])
            report['status']='FAIL' if change['failures'] else ('CONDITIONAL PASS' if change['review'] else 'PASS')
    except Exception:
        report['status']='ERROR'
        report['exception']=traceback.format_exc()
        raise
    finally:
        paths[-1].write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
        print('FACE_CONTACT_F013',report['status'],report.get('comparison',{}).get('review',[]))
    if report['status']=='FAIL':
        raise RuntimeError('See contact report')


if __name__=='__main__':
    main()
