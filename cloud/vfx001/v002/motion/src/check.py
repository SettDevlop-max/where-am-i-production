"""Independent projection and RGB checks. Uses decoded PNG pixels, no cached render result."""
import json,sys,hashlib,time,math
from pathlib import Path
from PIL import Image
import numpy as np
from optics import *
root=Path(__file__).resolve().parent.parent
audit=root/'audit';frames=root/'frames'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rot(f):
    t,_,a=pose(f);c,s=np.cos(a),np.sin(a);u,v=np.cos(t),np.sin(t)
    return np.array([[c,-s*u,s*v],[s,c*u,-c*v],[0,v,u]])
def project(A,x,y):
    z=D*A[2,2]-A[2,0]*x-A[2,1]*y
    return tuple((A[i,0]*x+A[i,1]*y-D*A[i,2])*D/z for i in (0,1))
def footprint(f):
    mat=rot(112).T@rot(f)
    px,py=project(mat,np.array([-962,962,-962,962]),np.array([-542,-542,542,542]))
    mx,my=project(mat.T,CX,CY)
    return float(mx+W/2),float(H/2-my),float(min(D*GUARD/2-max(abs(px)),D*GUARD*9/32-max(abs(py))))
def field():
    y,x=np.mgrid[-325:326,-375:376].astype('d')
    r=(x/RX)**2+(y/RY)**2
    band=(r>.78**2)&(r<1.05**2)
    a=.3*x+.1*y+13;b=.46*y-.12*x
    sm=np.maximum(0,1-r)**3;hd=np.where(r<1,1-.7*r,0.)
    mag=np.hypot(a,b);gain=(sm*mag).max()/(hd*mag).max()
    def calc(w):
        uy,ux=np.gradient(w*a);vy,vx=np.gradient(w*b)
        rms=np.sqrt((uy**2+ux**2+vy**2+vx**2)[band].mean())
        t=ux+vy;j=ux*vy-uy*vx
        return rms,t,j
    h,ht,hj=calc(hd*gain);g,t,j=calc(sm)
    unit=(sm*mag).max()
    assert abs((hd*gain*mag).max()-unit)<1e-8
    # Min over the entire strength interval on every sampled ray, using quadratic extrema.
    v=np.clip(-t/(2*np.maximum(j,1e-12)),0,GAIN)
    det=np.minimum(1+GAIN*t+GAIN**2*j,1+v*t+v*v*j)
    amp=np.array([strength(f) for f in range(1,193)])
    guard=min(footprint(f)[2] for f in np.arange(.75,192.26,.25))
    max_deflected=max(np.abs(CX+x+GAIN*sm*a).max()/(D*GUARD/2),np.abs(CY+y+GAIN*sm*b).max()/(D*GUARD*9/32))
    ab=[]
    for f in ANCHORS:
        z=strength(f)
        ab.append(dict(frame=f,amplitude=z,max_px=unit*z,matched_hard_rms=h*z,smooth_rms=g*z,
          min_det=float((1+z*t+z*z*j).min()),hard_min=float((1+z*ht+z*z*hj).min())))
    metrics=dict(anchors=ab,hard_gain=gain,boundary_drop_pct=100*(1-g/h),min_det_interval=det.min(),
      max_step_px=np.abs(np.diff(amp)).max()*unit,max_second_diff_px=np.abs(np.diff(amp,2)).max()*unit,
      min_guard_in_reference_px=guard,field_extent_ratio=max_deflected)
    assert guard>3 and max_deflected<1 and np.isfinite(det).all() and det.min()>.2
    assert ab[1]['max_px']>=25 and 0<ab[0]['max_px']<ab[1]['max_px'] and ab[2]['max_px']==0
    assert metrics['boundary_drop_pct']>=80 and metrics['max_step_px']<=2 and metrics['max_second_diff_px']<=.10
    return metrics
def pair(f,prev):
    xc,yc,margin=footprint(f)
    png=[frames/('%s_%04d.png'%(k,f)) for k in ('Control','Effect')]
    images=[np.array(Image.open(p)) for p in png]
    assert all(i.shape==(H,W,3) and i.dtype==np.uint8 for i in images)
    c,e=images
    d=e.astype('i2')-c;inside=d[145:805,615:1485]
    yy,xx=np.nonzero(np.any(d!=0,axis=2))
    outside=int(np.sum(((xx+.5-xc)/(RX+6))**2+((yy+.5-yc)/(RY+6))**2>1))
    x,y=round(xc),round(yc)
    j,i=np.ogrid[-72:73,-72:73];disk=i*i+j*j<=72**2
    def spot(im):
        cut=im[y-72:y+73,x-72:x+73][disk].astype('f4')
        return int((cut[:,0]*.299+cut[:,1]*.587+cut[:,2]*.114<36).sum())
    luma=float(d.mean(axis=(0,1))@np.array([.2126,.7152,.0722]))
    delta=float(np.abs(inside-prev).mean()) if prev is not None else None
    row=dict(frame=f,x=xc,y=yc,amplitude=strength(f),ctrl_spot=spot(c),fx_spot=spot(e),
      diff_pixels=len(xx),outside=outside,luma_difference=luma,area_mae=float(np.abs(inside).mean()),
      transition_mae=delta,control_rgb=hashlib.sha256(c).hexdigest(),effect_rgb=hashlib.sha256(e).hexdigest())
    ok=outside==0 and abs(luma)<1 and row['fx_spot']<23 and (delta is None or delta<2)
    if f in (1,192):ok &= len(xx)==0
    if f in (48,112):ok &= len(xx)>0
    row['pass']=bool(ok)
    return row,inside.copy(),{p.name:sha(p) for p in png}
if __name__=='__main__':
    seq=sys.argv[-1]=='full'
    status=field();print(json.dumps(status),flush=True)
    inputs={};rows=[];p=None;last=-1
    for f in (range(1,193) if seq else TEST):
        row,p,h=pair(f,p if f==last+1 else None);last=f;inputs.update(h);rows.append(row)
        if not row['pass'] or f in ANCHORS:print({k:v for k,v in row.items() if 'rgb' not in k},flush=True)
    assert len(set(i['control_rgb'] for i in rows))==len(rows)==len(set(i['effect_rgb'] for i in rows))
    ok=all(i['pass'] for i in rows)
    data=dict(field=status,rows=rows,input_png=inputs,result='PASS' if ok else 'FAIL')
    dest=audit/('full.json' if seq else 'anchor_metrics.json')
    dest.write_text(json.dumps(data,indent=2))
    assert ok
    print('PASS',len(rows))
