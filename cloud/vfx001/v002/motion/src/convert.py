"""Linear EXR interchange between Cycles and the deterministic volume bake."""
import bpy as b, numpy as np, sys
from pathlib import Path
out=Path(__file__).resolve().parent.parent/'build';s=b.context.scene
if sys.argv[-1]=='unpack':
    for name,source in [('rock','rock.exr0001.exr'),('depth','depth_0001.exr')]:
        a=b.data.images.load(str(out/source))
        assert tuple(a.size)==(2304,1296)
        arr=np.empty(2304*1296*4,'f');a.pixels.foreach_get(arr)
        arr=arr.reshape(1296,2304,4)
        if name=='depth': arr=arr[:,:,0].copy()
        print(name,arr.shape,np.min(arr),np.median(arr),np.max(arr))
        arr.tofile(out/(name+'.bin'))
else:
    a=b.data.images.new('Morning inversion',width=2304,height=1296,alpha=True,float_buffer=True)
    arr=np.fromfile(out/'atmosphere.bin','f');assert np.isfinite(arr).all() and arr.min()>=0 and arr.size==2304*1296*4
    a.pixels.foreach_set(arr);a.update()
    s.render.image_settings.file_format='OPEN_EXR';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='16'
    a.save_render(str(out/'dawn.exr'),scene=s)
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_depth='8'
    a.save_render(str(out/'dawn.png'),scene=s)
