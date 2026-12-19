"""Decode existing EXR with the saved AgX configuration. No scene rendering."""
import bpy,sys
from pathlib import Path
source,dest=map(Path,sys.argv[sys.argv.index('--')+1:])
dest.mkdir(exist_ok=True,parents=True)
s=bpy.context.scene
assert s.view_settings.view_transform=='AgX'
assert s.render.image_settings.file_format=='PNG'
for file in sorted(source.glob('WAI_ENV-R03-R04_F*_v001.exr')):
    im=bpy.data.images.load(str(file.resolve()))
    print('DECODE',file.name,im.colorspace_settings.name,list(im.size))
    im.save_render(str((dest/(file.stem+'.png')).resolve()),scene=s)
    bpy.data.images.remove(im)
