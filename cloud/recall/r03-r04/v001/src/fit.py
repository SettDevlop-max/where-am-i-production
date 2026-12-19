"""Correct the outlying rear workstation only. Open the v001 plate source, pass a NEW destination."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
target=Path(sys.argv[sys.argv.index('--')+1]).resolve()
assert not target.exists()
s=bpy.context.scene
s.frame_set(1)
bpy.context.view_layer.update()
assert len(s.objects)==2592 and not s.get('fit_revision')
col=next(c for c in s.collection.children if c.name.startswith('07 '))
obs=list(col.objects)
def bounds(o):
    ps=[o.matrix_world@Vector(v)for v in o.bound_box]
    return tuple([op(p[i]for p in ps)for i in range(3)]for op in (min,max))
def overlap(a,b):
    lo,hi=bounds(a)
    L,H=bounds(b)
    return [round(min(hi[i],H[i])-max(lo[i],L[i]),6) for i in range(3)]
def check():
    bad=[]
    for a in [o for o in s.objects if o.name.startswith('Stone top')]:
        for b in [o for o in s.objects if o.name.startswith(('Rack enclosure','Rack fascia','Rack slot','Metrology column','Service cart','Backrest','Cart top'))]:
            ext=overlap(a,b)
            if min(ext)>.00001:bad.append([a.name,b.name,ext])
    return bad
starts=[i for i,o in enumerate(obs) if o.name.startswith('Bench • shadow reveal')]
stop=next(i for i,o in enumerate(obs) if o.name=='Service cart')
assert len(starts)==5 and len(set(b-a for a,b in zip(starts,starts[1:]+[stop])))==1
unit=obs[starts[-1]:stop]
top=s.objects['Stone top.004']
assert top in unit and abs(top.location.y-8.4)<.0001 and not any(o.parent for o in unit)
before=check()
assert len(before)==8 and all(b[0]==top.name for b in before)
for o in unit:o.location.y-=.34
bpy.context.view_layer.update()
after=check()
assert not after
gap=min(bounds(o)[0][1] for o in s.objects if o.name.startswith('Rack slot') and o.location.x<0)-bounds(top)[1][1]
assert gap>.21
s['fit_revision']='Rear bench -340mm Y. Geometry only. Three stills belong to Set_v001.'
print('FIT',json.dumps(dict(moved=len(unit),delta_y=-.34,old_overlap=before,new_overlap=after,rear_slot_gap=round(gap,5))))
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
