"""Summarize results without re-rendering or launching Blender. Run at validation directory root."""
import json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
def read(name):return json.loads(Path(name).read_text())
def metric(a,b):
    p,q=[np.array(Image.open('result/'+x+'.png').convert('RGB'),float) for x in (a,b)]
    assert p.shape==q.shape==(288,512,3) and min(p.std(),q.std())>15
    delta=np.abs(p-q)
    return dict(rgb_mae=float(delta.mean()),p99=float(np.percentile(delta,99)),max=float(delta.max()))
def diff(x,y):
    a,b=[read('result/data'+n+'.json')for n in (x,y)]
    return {k:[j for j in sorted(set(a[k])|set(b[k]))if a[k].get(j)!=b[k].get(j)]for k in a}
ref=read('base/QC/logs/fit.json')
opened=read('result/fit52.json')
port=read('result/port52.json')
def check(r):
    assert r['status']=='PASS' and r['rays']==1344 and len(r['path'])==192 and r['path']==ref['path']
    return [k for k in ref if ref[k]!=r[k]]
assert read('result/env52/ENV001_report.json')['status']=='PASS_CPU_SMOKE_TEST'
im=Image.open('result/env52/ENV001_cpu.png')
assert im.size==(64,64) and im.getextrema()[0][1]>im.getextrema()[0][0]
gas=read('result/manta/report.json')
assert gas['status']=='PASS' and len(gas['files'])==6
for f,h in gas['files'].items():
    assert hashlib.sha256(Path('result/manta/gas/data',f).read_bytes()).hexdigest()==h
assert [x['frame'] for x in read('result/legacy_vdb.json')]==[1,89]
data=dict(asset='WAI_ENV-R03-R04_Fit_v001.blend',version='5.2.6 LTS',scope='Limited compatibility, no production migration',opened_changes=check(opened),rebuilt_changes=check(port),path_match=True,fit_read=diff('43','52'),build_initial=diff('52','Rebuilt'),build_adjusted=diff('52','Port'),text=read('result/lettering.json'),uncontrolled=metric('initial/pbr43','initial/pbr52'),controlled=metric('pbr43','pbr52'),rebuild_vs_open=metric('pbrPort','pbr52'),timings={x:read('result/'+x+'.json') for x in ('pbr43','pbr52','pbrPort')})
assert not any(v for k,v in data['fit_read'].items() if k!='materials')
assert not any(v for k,v in data['build_adjusted'].items() if k!='geometry')
assert set(data['text'])==set(data['build_adjusted']['geometry']) and all(t['sorted_vertices_equal']for t in data['text'].values())
Path('result/summary.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
print('Verified R010 paths, diagnostic PNG, Mantaflow cache, VDB and material controls.',data['controlled'],data['rebuild_vs_open'])
