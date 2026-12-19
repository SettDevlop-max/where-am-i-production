"""Render three native review plates from the saved model without changing the .blend."""
from pathlib import Path
import bpy,json,time,sys,resource,math
from mathutils import Vector
s=bpy.context.scene
out=Path(bpy.data.filepath).parent
checks=json.loads((out/'qc.json').read_text())
assert checks['distinct']==25 and checks['sole_min_z']>=-.001 and not any(checks['max_self_pairs'].values())
assert s.render.resolution_x==1920 and s.render.resolution_y==1080 and s.render.resolution_percentage==100
assert s.render.engine=='CYCLES' and s.cycles.device=='CPU'
def mat(name,color,metal=0):
    a=bpy.data.materials.new(name)
    if not a.node_tree:a.use_nodes=True
    p=a.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Metallic'].default_value=metal
    p.inputs['Roughness'].default_value=.42
    return a
def rig_view():
    # Build in-memory second study from evaluated FK coordinates, in the same projection.
    rig=bpy.data.objects['Leon.FK']
    s.camera.data.type='ORTHO';s.camera.data.ortho_scale=3.47
    r=s.camera.rotation_euler.to_matrix()@Vector((1,0,0))
    s.camera.location+=r*.8
    diff=r*1.5
    zinc=mat('Zinc',(.061,.090,.137),.44);amber=mat('Marker',(.97,.267,.028),.26)
    ivory=mat('Distal',(.48,.60,.74),.25)
    def line(p,q,w,m):
        v=q-p
        bpy.ops.mesh.primitive_cone_add(vertices=8,radius1=w,radius2=.32*w,depth=v.length,location=(p+q)/2)
        o=bpy.context.object;o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
        o.data.materials.append(m)
    marks={}
    for b in rig.pose.bones:
        if b.name=='Root':continue
        p=rig.matrix_world@b.head+diff;q=rig.matrix_world@b.tail+diff
        w=min(.035,max(.0045,(q-p).length*.16));line(p,q,w,ivory if b.name.endswith('_l') else zinc)
        if b.parent and b.parent.name!='Root' and (p-(rig.matrix_world@b.parent.tail+diff)).length>.001:
            line(rig.matrix_world@b.parent.tail+diff,p,min(.009,w*.65),zinc)
        for loc in (p,q):
            k=tuple(round(a,5) for a in loc)
            marks[k]=max(marks.get(k,0),w*.84)
    for k,w in marks.items():
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=w,location=k)
        o=bpy.context.object;o.data.materials.append(amber)
    # Outline of the dressed model from actual geometry, with no anatomical proxy added.
    # Bake the cage coordinates here. Applying an armature to a second,
    # translated copy would change its coordinates relative to the skeleton.
    wire=mat('Structure',(.080,.127,.181))
    for name,wid in [('A.01 • jacket and trousers',.0011),('Leon.Body',.00022)]:
        original=bpy.data.objects[name]
        old=[m.show_viewport for m in original.modifiers]
        for m in original.modifiers:m.show_viewport=m.type in ('ARMATURE','MASK')
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        e=original.evaluated_get(dg)
        geo=bpy.data.meshes.new_from_object(e)
        geo.transform(e.matrix_world)
        for m,flag in zip(original.modifiers,old):m.show_viewport=flag
        geo.materials.clear();geo.materials.append(wire)
        for p in geo.polygons:p.material_index=0
        c=bpy.data.objects.new('QC | '+name,geo);s.collection.objects.link(c);c.location=diff
        wf=c.modifiers.new('FK envelope','WIREFRAME');wf.thickness=wid;wf.use_even_offset=False
previews=[('Study | portrait',13,'Portrait',16),('Front | orthographic',13,'Turnaround',12),('Study | flex',25,'RigProbe',12)]
results={}
for cam,f,label,spp in previews:
    if '--' in sys.argv and label not in sys.argv:continue
    s.frame_set(f);s.camera=bpy.data.objects[cam]
    s.cycles.samples=spp
    for o in s.objects:
        if o.instance_type=='COLLECTION':o.hide_render=label!='Turnaround'
    if label=='RigProbe':rig_view()
    path=out/('WAI_CHR-001_Leon_%s_F%03d_v001.png'%(label,f))
    s.render.filepath=str(path);t=time.monotonic()
    bpy.ops.render.render(write_still=True)
    results[label]=dict(filename=path.name,seconds=round(time.monotonic()-t,3),spp_limit=spp,denoised=bool(s.cycles.use_denoising),
        size=path.stat().st_size,peak_process_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024)
    print('RESULT',results[label],flush=True)
    (out/('render_'+label+'.json')).write_text(json.dumps(results[label],indent=2))
