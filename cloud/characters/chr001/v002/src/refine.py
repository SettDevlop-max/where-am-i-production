"""Sculpt study v002 on the locked FK source. Arguments after -- are output directory only."""
import bpy, sys, hashlib, random, json
from pathlib import Path
from math import tanh,sin,cos,pi,exp,sqrt
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.noise import noise
import numpy as np
source=Path(bpy.data.filepath)
assert hashlib.sha256(source.read_bytes()).hexdigest()=='2310571b7a2f18b8eec36f28abc1e9f40efb65b9c6bcea0c7e13ac102245fad5'
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
out.mkdir(parents=True,exist_ok=True)
dest=out/'WAI_CHR-001_Leon_Face_v002.blend'
assert not dest.exists()
s=bpy.context.scene
s.frame_set(1)
O=bpy.data.objects
human=O['Leon.Body']
mesh=human.data
rng=random.Random(30103)
def gate(x):
    t=max(0,min(x,1))
    return t*t*(3-2*t)
def G(x):return exp(-x*x)
# Millimetre-space deformation, front-weighted so ears, temples and nape stay attached.
def sculpt(p):
    x,y,z=[t*1000 for t in p]
    a=abs(x);sg=1 if x>0 else -1
    f=gate((z-1471)/18)*gate((1628-z)/12)*gate((-y-29)/53)
    if not f:return p
    def patch(cx,cz,w,h):return G((a-cx)/w)*G((z-cz)/h)
    j=gate((a-13)/40)*gate((1583-z)/45)
    dx=-sg*(j*(3.3+4.4*G((z-1504)/19))+3.1*patch(28,1498,17,15))
    dx+=sg*(1.0*patch(52,1579,13,11)-1.7*patch(54,1555,16,15))
    dy=2.65*patch(47,1549,13,16)-2.3*patch(43,1579,16,10)
    dy-=1.95*patch(13,1506,18,12)
    dy+=.82*patch(0,1521,17,4)+1.0*patch(27,1518,7,10)
    dz=(2.5*G((z-1488)/13)+4.1*j*G((z-1501)/16))*gate((-y-55)/40)
    # Philtrum, lips, labiomental fold and nasolabial transition.
    lip=G((a/24)**4)*gate((-y-128)/10)
    dz-=.38*(z-1536)*G((z-1536)/8.7)*lip
    dz+=1.23*patch(21,1535,7,6)-.6*patch(0,1537,3.7,5)
    dy+=1.65*patch(0,1541,16,5)*lip-2.5*patch(0,1532,19,5)*lip
    dz-=.59*tanh((z-1535.45)/1.34)*lip*G((z-1535.45)/5.9)
    dy+=.83*G((a-(17+.45*(1557-z)))/3.4)*G((z-1548)/16)
    dy-=.85*patch(0,1578,7,20)
    dx+=sg*(.92*patch(11,1562,6,6)-.54*patch(6,1586,4,12))
    # Outer canthus slightly lifted, softly hooded upper margin, shaped lower lid.
    eyelid=.49*gate((-y-114)/15)
    dz+=eyelid*(1.03*patch(41,1602,7,6)+.58*patch(32,1598,8,3)-.40*patch(27,1607,9,3.1))
    dy+=eyelid*(-.46*patch(30,1607,13,2.2)+.70*patch(30,1610,14,1.65))
    dy-=1.85*patch(24,1616,18,5)+1.04*patch(29,1594,12,3.0)
    dy+=.85*G((z-1590.5-0.012*(a-30)**2)/2.7)*G((a-30)/15)
    return V((x+dx*f,y+dy*f,z+dz*f))*.001
def tone(x,y,z):
    a=abs(x)
    def spot(cx,cz,w,h):return G((a-cx)/w)*G((z-cz)/h)
    k=gate((-y-45)/46)
    rgb=np.array([.313,.162,.104])
    rgb+=np.array([.048,-.012,-.010])*(spot(44,1578,22,16)+.71*spot(3,1567,16,10)+spot(80,1583,10,29))
    rgb+=np.array([.021,.017,.011])*spot(25,1638,41,21)
    rgb*=1-k*(.20*spot(27,1600,22,16)+.51*spot(28,1608,18,6)+.12*spot(10,1612,8,13))
    rgb*=1-k*(.24*spot(30,1598,15,2.0)+.20*spot(29,1590,14,2.5))
    rgb*=1-k*.21*G((a-(17+.45*(1557-z)))/3.1)*G((z-1547)/14)
    rgb*=1-k*(.14*spot(47,1548,15,18)+.23*spot(2,1521,14,3.3))
    shadow=gate((1564+.33*max(a-34,0)-z)/29)*gate((a-15)/24)+.86*spot(0,1505,35,23)+.62*spot(3,1549,19,6)
    rgb+=(np.array([.165,.115,.092])-rgb)*min(.73,shadow*.65)*gate((-y-36)/38)
    if y<-132:
        lip=gate((24-a)/7)*gate((7.8-abs(z-1536))/3.5)
        rgb+=(np.array([.265,.087,.068])-rgb)*lip
        if abs(z-1536)<7 and y>-142 and a<18:rgb*=.44
        if 1557<z<1570 and 4<a<12 and -155<y<-146:rgb*=.42
    return rgb
tint=mesh.color_attributes['Tint'].data
for p in mesh.vertices:
    if p.co.z<1.47:continue
    x,y,z=[t*1000 for t in p.co]
    p.co=sculpt(p.co)
    f=gate((z-1470)/20)
    tint[p.index].color=(*(f*tone(x,y,z)+(1-f)*np.array(tint[p.index].color[:3])),1)
mesh.update()
# Lock procedural colour and pores to rest positions for the pose sweep.
skin=human.data.materials[0]
nodes=skin.node_tree.nodes;link=skin.node_tree.links.new
p=nodes.get('Principled BSDF')
rest=mesh.attributes.new('Dermis_rest','FLOAT_VECTOR','POINT')
rest.data.foreach_set('vector',np.array([v.co[:] for v in mesh.vertices],np.float32).ravel())
attr=nodes.new('ShaderNodeAttribute');attr.attribute_name='Dermis_rest';attr.location=(-1420,220)
for t in list(nodes):
    if t.type=='TEX_NOISE':
        link(attr.outputs['Vector'],t.inputs['Vector'])
        if t.inputs['Scale'].default_value<1000:t.inputs['Scale'].default_value=174
    if t.type=='BUMP':
        t.inputs['Strength'].default_value=.42;t.inputs['Distance'].default_value=.00023
    if t.type=='AMBIENT_OCCLUSION':t.inputs['Distance'].default_value=.009
p.inputs['Subsurface Weight'].default_value=.23
p.inputs['Subsurface Scale'].default_value=.00125
p.inputs['Roughness'].default_value=.436
p.inputs['Specular IOR Level'].default_value=.36
p.location=(730,280);nodes.get('Material Output').location=(1040,280)
tex=nodes.new('ShaderNodeTexNoise');tex.location=(-760,-350)
tex.inputs['Scale'].default_value=80;tex.inputs['Detail'].default_value=4
link(attr.outputs['Vector'],tex.inputs['Vector'])
r=nodes.new('ShaderNodeMapRange');r.location=(-300,-330)
for i,n in enumerate((.25,.77,.32,.59),1):r.inputs[i].default_value=n
link(tex.outputs[0],r.inputs[0]);link(r.outputs[0],p.inputs['Roughness'])
# Subtle interrupted forehead lines in rest space. Analytical contour with shallow displacement.
def node(kind,x,y):
    n=nodes.new(kind);n.location=(x,y);return n
def op(kind,a,b,x,y):
    t=node('ShaderNodeMath',x,y);t.operation=kind
    for ix,v in enumerate([a,b]):
        if isinstance(v,(float,int)):t.inputs[ix].default_value=v
        else:link(v,t.inputs[ix])
    return t.outputs[0]
mask=mesh.attributes.new('Forehead','FLOAT','POINT')
for pt in mesh.vertices:
    x,y,z=pt.co
    mask.data[pt.index].value=gate((-y-.102)/.022)*G((z-1.640)/.013)**2*G((x/.044)**2)
w=node('ShaderNodeAttribute',-1460,-920);w.attribute_name='Forehead'
sep=node('ShaderNodeSeparateXYZ',-1520,-560);link(attr.outputs['Vector'],sep.inputs[0])
wave=op('MULTIPLY',sep.outputs['Z'],672,-1280,-560)
wave=op('ADD',wave,op('MULTIPLY',tex.outputs[0],1.76,-1030,-770),-820,-670)
wave=op('SINE',wave,0,-620,-680)
wave=op('MAXIMUM',wave,0,-420,-680)
wave=op('POWER',wave,12,-220,-680)
wave=op('MULTIPLY',wave,w.outputs['Fac'],0,-660)
bump=node('ShaderNodeBump',330,-260);bump.invert=True
link(p.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
link(wave,bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal'])
bump.inputs['Distance'].default_value=.00016;bump.inputs['Strength'].default_value=.58
# Move existing guide hairs, retaining their bone attachments and all eye geometry.
for o in O:
    if o.name.startswith('Eye.'):
        for c in o.data.color_attributes['Tint'].data:
            r,g,b=c.color[:3]
            if r>b and r>.16:c.color=(r*.76,g*.78,b*.8,1)
            elif b>r*2 and b>.04:c.color=(r*1.38,g*1.12,b*1.19,1)
    if o.name.startswith('Lashes'):
        for spline in o.data.splines:
            for v in spline.points:
                v.co=(*sculpt(V(v.co[:3])),1);v.radius*=.80
    if o.name.startswith('Brow'):
        for spline in o.data.splines:
            jitter=rng.gauss(0,.00051)
            for v in spline.points:
                q=V(v.co[:3])
                q.z+=jitter-.0028*G((abs(q.x)-.033)/.018)
                q=sculpt(q);q.y-=.0006
                v.co=(*q,1);v.radius*=.82
def groom(q):
    x,y,z=q
    a=gate((z-1.623)/.055)
    d=gate((-y-.045)/.065)*gate((z-1.62)/.033)
    u=noise(q*52,noise_basis='PERLIN_ORIGINAL')
    return V((x-.005*a+.003*a*u,y+.003*d*u,z-.0038*a+.0031*d*u+.0045*d*G((x-.008)/.021)))
cap=O['Groom | scalp']
skull=BVHTree.FromPolygons([v.co[:] for v in mesh.vertices],[p.vertices[:] for p in mesh.polygons])
C=V((0,-.041,1.612))
def cover(q,amount):
    u=(q-C).normalized()
    hit=skull.ray_cast(C,u,.2)[0]
    if hit is not None and (hit-q).dot(u)+amount>0:
        q=hit+amount*u
    return q
for v in cap.data.vertices:
    v.co=cover(groom(v.co),.00155 if v.index>=100 else -.00060)
cap.data.update()
sweep=O['Groom | silver sweep']
for j,row in enumerate(sweep.data.splines):
    amp=rng.uniform(.00026,.0024);phase=rng.random()*6.28
    if rng.random()<.23:row.material_index=max(0,row.material_index-1)
    for k,v in enumerate(row.points):
        q=groom(V(v.co[:3]));u=k/(len(row.points)-1)
        q+=V((sin(phase+5*u),.6*cos(6*u+phase),sin(5*u+phase+1.1)))*amp*(.38+.8*u)
        q=cover(q,.0021+.00053*sin(phase+6*u))
        v.co=(*q,1);v.radius*=.76
# Transition hairs connect the dark hairline to the swept guide clumps.
sp=sweep.data.splines
for j in range(2550):
    parent=sp[rng.randrange(285*5)]
    base=V(parent.points[0].co[:3])
    if base.z<1.617:continue
    axis=(base-C).normalized()
    clump=rng.gauss(0,.0012)
    row=sp.new('POLY');row.points.add(10)
    row.material_index=rng.choice([0,0,1,1,2,2,2,3,4])
    root=cover(base-axis*.016,-.0003)
    spread=V((clump,-.0012,rng.uniform(-.006,.001)))
    for k,pt in enumerate(row.points):
        u=k/10
        a=V(parent.points[k].co[:3])
        q=a.lerp(root+spread,(1-u)**8)
        q.x+=clump*sin(u*3)
        pt.co=(*q,1);pt.radius=.38*(1-u**2)+.03
for mat in sweep.data.materials:
    b=mat.node_tree.nodes['Principled BSDF']
    b.inputs['Metallic'].default_value=.0;b.inputs['Roughness'].default_value=.49
    b.inputs['Specular IOR Level'].default_value=.24
    b.inputs['Base Color'].default_value=(*(c*.66 for c in mat.diffuse_color[:3]),1)
# Fine stubble on subdivided skin, with short tapered shafts and randomized coverage.
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
tree=BVHTree.FromObject(human,dg)
cu=bpy.data.curves.new('Shave','CURVE')
cu.dimensions='3D';cu.bevel_depth=.000046;cu.bevel_resolution=0
cu.materials.append(bpy.data.materials['Brow | espresso'])
shave=bpy.data.objects.new('Shave',cu);sweep.users_collection[0].objects.link(shave)
shave.parent=sweep.parent;shave.parent_type='BONE';shave.parent_bone='head'
shave.matrix_parent_inverse=sweep.matrix_parent_inverse.copy();shave.matrix_basis=sweep.matrix_basis.copy()
for i in range(19100):
    x=rng.uniform(-.061,.061);z=rng.uniform(1.484,1.574)
    a=abs(x)
    if z>1.554+.38*max(0,a-.028)+rng.gauss(0,.002):continue
    if abs(z-1.536)<.013-.004*(a/.025)**2 and a<.027:continue
    if a<.008 and z>1.542 or z<1.523 and a<.024 and z>1.516 and rng.random()<.76:continue
    q,n,_,_=tree.ray_cast((x,-.236,z),(0,1,0),.17)
    if q is None or q.y>-.075 or n.y>-.12:continue
    delta=V((rng.gauss(.18*x/.05,.23),0,rng.uniform(-1.05,-.3)))+n*.72
    row=cu.splines.new('POLY');row.points.add(1)
    row.points[0].co=(*(q-n*.00008),1);row.points[0].radius=rng.uniform(.59,1.08)
    row.points[1].co=(*(q+delta*rng.uniform(.00014,.00050)),1);row.points[1].radius=.22
s['Study']='CHR-001.3 v002 | F013 identity study | visual approval pending'
s.frame_set(13);s.camera=O['Study | portrait'];s.cycles.samples=16
bpy.data.texts.new('Review v002').write('Facial sculpt on v001. Preserve FK, topology and working jacket A. F013 portrait. No face rig or owner approval.')
print('Tapered stubble',len(cu.splines))
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
