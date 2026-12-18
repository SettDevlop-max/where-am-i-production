"""Build the complete editable, packed native Cycles comparison rig."""
from pathlib import Path
import math as m, sys, bpy as B
sys.path.insert(0,str(Path(__file__).parent))
from optics import *
root=Path(__file__).resolve().parent.parent;out=root/'build'
B.ops.wm.read_factory_settings(use_empty=True)
s=B.context.scene;s.name='VFX-001   /   Dawn inversion   •   v002'
s.unit_settings.system='METRIC';s.unit_settings.scale_length=100
r=s.render;r.engine='CYCLES';s.cycles.device='CPU'
s.cycles.samples=3;s.cycles.use_adaptive_sampling=False;s.cycles.seed=2294;s.cycles.use_animated_seed=False
s.cycles.max_bounces=0;s.cycles.use_denoising=False;s.cycles.pixel_filter_type='BLACKMAN_HARRIS';s.cycles.filter_width=1.1
r.resolution_x=W;r.resolution_y=H;r.resolution_percentage=100
r.fps=24;r.fps_base=1.;r.film_transparent=False;r.dither_intensity=0
r.use_motion_blur=True;r.motion_blur_shutter=.5
s.frame_start=1;s.frame_end=192
r.use_persistent_data=True;r.image_settings.file_format='PNG';r.image_settings.color_depth='8';r.image_settings.color_mode='RGB';r.image_settings.compression=12
r.filepath='//frames/Effect_'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=0
s.world=B.data.worlds.new('Black outside coverage');s.world.color=(0,0,0)
pos=(0,-12,6.4)
B.ops.object.camera_add(location=pos);cam=B.context.object;cam.name='Camera   /   pan from a fixed optical center'
cam.data.lens=48;cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36;cam.data.clip_end=450
cam.data.dof.use_dof=False;cam.data.display_size=.7
s.camera=cam
for fr in (0,193):
    cam.rotation_euler=pose(fr);cam.keyframe_insert('rotation_euler',frame=fr)
for c in cam.animation_data.action.fcurves:
    for k in c.keyframe_points:k.interpolation='LINEAR'
B.ops.object.empty_add(type='PLAIN_AXES',location=pos);basis=B.context.object
basis.name='Projection basis   /   do not translate';basis.rotation_euler=pose(112)
# Texture coordinates are derived from ray directions in the reference basis.
# An enclosing projection shell permits exact perspective rotation for a static view.
B.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,radius=250,location=pos)
shell=B.context.object;shell.name='Radiance dome   /   atmospheric depth bake'
shell.display_type='WIRE'
mat=B.data.materials.new('Optics   /   compact field + clean AOV');mat.use_nodes=True;shell.data.materials.append(mat)
nt=mat.node_tree;nodes=nt.nodes;nodes.clear()
def node(kind,title,x,y):
    v=nodes.new('ShaderNode'+kind);v.location=(x,y);v.name=title;v.label=title;return v
def wire(arg,socket):
    if isinstance(arg,(int,float)):socket.default_value=arg
    else:nt.links.new(arg,socket)
def op(name,fn,a,b,x,y):
    v=node('Math',name,x,y);v.operation=fn;wire(a,v.inputs[0]);wire(b,v.inputs[1]);return v.outputs[0]
tc=node('TexCoord','Fixed nodal axes',-2300,140);tc.object=basis
sep=node('SeparateXYZ','Reference direction',-2090,140);wire(tc.outputs['Object'],sep.inputs[0])
scale=op('Reference focal pixels','DIVIDE',-D,sep.outputs[2],-1880,-160)
x=op('Horizontal ray','MULTIPLY',sep.outputs[0],scale,-1680,250)
y=op('Vertical ray','MULTIPLY',sep.outputs[1],scale,-1680,20)
dx=op('Center X','SUBTRACT',x,CX,-1470,370);dy=op('Center Y','SUBTRACT',y,CY,-1470,-20)
qx=op('Radius X','DIVIDE',dx,RX,-1260,790);qy=op('Radius Y','DIVIDE',dy,RY,-1260,570)
xx=op('Square X','MULTIPLY',qx,qx,-1050,790);yy=op('Square Y','MULTIPLY',qy,qy,-1050,570)
rr=op('Squared radius','ADD',xx,yy,-840,680)
q=op('Taper','SUBTRACT',1.,rr,-630,680);q.node.use_clamp=True
core=op('Cubic falloff','POWER',q,3.,-420,680)
amp=node('Value','Pulse amplitude   /   editable',-410,470);amp.width=175
for f in range(1,193):
    amp.outputs[0].default_value=strength(f)
    amp.outputs[0].keyframe_insert('default_value',frame=f)
for c in nt.animation_data.action.fcurves:
    for k in c.keyframe_points:k.interpolation='LINEAR'
pulse=op('Phase × taper','MULTIPLY',amp.outputs[0],core,-200,590)
u=op('Horizontal strain','MULTIPLY',dx,.30,-1220,325);v=op('Shear X','MULTIPLY',dy,.10,-1220,120)
a=op('Horizontal field','ADD',u,v,-1000,250);a=op('Offset','ADD',a,13,-770,250)
b=op('Vertical strain','MULTIPLY',dy,.46,-1220,-110);c=op('Shear Y','MULTIPLY',dx,.12,-1220,-310)
b=op('Vertical field','SUBTRACT',b,c,-1000,-180)
sx=op('Delta X','MULTIPLY',a,pulse,20,300);sy=op('Delta Y','MULTIPLY',b,pulse,20,-80)
mx=op('Refracted X','ADD',x,sx,250,300);my=op('Refracted Y','ADD',y,sy,250,-80)
im=B.data.images.load(str(out/'dawn.exr'));im.name='Dawn   /   directional radiance in scene linear'
im.pack();im.filepath='//dawn.exr'
def tex(title,ax,ay,height):
    u=op('Projection U '+title,'DIVIDE',ax,D*GUARD,480,height+110)
    v=op('Projection V '+title,'DIVIDE',ay,D*GUARD*H/W,480,height-110)
    u=op('U bias '+title,'ADD',u,.5,690,height+110)
    v=op('V bias '+title,'ADD',v,.5,690,height-110)
    uv=node('CombineXYZ','Coordinates '+title,910,height);wire(u,uv.inputs[0]);wire(v,uv.inputs[1])
    it=node('TexImage',title,1120,height);it.image=im;it.extension='CLIP';it.interpolation='Linear';it.width=235;wire(uv.outputs[0],it.inputs[0])
    return it.outputs[0]
effect=tex('Optical field',mx,my,220);ctrl=tex('Reference field',x,y,-420)
em=node('Emission','Measured radiance',1410,220);wire(effect,em.inputs['Color'])
mo=node('OutputMaterial','Candidate',1640,220);wire(em.outputs[0],mo.inputs[0])
s.view_layers[0].aovs.add().name='Control'
ao=node('OutputAOV','Clean rays',1420,-420);ao.aov_name='Control';wire(ctrl,ao.inputs['Color'])
# Surface emits only to the camera. Never emit indirect light from this proxy.
mat.cycles.emission_sampling='NONE'
s.use_nodes=True;cn=s.node_tree.nodes;cn.clear()
rl=cn.new('CompositorNodeRLayers');co=cn.new('CompositorNodeComposite');co.location=(330,125)
s.node_tree.links.new(rl.outputs['Image'],co.inputs[0])
clean=cn.new('CompositorNodeOutputFile');clean.name='Clean control';clean.location=(330,-110);clean.base_path='//frames/'
clean.format.file_format='PNG';clean.format.color_depth='8';clean.format.color_mode='RGB';clean.format.compression=12
clean.file_slots[0].path='Control_';clean.file_slots[0].save_as_render=True
s.node_tree.links.new(rl.outputs['Control'],clean.inputs[0])
for f,label in [(1,'Neutral'),(48,'Rise'),(112,'Peak'),(192,'Full return')]:s.timeline_markers.new(label,frame=f)
s['usage']='F12 gives candidate and clean AOV. Render animation to frames/. Nodal pan only. No translation.'
s['scope']='VFX-001 v002 • procedural optical study. No final shot or physics approval.'
s['bake']='Terrain in separate source scene. Packed linear radiance. Rebuild using terrain.py, atmosphere.cpp and convert.py.'
s.frame_set(112)
for screen in B.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
B.context.preferences.filepaths.save_version=0
B.ops.wm.save_as_mainfile(filepath=str(out/'WAI_VFX-001_Optical_v002.blend'),compress=True,relative_remap=False)
