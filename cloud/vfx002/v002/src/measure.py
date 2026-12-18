"""Compare the exact v001 RGB and v002 RGB to an *independent* native render at each frame."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image
import sys,json,hashlib
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(path):return sha(Path(path).read_bytes())
matrix=np.array(json.loads(Path('base/qa/camera.json').read_text())['M'])
locks=json.loads(Path('native/locked.json').read_text())
refhash=Path('base/qa/rgb_sha256.txt').read_text().splitlines()
y,x=np.mgrid[2:1080:4,2:1920:4]
dx,dy,dz=np.einsum('ij,jhw->ihw',matrix[:3,:3],np.stack([(x-960)*.9/1920,(540-y)*.9/1920,-np.ones_like(x)]))
sx,sz=dx/dy,dz/dy
u,v,t=matrix[:3,3];x0,z0=u-v*sx,t-v*sz
def masks(f):
    # Intrinsic density occupancy. No mask is derived from the reference or either rendered result.
    rho=np.fromfile('io/B/grid/%04d.bin'%f,'<f2').astype('f').reshape(72,48,128)
    b=locks[str(f)]['probe']
    tau=0.
    for q in np.arange(-.94,.95,.04):
        z=sz*q+z0
        tau=tau+map_coordinates(rho,[25*z-10.5,np.full_like(z,25*q+23.5),25*(x0+q*sx)+63.5],order=1)*np.clip((2.77-z)*4,0,1)
    alpha=1-np.exp(-7.2*.04*np.sqrt(1+sx**2+sz**2)*tau)
    r=x0-b;h=z0-1.36
    sphere=r*r+h*h-(r*sx+h*sz)**2/(1+sx*sx+sz*sz)<.491**2
    rod=(abs(r)<.103)&(z0>1.7)
    plume=(x>=600)&(x<1360)&(y>=170)&(y<820)&~(sphere|rod)&(alpha>.12)
    yt=(.4175-z0)/sz;xt=x0+sx*yt
    bench=(abs(yt)<.63)&((abs(xt-b)<.84)|(abs(xt)<.85))
    return plume,bench
def luma(path):
    a=np.array(Image.open(path).convert('RGB'))
    assert a.shape==(1080,1920,3)
    Y=a.reshape(270,4,480,4,3).mean((1,3),dtype='f')@np.array([.2126,.7152,.0722],dtype='f')
    return [gaussian_filter(Y,2),gaussian_filter(Y,1.5)-gaussian_filter(Y,6),float((a>=254).mean()),sha(a.tobytes())]
def run(f,raw=False):
    lock=locks[str(f)]
    assert np.allclose(matrix,lock['camera']) and lock['vdb_sha256']==digest('base/B/cache/data/'+lock['vdb'])
    assert lock['spp']==48 and lock['object_count']==587 and lock['lens_mm']==40 and abs(lock['exposure']+.45)<1e-5
    ref=luma('native/F%03d.png'%f if raw else 'deliver/WAI_VFX-002_CyclesF%03d_v002.png'%f)
    old=luma('cmp/v001_%03d.png'%f);new=luma('final_frames/frame_%04d.png'%f)
    assert old[-1]==refhash[f-1].split()[0]
    a,b=masks(f)
    def score(row):
        delta=abs(row[0]-ref[0])
        return dict(plume=float(delta[a].mean()),bench=float(delta[b].mean()),band=float(abs(row[1]-ref[1])[a].mean()),
        band_rms=float(np.sqrt(np.mean(row[1][a]**2))),plume_Y=float(row[0][a].mean()),
        bench_Y=float(row[0][b].mean()),high_fraction=row[2],sha256_rgb=row[3])
    return dict(frame=f,plume_blocks=int(a.sum()),bench_blocks=int(b.sum()),v001=score(old),v002=score(new),native=score(ref))
def summarize(rows):
    means={}
    for key in ('plume','bench','band','band_rms','plume_Y','bench_Y','high_fraction'):
        means[key]={i:float(np.mean([r[i][key] for r in rows])) for i in ('v001','v002','native')}
        m=means[key]
        if key in ('plume','bench','band'):
            m['error_reduction_percent']=100*(1-m['v002']/m['v001'])
            m['improved_frames']=sum(r['v002'][key]<r['v001'][key] for r in rows)
    return means
if __name__=='__main__':
    anchors=[78,89,132]
    if len(sys.argv)>1:
        print(json.dumps(run(78),indent=2));sys.exit()
    rows=[run(f) for f in anchors]
    raw=[run(f,True) for f in anchors]
    keys=['plume','bench','band']
    def accept(m):return all(m[k]['v002']<m[k]['v001'] for k in keys) and m['plume']['improved_frames']>=2
    means=summarize(rows);sensitivity=summarize(raw)
    result={'pass':accept(means) and accept(sensitivity) and max(r['v002']['high_fraction'] for r in rows)<.002,
        'mean':means,'frames':rows,'raw_mean':sensitivity,'raw_frames':raw,
        'frozen':{f:digest(f) for f in ['src/config.json','src/transport.cpp','src/review.py','src/measure.py','io/refine.so']+['final_frames/frame_%04d.png'%f for f in anchors]}}
    Path('log/gate.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['pass'],json.dumps(means,indent=2),json.dumps(sensitivity,indent=2))
    assert result['pass']
