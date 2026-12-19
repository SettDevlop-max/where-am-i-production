"""Verify a legacy R11 VDB sequence via Blender's evaluated Volume. Read only."""
from pathlib import Path
import bpy,json,sys,hashlib
s=bpy.context.scene
obj=next(o for o in s.objects if o.type=='VOLUME')
out=[]
for f in (1,89):
    s.frame_set(f)
    v=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v.grids.load()
    print(f,v.grids.frame_filepath,v.grids.error_message,v.grids.is_loaded)
    names=[g.name for g in v.grids]
    p=Path(bpy.path.abspath(v.grids.frame_filepath))
    assert v.grids.is_loaded and 'density' in names and p.name==f'fluid_data_{f:04}.vdb'
    out.append(dict(frame=f,grids=names,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
assert out[0]['sha256']!=out[1]['sha256']
print('VDB',out)
Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(out,indent=2))
