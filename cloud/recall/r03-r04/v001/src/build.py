"""WHERE AM I? | Z02 / RD02. Build only. Run inside Blender 4.3.2."""
import bpy, sys, math, hashlib, random
from pathlib import Path
from math import sin,cos,pi,radians as rad
from mathutils import Vector, Euler
args=sys.argv[sys.argv.index('--')+1:]
donor, output=map(lambda f:Path(f).resolve(),args)
assert bpy.app.version[:3]==(4,3,2) and not output.exists()
assert hashlib.sha256(donor.read_bytes()).hexdigest()=='1ce171949c47d27cbea0c29f7eb46906bb84c7499d292d3caaf04ee04b82162c'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='RECALL  /  Z02 • RD02  /  blocking v001'
s.unit_settings.system='METRIC'
s.unit_settings.scale_length=1
s.frame_start=1
s.frame_end=192
r=s.render
r.engine='CYCLES'
r.fps=24
r.resolution_x,r.resolution_y,r.resolution_percentage=1920,1080,100
r.image_settings.file_format='PNG'
r.image_settings.color_depth='16'
r.image_settings.color_mode='RGB'
r.image_settings.compression=28
r.filepath='//plates/RECALL_'
r.use_motion_blur=True
r.motion_blur_shutter=.5
r.threads_mode='FIXED'
r.threads=9
c=s.cycles
c.device='CPU'
c.samples=40
c.use_denoising=False
c.use_adaptive_sampling=True
c.adaptive_threshold=.055
c.adaptive_min_samples=8
c.max_bounces=5
c.diffuse_bounces=3
c.glossy_bounces=3
c.transparent_max_bounces=8
c.sample_clamp_indirect=3.5
c.seed=2185
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=-.35
world=s.world=bpy.data.worlds.new('Coastal sky • north fill')
world.use_nodes=True
bg=world.node_tree.nodes.get("Background")
bg.inputs[0].default_value=(.59,.75,1,1)
bg.inputs[1].default_value=2.65
rng=random.Random(2185)
def group(label,hidden=False):
    global col
    col=bpy.data.collections.new(label)
    col.hide_render=hidden
    s.collection.children.link(col)
def add(name,data,p,rot=(0,0,0)):
    ob=bpy.data.objects.new(name,data)
    col.objects.link(ob)
    ob.location=p
    if hasattr(rot,'w'):ob.rotation_euler=rot.to_euler()
    else:ob.rotation_euler=rot
    return ob
with bpy.data.libraries.load(str(donor),link=False) as (a,b):
    b.materials=sorted(x for x in a.materials if x[0].isdigit())
working=[]
for original in b.materials:
    name=original.name
    m=original.copy()
    bpy.data.materials.remove(original)
    m.name=name
    working.append(m)
white,enamel,al,steel,slate,gun,gasket,black,bronze,amber,floor,smoke,cool,warm,ink,cab=working
def material(label,color,rough=.5,metal=0,emit=0):
    m=bpy.data.materials.new(label)
    m.use_nodes=True
    m.diffuse_color=(*color,1)
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs[0].default_value=m.diffuse_color
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    if emit:
        p.inputs['Emission Color'].default_value=m.diffuse_color
        p.inputs['Emission Strength'].default_value=emit
        m.cycles.emission_sampling='NONE'
    return m
def mineral(name,base,lo,hi,rough,scale,dist):
    m=material(name,base,rough,.09)
    n=m.node_tree.nodes
    link=m.node_tree.links.new
    p=n.get("Principled BSDF")
    coord=n.new('ShaderNodeTexCoord')
    coord.location=(-900,0)
    for k,(freq,port) in enumerate([(scale,'Base Color'),(170,'Normal'),(3.6,'Roughness')]):
        noise=n.new('ShaderNodeTexNoise')
        noise.location=(-670,250-350*k)
        noise.inputs['Scale'].default_value=freq
        noise.inputs['Detail'].default_value=4
        link(coord.outputs['Object'],noise.inputs[0])
        if k==1:
            t=n.new('ShaderNodeBump')
            t.inputs['Strength'].default_value=.32
            t.inputs['Distance'].default_value=dist
            link(noise.outputs[0],t.inputs['Height'])
        elif k==0:
            t=n.new('ShaderNodeValToRGB')
            for e,v,u in zip(t.color_ramp.elements,[lo,hi],[.26,.74]):
                e.position=u
                e.color=(*(a*v for a in base),1)
            link(noise.outputs[0],t.inputs[0])
        else:
            t=n.new('ShaderNodeMapRange')
            t.inputs[3].default_value=rough-.115
            t.inputs[4].default_value=rough+.115
            link(noise.outputs[0],t.inputs[0])
        t.location=(-410,250-k*350)
        link(t.outputs[0],p.inputs[port])
    return m
stone=mineral('17 | Board-cast limestone composite',(.405,.401,.375),.73,1.17,.61,2.6,.0012)
tile=mineral('18 | Honed basalt • silica seal',(.163,.187,.19),.71,1.23,.245,4.5,.00042)
counter=mineral('19 | Sintered worktop',(.42,.46,.455),.79,1.14,.34,82,.00034)
cream=material('20 | Print stock',(.73,.69,.62))
lamp=material('21 | Opal 3900K proxy',(1,.802,.59),.27,.04,7.5)
day=material('22 | Diffuser 5000K proxy',(.82,.91,1),.22,.01,6.5)
textlit=material('23 | White display',(.70,.86,.92),.38,.05,1.9)
screen=material('24 | Instrument LCD',(.007,.022,.033),.23,.15,.65)
signal=material('25 | Graph line',(.23,.61,.78),.35,.2,1.55)
grid=material('26 | Graticule',(.04,.113,.14),.47,.25,.42)
skywall=material('27 | Opposite elevation',(.42,.51,.565),.57,.15,.55)
glass=bpy.data.materials.new('28 | Thin AR vision panels')
glass.use_nodes=True
n=glass.node_tree.nodes
link=glass.node_tree.links.new
trans=n.new('ShaderNodeBsdfTransparent')
trans.inputs[0].default_value=(.91,.956,.965,1)
g=n.get("Principled BSDF")
g.inputs['Metallic'].default_value=1
g.inputs['Roughness'].default_value=.085
f=n.new('ShaderNodeFresnel')
f.inputs[0].default_value=1.44
mix=n.new('ShaderNodeMixShader')
for a,bp in zip([f,trans,g],mix.inputs):link(a.outputs[0],bp)
link(mix.outputs[0],n.get('Material Output').inputs[0])
for t in [cool,warm]: t.cycles.emission_sampling='NONE'
shapes={}
def mesh(key,label,verts,faces,mat):
    me=bpy.data.meshes.new(label)
    me.from_pydata(verts,[],faces)
    me.update()
    me.materials.append(mat)
    shapes[key]=me
    return me
def finish(ob,bev):
    if bev:
        b=ob.modifiers.new('Edge radius','BEVEL')
        b.width=bev
        b.segments=3 if bev>.006 else 2
        b.harden_normals=True
    return ob
def box(name,p,d,mat,bev=0,rot=(0,0,0)):
    key=('box',tuple(d),mat.name)
    if key not in shapes:
        pts=[(i*d[0]/2,j*d[1]/2,k*d[2]/2) for k in [-1,1] for j in [-1,1] for i in [-1,1]]
        mesh(key,name,pts,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)],mat)
    return finish(add(name,shapes[key],p,rot),bev)
def cyl(name,p,rr,h,mat,bev=0,rot=(0,0,0),count=32):
    key=('cyl',rr,h,mat.name,count)
    if key not in shapes:
        verts=[(rr*cos(i*2*pi/count),rr*sin(i*2*pi/count),z) for z in [-h/2,h/2] for i in range(count)]
        faces=[tuple(reversed(range(count))),tuple(range(count,count*2))]
        for i in range(count):
            j=(i+1)%count
            faces.append((i,j,j+count,i+count))
        me=mesh(key,name,verts,faces,mat)
        for poly in list(me.polygons)[2:]:poly.use_smooth=True
    return finish(add(name,shapes[key],p,rot),bev)
def rod(name,a,b,rr,mat,N=16):
    u,v=Vector(a),Vector(b)
    return cyl(name,(u+v)/2,rr,(u-v).length,mat,0,(v-u).to_track_quat('Z','Y'),N)
def line(name,pts,rr,mat):
    cr=bpy.data.curves.new(name,'CURVE')
    cr.dimensions='3D'
    cr.bevel_depth=rr
    cr.bevel_resolution=1
    cr.use_fill_caps=True
    sp=cr.splines.new('POLY')
    sp.points.add(len(pts)-1)
    for q,v in zip(sp.points,pts):q.co=(*v,1)
    cr.materials.append(mat)
    return add(name,cr,(0,0,0))
def label(txt,p,size,mat=ink,ang=0,align='CENTER',bold=False):
    cr=bpy.data.curves.new('Type • '+txt,'FONT')
    cr.body=txt
    cr.size=size
    cr.align_x=align
    cr.align_y='CENTER'
    cr.extrude=min(.0015,size*.01)
    cr.space_character=1.09 if not bold else 1.02
    cr.materials.append(mat)
    return add('Legend | '+txt,cr,p,(pi/2,0,ang))
def light(name,p,target,dim,power,rgb):
    d=bpy.data.lights.new(name,'AREA')
    d.shape='RECTANGLE'
    d.size,d.size_y=dim
    d.energy=power
    d.color=rgb
    d.spread=rad(145)
    ob=add(name,d,p,(Vector(target)-Vector(p)).to_track_quat('-Z','Y'))
    ob.visible_glossy=False
    return ob
NEUT=(.88,.94,1)
HOT=(1,.785,.57)
X=(pi/2,0,0)
Y=(0,pi/2,0)
group('01   |   Z02   •   shared floor + threshold')
box('Subfloor',(0,-1,-.115),(15,24,.13),black)
for i in range(-4,5):
    for j in range(-6 if abs(i)<2 else 0,5):
        x,y=i*1.62,(j+.5)*2
        box('Walking surface',(x,y,-.025),(1.617,1.997,.05),tile,.002)
for sign in (-1,1):
    x=sign*1.51
    box('Guidance inlay',(x,-6,.0004),(.024,12,.0008),bronze)
    for j in range(6):
        y=-1-2*j
        box('Return air grille',(sign*2.21,y,.001),(.34,1.99,.002),gasket)
        for k in range(11):
            box('Grille fin',(sign*(2.054+.03*k),y,.003),(.014,1.99,.003),al)
for y in [-.13,0,.13]:
    box('Flush transition',(0,y,.001),(2.54,.052,.002),steel,.0006)
group('02   |   R03   •   research passage')
box('Soffit void',(0,-6,3.93),(5.35,12,.23),gun)
box('Service substrate',(2.64,-6,1.9),(.15,12,3.8),gasket)
for side in [-1,1]:
    box('Edge trim',(side*2.457,-6,-.033),(.08,12,.065),gun,.002)
box('Back of stage',(0,-12,1.9),(5.4,.1,3.8),slate)
def window(x,ystart,count,step,h):
    length=step*count
    yc=ystart+length/2
    box('Insulated plinth',(x,yc,.24),(.31,length,.48),stone,.018)
    box('Sill cap',(x+.02,yc,.49),(.4,length,.05),al,.009)
    box('Grazing glass',(x-.085,yc,(h+.5)/2),(.009,length,h-.5),glass)
    for j in range(count+1):
        y=ystart+step*j
        box('Glazing mullion',(x,y,h/2),(.24,.085,h),gun,.012)
        box('Snap cap',(x+.123,y,h/2),(.023,.054,h),al,.005)
        for z in [.77,h-.76]:
            box('Hinge plate',(x+.135,y,z),(.035,.088,.15),steel,.007)
    for z in [.54,h-.87,h-.1]:box('Sash',(x,yc,z),(.21,length,.06),gun,.008)
window(-2.57,-12,8,1.5,3.8)
for j in range(8):
    y=-.75-1.5*j
    for z,h in [(.44,.6),(1.75,2),(3.2,.84)]:
        box('Demountable shell',(2.53,y,z),(.11,1.488,h),stone if j%3!=1 else enamel,.01)
    box('Kick rail',(2.46,y,.071),(.12,1.49,.138),gun,.005)
    box('Recessed wall wash',(2.40,y,.145),(.026,1.405,.025),lamp,.003)
    for sign in (-1,1):
        box('Perimeter cassette',(1.65*sign,y,3.55),(1.63,1.48,.12),slate,.014)
        box('Acoustic baffle',(1.23*sign,y,3.48),(.49,1.45,.035),black,.005)
        for k in range(7):box('Acoustic rib',((1.03+.067*k)*sign,y,3.448),(.026,1.445,.053),gun,.003)
        box('Extrusion',(1.84*sign,y,3.462),(.135,1.47,.074),gun,.012)
        box('LED diffuser',(1.84*sign,y,3.42),(.066,1.436,.017),day,.004)
    box('Overhead service tray',(0,y,3.675),(1.72,.055,.088),al,.006)
for x,rr,mat in [(-.57,.127,al),(-.28,.082,gun),(0,.172,steel),(.39,.094,bronze),(.63,.102,al)]:
    cyl('Return main',(x,-6,3.48),rr,12,mat,.006,X)
    for j in range(7):cyl('Union',(x,-1-1.5*j,3.48),rr+.023,.122,gun,.005,X)
for j in range(4):
    y=-1.65-3*j
    for sign in (-1,1):
        x=sign*2.34
        box('Structural pier',(x,y,1.74),(.27,.29,3.48),gun,.024)
        box('Service cover',(x-sign*.144,y,1.56),(.055,.246,2.79),al,.013)
        box('Column shoe',(x,y,.14),(.335,.327,.28),slate,.02)
        box('Mitred bracket',(sign*2.124,y,3.121),(.242,.302,.842),gun,.018,(0,sign*pi/4,0))
        box('Arris',(sign*2.115,y-.157,3.114),(.071,.023,.74),al,.006,(0,sign*pi/4,0))
        for z in [.42,2.64]:
            cyl('Pin',(x,y-.152,z),.023,.015,steel,.003,X,8)
    box('Tie beam',(0,y,3.388),(4.61,.3,.24),gun,.02)
    box('Practical housing',(0,y,3.239),(1.75,.263,.09),al,.018)
    box('Ceiling source',(0,y,3.185),(1.66,.195,.028),day,.009)
    light('Passage practical',(0,y,3.16),(0,y,0),(1.65,.2),80,NEUT)
for y in [-3.23,-9.23]:
    box('Utility hatch',(2.39,y,1.33),(.164,1.97,2.66),gun,.022)
    for t in (-1,1):
        yy=y+t*.445
        box('Isolated service leaf',(2.285,yy,1.27),(.06,.876,2.5),slate,.012)
        box('Inner seal',(2.25,yy,1.56),(.041,.59,.69),black,.045)
        box('Inspection port',(2.22,yy,1.56),(.039,.527,.627),smoke,.038)
        box('Flush grip',(2.236,y+t*.105,1.005),(.04,.065,.29),steel,.012)
    label('SERVICE',(2.286,y,2.58),.10,ink,-pi/2)
    box('Hatch luminaire',(2.26,y,2.76),(.18,1.1,.038),lamp,.005)
    light('Task wash',(2.107,y,2.69),(2.33,y,1.38),(.12,1.03),18,HOT)
for y in [-6.45]:
    label('Z 02',(2.46,y,1.92),.38,gun,-pi/2)
    label('RESEARCH',(2.46,y,1.64),.115,gun,-pi/2)
group('03   |   R03 → R04   •   staff portal, parked')
for sign in (-1,1):
    box('Pocket wall',(sign*4.29,0,1.34),(5.82,.52,2.68),stone,.012)
    box('Pocket lining',(sign*2.04,-.319,1.345),(1.405,.154,2.69),gun,.016)
    box('Parked leaf',(sign*1.958,-.43,1.286),(1.336,.09,2.57),slate,.016)
    box('Seal datum '+str(sign),(sign*1.27,-.43,1.275),(.04,.113,2.55),gasket,.005)
    box('Frame',(sign*1.35,-.008,1.322),(.15,.66,2.644),al,.012)
    box('Return',(sign*1.46,-.519,1.29),(.074,.117,2.58),steel,.008)
    box('Access cover',(sign*1.995,-.497,1.28),(.922,.075,2.54),gun,.009)
    box('View strip',(sign*1.91,-.542,1.72),(.569,.018,.77),smoke,.027)
    for k in range(6):box('Leaf slot',(sign*1.94,-.538,.23+k*.041),(.533,.011,.017),black,.003)
    box('Mark',(sign*1.437,-.585,1.07),(.018,.005,.55),amber)
box('Portal partition',(0,0,4.065),(14.6,.55,2.77),stone)
box('Clear soffit',(0,-.005,2.615),(2.69,.902,.13),gun,.008)
box('Transom',(0,-.417,2.951),(4.96,.31,.705),al,.022)
box('Room sign',(0,-.59,2.934),(4.43,.051,.55),gun,.014)
label('RD02',( -1.652,-.62,2.953),.253,textlit)
box('Divider',(-1.11,-.622,2.953),(.023,.015,.34),amber)
label('Spacetime Stabilization',(.472,-.62,2.959),.208,textlit)
box('Lintel strip',(0,-.43,2.561),(2.23,.12,.022),lamp)
light('Portal wash',(0,-.417,2.528),(0,-.6,0),(2.24,.136),44,HOT)
group('04   |   R04   •   laboratory envelope')
box('Lab roof',(0,5,5.47),(14.54,10.3,.27),slate)
box('East wall',(7.285,5,2.7),(.2,10,5.4),stone)
window(-7.15,0,5,2,5.4)
box('Back wall substrate',(-3,10.09,2.73),(8.52,.16,5.46),gasket)
for i in range(6):
    x=.545-1.415*i
    for j in range(3):
        z=.9+1.8*j
        box('Precast bay',(x,9.94,z),(1.406,.14,1.79),stone,.009)
        for sign in [-1,1]:
            for tz in [-.682,.682]:
                cyl('Cast tie',(x+sign*.526,9.865,z+tz),.022,.013,slate,.002,X,16)
for i in range(5):
    box('Rear mullion',(1.25+i*1.49,9.944,2.7),(.103,.25,5.4),gun,.012)
for z in [.38,2.923,4.76]:
    box('Rear transom',(4.23,9.95,z),(6,.21,.095),al,.009)
box('Rear view',(4.23,10.014,2.693),(5.94,.013,5.386),glass)
box('Kick wall',(4.23,9.93,.22),(6,.22,.44),slate)
for k in [-1,1]:
    box('Signage bracket',(-2.36+k*.083,9.764,2.788),(.083,.08,.475),bronze,.007,(0,.39,0))
label('R E C A L L',(-.71,9.75,2.798),.56,gun,bold=True)
label('SPACETIME  STABILIZATION',(-1.078,9.748,2.32),.147,gun)
for y in [1.4,4.8,8.25]:
    box('Lab girder',(0,y,5.107),(14.4,.35,.424),gun,.025)
    for sign in (-1,1):box('Girder seat',(6.912*sign,y,2.46),(.36,.39,4.92),stone,.018)
for x in [-4.7,-3.96,-.42,0,.42,4.34]:
    cyl('Insulated feed',(x,5,4.73),.159,9.7,al,.005,X)
    for y in [1,3,5,7,9]:cyl('Harness',(x,y,4.73),.18,.105,gun,.004,X)
for x in [-3.87,2.745]:
    for y in [2.14,5.42,8.6]:
        for h in [-1,1]:cyl('Pendant cable',(x+h*1.46,y,4.21),.012,2.22,gun,0,count=10)
        box('Track light',(x,y,3.144),(3.34,.282,.151),gun,.033)
        box('Lens',(x,y,3.06),(3.22,.246,.022),lamp,.008)
        box('Brushed edge',(x,y-.14,3.135),(3.23,.008,.034),al,.003)
        light('Bench practical',(x,y,3.03),(x,y,.1),(3.2,.25),136,HOT)
# Source geometry for daylight and broken reflection through the facade
group('05   |   Campus   •   light and backdrop')
for j in range(14):
    x=-20+3.3*j
    h=rng.uniform(3.2,11)
    y=rng.uniform(33,49)
    box('Distant mass',(x,y,h-10),(3.1,3,20),skywall,.087)
    for k in range(5):
        box('Shadow course',(x,y-1.52,h-.75-k*2.1),(3.08,.055,.715),slate)
        box('Sun blade',(x,y-1.74,h-.48-k*2.1),(3.26,.54,.1),skywall)
for j in range(10):
    y=-17+4.1*j
    box('Link pier',(-22,y,-2.6),(1.1,1.1,10.3),skywall)
for z in [-2.12,2.41]:
    box('Link soffit',(-22,0,z),(3.6,46,.46),skywall)
for j in range(21):
    box('Parapet post',(-20.38,-19+2*j,-1.34),(.06,.062,1.33),al)
box('Parapet',(-20.38,1,-.695),(.074,41,.07),steel)
box('Apron',(0,0,-8.16),(150,130,.305),skywall)
sun=bpy.data.lights.new('West sun • study','SUN')
sun.energy=6.15
sun.angle=rad(3.5)
sun.color=(1,.819,.631)
add('Sun / late working day',sun,(-10,-5,7),Vector((1,.46,-.65)).to_track_quat('-Z','Y'))
for j in range(3):
    y=-2.02-j*4
    light('Window sky R03',(-2.96,y,2.27),(1,y,1),(3.88,2.86),268,(.72,.835,1))
for y in [2.64,7.54]:
    light('Window sky R04',(-7.69,y,2.96),(1,y,.62),(4.59,4.57),840,(.77,.861,1))
light('Northeast bounce',(4.26,10.56,2.97),(2,5,1),(5.8,4.9),756,(.76,.852,1))
group('06   |   R04   •   metrology / mechanical reference')
cx,cy=2.06,7.065
def stack(z,rr,h,mat,bev=.005):
    return cyl('Metrology column',(cx,cy,z),rr,h,mat,bev,count=80)
for z,rr,h,m in [(.095,1.026,.19,gun),(.235,.975,.113,al),(.454,.846,.33,cab),(.684,.928,.132,al),(.788,.871,.075,steel),(.847,.84,.03,bronze),(1.796,.48,1.9,gun),(2.788,.916,.162,steel),(2.916,.98,.107,gun),(3.116,.79,.302,enamel),(3.335,.833,.138,gun),(3.468,.56,.135,steel),(3.803,.318,.56,slate),(4.52,.165,.942,steel)]:
    stack(z,rr,h,m)
for j in range(18):
    a=2*pi*j/18
    x,y=cx+.793*cos(a),cy+.793*sin(a)
    cyl('Stud',(x,y,.892),.041,.074,steel,.004,count=6)
    if j%3==1:
        cyl('Tie rod',(x,y,1.792),.043,1.942,steel,.004)
        for z in [1.002,2.594]:cyl('Ferrule',(x,y,z),.08,.175,gun,.007)
    x,y=cx+.648*cos(a),cy+.648*sin(a)
    cyl('Shield pipe',(x,y,1.791),.037,1.84,bronze if j%3 else al,.003)
for j in range(26):
    z=.936+j*.062
    stack(z,.56,.023,al if j%6 else bronze,.003)
for z in [1.014,1.39,2.26,2.578]:
    stack(z,.69,.042,steel)
for z in [1.204,2.418]:stack(z,.602,.034,day)
for j in range(3):
    x=cx-.57+.13*j
    line('Test conduit',[(x,cy,3.396),(x,cy,3.74),(x-.08,cy,3.82),(x-1.12,cy,3.82),(x-1.22,cy,3.92),(x-1.22,cy,4.77)],.034,al if j else bronze)
label('M   /   02',(cx,cy-.798,3.106),.116,gun)
def banks(x,y,num):
    for j in range(num):
        a=x+j*.818
        box('Rack enclosure',(a,y,1.01),(.804,.785,2.02),cab,.029)
        box('Rack fascia',(a,y-.402,1.045),(.71,.028,1.856),gun,.012)
        for k in range(10):
            z=.298+k*.165
            box('Rack slot',(a,y-.449,z),(.644,.077,.148),slate,.006)
            for v in [-1,0,1]:box('Cooling vent',(a-.092,y-.491,z+v*.026),(.32,.008,.015),black)
            box('ID',(a+.192,y-.495,z),(.126,.004,.023),amber if k%4==1 else ink)
        box('Bus',(a,y,2.147),(.64,.475,.26),gun,.014)
        cyl('Cable bundle',(a,y,3.6),.076,2.7,black)
banks(-5.8,9.32,4)
banks(4.52,8.81,3)
group('07   |   R04   •   workstations + instruments')
def display(x,y,z,scale,idx):
    def plate(name,a,b,w,h,ma,dep=.001):
        box(name,(x+a*scale,y-dep*scale,z+b*scale),(scale*w,.0012*scale,scale*h),ma)
    box('Display chassis',(x,y+.029,z),(1.074*scale,.052,.648*scale),gun,.018)
    plate('Active surface',0,0,1.033,.591,screen)
    box('Stand',(x,y+.068,(z+.906)/2),(.083,.047,z-.906),al,.008)
    box('Foot',(x,y+.069,.919),(.342,.232,.028),gun,.009)
    label('RD02   /   BENCH   '+str(idx),(x-.475*scale,y-.008,z+.249*scale),.032*scale,textlit,align='LEFT')
    for i in range(7):
        plate('Rule',-.157,i*.06-.184,.615,.0024,grid,.003)
        plate('Row',.323,i*.058-.188,.271,.003,grid,.003)
        plate('Reference',.253,i*.058-.164,.129,.006,ink,.004)
        plate('Value',.407,i*.058-.164,rng.uniform(.025,.092),.009,signal if i!=3 else amber,.004)
    for i in range(11):plate('Grid',i*.061-.461,-.004,.0017,.378,grid,.003)
    for k in range(2):
        pts=[]
        for i in range(81):
            t=i/80
            v=.13*sin(21*t+idx)*sin(t*pi)**2 if k==0 else .065*cos(t*12+.24*idx)
            pts.append((x+(-.458+.604*t)*scale,y-.007,z+scale*v))
        line('Offline trace',pts,.00262*scale,signal if not k else amber)
    for k in range(19):plate('Tick',-.456+.047*k,-.237,.029,.014 if k%3 else .025,grid if k>idx else signal,.004)
def chair(x,y):
    for i in range(5):
        a=i*2*pi/5
        px,py=x+.295*cos(a),y+.295*sin(a)
        rod('Spider',(x,y,.178),(px,py,.076),.022,gun)
        cyl('Castor',(px,py,.043),.043,.041,gasket,.007,Y,16)
    cyl('Lift',(x,y,.281),.041,.361,steel)
    box('Upholstery',(x,y,.493),(.511,.486,.117),gun,.055)
    box('Bracket',(x,y-.215,.705),(.094,.05,.49),al,.018)
    box('Backrest',(x,y-.24,.867),(.492,.114,.53),cab,.052,(.119,0,0))
    for i in range(5):box('Lumbar slat',(x,y-.296-.006*i,.79+i*.052),(.39,.022,.025),gun,.006)
def bench(x,y,idx):
    box('Bench • shadow reveal',(x,y,.827),(2.688,1.042,.086),gun,.012)
    box('Stone top',(x,y,.886),(2.77,1.11,.052),counter,.014)
    box('Lip',(x,y-.552,.844),(2.693,.019,.026),steel,.003)
    for sign in [-1,1]:
        xx=x+sign*1.25
        for side in [-1,1]:
            yy=y+side*.4
            box('Leg',(xx,yy,.437),(.079,.092,.793),al,.008)
            cyl('Leveler',(xx,yy,.027),.077,.054,gasket,.005)
        box('Foot rail',(xx,y,.17),(.083,.88,.07),gun,.005)
    xx=x+.787
    box('Mobile pedestal',(xx,y,.419),(.703,.91,.728),cab,.02)
    for k in range(4):
        z=.159+k*.175
        box('Drawer',(xx,y-.472,z),(.674,.045,.165),enamel,.009)
        box('Pull',(xx,y-.508,z+.041),(.366,.036,.035),gun,.006)
    box('Patch panel',(x-.3,y-.514,.763),(.718,.052,.086),al,.004)
    for k in range(6):
        cyl('Jack',(x-.54+.072*k,y-.544,.763),.021,.013,black,.002,X,12)
    display(x-.4,y+.134,1.378,.95,idx)
    display(x+.524,y+.193,1.296,.725,idx+1)
    box('Keyboard',(x-.44,y-.268,.929),(.473,.188,.033),gun,.006)
    for k in range(5):
        box('Key row',(x-.44,y-.328+.031*k,.948),(.433,.022,.009),slate,.002)
    for k in range(3):
        box('Notes',(x+.331,y-.275,.915+k*.003),(.335,.228,.002),cream,0,(0,0,rng.uniform(-.25,.25)))
    cyl('Sample jar',(x+1.026,y-.144,1.029),.075,.234,al,.005)
    cyl('Cap',(x+1.026,y-.144,1.153),.077,.023,gun,.004)
    for j in range(4):
        cyl('Tool',(x-1.066+.05*j,y+.314,1.067),.018,.311,steel,.002)
    box('Holder',(x-.99,y+.314,.985),(.259,.136,.145),cab,.006)
    for side in [-1,1]:
        line('Loom',[(x+side*.38,y+.164,1.29),(x+side*.34,y+.285,1.076),(x+side*.26,y+.323,.925),(x,y+.569,.924),(x,y+.59,.68)],.009,black)
    chair(x-.43,y-.927)
for j,(a,b) in enumerate([(-2.45,5.41),(2.53,4.69),(-5.47,5.41),(5.44,4.69),(-2.74,8.4)]):
    bench(a,b,2*j+1)
for a,b in [(-2.92,2.54),(3.21,2.24)]:
    box('Service cart',(a,b,.471),(1.54,.861,.79),cab,.037)
    box('Cart top',(a,b,.905),(1.62,.895,.087),al,.014)
    box('Instrument',(a,b,1.128),(.816,.553,.354),enamel,.015)
    box('Readout',(a,b-.281,1.141),(.541,.018,.197),screen,.004)
    for k in range(8):
        cyl('Button',(a-.212+.056*k,b-.298,1.132),.018,.022,amber if k==0 else steel,0,X,16)
    for v in [-1,1]:
        for w in [-1,1]:cyl('Wheel',(a+v*.648,b+w*.324,.08),.08,.051,black,.006,Y)
group('08   |   HYB-001   •   8 s track / 36 mm')
cd=bpy.data.cameras.new('Tracking • 30mm')
cd.sensor_fit='HORIZONTAL'
cd.sensor_width=36
cd.lens=30
cd.clip_start=.035
cd.clip_end=160
cd.dof.use_dof=False
cam=s.camera=add('CAM | R03 to R04',cd,(0,0,0))
group('09   |   CHR-001    •   guide ONLY / no beauty',True)
proxy=material('29 | Wardrobe envelope • A',(.036,.043,.055),.51)
sil=material('30 | Scale marker',(.32,.341,.35))
root=add('Leon | pelvis',None,(0,0,0))
root.empty_display_type='PLAIN_AXES'
root.empty_display_size=.16
root['standing_height_m']=1.71
root['reference']='CHR-001 | 9e16fbf79fae | uniform A | unapproved fit'
root['use']='blocking only • no performance or identity claim'
def part(name,parent,p,d,ma,radius):
    ob=box(name,p,d,ma,radius)
    ob.parent=parent
    ob.display_type='WIRE'
    return ob
part('Pelvic block',root,(0,0,.011),(.315,.222,.19),proxy,.074)
part('Jacket',root,(0,0,.289),(.369,.242,.488),proxy,.089)
part('Shoulders',root,(0,0,.448),(.437,.223,.169),proxy,.067)
part('Collar',root,(0,0,.536),(.132,.145,.132),proxy,.038)
hd=part('Head',root,(0,0,.675),(.169,.203,.23),sil,.069)
part('Eye bar',hd,(0,.099,.009),(.109,.024,.022),amber,.009)
part('ID tab',root,(-.098,.125,.374),(.052,.012,.079),ink,.004)
arms=[]; legs=[]
for i in (-1,1):
    arm=add('Shoulder '+str(i),None,(i*.212,0,.458))
    arm.parent=root
    arm.empty_display_size=.051
    part('Upper sleeve',arm,(0,0,-.147),(.101,.124,.294),proxy,.047)
    part('Lower sleeve',arm,(0,.038,-.428),(.084,.086,.28),proxy,.039).rotation_euler.x=.24
    part('Hand',arm,(0,.09,-.629),(.066,.086,.156),sil,.028)
    arms.append(arm)
    foot=part('Sole '+str(i),None,(0,0,0),(.104,.256,.087),gasket,.025)
    thigh=part('Upper leg',None,(0,0,0),(.134,.151,.449),proxy,.062)
    shin=part('Lower leg',None,(0,0,0),(.104,.116,.421),proxy,.045)
    legs.append((foot,thigh,shin))
def key(o,f):
    o.keyframe_insert('location',frame=f)
    o.keyframe_insert('rotation_euler',frame=f)
def ease(t):
    a=max(0,min(1,t))
    return a*a*(3-2*a)
def fit(o,a,b,f):
    o.location=(a+b)*.5
    o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler('XYZ',o.rotation_euler)
    key(o,f)
# 14 half cycles, last step gathers, followed by a staged turn. No animation render.
for f in range(1,193):
    t=(f-1)/191
    u=min((f-1)/12,14)
    yaw=-rad(114)*ease((f-165)/27)
    dy=.65*u-.325*max(u-13,0)**2
    turn=ease((f-157)/35)
    y=-3.7+dy
    pos=Vector((.178+.018*sin(pi*u),y,.92-(.022*cos(u*pi)**2)*(1-turn)))
    root.location=pos
    root.rotation_euler.z=yaw
    key(root,f)
    hd.rotation_euler.z=-rad(38)*ease((f-154)/33)
    key(hd,f)
    for k,(foot,thigh,shin) in enumerate(legs):
        side=2*k-1
        arms[k].rotation_euler.x=side*rad(23)*cos(pi*u)*(1-turn)
        key(arms[k],f)
        start=int((u-k)//2)*2+k
        v=min(1,u-start)
        fore=(start-.5+2*ease(v))*.65
        if start==13:fore=(12.5+ease(v))*.65
        if start>=14:fore=13.5*.65
        # Step-turn, separated support phases with progressive foot yaw.
        a=ease((f-169-6*k)/6)
        b=ease((f-181-6*k)/5)
        angle=-rad([45,65][k])*a-rad([63,43][k])*b
        off=Vector((side*.137,.037,0))
        mid=Euler((0,0,-rad([45,65][k]))).to_matrix()@Vector((side*.178,0,0))
        target=Euler((0,0,-rad(108))).to_matrix()@Vector((side*.167,.012,0))
        cur=off+(mid-off)*a+(target-mid)*b
        foot.location=(.178+cur.x,-3.7+fore+cur.y,.0435+.094*sin(v*pi)**2+.058*(sin(a*pi)**2+sin(b*pi)**2))
        foot.rotation_euler.z=angle
        key(foot,f)
        hip=pos+root.rotation_euler.to_matrix()@Vector((side*.092,0,0))
        ankle=foot.location+foot.rotation_euler.to_matrix()@Vector((0,-.039,.037))
        lower=ankle-hip
        forward=root.rotation_euler.to_matrix()@Vector((0,1,0))
        forward=(forward-forward.project(lower)).normalized()
        knee=(hip+ankle)*.5+forward*math.sqrt(max(.0001,.447**2-lower.length_squared*.25))
        fit(thigh,hip,knee,f);fit(shin,knee,ankle,f)
    travel=min((f-1)/12,14)
    # Integrated ease-out from the twelfth stride.
    yc=-7.89+.65*travel-.65*max(travel-12,0)**2/4
    yc+=.72*ease((f-125)/67)
    xc=-.61+.44*ease(t*2)-.49*ease((t-.55)/.45)
    cam.location=(xc,yc,1.451+.068*ease(t))
    aim=Vector((.035+.198*ease(t),y+.24,1.106+.052*ease(t)))
    cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
    cd.dof.focus_distance=(pos-cam.location).length
    cd.dof.keyframe_insert('focus_distance',frame=f)
    key(cam,f)
for a in bpy.data.actions:
    for curve in a.fcurves:
        for point in curve.keyframe_points:point.interpolation='LINEAR'
for f,m in [(1,'R03 / tracking'),(69,'Threshold / actor'),(96,'R03 → R04'),(148,'R04 / arrival'),(169,'Turn'),(192,'R04 / hold')]:
    s.timeline_markers.new(m,frame=f)
s.frame_set(1)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_extras=False
        area.spaces.active.overlay.show_floor=False
s['scope']='Technical set / staff route only. No G1 G2 G3. No final approval.'
s['axis']='X right / Y forward / Z up. Origin under clear opening.'
s['shutter']='180 deg • 1/48s'
s['renders']='Only F001 F096 F192 allowed for v001'
bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
print('BUILT',len(s.objects),len(bpy.data.materials),len(bpy.data.actions))
