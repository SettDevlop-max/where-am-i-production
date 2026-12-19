"""Hash scene data independent of Blender serialization metadata."""
import bpy, numpy as np, hashlib, json
from pathlib import Path
out=Path(bpy.data.filepath).parent
result={}
for ob in sorted(bpy.context.scene.objects,key=lambda o:o.name):
    h=hashlib.sha256()
    def emit(buf):h.update(np.asarray(buf,dtype='<f4').tobytes())
    def read(seq,key,n):
        buf=np.empty(n*len(seq),np.float32)
        seq.foreach_get(key,buf);emit(buf)
    emit(ob.matrix_world)
    if ob.type=='MESH':
        read(ob.data.vertices,'co',3)
        for a in ob.data.color_attributes:read(a.data,'color',4)
        for a in ob.data.uv_layers:read(a.uv,'vector',2)
    if ob.type=='CURVE':
        for spl in ob.data.splines:
            read(spl.points,'co',4);read(spl.points,'radius',1);emit([spl.material_index])
    result[ob.name]=h.hexdigest()
(out/'fingerprint.json').write_text(json.dumps(result,sort_keys=True,indent=2))
print('Geometry and curves',len(result))
