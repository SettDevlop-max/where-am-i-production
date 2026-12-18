"""Full decode of the encoded review copies. Pass readback as argument to verify remote copies."""
import subprocess as sp,json,sys,hashlib,numpy as np
from pathlib import Path
from fractions import Fraction
from PIL import Image
from optics import W,H
root=Path(__file__).resolve().parent.parent
location=sys.argv[1] if len(sys.argv)>1 else 'deliver'
out=root/'audit'
def digest(data):return hashlib.sha256(data).hexdigest()
def parse(path):
    data=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_frames','-show_entries','frame=best_effort_timestamp,pict_type','-of','json',str(path)]))
    s,=data['streams']
    assert s['codec_name']=='h264' and s['pix_fmt']=='yuv420p' and s['width']==W and s['height']==H and s['sample_aspect_ratio']=='1:1'
    assert Fraction(s['avg_frame_rate'])==Fraction(s['r_frame_rate'])==24
    assert float(s['duration'])==8.0 and s['nb_frames']=='192' and len(data['frames'])==192
    assert all(row['best_effort_timestamp']*Fraction(s['time_base'])==Fraction(i,24) for i,row in enumerate(data['frames']))
    blob=path.read_bytes();assert 0<blob.index(b'moov')<blob.index(b'mdat')
    return dict(stream=s,ordered_pts=True,faststart=True,byte_count=len(blob),sha256=digest(blob))
def decode(k):
    path=root/location/('WAI_VFX-001_'+k+'_v002.mp4')
    r=parse(path);src=k!='AB'
    cmd=['ffmpeg','-v','error','-xerror','-threads','3','-i',str(path),'-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24','-f','rawvideo','pipe:1']
    p=sp.Popen(cmd,stdout=sp.PIPE)
    hashes=[];mae=[];global_luma=[];motion=[];prev=None;spots=[]
    for f in range(1,193):
        data=p.stdout.read(W*H*3);assert len(data)==W*H*3
        hashes.append(digest(data));rgb=np.frombuffer(data,'u1').reshape(H,W,3)
        if location=='deliver':
            if src:
                ref=np.asarray(Image.open(root/'frames'/('%s_%04d.png'%(k,f))))
                err=abs(rgb.astype('i2')-ref).mean()
                mae.append(round(float(err),6))
                global_luma.append(float(rgb[::6,::6].mean(axis=(0,1))@np.array([.2126,.7152,.0722])))
                from check import footprint
                x,y,_=footprint(f);x,y=round(x),round(y)
                yy,xx=np.ogrid[-72:73,-72:73];crop=rgb[y-72:y+73,x-72:x+73][xx*xx+yy*yy<=72**2].astype('f')
                spots.append(int(((crop[:,0]*.299+crop[:,1]*.587+crop[:,2]*.114)<36).sum()))
                patch=rgb[140:815:2,610:1500:2].astype('i2')
                if prev is not None:motion.append(float(abs(patch-prev).mean()))
                prev=patch
            if f in (1,48,78,112,132,161,192):
                (root/'preview').mkdir(exist_ok=True)
                im=Image.fromarray(rgb);im.thumbnail((960,540))
                im.save(root/'preview'/('mp4_%s_%03d.jpg'%(k,f)),quality=95)
    assert not p.stdout.read(1) and p.wait()==0 and len(set(hashes))==192
    r.update(unique=len(set(hashes)),decoded_rgb_sha256=hashes)
    if location=='deliver' and src:
        assert max(mae)<3 and max(spots)<23
        r.update(mae=mae,max_mae=max(mae),mean_mae=float(np.mean(mae)),luma=global_luma,
                 max_luma_step=float(abs(np.diff(global_luma)).max()),patch_motion=motion,dark_counts=spots)
    if location!='deliver':
        orig=json.loads((out/('media_'+k+'.json')).read_text())
        assert all(r[key]==orig[key] for key in ('decoded_rgb_sha256','sha256','byte_count'))
    (out/(('remote_' if location!='deliver' else '')+'media_'+k+'.json')).write_text(json.dumps(r,indent=2))
    print(k,location,'PASS',r['unique'],r['byte_count'],r.get('max_mae'),r.get('mean_mae'),r.get('max_luma_step'),flush=True)
for k in sys.argv[2:] or ['Control','Effect','AB']:decode(k)
