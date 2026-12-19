"""Scene, articulated body and FK range probes for Leon."""
import bpy, sys, math, random, time, json
from math import sin,cos,sqrt,exp,pi,atan2,radians
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit import *
from checkmesh import inspect,require,new_base
V=Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1.
scene.render.fps=24
scene.frame_start=1
scene.frame_end=25
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=12
scene.cycles.max_bounces=4
scene.cycles.use_denoising=True
scene.cycles.use_adaptive_sampling=True
scene.cycles.adaptive_threshold=.04
scene.cycles.seed=2185
scene.render.resolution_x=1920
scene.render.resolution_y=1080
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.render.film_transparent=False
scene.render.filepath='//review.png'
bpy.context.preferences.filepaths.save_version=0
def col(name,parent=scene.collection):
    c=bpy.data.collections.new(name);parent.children.link(c)
    return c
actor=col('CHR-001 | Dr. Leon Vale • v001')
anatomy=col('01 | Anatomy + FK',actor)
details=col('02 | Face + hair • provisional',actor)
garment=col('03 | Uniform A • fitting',actor)
studio=col('04 | Studio • removable')
def obj(name,data,c):
    o=bpy.data.objects.new(name,data);c.objects.link(o);return o
def material(name,rgb,rough=.55,metal=0,texture=0):
    m=bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes=True
    m.diffuse_color=(*rgb,1);n=m.node_tree.nodes;link=m.node_tree.links.new
    p=n.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*rgb,1)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    if texture:
        tc=n.new('ShaderNodeTexCoord');tc.location=(-900,60)
        noise=n.new('ShaderNodeTexNoise');noise.location=(-640,60)
        noise.inputs['Scale'].default_value=texture
        noise.inputs['Detail'].default_value=2.0
        link(tc.outputs['Object'],noise.inputs['Vector'])
        bump=n.new('ShaderNodeBump');bump.location=(-340,30)
        bump.inputs['Strength'].default_value=.29
        bump.inputs['Distance'].default_value=.00032
        link(noise.outputs['Fac'],bump.inputs['Height']);link(bump.outputs['Normal'],p.inputs['Normal'])
        if texture<1100:
            mix=n.new('ShaderNodeMixRGB');mix.location=(-350,390);mix.blend_type='MIX'
            mix.inputs[1].default_value=(*(k*.40 for k in rgb),1)
            mix.inputs[2].default_value=(*(k*1.6 for k in rgb),1)
            link(noise.outputs['Fac'],mix.inputs[0]);link(mix.outputs[0],p.inputs['Base Color'])
    return m
def vertexcolor(m,name='Tint'):
    n=m.node_tree.nodes;p=n.get('Principled BSDF');c=n.new('ShaderNodeVertexColor')
    c.layer_name=name;c.location=(-330,410)
    m.node_tree.links.new(c.outputs['Color'],p.inputs['Base Color'])
def colors(m,arr):
    a=m.color_attributes.new(name='Tint',type='FLOAT_COLOR',domain='POINT')
    a.data.foreach_set('color',np.array([(*r,1.) for r in arr],dtype=np.float32).ravel())
def smooth(o,sub=0):
    for p in o.data.polygons:p.use_smooth=True
    if sub:
        a=o.modifiers.new('Surface • Catmull-Clark','SUBSURF')
        a.levels=min(1,sub);a.render_levels=sub
    return o
def mesh(name,verts,faces,mat,c=garment):
    m=bpy.data.meshes.new(name)
    m.from_pydata([tuple(x) for x in verts],[],faces);m.update()
    if mat:m.materials.append(mat)
    return obj(name,m,c)
arm=bpy.data.armatures.new('Leon | FK + root')
ctrl=obj('Leon.FK',arm,anatomy)
arm.display_type='OCTAHEDRAL'
ctrl.show_in_front=True
ctrl['usage']='FK probe. 1 rest / 13 relaxed / 25 reach. Separate hands collection. Keep production copies untouched.'
bpy.context.view_layer.objects.active=ctrl;ctrl.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for name,d in rig.items():
    b=arm.edit_bones.new(name)
    if name=='Root':
        b.head=(0,0,0);b.tail=(0,-.15,0);b.use_deform=False
    else:
        b.head=V(joint(d['head']['cube_name'][6:]))
        b.tail=V(joint(d['tail']['cube_name'][6:]))
        b.roll=d['roll']
for name,d in rig.items():
    if d['parent']:
        b=arm.edit_bones[name];b.parent=arm.edit_bones[d['parent']]
        b.use_connect=(b.head-b.parent.tail).length<.00001
bpy.ops.object.mode_set(mode='OBJECT')
for group,test in [('Central',lambda b:b.name[-2:] not in ('_l','_r')),('Limbs',lambda b:b.name[-2:] in ('_l','_r') and b.name.count('_')==1),('Digits',lambda b:b.name[-2:] in ('_l','_r') and b.name.count('_')>1)]:
    bc=arm.collections.new(group)
    for b in arm.bones:
        if test(b):bc.assign(b)
for b in arm.bones:
    b.color.palette='THEME04' if b.name.endswith('_l') else ('THEME03' if b.name.endswith('_r') else 'THEME09')
def bind(o,maps):
    o.parent=ctrl
    dg={}
    for i,row in enumerate(maps):
        assert row and abs(sum(row.values())-1)<1e-5
        for k,w in row.items():
            assert k in rig and w>=0
            if k not in dg:dg[k]=o.vertex_groups.new(name=k)
            dg[k].add([i],float(w),'REPLACE')
    a=o.modifiers.new('Leon • normalized DQ','ARMATURE');a.object=ctrl
    a.use_deform_preserve_volume=True
    return o
def follow(o,name='head'):
    bpy.context.view_layer.update()
    mat=o.matrix_world.copy()
    o.parent=ctrl;o.parent_type='BONE';o.parent_bone=name
    bpy.context.view_layer.update()
    o.matrix_world=mat
    return o
skin=material('Skin | muted warm clay',(.40,.225,.15),.52,0,1350)
vertexcolor(skin)
m=new_base(v,N,body,bodyuv)
stats=inspect(m);require(stats)
assert abs(stats['height_m']-1.71)<.0001 and abs(stats['floor_m'])<.0001
human=obj('Leon.Body',m,anatomy)
m.materials.append(skin)
human['height_m']=1.71; human['source']='HM08 CC0 + character fit v001 • see origin.json'
human['notes']='Disable Wardrobe coverage mask to inspect underlying cage in Edit Mode. Metric height excludes hair and soles.'
bind(human,[weights[i] for i in range(N)])
def tint(x,y,z):
    a=abs(x)
    base=np.array([.343,.173,.103])
    if z<1.48:return base
    def spot(h,w,c):return exp(-((z-h)/w)**2-((a-c[0])/c[1])**2)
    if y<-.09:
        base+=np.array([.035,-.018,-.01])*(spot(1.582,.020,(.045,.019))+.55*spot(1.565,.011,(0,.018)))
        base*=1-.46*spot(1.604,.017,(.03,.023))
        shadow=min(1,max(0,(1.568-z)/.04))*min(1,max(0,(a-.011)/.025))+spot(1.516,.027,(0,.038))
        base+=(np.array([.157,.108,.088])-base)*min(.83,shadow*.70)
        if y<-.141 and 1.525<z<1.545 and a<.027:
            fac=min(1,max(0,1.6-((z-1.536)/.009)**2-(a/.023)**2))
            base+=(np.array([.319,.108,.081])-base)*fac
        if 1.527<z<1.544 and y>-.139 and a<.016:base*=.5
        if 1.558<z<1.572 and .005<a<.012 and -.155<y<-.146:base*=.54
        if 1.592<z<1.615 and .012<a<.046 and y<-.124:
            base*=1-.30*exp(-((z-1.607)/.0035)**2)
        base*=1-.17*spot(1.544,.021,(.027,.005))
    return base
colors(m,[tint(*q) for q in v[:N]])
nodes=skin.node_tree.nodes
links=skin.node_tree.links
ao=nodes.new('ShaderNodeAmbientOcclusion');ao.inputs['Distance'].default_value=.015;ao.samples=4
ao.location=(-590,470)
combine=nodes.new('ShaderNodeMixRGB');combine.blend_type='MULTIPLY';combine.location=(-185,480)
combine.inputs[0].default_value=.76
links.new(nodes.get('Color Attribute').outputs[0] if nodes.get('Color Attribute') else next(n for n in nodes if n.type=='VERTEX_COLOR').outputs[0],combine.inputs[1])
links.new(ao.outputs[0],combine.inputs[2])
# Local variation in reflectance. All procedural inputs stay embedded.
p=nodes.get('Principled BSDF')
tc=next(n for n in nodes if n.type=='TEX_COORD')
n=nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=510;n.inputs['Detail'].default_value=4
n.location=(-820,810);links.new(tc.outputs['Object'],n.inputs['Vector'])
t=nodes.new('ShaderNodeMixRGB');t.location=(-510,830)
t.inputs[1].default_value=(.53,.38,.34,1);t.inputs[2].default_value=(1.25,1.38,1.46,1)
links.new(n.outputs['Fac'],t.inputs[0])
mix=nodes.new('ShaderNodeMixRGB');mix.location=(25,680);mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.47
links.new(combine.outputs[0],mix.inputs[1]);links.new(t.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],p.inputs['Base Color'])
p.inputs['Specular IOR Level'].default_value=.3
# Mask only hidden anatomy so garment fit remains reversible.
visible=human.vertex_groups.new(name='Visible with jacket A')
idx=[i for i,(x,y,z) in enumerate(v[:N]) if z>1.381 and abs(x)<.131 or
     (abs(x)>.370 and y<-.134 and z>0.86 and z<1.14)]
visible.add(idx,1,'REPLACE')
ma=human.modifiers.new('Wardrobe coverage • reversible','MASK')
ma.vertex_group=visible.name
smooth(human,2)
def point(bname,axis):
    p=ctrl.pose.bones[bname]; m=p.matrix
    q=(m.to_3x3()@V((0,1,0))).rotation_difference(V(axis).normalized())
    mat=(q @ m.to_quaternion()).to_matrix().to_4x4()
    mat.translation=m.translation;p.matrix=mat
    bpy.context.view_layer.update()
def poses():
    for f in (1,13,25):
        scene.frame_set(f)
        for b in ctrl.pose.bones:b.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
        if f!=1:
            for sign,side in [(1,'l'),(-1,'r')]:
                reach=(f==25 and sign==1)
                point('upperarm_'+side,(sign*.32,-.37,-.9) if reach else (sign*.34,.02,-.98))
                point('lowerarm_'+side,(sign*.09,-1,.20) if reach else (sign*.19,-.23,-1))
                point('hand_'+side,(sign*.02,-1,.05) if reach else (sign*.04,-.18,-1))
                for digit in ('index','middle','ring','pinky'):
                    for j in [1,2,3]:
                        pb=ctrl.pose.bones[digit+'_0%d_'%j+side]
                        # Small local curls around transverse phalanx axis.
                        axis=pb.matrix.to_3x3().inverted()@V((0,sign,0))
                        pb.rotation_quaternion=Quaternion(axis.normalized(),radians([0,5,11,5][j] if not reach else [0,2,4,2][j]))
            if f==25:
                point('thigh_r',(-.10,-.57,-.82));point('calf_r',(-.1,.49,-.87))
                # Keep the lifting boot parallel to the floor during knee flexion.
                foot=ctrl.pose.bones['foot_r']; landed=arm.bones['foot_r'].matrix_local.copy()
                landed.translation=foot.matrix.translation;foot.matrix=landed
                bpy.context.view_layer.update()
                point('head',(.075,-.075,1))
        for b in ctrl.pose.bones:
            b.rotation_quaternion.normalize()
            if b.rotation_quaternion.w<0:b.rotation_quaternion.negate()
            b.keyframe_insert('rotation_quaternion',frame=f,group=b.name)
        scene.timeline_markers.new({1:'A • BIND',13:'B • RELAXED',25:'C • FLEX / not a walk'}[f],frame=f)
    ctrl.animation_data.action.name='QC • FK range / non-locomotion'
    scene.frame_set(1)
poses()
if __name__=='__main__':
    for mod in human.modifiers:mod.show_viewport=mod.type=='ARMATURE'
    for frame in [1,7,13,19,25]:
        scene.frame_set(frame);bpy.context.view_layer.update()
        ev=human.evaluated_get(bpy.context.evaluated_depsgraph_get())
        data=ev.to_mesh();info=inspect(data)
        print('POSE',frame,info['intersections'],info['examples'][:2],info['height_m'])
        if info['examples']:print([data.vertices[i].co[:] for i in info['examples'][0][0]])
        ev.to_mesh_clear()
