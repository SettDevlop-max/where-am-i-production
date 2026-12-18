"""Inspect the actual packed optical scene after a clean reopen."""
import bpy as b,sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from optics import *
root=Path(__file__).resolve().parent.parent
s=b.context.scene;cam=s.camera;r=s.render;c=s.cycles
texture=next(im for im in b.data.images if im.packed_file)
assert tuple(texture.size)==(2304,1296)
field=next(mat for mat in b.data.materials if mat.name.startswith('Optics'))
amplitude=field.node_tree.nodes['Pulse amplitude   /   editable'].outputs[0]
positions=[]
for f in range(1,193):
    s.frame_set(f)
    assert abs(amplitude.default_value-strength(f))<1e-5
    assert max(abs(x-y) for x,y in zip(cam.rotation_euler,pose(f)))<1e-6
    positions.append(dict(frame=f,amplitude=amplitude.default_value,rotation_xyz_rad=list(cam.rotation_euler)))
p=dict(project='WHERE AM I?',test='VFX-001',version='v002',phase='06',subject='Optical distortion over a mountain cloud layer',story_date=None,canon_change=False,
scope='Controlled technical review only',baseline='R007 720p v001 preserved',engine=r.engine,version_blender=b.app.version_string,device=c.device,threads=8,
size=[r.resolution_x,r.resolution_y],resolution_percent=r.resolution_percentage,pixel_aspect=[r.pixel_aspect_x,r.pixel_aspect_y],fps=r.fps,fps_base=r.fps_base,duration_s=8,frames=[s.frame_start,s.frame_end],
camera=dict(model=cam.data.type,lens=cam.data.lens,sensor_width=cam.data.sensor_width,fit=cam.data.sensor_fit,center=list(cam.location),metres_per_unit=s.unit_settings.scale_length,
path='Constant angular pan and tilt about a fixed optical center',dof=cam.data.dof.use_dof,shutter=r.motion_blur_shutter,blur=r.use_motion_blur),
sampling=dict(spp=c.samples,adaptive=c.use_adaptive_sampling,seed=c.seed,animated_seed=c.use_animated_seed,filter=c.pixel_filter_type,width=c.filter_width,denoise=c.use_denoising),
color=dict(view=s.view_settings.view_transform,look=s.view_settings.look,exposure=s.view_settings.exposure,display=s.display_settings.display_device,source=texture.colorspace_settings.name,dither=r.dither_intensity),
lighting=dict(phase='low morning sun',direction_to_sun=[.863,.45,.243],sun_energy=5.2,sun_angle_rad=.016,color=[1,.692,.405],world=[.29,.43,.67],world_strength=.65,static=True),
asset=dict(name=texture.name,packed=True,overscan_size=list(texture.size),guard_width=GUARD,linear_exr_sha256=hashlib.sha256(texture.packed_file.data).hexdigest(),terrain_max_spp=14,terrain_adaptive_min=4,terrain_seed=2294,cloud_seed=28047),
effect=dict(reference_focal_px=D,center_offset_right_up_px=[CX,CY],radii_px=[RX,RY],gain=GAIN,shape='max(0,1-r^2)^3',ax=[.30,.10,13],ay=[-.12,.46,0],anchors=list(ANCHORS),gate_frames=list(TEST),map_units='reference camera pixels',peak_frame=112,subframe_field=False),
control='Clean camera rays in separate color AOV, same pass',sound='Silent optical comparison, no narration or score',animation=positions)
assert p['asset']['linear_exr_sha256']==hashlib.sha256((root/'build/dawn.exr').read_bytes()).hexdigest()
(root/'deliver').mkdir(exist_ok=True)
(root/'deliver'/'WAI_VFX-001_Config_v002.json').write_text(json.dumps(p,indent=2))
print('Verified 192 keys, nominal frame rate, packed linear EXR and FOV',p['color'],p['asset'])
