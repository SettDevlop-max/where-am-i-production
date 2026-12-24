"""Build the football, save .blend/.glb and a readback report.

python build_scene.py OUTDIR TEXDIR      (bpy module, or: blender -b -P build_scene.py -- OUTDIR TEXDIR)
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # must precede bmesh when using the PyPI module
import bmesh
import numpy as np
from mathutils import Matrix, Vector

from ballmath import R, edge_distance, macro_height, panels, to_sphere, uv

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT, TEX = Path(argv[0]).resolve(), Path(argv[1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(7)
MM = 0.001


def mesh_object(name, verts, faces, coll, mat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if mat:
        me.materials.append(mat)
    return ob


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def ball_mesh(name, coll, n):
    """All-quad panels, denser toward the seams, welded into one closed surface."""
    t = 1 - (1 - np.linspace(0, 1, n + 1)) ** 1.5
    a, b = np.meshgrid(t, t, indexing="ij")
    V, UV, F, base = [], [], [], 0
    ids = np.arange((n + 1) ** 2).reshape(n + 1, n + 1)
    quad = np.stack([ids[:-1, :-1], ids[1:, :-1], ids[1:, 1:], ids[:-1, 1:]], -1).reshape(-1, 4)
    for i, q in enumerate(panels()):
        cor = q["corners"]
        for k in range(q["n"]):
            c0, prev, nxt = cor[k], (cor[k] + cor[k - 1]) / 2, (cor[k] + cor[(k + 1) % q["n"]]) / 2
            xy = (a * (1 - b))[..., None] * prev + (a * b)[..., None] * c0 + ((1 - a) * b)[..., None] * nxt
            xy = xy.reshape(-1, 2)
            p = to_sphere(q, xy)
            d, _ = edge_distance(q, p)
            V.append(p * (R + macro_height(d))[:, None] * MM)
            UV.append(uv(i, xy))
            F.append(quad + base)
            base += len(xy)
    V, UV, F = np.concatenate(V), np.concatenate(UV), np.concatenate(F)
    ob = mesh_object(name, V.tolist(), F.tolist(), coll)
    me = ob.data
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV[F.ravel()].astype(np.float32).ravel())
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6)
    bm.to_mesh(me)
    info = dict(verts=len(bm.verts), faces=len(bm.faces), non_manifold=sum(not e.is_manifold for e in bm.edges),
                euler=len(bm.verts) - len(bm.edges) + len(bm.faces), volume_l=round(bm.calc_volume() * 1000, 3))
    bm.free()
    me.shade_smooth()
    # Seams stay creased: averaged normals there would catch light at the bottom of the groove.
    edge_of = np.empty(len(me.edges) * 2, np.int64)
    me.edges.foreach_get("vertices", edge_of)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    in_seam = np.linalg.norm(co.reshape(-1, 3), axis=1) < (R + macro_height(0.02)) * MM
    seam = in_seam[edge_of.reshape(-1, 2)].all(1)
    me.edges.foreach_set("use_edge_sharp", seam)
    me.edges.foreach_set("use_seam", seam)
    info["seam_mm"] = round(sum((me.vertices[a].co - me.vertices[b].co).length
                                for a, b in edge_of.reshape(-1, 2)[seam]) * 1000)
    return ob, info


def image(name, data=True):
    im = bpy.data.images.load(str(TEX / f"football_{name}.png"), check_existing=True)
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    return im


def ball_material():
    m = bpy.data.materials.new("MAT_Football_PBR")
    m.use_nodes = True
    nt, N = m.node_tree, m.node_tree.nodes
    b = N["Principled BSDF"]
    b.location, N["Material Output"].location = (300, 0), (620, 0)

    def tex(nm, y, data=True):
        t = N.new("ShaderNodeTexImage")
        t.image, t.label, t.location = image(nm, data), nm, (-500, y)
        t.interpolation = "Cubic"
        return t
    nt.links.new(tex("basecolor", 400, False).outputs[0], b.inputs["Base Color"])
    orm = tex("orm", 80)
    sep = N.new("ShaderNodeSeparateColor")
    sep.location = (-180, 80)
    nt.links.new(orm.outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs[1], b.inputs["Roughness"])
    nt.links.new(sep.outputs[2], b.inputs["Metallic"])
    nm = N.new("ShaderNodeNormalMap")
    nm.uv_map, nm.location = "UVMap", (-180, -240)
    nt.links.new(tex("normal_gl", -240).outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    b.inputs["IOR"].default_value = 1.5
    # glTF exporter reads ambient occlusion from this group; Cycles traces real occlusion instead.
    g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    gn = N.new("ShaderNodeGroup")
    gn.node_tree, gn.location = g, (300, 260)
    nt.links.new(sep.outputs[0], gn.inputs[0])
    return m


def grass_material(name, tip, base, dry):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt, N = m.node_tree, m.node_tree.nodes
    link = nt.links.new
    b = N["Principled BSDF"]
    at = N.new("ShaderNodeAttribute")
    at.attribute_name = "blade"                         # r: random, g: 0 root .. 1 tip
    sep = N.new("ShaderNodeSeparateColor")
    link(at.outputs["Color"], sep.inputs[0])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*base, 1), (*tip, 1)
    link(sep.outputs[1], ramp.inputs[0])
    var = N.new("ShaderNodeValToRGB")
    e = var.color_ramp.elements
    e[0].color, e[1].color = (0.62, 0.72, 0.55, 1), (1.25, 1.12, 0.9, 1)
    link(sep.outputs[0], var.inputs[0])
    mul = N.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs[0].default_value = 1
    link(ramp.outputs[0], mul.inputs[6])
    link(var.outputs[0], mul.inputs[7])
    gt = N.new("ShaderNodeMath")
    gt.operation, gt.inputs[1].default_value = "GREATER_THAN", 0.95
    link(sep.outputs[0], gt.inputs[0])
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    link(gt.outputs[0], mx.inputs[0])
    link(mul.outputs[2], mx.inputs[6])
    mx.inputs[7].default_value = (*dry, 1)
    link(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.42
    tr = N.new("ShaderNodeBsdfTranslucent")
    link(mx.outputs[2], tr.inputs[0])
    ms = N.new("ShaderNodeMixShader")
    ms.inputs[0].default_value = 0.38
    link(b.outputs[0], ms.inputs[1])
    link(tr.outputs[0], ms.inputs[2])
    link(ms.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def grass_tile(name, coll, mat, size, count, seg=5):
    """One patch of individually bent, V-folded blades. Lengths in metres."""
    V, F, C = [], [], []
    for _ in range(count):
        x, y = rng.uniform(-size / 2, size / 2, 2)
        L, w = rng.normal(0.029, 0.0055), rng.uniform(0.0011, 0.0019)
        L = max(L, 0.012)
        a, lean, bend = rng.uniform(0, 2 * math.pi), rng.uniform(0, 0.45), rng.uniform(0.1, 1.25)
        f, s, r0 = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]), rng.uniform()
        pos, ang, base = np.array([x, y, 0.0]), lean, len(V)
        for k in range(seg + 1):
            t = k / seg
            ww = w * (1 - t**2.2) + 0.00008
            for side, dz in ((-1, 0.35), (0, 0), (1, 0.35)):
                q = pos.copy()
                q[:2] += s * side * ww - f * dz * ww * math.cos(ang) * abs(side)
                V.append(q.tolist())
                C.append((r0, t, 0, 1))
            if k < seg:
                b = base + 3 * k
                F += [(b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4)]
            step = L / seg
            pos = pos + np.array([*(f * math.sin(ang) * step), math.cos(ang) * step])
            ang += bend / seg
    ob = mesh_object(name, V, F, coll, mat)
    at = ob.data.color_attributes.new("blade", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.array(C, np.float32).ravel())
    ob.data.shade_smooth()
    return ob


def noise_ground(name, c0, c1, scale, bump):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, link = m.node_tree.nodes, m.node_tree.links.new
    geo, no, ra, bu = (N.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeTexNoise", "ShaderNodeValToRGB",
                                          "ShaderNodeBump"))
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = scale, 8
    link(geo.outputs["Position"], no.inputs["Vector"])
    link(no.outputs[0], ra.inputs[0])
    e = ra.color_ramp.elements
    e[0].position, e[1].position, e[0].color, e[1].color = 0.35, 0.68, (*c0, 1), (*c1, 1)
    b = N["Principled BSDF"]
    link(ra.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.0
    bu.inputs["Distance"].default_value = bump
    link(no.outputs[0], bu.inputs["Height"])
    link(bu.outputs[0], b.inputs["Normal"])
    return m


def look_at(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    prop, env, lib = collection("FOOTBALL"), collection("ENV_Pitch"), collection("LIB_GrassTiles")

    ball, info = ball_mesh("Football", prop, 24)
    mat = ball_material()
    ball.data.materials.append(mat)
    assert info["non_manifold"] == 0 and info["euler"] == 2, info
    # Export the clean prop at the origin before posing it in the scene.
    ball.select_set(True)
    bpy.context.view_layer.objects.active = ball
    bpy.ops.export_scene.gltf(filepath=str(OUT / "football.glb"), use_selection=True, export_format="GLB",
                              export_image_format="JPEG", export_jpeg_quality=88, export_tangents=False)
    sink = 0.007
    ball.location = (0, 0, R * MM - sink)
    ball.rotation_euler = (math.radians(-24), math.radians(17), math.radians(38))

    gm = grass_material("MAT_Grass", (0.135, 0.235, 0.032), (0.030, 0.062, 0.010), (0.38, 0.30, 0.13))
    size = 0.12
    tiles = [grass_tile(f"GrassTile_{i}", lib, gm, size * 1.15, 760) for i in range(8)]
    lib.hide_render = lib.hide_viewport = True
    cam_xy, count = Vector((0.0, -1.32)), 0
    for ix in range(-34, 35):
        for iy in range(-13, 62):
            x, y = ix * size, iy * size
            if abs(x) > 0.42 + 0.30 * (y - cam_xy.y):   # keep only what the cameras can see, plus margin
                continue
            o = bpy.data.objects.new("Grass", tiles[int(rng.integers(8))].data)
            z = rng.uniform(0.86, 1.14) * (1 if y < 2 else 1.1)
            o.matrix_world = (Matrix.Translation((x + rng.uniform(-.01, .01), y + rng.uniform(-.01, .01), 0))
                              @ Matrix.Rotation(rng.integers(4) * math.pi / 2, 4, "Z") @ Matrix.Diagonal((1, 1, z, 1)))
            env.objects.link(o)
            count += 1
    mesh_object("Soil", [(-3, -2, 0), (3, -2, 0), (3, 8, 0), (-3, 8, 0)], [(0, 1, 2, 3)], env,
                noise_ground("MAT_Soil", (0.020, 0.018, 0.009), (0.050, 0.046, 0.022), 60, 0.004))
    mesh_object("FarField", [(-90, -40, -.004), (90, -40, -.004), (90, 140, .012), (-90, 140, .012)], [(0, 1, 2, 3)],
                env, noise_ground("MAT_FarGrass", (0.044, 0.068, 0.017), (0.066, 0.098, 0.026), 3, 0.0))
    # Defocused tree line
    tm = noise_ground("MAT_Trees", (0.010, 0.022, 0.006), (0.085, 0.120, 0.030), 2.6, 0.5)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1)
    proto = bpy.context.object
    co = np.array([v.co for v in proto.data.vertices])
    k = rng.normal(size=(14, 3)) * 3.2
    disp = 1 + 0.07 * np.sin(co @ k.T + rng.uniform(0, 6, 14)).sum(1) / 2
    proto.data.vertices.foreach_set("co", (co * disp[:, None]).astype(np.float32).ravel())
    proto.data.materials.append(tm)
    for i in range(900):                                # overlapping foliage clumps, taller mid-crown
        o = bpy.data.objects.new("Tree", proto.data)
        x = rng.uniform(-50, 50)
        top = 7.5 + 2.6 * math.sin(x * 0.31 + 1) + 1.7 * math.sin(x * 0.83) + 1.0 * math.sin(x * 2.1)
        s = rng.uniform(0.5, 1.5)
        o.location = (x, 66 + rng.uniform(-5, 7), top * rng.uniform(0.02, 1) ** 0.75)
        o.scale, o.rotation_euler = (s * 1.25, s, s * 0.85), tuple(rng.uniform(0, 6, 3))
        env.objects.link(o)
    bpy.data.objects.remove(proto)
    mesh_object("Hedge", [(-60, 73, -1), (60, 73, -1), (60, 73, 4.5), (-60, 73, 4.5)], [(0, 1, 2, 3)], env, tm)

    # Physical sky plus a matching sun lamp (the lamp samples far more efficiently than the sky disc).
    el, az = math.radians(27), math.radians(-128)       # sun behind the camera, on the left
    world = bpy.data.worlds.new("Sky")
    sc.world = world
    world.use_nodes = True
    W = world.node_tree.nodes
    sky = W.new("ShaderNodeTexSky")
    sky.sun_disc = False
    sky.sun_elevation, sky.sun_rotation = el, az
    world.node_tree.links.new(sky.outputs[0], W["Background"].inputs[0])
    W["Background"].inputs[1].default_value = 0.13
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 4.2, math.radians(0.9), (1.0, 0.86, 0.70)
    sun.location = (math.sin(az) * math.cos(el) * 5, math.cos(az) * math.cos(el) * 5, math.sin(el) * 5)
    look_at(sun, (0, 0, 0))
    env.objects.link(sun)

    def camera(name, loc, target, lens, fstop, focus):
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        c.location = loc
        look_at(c, target)
        c.data.lens, c.data.clip_start = lens, 0.01
        c.data.dof.use_dof, c.data.dof.aperture_fstop, c.data.dof.aperture_blades = True, fstop, 9
        c.data.dof.focus_distance = focus
        sc.collection.objects.link(c)
        return c
    ctr = Vector((0, 0, R * MM - sink))
    h = Vector((0.0, -1.32, 0.20))
    hero = camera("CAM_Hero", h, (0.035, 0, 0.112), 85, 7.1, (h - ctr).length - 0.095)
    m = Vector((0.17, -0.46, 0.22))
    camera("CAM_Macro", m, ctr + Vector((0.035, -0.06, 0.02)), 100, 16, (m - ctr).length - R * MM + 0.002)
    sc.camera = hero

    sc.render.engine, sc.cycles.device = "CYCLES", "CPU"
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 1920, 1080, 100, 24
    r.image_settings.file_format = "PNG"
    sc.cycles.samples, sc.cycles.use_adaptive_sampling, sc.cycles.adaptive_threshold = 160, True, 0.02
    sc.cycles.use_denoising, sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = True, 8, 4
    sc.cycles.sample_clamp_indirect = 6
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.35

    blend = OUT / "football.blend"
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    b = bpy.data.objects["Football"]
    rep = dict(blender=bpy.app.version_string, mesh=info, grass_instances=count, reopened=True,
               diameter_mm=[round(v * 1000, 1) for v in b.dimensions],
               images={i.name: [*i.size, bool(i.packed_file)] for i in bpy.data.images if i.size[0]})
    bpy.ops.wm.read_factory_settings(use_empty=True)    # read the export back in a clean file
    bpy.ops.import_scene.gltf(filepath=str(OUT / "football.glb"))
    g = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    rep["glb"] = dict(objects=len(g), faces=len(g[0].data.polygons), uv=len(g[0].data.uv_layers),
                      materials=[x.name for x in g[0].data.materials])
    (OUT / "build_report.json").write_text(json.dumps(rep, indent=2) + "\n")
    print("REPORT", json.dumps(rep))


main()
