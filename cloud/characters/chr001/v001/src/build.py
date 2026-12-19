"""Build a self-contained, editable .blend. Use -- draft for cheap inspections."""
import sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
import wardrobe,face,studio
scene.frame_set(13)
scene.camera=studio.facecam
ctrl.select_set(False)
bpy.context.view_layer.objects.active=human
scene['Asset ID']='WAI / CHR-001.2 / Leon v001 • review'
scene['Scope']='Base + FK probe + preliminary fitting. F01 bind, F13 relaxed, F25 flex. Not for final shots.'
scene['Scale']='Metres. Bind body only 1.710m. Silver hair above crown.'
scene['Source']='HM08 CC0, adapted. See source package and character sheet A.'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            a=area.spaces.active
            a.region_3d.view_distance=2.8
            a.region_3d.view_location=(0,0,.897)
            a.region_3d.view_rotation=(V((0,0,.88))-V((1,-4,1.10))).to_track_quat('-Z','Y')
            a.shading.color_type='MATERIAL';a.overlay.show_extras=False
            a.overlay.show_relationship_lines=False
ctrl.show_in_front=False
bpy.data.texts.new('README • Leon').write("""CHR-001.2 / Leon Vale, 2185. Proposal. Metric character.
F01 A bind, F13 relaxed, F25 flex. FK probes only. No root travel.
Select Leon.FK, enable In Front and switch to Pose Mode to edit joint rotation.
Collection 03 includes the provisional jacket A. Anatomy remains underneath.
Mask and smooth modifiers are reversible. Inspect base cage in Edit Mode.
Side and rear copies in Studio are for reference views only. They are hidden.
Facial rig and final wardrobe, shader, groom and resemblance are pending.
Base HM08, targets, weights and rig data from MPFB2 under CC0.
Project character, styling and source sheets remain with the project.
""")
if 'draft' in sys.argv:
    scene.cycles.samples=4;scene.render.resolution_percentage=52
    for name,cam,fr in [('sheet',studio.front,13),('head3',studio.facecam,13),('probe',studio.reach,25)]:
        studio.show_angles(name=='sheet')
        scene.frame_set(fr);scene.camera=cam;scene.render.filepath=str(root/'work'/(name+'.png'))
        bpy.ops.render.render(write_still=True)
else:
    out=root/('work/repeat' if 'repeat' in sys.argv else 'out');out.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WAI_CHR-001_Leon_BaseMeshFK_v001.blend'),compress=True)
