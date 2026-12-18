"""Run only from the saved .blend. Always keep the two outputs paired."""
import bpy as b, sys,time, json, resource,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from optics import *
root=Path(__file__).resolve().parent.parent
mode=sys.argv[-1]; assert mode in ('anchors','sequence','restore')
dst=root/('restore' if mode=='restore' else 'frames');dst.mkdir(exist_ok=True)
audit=root/'audit';audit.mkdir(exist_ok=True)
s=b.context.scene
assert s.render.engine=='CYCLES' and s.cycles.device=='CPU'
assert s.camera.data.lens==48 and s.camera.data.sensor_width==36 and s.camera.data.sensor_fit=='HORIZONTAL'
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,s.frame_start,s.frame_end,s.render.fps)==(W,H,100,1,192,24)
assert s.view_settings.view_transform=='AgX' and s.view_settings.exposure==0
assert not [p for p in b.utils.blend_paths(absolute=True,packed=False) if p and not Path(p).exists()]
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
targets=TEST if mode=='anchors' else ANCHORS
if mode=='sequence':
    gate=json.loads((audit/'gate.json').read_text())
    assert gate['result']=='PASS' and gate['inspected']==list(ANCHORS)
    assert gate['blend_sha256']==digest(b.data.filepath)
    for key,h in gate['input_png'].items():assert digest(dst/key)==h
    targets=[f for f in range(1,193) if f not in TEST]
r=s.render;r.threads_mode='FIXED';r.threads=8
s.node_tree.nodes['Clean control'].base_path=str(dst)+'/'
pulse=b.data.materials['Optics   /   compact field + clean AOV'].node_tree.nodes['Pulse amplitude   /   editable']
for f in targets:
    s.frame_set(f)
    a=float(pulse.outputs[0].default_value)
    assert abs(a-strength(f))<1.e-5 and max(abs(v-w) for v,w in zip(s.camera.rotation_euler,pose(f)))<1e-6
    paths=[dst/('%s_%04d.png'%(k,f)) for k in ('Control','Effect')]
    if all(p.exists() for p in paths):
        print('Retained existing pair',f,flush=True);continue
    r.filepath=str(paths[1]);start=time.monotonic()
    b.ops.render.render(write_still=True)
    sec=time.monotonic()-start
    assert all(p.exists() and p.stat().st_size>0 for p in paths)
    row=dict(frame=f,amplitude=a,rotation=list(s.camera.rotation_euler),seconds=sec,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,sha256=[digest(p) for p in paths])
    with open(audit/(mode+'.jsonl'),'a') as z:print(json.dumps(row),file=z)
    print('PAIR',f,'%.3f'%sec,flush=True)
