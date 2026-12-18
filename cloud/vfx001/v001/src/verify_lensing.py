"""Retrospective VFX-001 evidence test. No CGI generation. Run from an unpacked archive."""
import csv, hashlib, json, subprocess as sp, sys
from fractions import Fraction
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.optimize import least_squares

W,H,N=1280,720,192
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(path,data):path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
def probe(path):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-count_frames','-of','json',path]))
    v=next(t for t in info['streams'] if t['codec_type']=='video')
    assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_read_frames']))==(W,H,'24/1',N)
    assert abs(float(v['duration'])-8)<1e-6
    frames=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp','-of','json',path]))['frames']
    tick=Fraction(v['time_base'])
    pts=[int(f['best_effort_timestamp']) for f in frames]
    assert len(pts)==N and all(abs(t*tick-Fraction(i,24))<=tick/2 for i,t in enumerate(pts))
    sp.run(['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-i',path,'-f','null','-'],check=True)
    return info,pts
def reader(path,fmt='rgb24'):
    nchan=1 if fmt=='gray' else 3
    with sp.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-i',path,'-map','0:v:0','-fps_mode','passthrough','-pix_fmt',fmt,'-f','rawvideo','-'], stdout=sp.PIPE) as proc:
        for i in range(N):
            data=proc.stdout.read(W*H*nchan)
            assert len(data)==W*H*nchan
            yield np.frombuffer(data,'u1').reshape((H,W,nchan) if nchan>1 else (H,W))
        assert not proc.stdout.read(1) and proc.wait()==0
def top(a,n=5):return [[int(i)+1,float(a[i])] for i in np.argsort(a)[:n]]
def main(src,out):
    out.mkdir(exist_ok=True,parents=True)
    old=src/'VFX001_Hybrid_Lensing.mp4'
    up=src/'1000642275.mp4'
    jpg=src/'VFX001_preview.jpg'
    dup=src/'VFX001_preview(1).jpg'
    assert jpg.read_bytes()==dup.read_bytes()
    files={p.name:{'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in [old,jpg,dup,up]}
    if (src/'inputs.sha256').is_file():
        for row in (src/'inputs.sha256').read_text().splitlines():
            h,n=row.split('  ',1);assert h==files[n]['sha256']
    meta,pts=probe(old);upl,pts2=probe(up)
    dump(out/'video.json',meta);dump(out/'candidate.json',upl)
    assert all(x['codec_type']!='audio' for x in meta['streams'])
    target=np.array(Image.open(jpg).convert('RGB'),dtype='i2')
    assert target.shape==(H,W,3)
    hashes=[];mae=[];detail=[];levels=[]
    for frame in reader(old):
        hashes.append(sha(frame.tobytes()))
        diff=np.abs(frame-target)
        mae.append(float(diff.mean()));detail.append(float(diff[201:491,520:810].mean()))
        levels.append(float(frame[::8,::8].mean()))
    assert len(set(hashes))==N and min(levels)>10 and max(levels)<245
    gray=np.stack(list(reader(old,'gray')));bg=np.stack(list(reader(up,'gray')))
    def mesh(step,margin):
        y,x=np.mgrid[margin:H-margin:step,margin:W-margin:step]
        return y,x,(x-665)**2+(y-346)**2
    fy,fx,rd=mesh(9,24)
    use=rd>355**2
    fy=fy[use];fx=fx[use];first=gray[0].astype('f')
    base=gaussian_filter(first,1.5)
    # Hold out all measurement samples. The fit sees no central data.
    vy,vx,rr=mesh(4,6);use=~(((vy-24)%9==0)&((vx-24)%9==0))
    vy=vy[use];vx=vx[use];rr=rr[use]
    disk=rr<=145**2;periph=rr>340**2
    rings=[rr<=110**2,rr<=175**2,rr>400**2]
    # Nearest source index by RMS on the undistorted outer region.
    qy,qx,qr=mesh(8,6);keep=qr>340**2
    A=gray[:,qy[keep],qx[keep]].astype('f8');B=bg[:,qy[keep],qx[keep]].astype('f8')
    distances=np.sqrt(np.maximum(0,((A*A).sum(1)[:,None]+(B*B).sum(1)[None,:]-2*A@B.T)/A.shape[1]))
    beta=np.zeros(3);rows=[]
    def warp(b,x,y):
        factor=1+b[0]/1000
        return [360+(y-360)*factor+b[2],640+(x-640)*factor+b[1]]
    def sample(tex,xy):return map_coordinates(tex,xy,order=1,output='f8',mode='nearest')
    def avg(t):return float(t.mean())
    for i,im in enumerate(gray):
        obs=gaussian_filter(im.astype('f'),1.5)[fy,fx]
        def objective(b):return sample(base,warp(b,fx,fy))-obs
        fit=least_squares(objective,beta,loss='soft_l1',f_scale=2,bounds=([-70,-35,-35],[70,35,35]))
        assert fit.success
        beta=fit.x
        yy,xx=warp(beta,vx,vy)
        valid=(xx>=0)&(xx<=W-1)&(yy>=0)&(yy<=H-1)
        residual=np.abs(sample(first,[yy,xx])-im[vy,vx])
        raw=np.abs(first[vy,vx]-im[vy,vx])
        same=np.abs(bg[i,vy,vx].astype('f')-im[vy,vx])
        dprev=0 if i==0 else avg(np.abs(im.astype('i2')-gray[i-1]))
        best=int(np.argmin(distances[i]))
        rows.append(dict(frame=i+1,seconds=i/24,pts=pts[i],upload_pts=pts2[i],rgb_sha256=hashes[i],preview_rgb_mae=mae[i],preview_crop_mae=detail[i],
            mean_gray=avg(im),delta_gray=dprev,scale=1/(1+float(beta[0])/1000),dx=float(beta[1]),dy=float(beta[2]),
            center=avg(residual[disk&valid]),outer=avg(residual[periph&valid]),unregistered_center=avg(raw[disk&valid]),unregistered_outer=avg(raw[periph&valid]),
            inner110=avg(residual[rings[0]&valid]),inner175=avg(residual[rings[1]&valid]),outer400=avg(residual[rings[2]&valid]),
            upload_center=avg(same[disk]),upload_outer=avg(same[periph]),closest_upload_frame=best+1,minimum_outer_rms=float(distances[i,best])))
    with (out/'frames.csv').open('w',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    def col(key):return np.array([r[key] for r in rows])
    peak=int(np.argmax(col('center')));active=np.flatnonzero(col('center')>=5)
    assert len(active)
    summary=dict(files=files,verified_frames=N,unique_rgb=len(set(hashes)),rgb_mean_range=[min(levels),max(levels)],
        preview_nearest=top(mae),preview_nearest_crop=top(detail),duplicate_jpeg=True,nominal_video_seconds=8,
        first_and_last_center_ge_5=[int(active[0])+1,int(active[-1])+1],count_center_ge_5=len(active),
        peak=peak+1,peak_center=rows[peak]['center'],peak_outer=rows[peak]['outer'],
        nearest_upload_range=[min(col('closest_upload_frame')).item(),max(col('closest_upload_frame')).item()],
        first_frame_upload_by_rms=top(distances[0]),last_scale=rows[-1]['scale'],
        start_gray_delta_below_0_02=[i+1 for i,r in enumerate(rows[:24]) if i>0 and r['delta_gray']<.02],
        peak_delta_index=int(np.argmax(col('delta_gray')))+1,peak_delta=float(col('delta_gray').max()),
        second_half_means={k:avg(col(k)[96:]) for k in ('center','outer','inner110','inner175','outer400','upload_outer','unregistered_outer')})
    dump(out/'results.json',summary)
    print(json.dumps(summary,indent=2))
if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
