"""Apply fixed mappings to a single linear EXR; use Blender AgX once per output."""
import bpy as b, numpy as np, json
from pathlib import Path
out=Path(__file__).parent/'out'
s=b.context.scene
src=b.data.images.load(str(out/'WAI_VFX-001_Plate_v002.exr'))
w,h=src.size;assert (w,h)==(1920,1080)
buf=np.empty(h*w*4,'f');src.pixels.foreach_get(buf);img=buf.reshape(h,w,4)
# Blender buffer bottom to top. Anchor at horizon with a slight asymmetry.
y,x=np.mgrid[:h,:w].astype('f')
cx,cy=960.,530.;dx=x-cx;dy=y-cy
r=np.sqrt((dx/335.)**2+(dy/290.)**2)
q=np.clip(r,0,1);core=(1-q*q)**3
# Hard cutoff control and smooth candidate have exactly the same centre field.
# A bounded inverse mapping makes no claims about geodesics.
ux=dx*.30+dy*.10+13;uy=dy*.46-dx*.12
# A modest saddle deformation avoids a silhouette that reads as a glass sphere.
def sample(xx,yy):
    i=np.floor(xx).astype('i');j=np.floor(yy).astype('i')
    a=(xx-i)[...,None];d=(yy-j)[...,None];i1=np.minimum(i+1,w-1);j1=np.minimum(j+1,h-1)
    return (1-d)*((1-a)*img[j,i]+a*img[j,i1])+d*((1-a)*img[j1,i]+a*img[j1,i1])
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8';s.render.dither_intensity=0
def save(a,name):
    im=b.data.images.new(name,width=w,height=h,float_buffer=True,alpha=True);im.colorspace_settings.name='Linear Rec.709';im.pixels.foreach_set(np.ascontiguousarray(a,'f').ravel());im.update();im.save_render(str(out/(name+'.png')),scene=s);b.data.images.remove(im)
save(img,'control')
def metric(mx,my):
    a,b=np.gradient(mx);c,d=np.gradient(my);jac=b*c-a*d
    g=np.sqrt(np.gradient(mx-x)[0]**2+np.gradient(mx-x)[1]**2+np.gradient(my-y)[0]**2+np.gradient(my-y)[1]**2)
    return dict(max_displacement_px=float(np.hypot(mx-x,my-y).max()),min_jacobian=float(jac.min()),outer_gradient_rms=float(np.sqrt((g[(r>.78)&(r<1.05)]**2).mean())),unaffected_outside=bool(np.array_equal(mx[r>=1],x[r>=1]) and np.array_equal(my[r>=1],y[r>=1])),in_bounds=bool(mx.min()>=0 and my.min()>=0 and mx.max()<=w-1 and my.max()<=h-1))
rows=[]
for f,amp in [(48,.45),(112,1.),(192,.18)]:
    row=dict(frame=f,amplitude=amp)
    for name,weight in [('hard',np.where(r<1,1-.70*q*q,0)),('smooth',core)]:
        mx=x+amp*weight*ux;my=y+amp*weight*uy
        stats=metric(mx,my);assert stats['in_bounds']
        a=sample(mx,my);assert np.isfinite(a).all()
        assert np.array_equal(a[r>=1].astype('f'),img[r>=1])
        save(a,'%s_%03d'%(name,f));row[name]=stats
    rows.append(row)
result=dict(rows=rows,pass_geometry=all(row['smooth']['min_jacobian']>0 and row['smooth']['unaffected_outside'] and row['smooth']['outer_gradient_rms']<row['hard']['outer_gradient_rms'] for row in rows) and rows[1]['smooth']['max_displacement_px']>=10)
(out/'metrics.json').write_text(json.dumps(result,indent=2));print(result)
assert result['pass_geometry']
