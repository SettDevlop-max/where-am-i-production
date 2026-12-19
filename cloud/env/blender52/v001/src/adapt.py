"""Prepare a port of a pinned copy of the R010 build script. No in-place edits."""
from pathlib import Path
import hashlib,sys
source,target=map(Path,sys.argv[1:])
assert not target.exists() and source.resolve()!=target.resolve()
assert hashlib.sha256(source.read_bytes()).hexdigest()=='c18845f09199432317e5eb30b07aee50991aa60ca586e35d69eee6a3f54c32a1'
txt=source.read_text()
def change(old,new):
    global txt
    assert txt.count(old)==1,old
    txt=txt.replace(old,new)
change("bpy.app.version[:3]==(4,3,2)","bpy.app.version[:3]==(5,2,6)")
change('    for curve in a.fcurves:', '''    curves = [fc for layer in a.layers for strip in layer.strips
              for bag in strip.channelbags for fc in bag.fcurves]
    assert curves, a.name
    for curve in curves:''')
change("world.use_nodes=True", "# 5.2 creates world shader nodes by default.")
change("    m.use_nodes=True","    # 5.2 creates material nodes by default.")
change("glass.use_nodes=True","# Material nodes are already present.")
change("    p.inputs[0].default_value=m.diffuse_color", """    p.inputs[0].default_value=m.diffuse_color
    p.inputs['Subsurface Scale'].default_value=.05""")
change("g.inputs['Metallic'].default_value=1","""g.inputs['Subsurface Scale'].default_value=.05
g.inputs['Metallic'].default_value=1""")
change("            t.inputs['Strength'].default_value=.32","""            t.inputs['Filter Width'].default_value=1.0
            t.inputs['Strength'].default_value=.32""")
compile(txt,str(target),'exec')
target.write_text(txt)
