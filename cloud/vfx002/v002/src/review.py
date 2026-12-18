"""Run inside Blender in batch mode. Scene-linear composition then one AgX transform."""
import bpy as b, numpy as np, os, sys,ctypes as ct,time,json,resource
from pathlib import Path
src=Path(__file__).resolve().parent
p=src.parent/'base'
sys.path.insert(0,str(p/'src'))
from rig import *
pc=p/'plates'
args=sys.argv[sys.argv.index('--')+1:];lib=ct.CDLL(os.path.abspath(args[0]))
out=Path(args[1]).resolve();out.mkdir(exist_ok=True,parents=True)
arr=np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')
lib.clean.argtypes=[arr,ct.c_int,ct.c_int,ct.c_int,ct.c_float];lib.clean.restype=None
lib.edge.argtypes=[arr,ct.c_int,ct.c_int];lib.edge.restype=None
lib.refine.argtypes=[arr,arr,arr,ct.c_float,ct.c_float,ct.c_float,ct.c_float];lib.refine.restype=None
cam=np.array(json.loads((p/'qa/camera.json').read_text())['M'],'f')
s=b.context.scene
assert s.view_settings.view_transform=='AgX' and abs(s.view_settings.exposure+.45)<1e-5
assert np.allclose(cam,np.array(s.camera.matrix_world),atol=1e-6)
assert s.camera.data.lens==40.0 and s.camera.data.sensor_width==36.
params=json.loads((src/'config.json').read_text())
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=12
s.render.image_settings.color_depth='8';s.render.dither_intensity=.65
im=b.data.images.new('Scene-linear review buffer',width=1920,height=1080,alpha=True,float_buffer=True)
im.colorspace_settings.name='Linear Rec.709';im.alpha_mode='PREMUL'
def plate(n):
    x=pc/(n+'.npy')
    if x.exists():a=np.load(x).astype('f')
    else:
        ref=b.data.images.load(str(pc/(n+'.exr')))
        w,h=ref.size;a=np.empty((h,w,4),'f');ref.pixels.foreach_get(a.ravel());a=a[::-1].copy();b.data.images.remove(ref)
    lib.clean(a,a.shape[1],a.shape[0],3 if n=='bench' else 2,14.5 if n=='bench' else 5.5)
    if n!='bench':lib.edge(a,a.shape[1],a.shape[0])
    return a
start=time.monotonic()
stage=plate('bench')
def save(buf,path):
    im.pixels.foreach_set(np.ascontiguousarray(buf[::-1]).reshape(-1));im.update()
    im.save_render(str(path),scene=s)

last=None
anchors=(78,89,132)
if len(args)>2:
    frames=[int(v) for v in args[2:]]
    assert set(frames)<=set(anchors)
else:
    import hashlib
    gate=json.loads(Path('log/gate.json').read_text())
    assert gate['pass'] and Path('log/visual.ok').read_text().strip()==hashlib.sha256(Path('log/gate.json').read_bytes()).hexdigest()
    for file,digest in gate['frozen'].items():
        assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==digest,file
    frames=[i for i in range(1,193) if i not in anchors]
    assert all((out/('frame_%04d.png'%i)).is_file() for i in anchors)
for f in frames:
    ts=time.monotonic()
    r=max(46,min(132,f))
    if r!=last:
        n='rig_%04d'%r;hero=plate(n);meta=json.loads((pc/(n+'.json')).read_text());last=r
    x,y,w,h=[meta[k] for k in ('x','y','w','h')]
    buf=stage.copy();window=buf[y:y+h,x:x+w];window[:,:,:3]*=1.-hero[:,:,3:];window[:,:,:3]+=hero[:,:,:3]
    rho=np.fromfile(p.parent/'io/B/grid'/('%04d.bin'%f),'<f2').astype('f')
    assert rho.size==128*48*72
    lib.refine(buf,rho,cam,probe_x(f),params['direct'],params['diffuse'],params['upper_fill'])
    assert np.isfinite(buf).all()
    if f==78:np.save('io/review_078',buf[:,:,:3])
    save(buf,out/('frame_%04d.png'%f))
    print('COMP',f,round(time.monotonic()-ts,3),round(time.monotonic()-start,3),'s',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'KiB',flush=True)
