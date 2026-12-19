"""First-pass eye inserts, brows, paired temple contacts, swept silver groom."""
from core import *
import random
from mathutils import noise
rng=random.Random(2148)
def tint_mat(name,base,r):
    m=material(name,base,r);vertexcolor(m);return m
eyes=tint_mat('Iris | blue grey',(.14,.24,.31),.24)
eyes.node_tree.nodes.get('Principled BSDF').inputs['Coat Weight'].default_value=.33
brow=material('Brow | espresso',(.042,.022,.015),.67)
lash=material('Lid | dark brown',(.058,.023,.013),.53)
steel=material('Interface | titanium',(.115,.143,.158),.27,.82)
glass=material('Interface | oxide',(.016,.021,.029),.24,.45)
pale=material('Interface | pin',(.36,.46,.5),.23,.85)
hair=[material('Groom | '+k,r,.54,.12) for k,r in [
    ('graphite',(.062,.068,.079)),('shadow',(.121,.133,.151)),('ash',(.223,.234,.252)),('silver',(.355,.367,.38)),('light',(.59,.59,.602))]]
headtree=BVHTree.FromPolygons(v[:N].tolist(),body)
def shell(x,z):
    hit=headtree.ray_cast((x,-.25,z),(0,1,0))
    return hit[:2]
def dot(name,p,r,mat,sy=1):
    verts=[];fs=[]
    for j in range(9):
        t=pi*(j+.01)/8.02
        for i in range(12):
            a=i*pi/6
            verts.append(V(p)+r*V((cos(a)*sin(t),sy*sin(a)*sin(t),cos(t))))
            if j:
                k=12*j+i;l=12*j+(i+1)%12
                fs.append([k-12,k,l,l-12])
    return follow(smooth(mesh(name,verts,fs,mat,details),1))
def paths(label,rows,mats,bevel=0.0002,res=0):
    cu=bpy.data.curves.new(label,'CURVE');cu.dimensions='3D'
    cu.bevel_resolution=res;cu.bevel_depth=bevel;cu.resolution_u=1
    for mat in mats:cu.materials.append(mat)
    for pts,mi,width in rows:
        s=cu.splines.new('POLY');s.points.add(len(pts)-1);s.material_index=mi
        s.points.foreach_set('co',np.array([(*p,1) for p in pts],dtype=np.float32).ravel())
        if isinstance(width,list):s.points.foreach_set('radius',np.asarray(width,dtype=np.float32))
        else:s.points.foreach_set('radius',np.full(len(pts),width,dtype=np.float32))
    return follow(obj(label,cu,details))
def eye(sg):
    center=V(joint(('l' if sg>0 else 'r')+'-eye'))
    center.y-=.00062; center.z-=.00157
    radius=.01465
    vs=[];fs=[];cs=[]
    rings=62;length=100
    for j in range(rings+1):
        theta=.0001+.60*(j/36)**1.10 if j<=36 else .6001+(pi-.6002)*(j-36)/(rings-36)
        r=sin(theta)*radius
        for i in range(length):
            a=2*pi*i/length
            p=V((r*cos(a),-radius*cos(theta),r*sin(a)))
            iris=(theta<.44)
            if iris:
                p.y-=.00063*max(0,1-(r/.0065)**2)
                fac=1+.17*sin(25*a+r*1000)+.20*cos(45*a-r*750)+rng.uniform(-.16,.16)
                col=np.array([.024,.059,.095])*fac*(1-.23*sin(a))
                if r<.00265:col=np.array([.003,.005,.006])
                elif r<.0030:col=np.array([.143,.149,.121])*fac
                elif r>.00550:col*=.25
            else:
                col=np.array([.285,.265,.244])*max(.48,1-.5*(r/.015)**2)
            vs.append(center+p);cs.append(col)
            if j:
                k=j*length+i;l=j*length+(i+1)%length
                fs.append((k-length,k,l,l-length))
    o=mesh('Eye.'+('L' if sg>0 else 'R'),vs,fs,eyes,details)
    colors(o.data,cs);follow(smooth(o))
def features(sg):
    eye(sg)
    chain=[];points=[]
    for x,z,r in [(.056,1.634,.00155),(.058,1.647,.00125)]:
        p,n=shell(sg*x,z);pt=p+n*.0006
        dot('Temple | flush back',pt,r*1.14,glass)
        dot('Temple | contact',pt+n*.0005,r,steel)
        dot('Temple | inset',pt+n*r*.96,r*.38,pale)
        points.append((x,z))
    points.append((.061,1.656))
    for a,b in zip(points,points[1:]):
        for t in np.linspace(0,1,10):
            x,z=np.array(a)*(1-t)+np.array(b)*t;p,n=shell(sg*x,z)
            chain.append(p+n*.00041)
    paths('Temple | filament',[(chain,0,1)],[steel],.0002,1)
    brows=[]
    def arch(t):
        return .009+.044*t,1.613+.006*sin(t*pi*.89)-.001*t-.003*max(0,(t-.73)/.27)
    for j in range(490):
        u=rng.random()*.96+rng.gauss(0,.021);h=max(-1.35,min(1.35,rng.gauss(0,.62)))
        pts=[]
        for t in (0,.25,.5,.75,1.):
            a=u+(.041+.062*u)*t
            x,z=arch(a);z+=.0035*(1-a**2)*h+.0017*(t-.55)*(1.3-2*a)
            p,n=shell(sg*x,z);pts.append(p+n*(.00028+.00051*sin(pi*t)))
        brows.append((pts,0 if j%7 else 1,[.52,1,.9,.63,.12]))
    paths('Brow | hair strokes',brows,[brow,hair[0]],.00014)
for side in (-1,1):features(side)

# Follow the canthus and lid margin using the source cage. Each lash has a tapered tip.
for s in (1,-1):
    rows=[]
    for ids,top in [([63,60,57,54,1,0,6,9,12],True),([72,53,50,47,44,41,36,33,12],False)]:
        vs=np.array([v[i]*[-s,1,1] for i in ids])
        for j in range(1,71):
            u=j/72
            p=V(tuple(np.interp(u,np.linspace(0,1,len(vs)),vs[:,d]) for d in range(3)))
            p.y-=.00042
            l=rng.uniform(.0023,.0045)*sin(u*pi)**.55*(1 if top else .55)
            delta=V((s*l*.52,-l*.81,l*(.46 if top else -.79)))
            rows.append(([p,p+delta*.48-V((0,.00023,.00013)),p+delta],0,[1,.63,.08]))
    paths('Lashes',rows,[lash],.000128)
# Scalp parameterization. Unit head projected onto surface. Short sides, swept crown.
C=V((0,-.041,1.612))
def unit(t,h):return V((sin(t)*cos(h),-cos(t)*cos(h),sin(h)))
def hairline(t):
    a=abs(t)
    return float(np.interp(a,[0,.18,.40,.64,.84,.99,1.065,1.17,1.22,1.28,1.43,1.72,1.94,2.04,2.25,2.54,pi],
                            [.54,.558,.594,.55,.42,.23,.23,.16,.012,-.064,.082,.086,.013,-.27,-.48,-.57,-.57]))+.012*cos(13*t+.3)
def scalp(u,lift,extra=0):
    ray=V((u.x*.074,u.y*.098,u.z*.097))
    p,n,idx,d=headtree.ray_cast(C,ray.normalized(),.24)
    if p is None:raise RuntimeError('hair projection')
    # Direct the clumps away from the angular scalp along a smooth normal.
    k=V((u.x*1.22,u.y,u.z)).normalized()
    fringe=max(0,min(1,(u.z-.23)*2.3))*max(0,min(1,(-u.y+.48)*1.56))
    volume=.0026+.006*max(u.z,0)**2+.0063*fringe
    volume-=.0041*fringe*exp(-((u.x-.43-.09*u.y)/.057)**2)
    volume+=.00082*fringe*sin(32*u.x+18*u.z+4*u.y)
    return p+k*(volume*lift+extra)
def coif():
    vs=[];fs=[];nx=100;ny=26
    for j in range(ny+1):
        r=j/ny
        for i in range(nx):
            t=(i/nx-.5)*2*pi;h0=hairline(t);u=unit(t,h0*(1-r)+(pi*.5-.004)*r)
            vs.append(scalp(u,.84 if j else .13,-.0007 if not j else 0))
            if j:
                a=(j-1)*nx+i;b=(j-1)*nx+(i+1)%nx
                fs.append([a,b,b+nx,a+nx])
    fs.append(list(range(ny*nx,(ny+1)*nx)))
    cap=mesh('Groom | scalp',vs,fs,hair[0],details)
    follow(smooth(cap,1))
    rows=[]
    for j in range(1360):
        t=rng.uniform(-pi,pi)
        a=hairline(t);h=a+(pi/2-a)*rng.random()**1.35
        if j<285:
            t=rng.uniform(-1.20,1.20);h=hairline(t)+rng.random()**2*.11
        if 285<=j<580:
            t=rng.uniform(-1.65,1.65);h=hairline(t)+rng.random()*.64
        top=max(0,min(1,(h-.12)/.54))
        seed=rng.random();length=(.32+top*.69)*(.80+.40*seed)
        sign=1 if unit(t,h).x>.43+.09*unit(t,h).y else -1
        tint=rng.uniform(-1.12,1.18)
        steps=13
        guide=unit(t,h);cpts=[]
        for k in range(steps):
            u=k/(steps-1)
            bulk=top*(1-u*.54)*max(0,min(1,-guide.y+1))
            delta=V((sign*(1.49-.96*u)*bulk+.12*sin(5*u+t*7),1.10+.14*top,-.75+bulk*1.33+.18*sin(5*u+seed)))
            delta-=guide*delta.dot(guide)
            amt=(.0004+.0027*top)*(1+seed)*sin(pi*u)
            cpts.append(scalp(guide,.56+.52*sin(u*pi*.83),amt))
            guide=(guide+delta.normalized()*(length/steps)).normalized()
        for strand in range(5):
            r=rng.random();off=V((rng.gauss(0,.0013),rng.gauss(0,.001),rng.gauss(0,.0015)))
            mi=max(0,min(4,int(round(1.55+top*.9+tint+rng.gauss(0,.94)))))
            pts=[];widths=[]
            for k,p in enumerate(cpts):
                u=k/(steps-1);pts.append(p+off*(1-.57*u)+V((.00041*sin(10*u+7*r),0,0)))
                widths.append((.46+.67*r)*max(.035,1-u**3))
            rows.append((pts,mi,widths))
    paths('Groom | silver sweep',rows,hair,.000229)
coif()
