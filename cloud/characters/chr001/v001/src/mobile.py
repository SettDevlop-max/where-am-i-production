"""Dressed, static F013 for phone inspection. Simplified PBR and groom. No rig export."""
import bpy,json,sys,struct,math
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
s.frame_set(13)
dest=Path(bpy.data.filepath).parent/'WAI_CHR-001_Leon_Phone_F013_v001.glb'
parts=list(next(c for c in s.collection.children if c.name.startswith('CHR-001')).all_objects)
bpy.ops.object.select_all(action='DESELECT')
for o in parts:
    if o.type not in ['CURVE','MESH']:continue
    if o.type=='CURVE':
        if o.name.startswith('Groom'):
            # Sample whole clumps rather than truncating hairs.
            sp=o.data.splines
            pts=[(list(tuple(p.co) for p in row.points),row.material_index,[p.radius for p in row.points]) for row in list(sp)[::10]]
            sp.clear()
            for xyz,i,r in pts:
                q=sp.new('POLY');q.points.add(len(xyz)-1);q.material_index=i
                for point,co,t in zip(q.points,xyz,r):point.co=co;point.radius=t*1.93
        if o.name.startswith('Brow'):
            for row in o.data.splines:
                for p in row.points:p.radius*=1.15
    for mod in o.modifiers:
        if mod.type=='SUBSURF':mod.levels=min(1,mod.levels)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
copies=[];cache={}
for o in parts:
    if o.type not in ('MESH','CURVE'):continue
    ev=o.evaluated_get(dg)
    m=bpy.data.meshes.new_from_object(ev)
    if not m.polygons:continue
    m.transform(ev.matrix_world)
    for i,mat in enumerate(list(m.materials)):
        if not mat:continue
        if mat.name not in cache:
            c=bpy.data.materials.new('Mini | '+mat.name)
            if not c.node_tree:c.use_nodes=True
            p=c.node_tree.nodes.get('Principled BSDF')
            b=mat.node_tree.nodes.get('Principled BSDF')
            p.inputs['Roughness'].default_value=b.inputs['Roughness'].default_value
            p.inputs['Metallic'].default_value=b.inputs['Metallic'].default_value
            if m.color_attributes.get('Tint'):
                attrib=c.node_tree.nodes.new('ShaderNodeVertexColor');attrib.layer_name='Tint'
                c.node_tree.links.new(attrib.outputs['Color'],p.inputs['Base Color'])
            else:
                p.inputs['Base Color'].default_value=mat.diffuse_color if 'scalp' not in o.name else (.195,.205,.221,1)
            cache[mat.name]=c
        m.materials[i]=cache[mat.name]
    ob=bpy.data.objects.new('F013 | '+o.name,m);copies.append(ob)
for o in copies:s.collection.objects.link(o);o.select_set(True)
bpy.context.view_layer.objects.active=copies[0]
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',use_selection=True,export_animations=False,
    export_skins=False,export_morph=False,export_cameras=False,export_lights=False,export_texcoords=False)
raw=dest.read_bytes()
magic,v,n,size,t=struct.unpack('<4s4I',raw[:20])
assert magic==b'glTF' and n==len(raw) and v==2
j=json.loads(raw[20:20+size])
assert 'animations' not in j and not any('uri' in b for b in j['buffers'])
assert any('COLOR_0' in p['attributes'] for m in j['meshes'] for p in m['primitives'])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(dest))
bpy.context.view_layer.update()
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
pts=[(o.matrix_world@Vector(p)).z for o in meshes for p in o.bound_box]
assert min(pts)>-.002 and 1.710<max(pts)<1.77 and len(meshes)>=60
assert any('Leon.Body' in o.name for o in meshes)
report=dict(glb_bytes=n,meshes=len(meshes),min_z=min(pts),max_z=max(pts),static_frame=13,
            triangles=sum(len(o.data.polygons) for o in meshes),import_check='PASS')
(dest.parent/'phone.json').write_text(json.dumps(report,indent=2));print(report)
