"""Direct decoding and consistency checks, preserving scene-linear and display plates."""
from pathlib import Path
import hashlib,sys,subprocess as sp,json
import numpy as np
from PIL import Image
out=Path(sys.argv[1])
def plate(f):
    png=out/f'WAI_ENV-R03-R04_F{f:03}_v001.png'
    exr=png.with_suffix('.exr')
    raw=png.read_bytes()
    assert raw[24:26]==bytes([16,2])
    with Image.open(png) as im:
        assert im.size==(1920,1080) and im.mode=='RGB'
        im.verify()
    im=np.array(Image.open(png),np.float32)/255
    y=im@np.array([.2126,.7152,.0722])
    probe=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(exr)]))['streams'][0]
    assert (probe['codec_name'],probe['width'],probe['height'])==('exr',1920,1080)
    lin=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i',str(exr),'-pix_fmt','gbrpf32le','-f','rawvideo','-']),'<f4').reshape((3,1080,1920))
    assert np.isfinite(lin).all()
    l=lin[0]*.7152+lin[1]*.0722+lin[2]*.2126
    # Monotonic check after spatial averaging, tolerant of AgX and half-float.
    def avg(x):return x.reshape(54,20,96,20).mean((1,3)).ravel()
    def rk(x):return x.argsort().argsort()
    rho=float(np.corrcoef(rk(avg(y)),rk(avg(l)))[0,1])
    dark=float((y<.01).mean())
    bright=float((y>.99).mean())
    back=np.array(Image.open(Path("qcColor")/png.name),np.int16)
    delta=np.abs(back-np.array(Image.open(png),np.int16))
    assert y.std()>.08 and dark<.15 and bright<.04 and delta.mean()<.10 and delta.max()<=2
    return dict(frame=f,status='PASS',native=[1920,1080],sha256_png=hashlib.sha256(raw).hexdigest(),sha256_exr=hashlib.sha256(exr.read_bytes()).hexdigest(),Yprime_mean=float(y.mean()),Yprime_sigma=float(y.std()),fraction_Yprime_below_01=dark,fraction_Yprime_above_99=bright,linear_range=[float(l.min()),float(l.max())],rank_20px_diagnostic=rho,AgX_redecode_MAE_8bit=float(delta.mean()),AgX_redecode_max_8bit=int(delta.max()))
selected=[int(n) for n in sys.argv[2:]] or [1,96,192]
assert set(selected)<={1,96,192}
results=[plate(f) for f in selected]
assert len(set(x['sha256_png'] for x in results))==len(selected)
print(json.dumps(results,indent=2))
