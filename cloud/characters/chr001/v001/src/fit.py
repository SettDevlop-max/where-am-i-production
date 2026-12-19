"""CHR-001 • metric anatomy from pinned HM08 graphical assets, Z up, looks -Y."""
import numpy as np
from pathlib import Path
import json, gzip, hashlib, collections
root=Path(__file__).resolve().parents[1]
data=root/'data'
origin=json.loads((data/'origin.json').read_text())
for item in origin['files']:
    assert item and hashlib.sha256((data/item['name']).read_bytes()).hexdigest()==item['sha256']
groups=collections.defaultdict(list)
uv=[]; bodyuv=[]; vertices=[]
for line in (data/'base.obj').read_text().splitlines():
    if line.startswith('v '): vertices.append([float(x) for x in line.split()[1:]])
    elif line.startswith('vt '): uv.append([float(x) for x in line.split()[1:3]])
    elif line.startswith('g '): group=line.split()[1]
    elif line.startswith('f '):
        face=[tuple(int(v)-1 for v in t.split('/')[:2]) for t in line.split()[1:]]
        groups[group].append([p[0] for p in face])
        if group=='body':bodyuv.extend([uv[p[1]] for p in face])
v=np.array(vertices)
def apply(name,factor):
    with gzip.open(data/(name+'.target.gz'),'rt') as f:
        for line in f:
            if not line.strip() or line.startswith('#'):continue
            idx,x,y,z=line.split()
            v[int(idx)]+=np.array([float(x),float(y),float(z)])*factor
for a,w in [('young',.76),('old',.24)]:
    apply('caucasian-male-'+a,w)
    for muscle,m in [('averagemuscle',.53),('maxmuscle',.47)]:
        apply('universal-male-'+a+'-'+muscle+'-averageweight',m*w)
for k,w in {'head-rectangular':.38,'head-square':.22,'head-scale-horiz-incr':.08,
            'chin-width-incr':.34,'chin-prominent-incr':.17,'chin-bones-incr':.22,
            'eyebrows-trans-down':.15,'eyebrows-trans-forward':.16,'nose-hump-incr':.15,
            'nose-scale-depth-incr':.07,'nose-scale-horiz-decr':.12,'mouth-scale-horiz-incr':.12,
            'mouth-upperlip-volume-decr':.32,'mouth-lowerlip-volume-decr':.27,
            'neck-scale-horiz-incr':.24,'torso-vshape-incr':.20}.items():apply(k,w)
for s in 'lr':
    apply(s+'-cheek-bones-incr',.33)
    apply(s+'-eye-bag-incr',.16)
body=groups['body']; N=max(max(f) for f in body)+1
v=v[:,[0,2,1]]*[1,-1,1]
v[:,2]-=v[:N,2].min()
v*=1.710/v[:N,2].max()
def inds(k):return np.unique(groups[k])
def joint(k):return v[inds('joint-'+k)].mean(0)
v[:,1]-=joint('pelvis')[1]
rig=json.loads((data/'rig.game_engine.json').read_text())
wg=json.loads((data/'weights.game_engine.json').read_text())['weights']
weights=collections.defaultdict(dict)
for b,rows in wg.items():
    for i,w in rows:
        if w>.0001:weights[i][b]=w
for i,row in weights.items():
    total=sum(row.values())
    for k in row:row[k]/=total
if __name__=='__main__':
    print('N',N,'height',np.ptp(v[:N,2]),'missing weights',[i for i in range(N) if not weights[i]][:25])
    for k in groups:
        if k.startswith('joint-') and not k.startswith('joint-r-') and not 'toe' in k:
            print(k,np.round(joint(k[6:])*1000,1))
        if k in ['helper-tights','helper-l-eye','helper-hair','helper-r-eye']:
            xyz=v[inds(k)]
            print(k,*[np.round(f(xyz,axis=0)*1000,1) for f in [np.min,np.mean,np.max]])
    for z in range(1700,1430,-10):
        p=v[:N]*1000; p=p[np.abs(p[:,2]-z)<5]
        if len(p):print(z,'x max',round(max(p[:,0]),1),'y extremes',round(min(p[:,1]),1),round(max(p[:,1]),1),'n',len(p))
