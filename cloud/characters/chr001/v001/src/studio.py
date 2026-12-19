from core import *
world=bpy.data.worlds.new('Slate studio');scene.world=world
if not world.node_tree: world.use_nodes=True
bg=world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.41,.49,.60,1);bg.inputs[1].default_value=.255
studio_mat=material('Studio | concrete',(.14,.166,.203),.81)
sweep=[(-20,-.001),(1.15,-.001)]+[(1.15+1.1*sin(x),1.099-1.1*cos(x)) for x in np.linspace(.01,pi/2,24)]+[(2.25,14)]
floor=smooth(mesh('Infinity cove',[(x,y,z) for y,z in sweep for x in [-25,25]],
    [[i,i+1,i+3,i+2] for i in range(0,2*(len(sweep)-1),2)],studio_mat,studio))
def light(name,xyz,power,w,h,color,target=(0,0,1.16)):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='RECTANGLE';d.size=w;d.size_y=h;d.color=color
    o=obj(name,d,studio);o.location=xyz;o.rotation_euler=(V(target)-V(xyz)).to_track_quat('-Z','Y').to_euler()
light('01 • key',(-2.4,-2.3,3.2),226,1.78,2.7,(1,.896,.785))
light('02 • bounce',(2.4,-1.45,2.05),74,2,2.35,(.799,.879,1))
light('03 • edge',(.91,1.4,2.67),205,1.45,1.32,(.818,.893,1))
light('04 • front',(-.16,-2.4,1.75),14,1.55,.53,(1,.96,.91))
def camera(name,p,target,scale,focal=None):
    d=bpy.data.cameras.new(name);o=obj(name,d,studio)
    o.location=p;o.rotation_euler=(V(target)-V(p)).to_track_quat('-Z','Y').to_euler()
    d.sensor_width=36;d.clip_start=.01;d.clip_end=50
    if focal:d.lens=focal
    else:d.type='ORTHO';d.ortho_scale=scale
    return o
front=camera('Front | orthographic',(0,-6,1.28),(0,0,.878),3.44)
facecam=camera('Study | portrait',(.34,-1.39,1.612),(0,-.06,1.49),0,53)
facecam.data.lens=52
profile=camera('Side | orthographic',(4,-.04,.876),(0,-.04,.876),3.44)
rear=camera('Back | orthographic',(0,1,.876),(0,0,.876),3.44)
hand=camera('Study | hand',(.87,-.53,1.21),(.492,-.257,1.025),0,36)
def tableau():
    for s,t in [(-1,pi/2),(1,pi)]:
        o=obj('Turntable reference • '+str(s),None,studio)
        o.instance_type='COLLECTION';o.instance_collection=actor
        o.location.x=s*1.021
        o.rotation_euler.z=t
        o.empty_display_size=.05
    # Keep the auxiliary views off in the editable scene.
    for o in studio.objects:
        if o.instance_type=='COLLECTION':o.hide_render=True;o.hide_set(True)
tableau()
def show_angles(flag):
    for o in studio.objects:
        if o.instance_type=='COLLECTION':o.hide_render=not flag
scene.camera=front
reach=camera('Study | flex',(-2.22,-3.42,1.285),(.08,-.063,.888),0,42)


