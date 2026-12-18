"""Render negative -> separate view only. No signal from the review video."""
import bpy as b, numpy as np, sys,ctypes as ct, json,hashlib
from pathlib import Path
s=b.context.scene
assert s.view_settings.view_transform=='AgX' and abs(s.view_settings.exposure+.45)<1e-5
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
lib=ct.CDLL(str(Path('io/pass.so').resolve()))
arr=np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')
lib.clean.argtypes=[arr,ct.c_int,ct.c_int,ct.c_int,ct.c_float]
lib.clean.restype=None
for token in sys.argv[sys.argv.index('--')+1:]:
    f=int(token); path=Path('native/F%03d.exr'%f)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==json.loads(path.with_suffix('.json').read_text())['sha256']
    img=b.data.images.load(str(path.resolve()))
    w,h=img.size;assert (w,h)==(1920,1080)
    a=np.empty((h,w,4),'f');img.pixels.foreach_get(a.ravel())
    assert np.isfinite(a).all()
    print(f,'linear min, max, mean',a.min(),a.max(),a.mean((0,1)))
    # Light edge-preserving filter of linear pixels. Do not edit the render negative.
    lib.clean(a,w,h,4,3.7)
    np.save('io/native_%03d'%f,a[::-1,:,:3])
    im=b.data.images.new('View',width=w,height=h,alpha=True,float_buffer=True)
    im.colorspace_settings.name='Linear Rec.709';im.alpha_mode='PREMUL'
    im.pixels.foreach_set(a.reshape(-1));im.update()
    im.save_render(str(Path('deliver/WAI_VFX-002_CyclesF%03d_v002.png'%f).resolve()),scene=s)
    b.data.images.remove(img);b.data.images.remove(im)
