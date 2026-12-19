"""Provisional graphite research separates, parameterized over HM08 fit cage."""
from core import *
import bmesh
from mathutils.interpolate import poly_3d_calc
from mathutils import geometry
shell=material('A | graphite twill',(.025,.032,.045),.71,0,740)
edge=material('A | seams',(.014,.017,.022),.56,0,870)
flap=material('A | reinforcements',(.019,.025,.035),.63,0,650)
pants=material('A | ripstop trousers',(.021,.026,.035),.75,0,630)
thread=material('A | topstitch',(.096,.104,.117),.78)
signal=material('A | amber thread',(.85,.164,.014),.58)
boot=material('A | matte boot',(.014,.017,.022),.38,0,980)
sole=material('A | rubber',(.007,.009,.013),.67)
metal=material('A | brushed steel',(.19,.214,.23),.36,.78)
paper=material('A | security laminate',(.39,.46,.50),.38)
black=material('A | inner',(.008,.010,.014),.62)
def bevel(o,width=.001,seg=2):
    b=o.modifiers.new('Edge radius','BEVEL');b.segments=seg;b.width=width;b.harden_normals=True
    return o
def shellnorm(verts,faces):
    nor=np.zeros_like(verts)
    for f in faces:
        a,b,c=verts[f[:3]]
        d=np.cross(b-a,c-a)
        nor[f]+=d/(1.e-12+np.linalg.norm(d))
    return nor/np.maximum(1.e-12,np.linalg.norm(nor,axis=1)[:,None])
def newcloth():
    g='helper-tights';idx=inds(g);i0=idx[0]
    f=(np.array(groups[g])-i0).tolist()
    vs=v[idx].copy();nor=shellnorm(vs,f)
    pts=[]
    for j,(x,y,z) in enumerate(vs):
        a=abs(x);p=vs[j].copy()
        coat=z>.987
        extra=.010 if coat else .007
        if a<.19 and .97<z<1.28:
            extra+=.012*exp(-((z-1.09)/.124)**2)
        if z>1.42:extra=.004
        if z<.87:
            extra+=.016*exp(-((z-.22)/.175)**2)+.005*exp(-((z-.57)/.21)**2)
            extra+=.008*sin(z*86+x*25+y*19)*exp(-((z-.255)/.165)**2)
            extra+=.006*cos(z*94+x*24-y*32)*exp(-((z-.49)/.054)**2)
        if a>.31:
            extra+=.0065*sin(76*z+39*y+18*a)*exp(-((z-1.175)/.09)**2)
        if z<.85 and a<.055:extra*=max(0,(a-.027)/.028)
        p+=nor[j]*extra
        if .932<z<1.047 and a<.19:
            p[0]*=1+.042*exp(-((z-.982)/.046)**2)
        pts.append(p)
    # Feet are covered by separate work boots.
    pts=np.array(pts)
    # Refit the tight bends, retaining the surrounding seam coordinates.
    hood=collections.defaultdict(set)
    for face in f:
        for a,b in zip(face,face[1:]+face[:1]):hood[a].add(b);hood[b].add(a)
    ma=np.array([[weights[k].get(b,0.) for b in rig] for k in idx])
    X,Y,Z=vs.T
    def falloff(d):return np.clip(1.6-d,0,1)
    gate=np.maximum.reduce([falloff((abs(X)/.075)**2+((Z-.838)/.087)**2),
                           falloff(((abs(X)-.188)/.080)**2+((Z-1.266)/.111)**2),
                           .48*falloff(((abs(X)-.148)/.093)**2+((Z-.538)/.091)**2),
                           .72*falloff(((abs(X)-.338)/.098)**2+((Z-1.185)/.086)**2)])
    selected=np.flatnonzero(gate>0)
    for step in range(11):
        for values,speed in [(pts,.62),(ma,.58)]:
            av=np.array([values[sorted(hood[j])].mean(0) for j in selected])
            values[selected]+=(av-values[selected])*gate[selected,None]*speed
    # Normalized skinning after proximal diffusion.
    def mapped(j):
        row={b:w for b,w in zip(rig,ma[j]) if w>.0001};s=sum(row.values())
        return {b:w/s for b,w in row.items()}
    ff=[a for a in f if np.mean(vs[a,2])>.129]
    used=sorted(set(i for a in ff for i in a))
    table={i:j for j,i in enumerate(used)}
    o=mesh('A.01 • jacket and trousers',[pts[i] for i in used],[[table[i] for i in a] for a in ff],shell)
    o.data.materials.append(pants);o.data.materials.append(flap);o.data.materials.append(edge)
    for poly,a in zip(o.data.polygons,ff):
        x,y,z=vs[a].mean(0)
        if z<.973:poly.material_index=1
        elif z>1.45:poly.material_index=2
        
        elif abs(x)>.405 and y<-.165:poly.material_index=3
    maps=[mapped(i) for i in used]
    bind(o,maps);smooth(o,2)
    sol=o.modifiers.new('Cloth thickness','SOLIDIFY');sol.thickness=.0025;sol.offset=0
    # Bunched cloth at ankle and elbow, localized in rest coordinates.
    g=o.vertex_groups.new(name='Fabric gathering')
    for i,j in enumerate(used):
        x,y,z=vs[j];w=.92*exp(-((z-.22)/.098)**2)+.51*exp(-((z-.52)/.088)**2)
        w+=.41*exp(-((z-1.152)/.090)**2)*min(1,max(0,(abs(x)-.25)/.10))
        if w>.004:g.add([i],min(1.,w),'REPLACE')
    tex=bpy.data.textures.new('Twill • sleeve and ankle',type='CLOUDS');tex.noise_scale=.045;tex.noise_depth=1
    d=o.modifiers.new('Set creases','DISPLACE');d.texture=tex;d.strength=.021;d.vertex_group=g.name
    # Keep thickness last so the inner layer follows the folds.
    o.modifiers.move(len(o.modifiers)-1,len(o.modifiers)-2)
    return o,maps
coat,maps=newcloth()
# Surface projection, skin weights interpolated from the same four cage points.
coords=[q.co.copy() for q in coat.data.vertices];faces=[list(p.vertices) for p in coat.data.polygons]
tree=BVHTree.FromPolygons(coords,faces)
def onto(x,z,lift,mode='front'):
    if mode=='front':a,u=V((x,-.6,z)),V((0,1,0))
    elif mode=='back':a,u=V((x,.6,z)),V((0,-1,0))
    else:
        sg=1 if mode=='left' else -1
        a,u=V((sg*.62,x,z)),V((-sg,0,0))
    p,normal,i,_=tree.ray_cast(a,u)
    if p is None: raise ValueError((x,z,mode))
    ind=faces[i]; ww=poly_3d_calc([coords[q] for q in ind],p)
    row=collections.defaultdict(float)
    for w,j in zip(ww,ind):
        for b,t in maps[j].items():row[b]+=max(w,0)*t
    return p-u*lift,{k:w/sum(row.values()) for k,w in row.items()}
def panel(name,x0,x1,z0,z1,lift,mat,nx=5,nz=5,mode='front',thick=.0015,r=.0006):
    vp=[];fm=[];wt=[]
    rev=mode in ('back','right')
    for j in range(nz+1):
        for i in range(nx+1):
            x=x0+(x1-x0)*i/nx;z=z0+(z1-z0)*j/nz
            p,row=onto(x,z,lift,mode);vp.append(p);wt.append(row)
            k=len(vp)-1
            if i*j:
                f=[k-nx-2,k-nx-1,k,k-1]
                fm.append(f[::-1] if rev else f)
    o=mesh(name,vp,fm,mat);bind(o,wt);smooth(o)
    if thick:
        sol=o.modifiers.new('Gusset','SOLIDIFY');sol.thickness=thick;sol.offset=-1
        bevel(o,r)
    return o
def loft(name,rings,mat,bone=None,skinmap=False,sub=1,caps=True):
    n=len(rings[0]);faces=[];vs=[q for r in rings for q in r]
    for j in range(len(rings)-1):
        for i in range(n):
            a=n*j+i;b=n*j+(i+1)%n
            faces.append([a,b,b+n,a+n])
    if caps:faces+=[list(reversed(range(n))),list(range(len(vs)-n,len(vs)))]
    o=mesh(name,vs,faces,mat)
    if skinmap:bind(o,[maps[nearest(q)] for q in vs])
    if bone:follow(o,bone)
    smooth(o,sub)
    return o
def nearest(q):
    p,no,i,_=tree.find_nearest(V(q))
    return min(faces[i],key=lambda n:(coords[n]-p).length_squared)
def roundrect(z,cx,cy,rx,ry,p=.76,n=32):
    def power(f):return math.copysign(abs(f)**p,f)
    return [(cx+rx*power(cos(t*2*pi/n)),cy+ry*power(sin(t*2*pi/n)),z) for t in range(n)]
def trim(name,levels,mat,bone=None,smap=True,sub=1,caps=False):
    return loft(name,[roundrect(*q) for q in levels],mat,bone,smap,sub,caps)
# Standing collar, following the neck with a lower front edge.
for name,rows,mat in [
    ('A.02 • collar',[(1.403,.056,.043),(1.43,.059,.05),(1.44,.069,.068),(1.485,.074,.074),(1.489,.074,.074),(1.49,.071,.07),(1.477,.067,.066),(1.448,.067,.060)],flap),
    ('A.02 • piping',[(1.48,.0745,.0745),(1.482,.0748,.0748),(1.484,.074,.074)],edge)]:
    rings=[]
    for z,rx,ry in rows:
        ring=roundrect(z,0,-.027,rx,ry,.96,40)
        rings.append([(x,y,r+.01*(y+.027)/ry) for x,y,r in ring])
    loft(name,rings,mat,skinmap=True,sub=2,caps=False)
# Narrow ripstop hem, zipper and zipper pull.
def garment_hem():
    # Fitted edge strip. Wrap the torso only, follow the local jacket weights.
    points=[];fs=[];ws=[];n=64
    for k,(h,outward) in enumerate([(.954,.0002),(.956,.005),(.961,.006),(.977,.006),(.980,.004),(.982,-.001)]):
        for j in range(n):
            q=2*pi*j/n
            u=V((cos(q),sin(q),0));base=V((0,-.024,h))
            p,nor,i,d=tree.ray_cast(base,u)
            assert p and d<.206
            vs=faces[i];wts=poly_3d_calc([coords[j] for j in vs],p)
            w=collections.defaultdict(float)
            for f,vtx in zip(wts,vs):
                for b,val in maps[vtx].items():w[b]+=max(0,f)*val
            ws.append({b:t/sum(w.values()) for b,t in w.items()});points.append(p+u*outward)
            a=k*n+j;b=k*n+(j+1)%n
            if k:fs.append([a-n,b-n,b,a])
    o=mesh('A.03 • fitted hem',points,fs,flap);bind(o,ws);smooth(o,1)
garment_hem()
panel('A.04 • placket',-.017,.017,.966,1.468,.006,edge,4,48)
panel('A.04 • coil',-.0015,.0015,.974,1.464,.008,metal,2,50)
panel('A.04 • pull',-.0035,.0035,1.409,1.433,.008,metal,2,4)
for side in [-1,1]:
    def span(x,y):return sorted([x*side,y*side])
    def patch(n,x0,x1,z0,z1,d,m,*args):return panel(n,*span(x0,x1),z0,z1,d,m,*args)
    patch('A.04 • facing',.005,.013,.972,1.458,.008,flap,2,42)
    for h,a,b,t in [(1.2,.042,.137,.106),(1.019,.075,.144,.082)]:
        patch('A.05 • welt',a,b,h,h+t,.0045,flap,7,7)
        patch('A.05 • flap',a-.002,b+.001,h+t-.025,h+t+.001,.009,shell,7,3)
        patch('A.05 • stitch',a,b,h+t-.022,h+t-.021,.010,thread,9,1)
        patch('A.05 • tack',a+.008,a+.012,h+t-.025,h+t-.018,.011,signal,1,1)
    mode='left' if side==1 else 'right'
    for a,b,lift,m in [(.626,.760,.008,flap),(.729,.762,.015,shell),(.731,.733,.016,edge)]:
        panel('A.06 • cargo',-.056,.031,a,b,lift,m,6,6,mode,.004)
panel('A.07 • yoke',-.163,.163,1.351,1.359,.003,edge,20,1,'back')
panel('A.07 • locator',-.003,.003,1.347,1.366,.005,signal,1,3,'back')
# Simple clipped badge, no invented branding, no new in-universe text.
for x0,x1,z0,z1,d,mat in [
 (.061,.115,1.205,1.277,.014,black),(.065,.111,1.21,1.273,.016,paper),
 (.07,.106,1.22,1.224,.017,flap),(.07,.087,1.215,1.218,.017,edge),
 (.07,.106,1.262,1.268,.017,flap),(.08,.096,1.27,1.295,.019,metal),
 (.075,.101,1.229,1.259,.017,flap),(.077,.099,1.23,1.238,.018,thread),
 (.082,.094,1.237,1.254,.018,thread)]:
    panel('A.08 • access pass blockout',x0,x1,z0,z1,d,mat,3,3)
for sg,s in [(-1,'r'),(1,'l')]:
    # Variable shoe last: rounded forefoot, flat soles, padded ankle and laces.
    def shoe(q,mat,label,sub=1):
        return trim('A.09 • '+label+'.'+s,[(z,sg*x,y,rx,ry,p) for z,x,y,rx,ry,p in q],mat,'foot_'+s,False,sub,True)
    shoe([(0,.19,-.078,.053,.136,.67),(0,.19,-.078,.058,.142,.63),(.004,.19,-.078,.06,.143,.64),(.027,.19,-.078,.061,.142,.66),(.031,.19,-.078,.059,.14,.65)],sole,'sole')
    shoe([(.027,.19,-.078,.058,.14,.65),(.031,.19,-.078,.059,.141,.65),(.039,.19,-.078,.056,.14,.66),
          (.064,.19,-.075,.056,.133,.68),(.076,.19,-.067,.054,.124,.72),(.083,.19,-.043,.051,.100,.84),
          (.105,.189,-.022,.048,.078,.90),(.13,.186,-.009,.049,.064,.88),(.181,.182,-.003,.055,.060,.89),
          (.182,.182,-.003,.055,.060,.93)],boot,'work boot',2)
    for z,rx,ry,cy in [(.034,.059,.142,-.078),(.151,.055,.063,-.007),(.172,.057,.063,-.004)]:
        shoe([(z+d,.19 if z<.05 else .184,cy,rx,ry,.66 if z<.05 else .89) for d in [-.003,0,.005]],edge,'binding')
    for i in range(5):
        z=.092+i*.013;y=-.116+.045*(1-exp(-.78*i))
        shoe([(z+d,.189-.001*i,y,.031,.005,.77) for d in [-.003,0,.003]],flap,'laces')
# A narrow seam on each shoulder visually separates sleeve and yoke.
for s in [-1,1]:
    for name,x0,x1,h0,h1,d,mat in [('cut',.061,.186,1.35,1.354,.004,edge),
        ('stitch',.062,.184,1.355,1.356,.0047,thread)]:
        panel('A.10 • '+name,*sorted([s*x0,s*x1]),h0,h1,d,mat,16,1)
    mode='left' if s==1 else 'right'
    for a,b,d,mat in [(1.226,1.321,.005,flap),(1.299,1.324,.009,shell),(1.301,1.303,.010,edge)]:
        panel('A.11 • sleeve pocket',-.041,.015,a,b,d,mat,6,8,mode,.003)
