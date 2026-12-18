"""Run against the verified static v002 scene. One unit is 100 metres."""
import bpy as B, numpy as np, math as m, sys, time
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent.parent
out=root/'build'; out.mkdir(exist_ok=True)
s=B.context.scene
assert len([o for o in s.objects if o.type=='MESH'])==4
s.name='01   /   Ridge source   •   Cycles'
s.unit_settings.system='METRIC';s.unit_settings.scale_length=100
s.world.use_nodes=True
wn=s.world.node_tree;wn.nodes.clear()
bg=wn.nodes.new('ShaderNodeBackground');bg.inputs[0].default_value=(.29,.43,.67,1);bg.inputs[1].default_value=.65
wo=wn.nodes.new('ShaderNodeOutputWorld');wo.location=(260,0);wn.links.new(bg.outputs[0],wo.inputs[0])
s.world.name='Diffuse illumination • open sky'
sun=next(o for o in s.objects if o.type=='LIGHT')
sun.rotation_euler=Vector((-.863,-.45,-.243)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=5.2;sun.data.angle=.016;sun.data.color=(1,.692,.405);sun.name='Sun   /   rising from camera right'
cam=s.camera; cam.data.sensor_fit='HORIZONTAL'
cam.rotation_euler=(m.pi/2-.104,0,0);cam.data.lens=48/1.10;cam.data.clip_end=650
cam.name='Nodal point   /   reserve 10% for the pan'
s.render.resolution_x=2304;s.render.resolution_y=1296
s.render.film_transparent=True;s.render.use_motion_blur=False
s.cycles.samples=14;s.cycles.seed=2294;s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_min_samples=4;s.cycles.adaptive_threshold=.035
s.cycles.max_bounces=1;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=0
s.render.image_settings.file_format='OPEN_EXR';s.render.image_settings.color_mode='RGBA';s.render.image_settings.color_depth='16'
s.view_layers[0].use_pass_z=True
s.use_nodes=True;n=s.node_tree.nodes;n.clear();rl=n.new('CompositorNodeRLayers')
co=n.new('CompositorNodeComposite');co.location=(350,80);s.node_tree.links.new(rl.outputs['Image'],co.inputs[0])
dep=n.new('CompositorNodeOutputFile');dep.location=(350,-120);dep.base_path='//'
dep.format.file_format='OPEN_EXR';dep.format.color_depth='32';dep.format.color_mode='RGB';dep.file_slots[0].path='depth_'
s.node_tree.links.new(rl.outputs['Depth'],dep.inputs[0])
s.render.filepath='//rock.exr';s.frame_set(1)
# The four existing ridges contribute low-frequency relief, then are resampled
# along new alpine crest lines. A ridged multifractal adds talus and spurs.
def noise(x,y,seed):
    def value(x,y):
        z=(x*122949829+y*22513747+seed*5317)&0xffffffff
        z=((z^(z>>16))*0x45d9f3b)&0xffffffff
        z=((z^(z>>16))*0x45d9f3b)&0xffffffff
        return (z^(z>>16))*(1/2147483648)-1
    i=np.floor(x).astype('i8');j=np.floor(y).astype('i8')
    u=x-i;v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v)
    return ((1-u)*value(i,j)+u*value(i+1,j))*(1-v)+((1-u)*value(i,j+1)+u*value(i+1,j+1))*v
for layer,o in enumerate(sorted([o for o in s.objects if o.type=='MESH'],key=lambda o:o.name)):
    old=o.data
    oldp=np.empty(len(old.vertices)*3,'f');old.vertices.foreach_get('co',oldp)
    oldh=oldp.reshape(65,301,3)[:,:,2]
    d=[10,24,48,90][layer];nx=[1217,881,641,469][layer];ny=[526,385,300,192][layer]
    uy,ux=np.mgrid[:ny,:nx];u=ux/(nx-1);v=uy/(ny-1)
    x=(u-.5)*1.52;y=(v-.5)*.67
    z0=oldh[(v*64).astype('i'),(u*300).astype('i')]
    z0=(z0-z0.mean())/z0.std()
    base=noise(x*8+7,y*8+3,layer+11)
    line=y-.032*base-.045*np.sin(x*13+layer*1.3)-x*.12
    X=x+.025*noise(x*19,y*13,layer+42)+line*.23
    Y=line*.52
    ridges=0;ampl=1.;weight=1
    for j in range(8):
        xx=X*(12*2.07**j);yy=Y*(12*2.07**j)
        f=1.-np.abs(noise(xx,yy,298+layer+j*13))
        f=f*f*weight
        ridges=ridges+ampl*f
        weight=np.clip(f*2.4,.14,1.)
        ampl*=.52;X,Y=X*.8+Y*.6,-X*.6+Y*.8
    def peak(x0,w):return np.exp(-np.abs((x-x0)/w)**1.44)
    h=[-.324+.128*peak(-.182,.082)+.103*peak(.090,.077)+.039*peak(-.34,.11)+.086*peak(.335,.091),
       -.237+.177*peak(.358,.109)+.102*peak(-.407,.105)+.045*peak(.246,.095),
       -.146+.110*peak(-.35,.16)+.083*peak(.465,.16)+.04*peak(.18,.16),
       -.098+.073*peak(-.196,.12)+.057*peak(.185,.20)+.071*peak(.373,.115)][layer]
    h=h+(.049-.0095*layer)*(ridges-1.0)+.016*base
    h=h-np.abs(line)*(.76+.19*base)+.008*z0
    vert=np.stack((x*d,(y+1)*d-12,6.4+h*d),axis=-1).astype('f').reshape(-1,3)
    ix=(uy*nx+ux)[:-1,:-1].ravel()
    faces=np.stack((ix,ix+1,ix+1+nx,ix+nx),-1).astype('i')
    mesh=B.data.meshes.new('Stratified rock %02d'%layer)
    mesh.vertices.add(len(vert));mesh.vertices.foreach_set('co',vert.ravel())
    mesh.loops.add(faces.size);mesh.loops.foreach_set('vertex_index',faces.ravel())
    mesh.polygons.add(len(faces));mesh.polygons.foreach_set('loop_start',np.arange(0,faces.size,4,dtype='i'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool));mesh.update(calc_edges=True)
    mat=old.materials[0];mesh.materials.append(mat);o.data=mesh;B.data.meshes.remove(old)
    nt=mat.node_tree;nodes=nt.nodes;nodes.clear();link=nt.links.new
    def node(t,x,y):
        a=nodes.new('ShaderNode'+t);a.location=(x,y);return a
    p=node('BsdfPrincipled',500,50);p.inputs['Roughness'].default_value=.86
    p.inputs['Specular IOR Level'].default_value=.25
    outmat=node('OutputMaterial',840,50);link(p.outputs[0],outmat.inputs[0])
    geo=node('NewGeometry',-1100,-20);sep=node('SeparateXYZ',-840,290);link(geo.outputs['Normal'],sep.inputs[0])
    no=node('TexNoise',-800,0);no.inputs['Scale'].default_value=8.7;no.inputs['Detail'].default_value=6.5
    no.inputs['Roughness'].default_value=.68;link(geo.outputs['Position'],no.inputs['Vector'])
    rock=node('ValToRGB',-530,-40);link(no.outputs[0],rock.inputs[0])
    for elem,pos,col in zip(rock.color_ramp.elements,[.25,.72],[(.018,.019,.022,1),(.21,.193,.16,1)]):
        elem.position=pos;elem.color=col
    bump=node('Bump',240,-180);link(no.outputs[0],bump.inputs['Height']);bump.inputs['Distance'].default_value=.063;bump.inputs['Strength'].default_value=.57; link(bump.outputs[0],p.inputs['Normal'])
    add=node('Math',-500,300);add.operation='ADD';link(sep.outputs[2],add.inputs[0]);link(no.outputs[0],add.inputs[1])
    snow=node('MapRange',-290,320);link(add.outputs[0],snow.inputs[0]);snow.inputs[1].default_value=1.27;snow.inputs[2].default_value=1.44
    mix=node('MixRGB',30,160);link(snow.outputs[0],mix.inputs[0]);link(rock.outputs[0],mix.inputs[1]);mix.inputs[2].default_value=(.64,.73,.79,1);link(mix.outputs[0],p.inputs[0])
    print(o.name,len(mesh.vertices),float(vert[:,2].max()),flush=True)
B.context.preferences.filepaths.save_version=0
B.ops.wm.save_as_mainfile(filepath=str(out/'terrain.blend'),compress=True,relative_remap=False)
