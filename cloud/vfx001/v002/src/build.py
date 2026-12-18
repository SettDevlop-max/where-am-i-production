"""Native 1080p clean test landscape. No story location implied."""
import bpy as b, numpy as np, math
from mathutils import Vector
from pathlib import Path
out=Path(__file__).parent/'out'
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=16;s.cycles.use_denoising=False
s.cycles.max_bounces=3;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=1
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.fps=24;s.frame_start=1;s.frame_end=192
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=0
rng=np.random.default_rng(2294)
def fractal(x,y):
    v=np.zeros_like(x)
    for k in range(6):
        f=2**k
        v+=np.sin(x*f*.73+np.sin(y*f*.49)+k*1.7)*np.cos(y*f*.66+np.sin(x*f*.41)+k*2)*(.5**k)
    return v
# Layered physical mountain ridges, viewed from a fixed distant camera.
for layer,(yy,h,basecol) in enumerate([(10,4.8,(.047,.067,.072)),(20,6.2,(.08,.13,.17)),(34,8.9,(.14,.22,.29)),(52,11.2,(.23,.34,.43))]):
    nx,ny=301,65
    xx=np.linspace(-35-yy*.3,35+yy*.3,nx)
    y=np.linspace(yy-4,yy+11,ny)
    X,Y=np.meshgrid(xx,y)
    ridge=0
    for center in np.arange(-50,51,10):
        ridge+=rng.uniform(.7,1.45)*np.exp(-((X-center-rng.uniform(-3,3))/rng.uniform(2.1,5.5))**2)
    crest=np.exp(-((Y-yy-2.8-.7*np.sin(X*.46+layer))/4.6)**2)
    fine=fractal(X*.3+layer,Y*.32)
    Z=np.maximum(.04,(ridge*.72+.32+.31*fine)*h*crest + .16*fine)
    verts=np.stack([X,Y,Z],-1).reshape(-1,3).tolist()
    faces=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
    mesh=b.data.meshes.new(f'Ridge {layer+1}');mesh.from_pydata(verts,[],faces);mesh.update()
    o=b.data.objects.new(mesh.name,mesh);s.collection.objects.link(o)
    for p in mesh.polygons:p.use_smooth=True
    m=b.data.materials.new('Weathered rock ridge '+str(layer));m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links
    p=n.get('Principled BSDF');p.inputs['Roughness'].default_value=.92
    p.inputs['Base Color'].default_value=(*basecol,1)
    noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=2.8;noise.inputs['Detail'].default_value=4
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=(*(v*.46 for v in basecol),1);ramp.color_ramp.elements[1].position=.78;ramp.color_ramp.elements[1].color=(*(min(1,v*1.6) for v in basecol),1)
    l.new(noise.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs['Color'],p.inputs['Base Color'])
    # Distant airlight, baked into the materials for this diagnostic plate.
    p.inputs['Emission Color'].default_value=(*basecol,1);p.inputs['Emission Strength'].default_value=.10+layer*.16
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.25;bump.inputs['Distance'].default_value=.1;l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],p.inputs['Normal']);o.data.materials.append(m)
# Directional cloud texture on the world, not an image or an upscaled plate.
w=b.data.worlds.new('Daylight / procedural high cloud');s.world=w;w.use_nodes=True
n=w.node_tree.nodes;l=w.node_tree.links;bg=n.get('Background')
tex=n.new('ShaderNodeTexCoord');sep=n.new('ShaderNodeSeparateXYZ');l.new(tex.outputs['Normal'],sep.inputs[0])
sky=n.new('ShaderNodeValToRGB');sky.color_ramp.elements[0].color=(.48,.63,.79,1);sky.color_ramp.elements[0].position=.0;sky.color_ramp.elements[1].color=(.12,.27,.53,1);sky.color_ramp.elements[1].position=.8;l.new(sep.outputs['Z'],sky.inputs[0])
mapping=n.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(4,4,15);l.new(tex.outputs['Normal'],mapping.inputs[0])
noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=6;noise.inputs['Detail'].default_value=5;noise.inputs['Roughness'].default_value=.66;l.new(mapping.outputs[0],noise.inputs['Vector'])
cr=n.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.44;cr.color_ramp.elements[0].color=(0,0,0,1);cr.color_ramp.elements[1].position=.67;cr.color_ramp.elements[1].color=(1,1,1,1);l.new(noise.outputs['Fac'],cr.inputs[0])
mix=n.new('ShaderNodeMixRGB');mix.inputs[2].default_value=(.75,.79,.83,1);l.new(cr.outputs['Color'],mix.inputs[0]);l.new(sky.outputs['Color'],mix.inputs[1]);l.new(mix.outputs[0],bg.inputs['Color']);bg.inputs['Strength'].default_value=.8
b.ops.object.light_add(type='SUN',location=(-15,-10,20));sun=b.context.object;sun.rotation_euler=Vector((.4,.65,-.65)).to_track_quat('-Z','Y').to_euler();sun.data.energy=2.0;sun.data.angle=.16;sun.data.color=(1,.92,.8)
b.ops.object.camera_add(location=(0,-12,6.4));cam=b.context.object;cam.rotation_euler=(Vector((0,22,7.1))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=48;cam.data.sensor_width=36;cam.data.clip_end=200;s.camera=cam
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='16';s.render.filepath='//VFX001_Plate_v002.png'
b.ops.wm.save_as_mainfile(filepath=str(out/'WAI_VFX-001_Plate_v002.blend'))
# Smoke / render before full resolution.
s.render.resolution_percentage=10;s.cycles.samples=2;s.render.filepath=str(out/'smoke.png');b.ops.render.render(write_still=True)
s.render.resolution_percentage=100;s.cycles.samples=16;s.render.image_settings.file_format='OPEN_EXR';s.render.image_settings.color_depth='16';s.render.filepath=str(out/'WAI_VFX-001_Plate_v002.exr');b.ops.render.render(write_still=True)
im=b.data.images.load(s.render.filepath);s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8';im.save_render(str(out/'WAI_VFX-001_Plate_v002.png'),scene=s)
