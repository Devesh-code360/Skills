"""Builds scene.blend (the Whale example): all sets, characters, per-shot scenes with cameras, animation and compositing."""
import bpy, bmesh, sys, os, math, random, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, sets, poses
from lib import V, coll, new_obj, prim, put, sec2f, smooth, ease, lerp, vlerp
from mathutils import Vector, Matrix, Quaternion, Euler, noise

T_START = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
MASTER = bpy.context.scene
MASTER.name = "MASTER"
MASTER.render.fps = 24
NAMES = ["uw", "mouth", "shark", "memory", "surface", "xsec", "diver", "gear", "torch", "outline", "bubbles",
         "deckhand", "whale", "whale_xray", "fish", "boat"]
C = {}
for n in NAMES:
    C[n] = coll("C_" + n)
    MASTER.collection.children.link(C[n])
    lc = MASTER.view_layers[0].layer_collection.children[C[n].name]
bpy.context.view_layer.active_layer_collection = MASTER.view_layers[0].layer_collection


def log(*a):
    print(f"[{time.time() - T_START:6.1f}s]", *a, flush=True)


# =====================================================================  shared materials
sets.mat_bubble()
sets.mat_fish()
sets.mat_snow()
W = sets.make_worlds()
log("worlds")

# =====================================================================  sets
sets.gn_snow("GN_snow_mouth", count=1400, box=(10, 6, 4), drift=0.01)
UW = sets.build_underwater(C)
log("underwater set")
MO = sets.build_mouth(C)
log("mouth set")
SH = sets.build_shark(C)
MEM = sets.build_memory(C)
SU = sets.build_surface(C)
XS = sets.build_xsec(C)
log("other sets")

# fish school
FISH = sets.fish_mesh()
SCHOOL_NG = sets.gn_school("GN_school", FISH, count=3200, box=(16.0, 7.0, 5.0), speed=1.3)
SCHOOL = new_obj("school", bpy.data.meshes.new("school"), C["fish"])
SCHOOL_MD = lib.add_gn(SCHOOL, SCHOOL_NG)
SCHOOL.rotation_mode = 'XYZ'


def gn_id(md, name):
    for it in md.node_group.interface.items_tree:
        if it.item_type == 'SOCKET' and it.in_out == 'INPUT' and it.name == name:
            return it.identifier
    raise KeyError(name)


def gn_key(md, name, value, f):
    ident = gn_id(md, name)
    getattr(md.properties.inputs, ident).value = value
    md.id_data.keyframe_insert(f'modifiers["{md.name}"].properties.inputs.{ident}.value', frame=f)


# =====================================================================  whale
wobjs = lib.import_glb("whale")
WHALE = wobjs[0]
WHALE.name = "whale"
put(WHALE, C["whale"])
WHALE.rotation_mode = 'XYZ'
WS = 14.0 / 1.902
WHALE.scale = (WS,) * 3
JAW = lib.whale_jaw_shape(WHALE, up_deg=31.0, low_deg=23.0)
for p in WHALE.data.polygons:
    p.use_smooth = True
# whale eye (local mesh coords)
_ev = [v.co for v in WHALE.data.vertices if abs(v.co.y + 0.355) < 0.02 and abs(v.co.z - 0.19) < 0.02]
EYE_X = max(v.x for v in _ev) if _ev else 0.17
EYE_L = V((EYE_X, -0.355, 0.19))
log("whale eye x", EYE_X)
# x-ray copy
WX = WHALE.copy()
WX.name = "whale_xray"
C["whale_xray"].objects.link(WX)
WX.animation_data_clear()
m, nb = lib.mat_new("xray")
out = nb.n("ShaderNodeOutputMaterial")
lw = nb.n("ShaderNodeLayerWeight", {"Blend": 0.5})
fres = nb.math("POWER", lw.outputs["Facing"], 2.2)
em = nb.n("ShaderNodeEmission", {"Color": (0.35, 0.8, 1.0), "Strength": nb.math("MULTIPLY", fres, 2.2)})
em2 = nb.n("ShaderNodeEmission", {"Color": (0.15, 0.35, 0.45), "Strength": 0.05})
tr = nb.n("ShaderNodeBsdfTransparent")
a1 = nb.n("ShaderNodeAddShader")
nb.link(em.outputs[0], a1.inputs[0])
nb.link(em2.outputs[0], a1.inputs[1])
a2 = nb.n("ShaderNodeAddShader")
nb.link(a1.outputs[0], a2.inputs[0])
nb.link(tr.outputs[0], a2.inputs[1])
nb.link(a2.outputs[0], out.inputs[0])
m.surface_render_method = 'BLENDED'
m.use_backface_culling = False
WX.material_slots[0].link = 'OBJECT'
WX.material_slots[0].material = m
log("whale")

# =====================================================================  boat
bobjs = lib.import_glb("boat")
BOAT = bobjs[0]
BOAT.name = "boat"
put(BOAT, C["boat"])
# clear the deck clutter (cooler, bucket, canisters) where the diver will lie at the end
_bm = bmesh.new()
_bm.from_mesh(BOAT.data)
_del = [fc for fc in _bm.faces if all(0.015 < v.co.x < 0.25 and abs(v.co.y) < 0.29 and -0.25 < v.co.z < -0.03 for v in fc.verts)
        and max(v.co.z for v in fc.verts) > -0.226]
bmesh.ops.delete(_bm, geom=_del, context='FACES')
_bm.to_mesh(BOAT.data)
_bm.free()
log("deck faces removed", len(_del))
BS = 10.0 / 1.902
BOAT.scale = (BS,) * 3
BOAT.rotation_mode = 'XYZ'
WATERLINE = -0.37
BOAT0 = sets.SURF0 + V((0, 0, -WATERLINE * BS))
BOAT.location = BOAT0
BOATX = BOAT.copy()
BOATX.name = "boat_xsec"
C["xsec"].objects.link(BOATX)
BOATX.location = sets.XSEC0 + V((-3.5, 5.0, sets.SURF_Z - WATERLINE * BS))
BOATX.rotation_euler = (0, 0, 0)


def boat_mat(f):
    t = (f - 1) / 24.0
    rx = math.radians(1.2) * math.sin(t * 1.3)
    ry = math.radians(0.8) * math.sin(t * 0.9 + 1)
    z = 0.06 * math.sin(t * 1.1)
    return Matrix.Translation(BOAT0 + V((0, 0, z))) @ Euler((rx, ry, 0)).to_matrix().to_4x4()


def boat_pt(f, p_local):
    """p_local in boat model units (before scale)."""
    return boat_mat(f) @ (V(p_local) * BS)


def key_boat(f):
    M = boat_mat(f)
    lib.key_obj(BOAT, f, loc=M.to_translation(), rot=M.to_euler('XYZ'))


DECK_Z = -0.235
log("boat")

# =====================================================================  characters
DIV, DBODY = lib.import_char("diver", "diver", C["diver"])
ARM_REST = DIV.matrix_world.copy()
DECK, DKBODY = lib.import_char("deckhand", "deckhand", C["deckhand"])
for o in (DBODY, DKBODY):
    for p in o.data.polygons:
        p.use_smooth = True


def posed_point(arm, bone, p_rest):
    p_arm = ARM_REST.inverted() @ V(p_rest)
    b = arm.data.bones[bone]
    pb = arm.pose.bones[bone]
    return arm.matrix_world @ (pb.matrix @ (b.matrix_local.inverted() @ p_arm))


def parent_to_bone(o, arm, bname):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = arm
    o.parent_type = 'BONE'
    o.parent_bone = bname
    bpy.context.view_layer.update()
    o.matrix_world = mw


def outline_loop(pts2d, y, scale=1.0, dz=0.0):
    return [V((x * scale, y, z * scale + dz)) for (x, z) in pts2d]


def bm_loft_loops(bm, loops, close=True):
    vl = [[bm.verts.new(p) for p in L] for L in loops]
    n = len(vl[0])
    for a, b in zip(vl[:-1], vl[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    return vl


def mask_outline(n=40, w=0.079, h=0.041):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        x = w * math.copysign(abs(c) ** 0.55, c)
        z = h * math.copysign(abs(s) ** 0.55, s)
        if z < 0:
            z -= 0.03 * math.exp(-(x / 0.022) ** 2)  # nose pocket
        pts.append((x, z))
    return pts


def build_gear():
    g = C["gear"]
    black = lib.mat_basic("rubber", (0.015, 0.015, 0.017), rough=0.45)
    # --- hood (from head geometry, smoothed and inflated)
    me = DBODY.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(DBODY.matrix_world)

    def inhead(v):
        c = v.co
        if c.z < 1.43 or abs(c.x) > 0.14 or c.y < -0.235 or c.y > 0.13:
            return False
        if c.z < 1.53 and c.y > 0.0 and abs(c.x) > 0.06:
            return False
        return True
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(inhead(v) for v in f.verts)], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    for i in range(14):
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * 0.011
    for i in range(6):
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    opening = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.y < -0.03 and (c.x / 0.072) ** 2 + ((c.z - 1.538) / 0.094) ** 2 < 1.0:
            opening.append(f)
    bmesh.ops.delete(bm, geom=opening, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    hme = bpy.data.meshes.new("hood")
    bm.to_mesh(hme)
    bm.free()
    hood = new_obj("hood", hme, g)
    for p in hme.polygons:
        p.use_smooth = True
    sol = hood.modifiers.new("sol", 'SOLIDIFY')
    sol.thickness = 0.004
    neo, nb = lib.mat_new("neoprene")
    out = nb.n("ShaderNodeOutputMaterial")
    tc = nb.n("ShaderNodeTexCoord")
    nz = nb.n("ShaderNodeTexNoise", {"Vector": tc.outputs["Object"], "Scale": 400.0, "Detail": 2})
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Base Color": (0.018, 0.018, 0.02), "Roughness": 0.55})
    bmp = nb.n("ShaderNodeBump", {"Strength": 0.15, "Height": nz.outputs[0]})
    nb.link(bmp.outputs[0], bs.inputs["Normal"])
    nb.link(bs.outputs[0], out.inputs[0])
    hme.materials.append(neo)
    # --- mask
    ol = mask_outline()
    cy, cz = -0.2, 1.586
    bm = bmesh.new()
    loops = [outline_loop(ol, cy - 0.024, 1.0, cz), outline_loop(ol, cy - 0.019, 1.04, cz), outline_loop(ol, cy - 0.012, 1.06, cz),
             outline_loop(ol, cy + 0.012, 1.13, cz), outline_loop(ol, cy + 0.033, 1.17, cz)]
    bm_loft_loops(bm, loops)
    mme = bpy.data.meshes.new("mask")
    bm.to_mesh(mme)
    bm.free()
    mask = new_obj("mask", mme, g)
    for p in mme.polygons:
        p.use_smooth = True
    s2 = mask.modifiers.new("sol", 'SOLIDIFY')
    s2.thickness = 0.003
    mme.materials.append(black)
    # glass
    bm = bmesh.new()
    gv = [bm.verts.new(p) for p in outline_loop(ol, cy - 0.021, 0.97, cz)]
    bm.faces.new(gv)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    gme = bpy.data.meshes.new("mask_glass")
    bm.to_mesh(gme)
    bm.free()
    glass = new_obj("mask_glass", gme, g)
    gm, nb = lib.mat_new("glass")
    out = nb.n("ShaderNodeOutputMaterial")
    lwn = nb.n("ShaderNodeLayerWeight", {"Blend": 0.12})
    gl = nb.n("ShaderNodeBsdfGlossy", {"Roughness": 0.03})
    trn = nb.n("ShaderNodeBsdfTransparent", {"Color": (0.9, 0.97, 1.0)})
    mx = nb.n("ShaderNodeMixShader")
    nb.link(nb.math("ADD", nb.math("MULTIPLY", lwn.outputs["Fresnel"], 0.85), 0.08), mx.inputs[0])
    nb.link(trn.outputs[0], mx.inputs[1])
    nb.link(gl.outputs[0], mx.inputs[2])
    nb.link(mx.outputs[0], out.inputs[0])
    gm.surface_render_method = 'BLENDED'
    gme.materials.append(gm)
    # strap
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1.0, depth=1.0, end_fill_type='NOTHING')
    strap = bpy.context.active_object
    strap.name = "mask_strap"
    put(strap, g)
    strap.location = (0, -0.035, 1.605)
    strap.scale = (0.112, 0.135, 0.018)
    strap.rotation_euler = (math.radians(-12), 0, 0)
    strap.data.materials.append(black)
    lib.apply_mods(strap)
    bpy.context.view_layer.update()
    strap.data.transform(strap.matrix_basis)
    strap.matrix_basis = Matrix()
    # cut strap front (inside mask area)
    bm = bmesh.new()
    bm.from_mesh(strap.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < -0.12], context='FACES')
    bm.to_mesh(strap.data)
    bm.free()
    sol3 = strap.modifiers.new("sol", 'SOLIDIFY')
    sol3.thickness = 0.003
    # --- regulator
    reg_parts = []
    rc = V((-0.004, -0.222, 1.492))
    body = prim("cyl", "reg_body", g, loc=rc, rot=(math.pi / 2, 0, 0), scale=(0.031, 0.031, 0.02), vertices=24)
    cover = prim("cyl", "reg_cover", g, loc=rc + V((0, -0.022, 0)), rot=(math.pi / 2, 0, 0), scale=(0.026, 0.026, 0.004), vertices=24)
    tee = prim("cube", "reg_tee", g, loc=rc + V((0, -0.004, -0.032)), scale=(0.032, 0.012, 0.011))
    mp = prim("cyl", "reg_mouth", g, loc=rc + V((0, 0.03, -0.002)), rot=(math.pi / 2, 0, 0), scale=(0.016, 0.009, 0.02), vertices=16)
    port = prim("cyl", "reg_port", g, loc=rc + V((-0.035, 0.0, 0.0)), rot=(0, math.pi / 2, 0), scale=(0.011, 0.011, 0.016), vertices=12)
    greym = lib.mat_basic("reg_grey", (0.12, 0.12, 0.13), rough=0.35)
    for o in (body, tee, mp, port):
        o.data.materials.append(black)
    cover.data.materials.append(greym)
    reg = lib.join([body, cover, tee, mp, port], "regulator")
    for p in reg.data.polygons:
        p.use_smooth = True
    # hose
    cu = bpy.data.curves.new("hose", 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 0.0085
    cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER')
    pts = [V((-0.05, -0.222, 1.492)), V((-0.115, -0.17, 1.43)), V((-0.135, -0.02, 1.43)), V((-0.11, 0.08, 1.47))]
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    hose = new_obj("reg_hose", cu, g)
    cu.materials.append(black)
    # bubble emitter
    emit = bpy.data.objects.new("bubble_emitter", None)
    g.objects.link(emit)
    emit.location = rc + V((0, -0.006, -0.045))
    for o in (hood, mask, glass, strap, reg, hose, emit):
        parent_to_bone(o, DIV, "Head")
    # --- fins (in diver collection: stay on at the boat too)
    fins = []
    finm = lib.mat_basic("fin_m", (0.02, 0.022, 0.025), rough=0.35)
    for side, bone in ((1, "LeftFoot"), (-1, "RightFoot")):
        secs = [(0.0, 0, 0.05, 0.058, 0.05), (0.1, 0, 0.048, 0.062, 0.048), (0.19, 0, 0.035, 0.058, 0.032), (0.25, 0, 0.026, 0.075, 0.012),
                (0.4, 0, 0.022, 0.1, 0.007), (0.58, 0, 0.018, 0.112, 0.005), (0.7, 0, 0.016, 0.115, 0.004), (0.72, 0, 0.016, 0.1, 0.003)]
        f = lib.loft(f"fin{side}", secs, C["diver"], ring=16)
        f.rotation_euler = (0, 0, -math.pi / 2)
        f.location = (side * 0.172, 0.05, 0.0)
        lib.apply_mods(f)
        bpy.context.view_layer.update()
        f.data.transform(f.matrix_basis)
        f.matrix_basis = Matrix()
        f.data.materials.append(finm)
        parent_to_bone(f, DIV, bone)
        fins.append(f)
    # --- torch on the back of the right hand (Goodman style)
    tc_ = C["torch"]
    hand_dir = V((-0.2, -0.3, -0.93)).normalized()
    tcen = V((-0.488, -0.125, 0.86))
    tq = hand_dir.to_track_quat('Z', 'Y')
    torch = prim("cyl", "torch", tc_, loc=tcen, scale=(0.021, 0.021, 0.08), vertices=20)
    torch.rotation_mode = 'QUATERNION'
    torch.rotation_quaternion = tq
    torch.data.materials.append(lib.mat_basic("torch_body", (0.02, 0.02, 0.02), rough=0.3))
    lens = prim("cyl", "torch_lens", tc_, loc=tcen + hand_dir * 0.081, scale=(0.019, 0.019, 0.003), vertices=20)
    lens.rotation_mode = 'QUATERNION'
    lens.rotation_quaternion = tq
    lm, nb = lib.mat_new("torch_lens_m")
    out = nb.n("ShaderNodeOutputMaterial")
    ob = nb.n("ShaderNodeObjectInfo")
    sepc = nb.n("ShaderNodeSeparateColor", {"Color": ob.outputs["Color"]})
    em = nb.n("ShaderNodeEmission", {"Color": (0.85, 0.93, 1.0), "Strength": nb.math("MULTIPLY", sepc.outputs[0], 60.0)})
    nb.link(em.outputs[0], out.inputs[0])
    lens.data.materials.append(lm)
    spot = new_obj("torch_spot", bpy.data.lights.new("torch_spot", 'SPOT'), tc_)
    spot.data.energy = 0.0
    spot.data.spot_size = math.radians(38)
    spot.data.spot_blend = 0.55
    spot.data.color = (0.85, 0.93, 1.0)
    spot.data.shadow_soft_size = 0.02
    spot.location = tcen + hand_dir * 0.09
    spot.rotation_mode = 'QUATERNION'
    spot.rotation_quaternion = (-hand_dir).to_track_quat('Z', 'Y')
    for o in (torch, lens, spot):
        parent_to_bone(o, DIV, "RightHand")
    # --- outline (inverted hull)
    ol_o = DBODY.copy()
    ol_o.name = "diver_outline"
    C["outline"].objects.link(ol_o)
    ol_o.parent = DIV
    sm = ol_o.modifiers.new("shell", 'SOLIDIFY')
    sm.thickness = 0.011
    sm.offset = 1.0
    sm.use_flip_normals = True
    gold, nb = lib.mat_new("gold_outline")
    out = nb.n("ShaderNodeOutputMaterial")
    ob = nb.n("ShaderNodeObjectInfo")
    sepc = nb.n("ShaderNodeSeparateColor", {"Color": ob.outputs["Color"]})
    em = nb.n("ShaderNodeEmission", {"Color": (1.0, 0.62, 0.18), "Strength": nb.math("MULTIPLY", sepc.outputs[0], 12.0)})
    nb.link(em.outputs[0], out.inputs[0])
    gold.use_backface_culling = True
    ol_o.material_slots[0].link = 'OBJECT'
    ol_o.material_slots[0].material = gold
    ol_o.color = (1, 1, 1, 1)
    # bubbles
    bub = new_obj("bubbles", bpy.data.meshes.new("bubbles"), C["bubbles"])
    bmd = lib.add_gn(bub, sets.gn_bubbles())
    getattr(bmd.properties.inputs, gn_id(bmd, "Emitter")).value = emit
    return {"hood": hood, "mask": mask, "reg": reg, "emit": emit, "torch": torch, "lens": lens, "spot": spot,
            "outline": ol_o, "bubbles": bub, "bub_md": bmd, "fins": fins}


GEAR = build_gear()
log("gear")

# rest-pose reference points (metres, character frame)
P_EYES = V((0.0, -0.17, 1.586))
P_FWD = V((0.0, -0.8, 1.586))
P_REG = V((0.0, -0.235, 1.47))
P_RPALM = V((-0.445, -0.13, 0.78))
P_LPALM = V((0.435, -0.13, 0.78))
P_CHEST = V((0.0, -0.12, 1.25))
P_HIPS = V((0.0, -0.06, 0.94))
P_HEAD = V((0.0, -0.06, 1.6))

# =====================================================================  shot table
CUTS = [("S01", 0.0), ("S02", 0.8), ("S03", 1.7), ("S04", 3.6), ("S05", 4.9), ("S06", 5.76), ("S07", 7.0), ("S08", 7.98),
        ("S09", 9.2), ("S10", 9.76), ("S11", 10.34), ("S12", 11.7), ("S13", 12.52), ("S14", 14.0), ("S15", 14.7),
        ("S16", 16.06), ("S17", 17.2), ("S18", 18.24), ("S19", 19.26), ("S20", 20.48), ("S21", 21.46), ("S22", 23.0),
        ("S23", 24.44), ("S24", 25.24), ("S25", 26.36), ("S26", 27.1), ("S27", 28.14), ("S28", 29.08), ("S29", 30.4),
        ("S30", 31.9)]
LAST_FRAME = 809
RANGES = {}
for i, (n, t) in enumerate(CUTS):
    s = sec2f(t)
    e = sec2f(CUTS[i + 1][1]) - 1 if i + 1 < len(CUTS) else LAST_FRAME
    RANGES[n] = (s, e)

SHOT_SPEC = {
    # name: (collections, world, grade)
    "S01": (["uw", "diver", "gear", "bubbles", "fish"], "uw", "uw"),
    "S02": (["uw", "diver", "gear", "bubbles"], "uw", "uw"),
    "S03": (["xsec", "diver", "gear"], "xsec", "xsec"),
    "S04": (["uw", "diver", "gear", "bubbles", "whale", "fish"], "uw", "uw"),
    "S05": (["uw", "diver", "gear", "bubbles", "whale", "fish"], "uw", "uw"),
    "S06": (["uw", "whale", "fish"], "close", "uw"),
    "S07": (["mouth", "diver", "gear", "bubbles"], "dark", "dark"),
    "S08": (["shark"], "shark", "cold"),
    "S09": (["mouth", "diver", "gear", "bubbles", "torch"], "dark", "dark"),
    "S10": (["mouth", "diver", "gear", "bubbles", "torch"], "dark", "dark"),
    "S11": (["mouth", "diver", "gear", "bubbles", "torch"], "dark", "dark"),
    "S12": (["mouth", "diver", "gear", "bubbles", "torch"], "dark", "dark"),
    "S13": (["whale_xray", "diver", "gear"], "xray", "xray"),
    "S14": (["uw", "whale", "fish"], "uw", "uw"),
    "S15": (["uw", "whale", "fish"], "uw", "uw"),
    "S16": (["uw", "whale", "fish", "diver", "gear", "bubbles"], "uw", "uw"),
    "S17": (["uw", "whale", "fish"], "uw", "uw"),
    "S18": (["mouth", "diver", "gear", "bubbles", "torch"], "dark", "dark"),
    "S19": (["mouth", "diver", "gear", "bubbles", "torch"], "dark", "dark"),
    "S20": (["mouth", "diver", "gear", "bubbles", "torch"], "dark", "dark"),
    "S21": (["memory"], "memory", "warm"),
    "S22": (["uw", "whale"], "uw", "uw"),
    "S23": (["uw", "whale"], "uw", "uw"),
    "S24": (["surface", "whale", "boat", "deckhand"], "sky", "day"),
    "S25": (["surface", "whale", "boat"], "sky", "day"),
    "S26": (["surface", "whale", "boat", "diver", "gear"], "sky", "day"),
    "S27": (["surface", "boat", "diver", "gear", "deckhand"], "sky", "day"),
    "S28": (["surface", "boat", "diver", "gear", "deckhand"], "sky", "day"),
    "S29": (["surface", "boat", "diver", "deckhand"], "sky", "day"),
    "S30": (["surface", "boat", "whale", "diver", "deckhand"], "sky", "day"),
}

CAMS = {}
SHOT_COLL = {}
for n, (s, e) in RANGES.items():
    sc_ = coll("C_" + n)
    SHOT_COLL[n] = sc_
    MASTER.collection.children.link(sc_)
    cd = bpy.data.cameras.new(n + "_cam")
    cd.sensor_width = 36
    cd.clip_start = 0.02
    cd.clip_end = 3000
    cam = new_obj(n + "_cam", cd, sc_)
    cam.rotation_mode = 'QUATERNION'
    CAMS[n] = cam


def key_cam(cam, f, loc, target, lens=None, focus=None, fstop=None, roll=0.0, shake=0.0, shake_f=1.0):
    loc = V(loc)
    target = V(target)
    if shake:
        t = f / 24.0 * shake_f
        sv = V((noise.noise(V((t * 3.1, 0.3, 1.7))), noise.noise(V((t * 3.3, 5.1, 2.2))), noise.noise(V((t * 2.9, 9.4, 0.4)))))
        loc = loc + sv * shake
        target = target + sv * shake * 0.6
    d = target - loc
    q = d.to_track_quat('-Z', 'Y')
    if roll:
        q = q @ Quaternion((0, 0, 1), roll)
    cam.location = loc
    cam.rotation_quaternion = q
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_quaternion", frame=f)
    cd = cam.data
    if lens is not None:
        cd.lens = lens
        cd.keyframe_insert("lens", frame=f)
    if focus is not None:
        cd.dof.use_dof = True
        cd.dof.focus_distance = focus if not isinstance(focus, Vector) else (focus - loc).length
        cd.dof.keyframe_insert("focus_distance", frame=f)
    if fstop is not None:
        cd.dof.aperture_fstop = fstop
        cd.dof.keyframe_insert("aperture_fstop", frame=f)


def key_diver(f, loc, rot, spec, twist=None):
    lib.key_obj(DIV, f, loc=V(loc), rot=rot)
    lib.pose(DIV, spec, frame=f, twist=twist)


def key_deck(f, loc, rot, spec):
    lib.key_obj(DECK, f, loc=V(loc), rot=rot)
    lib.pose(DECK, spec, frame=f)


def key_whale(f, mouth_world, yaw=0.0, pitch=0.0, roll=0.0, close=0.0, mouth_local=V((0, -0.72, 0.28)), obj=None):
    R = (Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(pitch, 3, 'X') @ Matrix.Rotation(roll, 3, 'Y'))
    org = V(mouth_world) - R @ (WS * V(mouth_local))
    for o in ([obj] if obj else [WHALE]):
        o.location = org
        o.rotation_euler = R.to_euler('XYZ')
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_euler", frame=f)
    JAW.value = close
    JAW.keyframe_insert("value", frame=f)
    return org, R


def whale_pt(local):
    """World position of a whale mesh-local point given WHALE's current transform."""
    return WHALE.matrix_world @ V(local)


def key_school(f, loc, rot=(0, 0, 0), density=1.0, speed=1.3, scale=1.0):
    lib.key_obj(SCHOOL, f, loc=V(loc), rot=rot, scale=scale)
    gn_key(SCHOOL_MD, "Density", density, f)
    gn_key(SCHOOL_MD, "Speed", speed, f)


def key_light(lt, f, energy):
    lt.data.energy = energy
    lt.data.keyframe_insert("energy", frame=f)


def key_color(o, f, val):
    o.color = (val, val, val, val)
    o.keyframe_insert("color", frame=f)


def key_bubbles(f, on=1.0, drift=(0, 0, 0)):
    gn_key(GEAR["bub_md"], "On", on, f)
    gn_key(GEAR["bub_md"], "Drift", V(drift), f)


def update():
    bpy.context.view_layer.update()


def goto(f):
    MASTER.frame_set(f)


EXTRA_LIGHTS = {}


def shot_light(shot, name, kind, loc, energy, color=(1, 1, 1), size=0.5, target=None, spot=None):
    ld = bpy.data.lights.new(shot + "_" + name, kind)
    ld.energy = energy
    ld.color = color
    if kind in ('POINT', 'SPOT'):
        ld.shadow_soft_size = size
    if kind == 'AREA':
        ld.size = size
    if kind == 'SPOT' and spot:
        ld.spot_size = math.radians(spot)
        ld.spot_blend = 0.6
    o = new_obj(shot + "_" + name, ld, SHOT_COLL[shot])
    o.location = loc
    if target is not None:
        o.rotation_euler = (V(target) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    EXTRA_LIGHTS[shot + "_" + name] = o
    return o


def frames(n):
    s, e = RANGES[n]
    for f in range(s, e + 1):
        u = (f - s) / 24.0
        p = (f - s) / max(1, (e - s))
        yield f, u, p


SF = sets.floor_h
M0 = sets.MOUTH0
S0 = sets.SURF0
UWSUN = UW["sun"]

# ---------------------------------------------------------------------------------- S01
def shot_S01():
    n = "S01"
    cam = CAMS[n]
    for f, u, p in frames(n):
        t = (f - 1) / 24
        y0 = 1.25 - 0.38 * u
        key_diver(f, (0.05 * math.sin(t * 1.4), y0, 0.95 + 0.03 * math.sin(t * 1.7)), (math.radians(84), 0.06 * math.sin(t * 1.2), math.radians(4)),
                  poses.swim(t + 0.2, kick=0.8))
        key_bubbles(f, 1.0, (0, -0.38, 0))
        c = V((0, y0 - 0.85, 0.95))
        key_cam(cam, f, c + V((-2.35 + 0.25 * p, -2.4 + 0.35 * p, -0.35)), c + V((0, 0, 0.45)), lens=26, focus=2.9, fstop=4.0, shake=0.01)
        key_school(f, (4, -14, 6.0), (0, 0, math.radians(30)), density=0.5)


# ---------------------------------------------------------------------------------- S02
def shot_S02():
    n = "S02"
    cam = CAMS[n]
    LOB = UW["lobster"]
    L = LOB.location.copy()
    L0rot = LOB.rotation_euler.copy()
    rot = (math.radians(70), 0.0, math.radians(-15))
    # solve diver location so the palm meets the lobster at full reach
    s, e = RANGES[n]
    goto(s)
    key_diver(s, (0, 0, 0), rot, poses.reach(0, 1.0))
    update()
    palm = posed_point(DIV, "RightHand", P_RPALM) - DIV.location
    base = L + V((0, 0, 0.07)) - palm
    grab_u = 0.36
    held = None
    for f, u, p in frames(n):
        t = (f - 1) / 24
        goto(f)
        if u < grab_u:
            r = lerp(0.35, 1.0, ease(u / grab_u))
            loc = base + V((0, 0.12, 0.22)) * (1 - ease(u / grab_u))
        else:
            k = ease((u - grab_u) / 0.5)
            r = lerp(1.0, 0.55, k)
            loc = base + V((0, 0.05, 0.38)) * k
        key_diver(f, loc, rot, poses.reach(t, r))
        key_bubbles(f, 1.0, (0, 0, 0))
        update()
        pp = posed_point(DIV, "RightHand", P_RPALM)
        if u >= grab_u:
            if held is None:
                held = L - pp
            lib.key_obj(LOB, f, loc=pp + held, rot=(L0rot.x + 0.4 * (u - grab_u), L0rot.y, L0rot.z))
        else:
            lib.key_obj(LOB, f, loc=L, rot=L0rot)
        key_cam(cam, f, L + V((-0.75 + 0.1 * p, -0.62 + 0.12 * p, 0.1 + 0.04 * p)), L + V((0.0, 0.0, 0.16)), lens=30, focus=0.95, fstop=2.8, shake=0.004)
    # restore lobster outside this shot
    for f in (s - 1, e + 1):
        lib.key_obj(LOB, f, loc=L, rot=L0rot)


# ---------------------------------------------------------------------------------- S03 cross-section
def shot_S03():
    n = "S03"
    cam = CAMS[n]
    X0 = sets.XSEC0
    s, e = RANGES[n]
    dpos = X0 + V((-4.4, 4.0, 1.1))
    ruler_x = X0 + V((-2.2, 0.5, 0))
    top_z = sets.SURF_Z
    bot_z = 1.0
    for f, u, p in frames(n):
        t = (f - 1) / 24
        key_diver(f, dpos + V((0.25 * u, 0, 0.03 * math.sin(t * 2))), (math.radians(90), 0, math.radians(90)), poses.swim(t, kick=0.7))
        # ruler grows downward
        g = ease((u - 0.05) / 0.5)
        h = max(0.001, (top_z - bot_z) * g)
        XS["bar"].location = ruler_x + V((0, 0, top_z - h))
        XS["bar"].scale = (1, 1, h)
        XS["capT"].location = ruler_x + V((0, 0, top_z))
        XS["capB"].location = ruler_x + V((0, 0, top_z - h))
        for o in (XS["bar"], XS["capT"], XS["capB"]):
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
        ts = ease((u - 0.4) / 0.25)
        XS["text"].location = ruler_x + V((0.85, 0, (top_z + bot_z) / 2))
        XS["text"].scale = (max(0.001, ts),) * 3
        XS["text"].keyframe_insert("location", frame=f)
        XS["text"].keyframe_insert("scale", frame=f)
        ctr = X0 + V((-2.4, 0, 7.6))
        key_cam(cam, f, ctr + V((1.5 - 1.2 * p, -31.0 + 2.0 * p, 1.5)), ctr + V((0, 5, 0)), lens=50, fstop=16, focus=33.0)


# ---------------------------------------------------------------------------------- S04 huge shadow
def shot_S04():
    n = "S04"
    cam = CAMS[n]
    for f, u, p in frames(n):
        t = (f - 1) / 24
        dl = V((0.0, 0.2, 1.15 + 0.03 * math.sin(t * 2)))
        key_diver(f, dl, (math.radians(62), 0.05 * math.sin(t), math.radians(180 + 10)), poses.swim(t, kick=0.4, arms="hover", look=0.5))
        key_bubbles(f, 1.0, (0, 0, 0))
        mouth = V((0.6, -12.5 + 4.0 * u, 7.2 - 1.4 * u))
        key_whale(f, mouth, yaw=math.radians(180 + 6), pitch=math.radians(-14), close=0.0)
        key_light(UWSUN, f, lerp(7.0, 2.2, smooth((u - 0.3) / 0.9)))
        sh = 0.006 + 0.05 * smooth((u - 1.05) / 0.15)
        key_cam(cam, f, V((0.7, 3.2 - 0.4 * p, 0.45)), V((0.15, -5.0, 4.6)), lens=20, focus=3.4, fstop=5.6, shake=sh, shake_f=2.0)
        key_school(f, (0, -8, 4.0), (0, 0, math.radians(95)), density=0.6)


# ---------------------------------------------------------------------------------- S05 mouth rushing
def shot_S05():
    n = "S05"
    cam = CAMS[n]
    for f, u, p in frames(n):
        t = (f - 1) / 24
        key_diver(f, V((0.4, 0.3, 1.0)), (math.radians(40), 0.4, math.radians(200)), poses.tumble(t * 0.5))
        key_bubbles(f, 1.0, (0, 0, 0))
        mouth = V((0.3, -6.5 + 7.5 * ease(u / 0.86), 3.1 - 0.5 * u))
        key_whale(f, mouth, yaw=math.radians(180 + 4), pitch=math.radians(-2), close=0.0)
        key_light(UWSUN, f, 2.5)
        key_cam(cam, f, V((0.9, 3.6, 0.7)), V((0.2, -4.0, 2.4)), lens=20, focus=3.0, fstop=4.0, shake=0.03, shake_f=2.5)
        key_school(f, (0.3, -3.0, 2.4), (0, 0, math.radians(90)), density=1.0, speed=2.5)


# ---------------------------------------------------------------------------------- S06 jaws close (inside looking out)
def shot_S06():
    n = "S06"
    cam = CAMS[n]
    w = W["close"]
    bg = w.node_tree.nodes["BG"]
    for f, u, p in frames(n):
        mouth = V((0.0, -2.0, 3.0))
        org, R = key_whale(f, mouth, yaw=math.radians(180), pitch=math.radians(-3), close=smooth((u - 0.12) / 0.62))
        M = Matrix.Translation(org) @ R.to_4x4() @ Matrix.Scale(WS, 4)
        c_loc = M @ V((0.0, -0.6, 0.258))
        c_tgt = M @ V((0.0, -1.5, 0.52))
        dark = smooth((u - 0.3) / 0.6)
        key_light(UWSUN, f, lerp(2.5, 0.0, dark))
        bg.inputs[1].default_value = lerp(1.0, 0.0, dark)
        bg.inputs[1].keyframe_insert("default_value", frame=f)
        key_cam(cam, f, c_loc, c_tgt, lens=16, focus=3.0, fstop=8.0, shake=0.02 + 0.03 * smooth(u / 0.3), shake_f=2.0)
        key_school(f, mouth + V((0, 6, 0)), (0, 0, math.radians(90)), density=0.8, speed=2.0)


# ---------------------------------------------------------------------------------- mouth set helpers
def mouth_diver(f, t, base, rot=(0, 0, 0), **kw):
    spec = poses.curled(t, **kw)
    key_diver(f, base, rot, spec)
    return spec


def face_cam(n, f, dist, side=0.0, up=0.0, lens=55, fstop=2.0, shake=0.004, tgt_off=V((0, 0, 0))):
    eye = posed_point(DIV, "Head", P_EYES)
    fwd = (posed_point(DIV, "Head", P_FWD) - eye).normalized()
    upv = (posed_point(DIV, "Head", P_EYES + V((0, 0, 0.3))) - eye).normalized()
    rgt = fwd.cross(upv).normalized()
    loc = eye + fwd * dist + rgt * side + upv * up
    key_cam(CAMS[n], f, loc, eye + tgt_off, lens=lens, focus=(eye - loc).length, fstop=fstop, shake=shake)
    return eye, fwd, upv, rgt


MB = M0 + V((0.0, 0.0, 0.3))  # diver base in the mouth


def shot_S07():
    n = "S07"
    lt = shot_light(n, "rim", 'SPOT', M0 + V((0, 0, 0)), 0, (0.6, 0.75, 1.0), size=0.3, spot=40)
    lt2 = shot_light(n, "fill", 'POINT', M0, 0, (1.0, 0.5, 0.5), size=0.4)
    for f, u, p in frames(n):
        t = (f - 1) / 24
        goto(f)
        mouth_diver(f, t, MB, rot=(0, 0, math.radians(-15)), head_up=0.85, breath=1.5)
        key_bubbles(f, 1.0)
        update()
        eye, fwd, upv, rgt = face_cam(n, f, lerp(0.85, 0.6, ease(p)), side=0.08, up=-0.03, lens=60, fstop=2.2)
        lt.location = eye + rgt * 0.6 + upv * 0.35 + fwd * 0.3
        lt.rotation_euler = (eye - lt.location).to_track_quat('-Z', 'Y').to_euler()
        lt.keyframe_insert("location", frame=f)
        lt.keyframe_insert("rotation_euler", frame=f)
        key_light(lt, f, 6.0)
        lt2.location = eye + fwd * 0.6 - upv * 0.4 - rgt * 0.3
        lt2.keyframe_insert("location", frame=f)
        key_light(lt2, f, 0.8)


# ---------------------------------------------------------------------------------- S08 shark (imagined)
def shot_S08():
    n = "S08"
    cam = CAMS[n]
    shark = SH["shark"]
    shark.rotation_mode = 'XYZ'
    for f, u, p in frames(n):
        k = ease(min(1, u / 1.15)) ** 1.3
        pos = sets.SHARK0 + V((lerp(6.5, 0.55, k), lerp(0.8, 0.0, k), lerp(-0.5, 0.1, k)))
        yaw = math.radians(180) + 0.16 * math.sin(u * 11) * (1 - k * 0.6)
        lib.key_obj(shark, f, loc=pos, rot=(0.1 * math.sin(u * 5), math.radians(-6), yaw))
        key_cam(cam, f, sets.SHARK0 + V((-1.8, -0.3, 0.35)), sets.SHARK0 + V((4, 0.2, 0.15)), lens=24, focus=max(0.8, (pos - (sets.SHARK0 + V((-1.8, 0, 0)))).length - 1.3),
                fstop=2.8, shake=0.02 + 0.06 * k, shake_f=3.0)


# ---------------------------------------------------------------------------------- S09 torch on
def shot_S09():
    n = "S09"
    cam = CAMS[n]
    for f, u, p in frames(n):
        t = (f - 1) / 24
        goto(f)
        mouth_diver(f, t, MB, rot=(0, 0, math.radians(-30)), head_up=0.4, arm_reach=0.8)
        key_bubbles(f, 1.0)
        on = 0.0 if u < 0.13 else (0.35 if u < 0.17 else (0.0 if u < 0.2 else 1.0))
        key_light(GEAR["spot"], f, 55.0 * on)
        key_color(GEAR["lens"], f, on)
        update()
        h = posed_point(DIV, "RightHand", P_RPALM)
        hd = (posed_point(DIV, "RightHand", P_RPALM + V((-0.2, -0.3, -0.93)) * 0.3) - h).normalized()
        side = hd.cross(V((0, 0, 1))).normalized()
        loc = h - hd * 0.55 + side * 0.3 + V((0, 0, 0.22))
        key_cam(cam, f, loc + side * (0.06 * p), h + hd * 1.2, lens=24, focus=(h - loc).length, fstop=2.8, shake=0.004)


# ---------------------------------------------------------------------------------- S10 baleen touch
TOUCH_BALEEN = poses.curled(0.0, head_up=0.6)
TOUCH_BALEEN.update({"RightArm": V((-0.85, -0.45, 0.25)).normalized(), "RightForeArm": V((-0.75, -0.5, 0.4)).normalized(),
                     "RightHand": V((-0.6, -0.5, 0.6)).normalized()})


def shot_S10():
    n = "S10"
    cam = CAMS[n]
    s, e = RANGES[n]
    target = M0 + V((0.35, -1.14, 1.42))
    goto(s)
    key_diver(s, (0, 0, 0), (0, 0, math.radians(-20)), TOUCH_BALEEN)
    update()
    palm = posed_point(DIV, "RightHand", P_RPALM) - DIV.location
    base = target - palm
    for f, u, p in frames(n):
        t = (f - 1) / 24
        goto(f)
        k = ease(u / 0.4)
        spec = dict(TOUCH_BALEEN)
        key_diver(f, base + V((0.0, 0.18, -0.05)) * (1 - k), (0, 0, math.radians(-20)), spec)
        key_bubbles(f, 1.0)
        key_light(GEAR["spot"], f, 55.0)
        key_color(GEAR["lens"], f, 1.0)
        update()
        key_cam(cam, f, target + V((0.75 - 0.08 * p, 0.55, -0.12)), target + V((-0.05, -0.05, 0.05)), lens=35, focus=0.95, fstop=2.2, shake=0.004)


# ---------------------------------------------------------------------------------- S11 tongue touch
TOUCH_DOWN = poses.curled(0.0, head_up=0.3)
TOUCH_DOWN.update({"RightArm": V((-0.3, -0.65, -0.7)).normalized(), "RightForeArm": V((-0.15, -0.55, -0.82)).normalized(),
                   "RightHand": V((-0.05, -0.45, -0.9)).normalized(), "Spine": V((0, -0.55, 1)).normalized(), "Spine01": V((0, -0.5, 1)).normalized()})


def shot_S11():
    n = "S11"
    cam = CAMS[n]
    s, e = RANGES[n]
    tx, ty = 0.55, 0.35
    tz = M0.z + (0.35 * math.exp(-(ty / 1.6) ** 2) - 0.15 + 0.08 * noise.noise(V((tx / 1.3, ty / 1.3, 1.0))) + 0.03 * noise.noise(V((tx * 2.5, ty * 2.5, 5.0))))
    target = M0 + V((tx, ty, 0)) + V((0, 0, tz - M0.z + 0.025))
    goto(s)
    key_diver(s, (0, 0, 0), (0, 0, math.radians(200)), TOUCH_DOWN)
    update()
    palm = posed_point(DIV, "RightHand", P_RPALM) - DIV.location
    base = target - palm
    for f, u, p in frames(n):
        t = (f - 1) / 24
        goto(f)
        k = ease(u / 0.45)
        press = 0.02 * math.sin(max(0, u - 0.45) * 5)
        key_diver(f, base + V((0.0, 0.0, 0.16 * (1 - k) - press)), (0, 0, math.radians(200)), TOUCH_DOWN)
        key_bubbles(f, 1.0)
        key_light(GEAR["spot"], f, 55.0)
        key_color(GEAR["lens"], f, 1.0)
        key_cam(cam, f, target + V((0.55 - 0.1 * p, -0.42 + 0.05 * p, 0.14)), target + V((0, 0, 0.05)), lens=32, focus=0.72, fstop=2.0, shake=0.003)


# ---------------------------------------------------------------------------------- S12 inside, outline glow
def shot_S12():
    n = "S12"
    cam = CAMS[n]
    for f, u, p in frames(n):
        t = (f - 1) / 24
        goto(f)
        mouth_diver(f, t, MB, rot=(0, 0, math.radians(-70)), head_up=0.3, arm_reach=0.5)
        key_bubbles(f, 1.0)
        key_light(GEAR["spot"], f, 45.0)
        key_color(GEAR["lens"], f, 1.0)
        key_color(GEAR["outline"], f, ease(u / 0.35))
        c = MB + V((0, 0, 0.35))
        d = lerp(2.6, 4.6, ease(p))
        key_cam(cam, f, c + V((-d * 0.95, -d * 0.25, 0.55 + 0.25 * p)), c + V((0, 0, -0.05)), lens=24, focus=d, fstop=4.0, shake=0.004)


# ---------------------------------------------------------------------------------- S13 x-ray reveal
def shot_S13():
    n = "S13"
    cam = CAMS[n]
    for f, u, p in frames(n):
        t = (f - 1) / 24
        goto(f)
        org, R = key_whale(f, V((0, 0, 0)), yaw=math.radians(-90), pitch=math.radians(4), close=1.0, obj=WX)
        Mw = Matrix.Translation(org) @ R.to_4x4() @ Matrix.Scale(WS, 4)
        inside = Mw @ V((0.0, -0.6, 0.2))
        key_diver(f, inside + V((0, 0, -0.55)), (0, 0, math.radians(-90)), poses.curled(t, head_up=0.2))
        key_color(GEAR["outline"], f, 1.0)
        center = Mw @ V((0, -0.05, 0.1))
        k = ease(p)
        tgt = inside.lerp(center, k)
        d = lerp(5.0, 28.0, k)
        ang = math.radians(lerp(-70, -105, k))
        loc = tgt + V((math.cos(ang) * d, math.sin(ang) * d, lerp(1.0, 5.0, k)))
        key_cam(cam, f, loc, tgt, lens=35, focus=(loc - inside).length, fstop=11.0, shake=0.0)


# ---------------------------------------------------------------------------------- S14-S17 whale feeding
def shot_S14():
    n = "S14"
    cam = CAMS[n]
    for f, u, p in frames(n):
        mouth = V((-4.0 + 3.0 * u, 2.0, 7.0 + 2.6 * u))
        key_whale(f, mouth, yaw=math.radians(-90), pitch=math.radians(-28), close=0.0)
        key_light(UWSUN, f, 7.0)
        key_cam(cam, f, V((-6.0 + 0.6 * p, 12.5 - 0.4 * p, 1.2)), V((-3.5 + 0.6 * p, 0.0, 6.5)), lens=22, focus=12.0, fstop=8.0, shake=0.01)
        key_school(f, mouth + V((2.2, 0, 0.6)), (0, math.radians(-25), math.radians(-90)), density=1.0, speed=1.6)


def shot_S15():
    n = "S15"
    cam = CAMS[n]
    for f, u, p in frames(n):
        mouth = V((-1.0 - 2.6 * u, 0.0, 4.5 + 0.7 * u))
        org, R = key_whale(f, mouth, yaw=math.radians(-90), pitch=math.radians(-8), close=0.0)
        key_light(UWSUN, f, 7.0)
        cam_t = mouth + V((3.2, 0.0, -0.4))
        key_cam(cam, f, cam_t + V((-1.5, 10.5, 0.6)), cam_t, lens=26, focus=10.5, fstop=5.6, shake=0.012)
        key_school(f, V((-4.5, 0.0, 4.7)), (0, 0, math.radians(-90)), density=1.0, speed=1.0)


def shot_S16():
    n = "S16"
    cam = CAMS[n]
    for f, u, p in frames(n):
        t = (f - 1) / 24
        dpos = V((-1.5, 0.3, 2.4))
        key_diver(f, dpos + V((0, 0.0, 0.02 * math.sin(t * 2))), (math.radians(78), 0.0, math.radians(-90 + 15)), poses.swim(t, kick=0.5))
        key_bubbles(f, 1.0)
        mouth = V((7.5 - 8.5 * ease(u / 1.1), 0.2, 4.0 - 0.4 * u))
        key_whale(f, mouth, yaw=math.radians(-90), pitch=math.radians(5), close=0.55 * smooth((u - 0.8) / 0.35))
        key_light(UWSUN, f, 6.5)
        key_cam(cam, f, V((0.5 + 0.4 * p, 13.5 - 0.6 * p, 2.0)), V((0.0, 0.0, 3.3)), lens=24, focus=13.5, fstop=8.0, shake=0.01)
        key_school(f, V((-0.5, 0.2, 3.4)), (0, 0, math.radians(-90)), density=0.85, speed=1.0)


def shot_S17():
    n = "S17"
    cam = CAMS[n]
    for f, u, p in frames(n):
        mouth = V((-2.0 - 1.0 * u, 0.0, 4.0 + 0.2 * u))
        org, R = key_whale(f, mouth, yaw=math.radians(-90), pitch=math.radians(-4), close=0.0)
        Mw = Matrix.Translation(org) @ R.to_4x4() @ Matrix.Scale(WS, 4)
        eye = Mw @ EYE_L
        outv = (R @ V((1, 0, 0))).normalized()
        fwdv = (R @ V((0, -1, 0))).normalized()
        loc = eye + outv * lerp(4.2, 3.5, p) + fwdv * 1.3 + V((0, 0, 0.35))
        key_light(UWSUN, f, 7.0)
        key_cam(cam, f, loc, eye + fwdv * 0.5, lens=40, focus=(eye - loc).length, fstop=2.8, shake=0.006)
        key_school(f, mouth + V((-4.0, 2.0, 0.5)), (0, 0, math.radians(-90)), density=0.5, speed=1.0)


# ---------------------------------------------------------------------------------- S18-S20 breathing in the dark
def shot_S18():
    n = "S18"
    lt = shot_light(n, "rim", 'POINT', M0, 0, (0.7, 0.85, 1.0), size=0.2)
    for f, u, p in frames(n):
        t = (f - 1) / 24
        goto(f)
        mouth_diver(f, t, MB, rot=(0, 0, math.radians(-15)), head_up=0.9, breath=1.6)
        key_bubbles(f, 1.0)
        key_light(GEAR["spot"], f, 30.0)
        key_color(GEAR["lens"], f, 1.0)
        update()
        reg = posed_point(DIV, "Head", P_REG)
        eye, fwd, upv, rgt = face_cam(n, f, 0.5, side=-0.32, up=0.05, lens=50, fstop=2.0, tgt_off=V((0, 0, 0)))
        key_cam(CAMS[n], f, reg + fwd * 0.42 - rgt * 0.3 + upv * (0.02 + 0.06 * p), reg + upv * 0.12, lens=50, focus=0.5, fstop=2.0, shake=0.004)
        lt.location = reg + rgt * 0.4 + upv * 0.5 - fwd * 0.1
        lt.keyframe_insert("location", frame=f)
        key_light(lt, f, 3.0)


def shot_S19():
    n = "S19"
    lt = shot_light(n, "key", 'POINT', M0, 0, (0.75, 0.88, 1.0), size=0.3)
    for f, u, p in frames(n):
        t = (f - 1) / 24
        goto(f)
        mouth_diver(f, t, MB, rot=(0, 0, math.radians(-15)), head_up=0.85, breath=1.6)
        key_bubbles(f, 1.0)
        key_light(GEAR["spot"], f, 30.0)
        key_color(GEAR["lens"], f, 1.0)
        update()
        eye, fwd, upv, rgt = face_cam(n, f, lerp(0.62, 0.45, ease(p)), side=0.1, up=0.0, lens=60, fstop=2.0)
        lt.location = eye + fwd * 0.5 - rgt * 0.4 - upv * 0.25
        lt.keyframe_insert("location", frame=f)
        key_light(lt, f, 2.2)


def shot_S20():
    n = "S20"
    lt = shot_light(n, "warm", 'POINT', M0, 0, (1.0, 0.68, 0.38), size=0.4)
    lt2 = shot_light(n, "key", 'POINT', M0, 0, (0.75, 0.88, 1.0), size=0.3)
    for f, u, p in frames(n):
        t = (f - 1) / 24
        goto(f)
        mouth_diver(f, t, MB, rot=(0, 0, math.radians(-15)), head_up=0.75, breath=1.0)
        key_bubbles(f, 1.0)
        key_light(GEAR["spot"], f, 25.0)
        key_color(GEAR["lens"], f, 1.0)
        update()
        eye, fwd, upv, rgt = face_cam(n, f, lerp(0.48, 0.36, ease(p)), side=-0.05, up=0.01, lens=70, fstop=1.8)
        lt.location = eye + fwd * 0.45 + rgt * 0.35 + upv * 0.2
        lt.keyframe_insert("location", frame=f)
        key_light(lt, f, lerp(0.2, 6.0, ease(p)))
        lt2.location = eye + fwd * 0.5 - rgt * 0.4 - upv * 0.25
        lt2.keyframe_insert("location", frame=f)
        key_light(lt2, f, lerp(2.0, 0.6, p))


# ---------------------------------------------------------------------------------- S21 memory
def shot_S21():
    n = "S21"
    cam = CAMS[n]
    Mm = sets.MEM0
    wife, kid1, kid2 = MEM["wife"], MEM["kid1"], MEM["kid2"]
    for o in (wife, kid1, kid2):
        o.rotation_mode = 'XYZ'
    b0 = {o.name: o.location.copy() for o in (wife, kid1, kid2)}
    for f, u, p in frames(n):
        t = (f - 1) / 24
        lib.key_obj(wife, f, loc=b0["wife"] + V((0.1 * u, 0, 0)), rot=(0, 0, math.radians(-10 + 4 * math.sin(t))))
        lib.key_obj(kid1, f, loc=b0["kid1"] + V((0.5 * u, -0.1 * u, abs(math.sin(t * 7)) * 0.12)), rot=(0, 0.06 * math.sin(t * 7), math.radians(20)))
        lib.key_obj(kid2, f, loc=b0["kid2"] + V((-0.3 * u, 0, abs(math.sin(t * 6 + 1)) * 0.1)), rot=(0, 0.08 * math.sin(t * 6), math.radians(-25)))
        key_cam(cam, f, Mm + V((0.3 - 0.4 * p, -1.8 + 0.5 * p, 1.1)), Mm + V((0.0, 4.0, 1.0)), lens=50, focus=0.8, fstop=1.2, shake=0.004)


# ---------------------------------------------------------------------------------- S22-S23 rising
def shot_S22():
    n = "S22"
    cam = CAMS[n]
    for f, u, p in frames(n):
        mouth = V((0.0 + 0.6 * u, 0.0, 6.0 + 2.2 * u))
        key_whale(f, mouth, yaw=math.radians(-90), pitch=math.radians(-48), close=1.0, mouth_local=V((0, -0.62, 0.22)))
        key_light(UWSUN, f, 7.0)
        key_cam(cam, f, V((5.5, 11.0, 0.5)), V((-1.0 + 0.6 * u, 0.0, 7.5 + 1.4 * u)), lens=20, focus=12.0, fstop=8.0, shake=0.008)


def shot_S23():
    n = "S23"
    cam = CAMS[n]
    for f, u, p in frames(n):
        mouth = V((0.0, 0.0, 10.2 + 3.0 * ease(u / 0.8)))
        key_whale(f, mouth, yaw=math.radians(-90), pitch=math.radians(-62), close=1.0, mouth_local=V((0, -0.62, 0.22)))
        key_light(UWSUN, f, 7.0)
        key_cam(cam, f, V((3.0, 6.5, 9.0)), mouth + V((0, 0, 0.5)), lens=20, focus=7.0, fstop=6.0, shake=0.01)


# ---------------------------------------------------------------------------------- surface shots
WH_SURF = S0 + V((-1.0, -11.0, 0.0))   # breach point


def spray_key(i, f, T0, pos, radius=2.5, up=7.0, out=3.0, life=2.2, size=1.0, spread=0.6):
    o = SU["sprays"][i]
    md = o.modifiers[0]
    lib.key_obj(o, f, loc=V(pos))
    for nm, v in (("T0", T0), ("Radius", radius), ("Up", up), ("Out", out), ("Life", life), ("Size", size), ("Spread", spread)):
        gn_key(md, nm, v, f)


def foam_key(i, f, pos, radius, alpha):
    o = SU["foams"][i]
    lib.key_obj(o, f, loc=V(pos) + V((0, 0, 0.05)), scale=(radius, radius, 1))
    key_color(o, f, alpha)


def surface_defaults(f):
    key_boat(f)
    for i in range(3):
        spray_key(i, f, -100.0, S0)
        foam_key(i, f, S0, 1.0, 0.0)


def shot_S24():
    n = "S24"
    cam = CAMS[n]
    s, e = RANGES[n]
    T0 = (s - 1) / 24 + 0.12
    for f, u, p in frames(n):
        t = (f - 1) / 24
        surface_defaults(f)
        k = ease(min(1.0, (u - 0.05) / 0.85))
        mouth = WH_SURF + V((0, 0, lerp(-3.5, 6.2, k)))
        key_whale(f, mouth, yaw=math.radians(-75), pitch=math.radians(-72), close=1.0)
        spray_key(0, f, T0, WH_SURF + V((0, 0, 0.1)), radius=2.6, up=9.0, out=3.5, life=2.2, size=1.2, spread=0.5)
        foam_key(0, f, WH_SURF, lerp(2.0, 6.0, ease(u / 1.0)), 1.0 if u > 0.1 else 0.0)
        bp = boat_pt(f, (0.5, -0.22, DECK_Z))
        key_deck(f, bp, (0, 0, math.radians(-160)), {"Head": V((-0.3, -0.2, 1)).normalized(), "neck": V((-0.1, 0, 1)).normalized()})
        key_cam(cam, f, S0 + V((15.0 - 1.0 * p, 13.5, 1.4)), S0 + V((-1.0, -5.5, 3.2)), lens=26, focus=20.0, fstop=8.0, shake=0.02 + 0.03 * smooth((u - 0.1) / 0.3), shake_f=1.5)


def shot_S25():
    n = "S25"
    cam = CAMS[n]
    s, e = RANGES[n]
    T0 = (s - 1) / 24
    for f, u, p in frames(n):
        surface_defaults(f)
        sh = math.sin(u * 2 * math.pi * 2.2)
        mouth = WH_SURF + V((0, 0, 5.8 - 0.6 * u))
        key_whale(f, mouth, yaw=math.radians(-75) + 0.3 * sh, pitch=math.radians(-70), roll=0.35 * sh, close=1.0)
        spray_key(0, f, T0 - 1.1, WH_SURF + V((0, 0, 0.1)), radius=2.6, up=9.0, out=3.5, life=2.2, size=1.2, spread=0.5)
        spray_key(1, f, T0 + 0.1, mouth + V((0, 0, -1.5)), radius=1.4, up=3.0, out=7.0, life=1.5, size=0.8, spread=0.5)
        foam_key(0, f, WH_SURF, 6.5, 1.0)
        key_cam(cam, f, WH_SURF + V((9.0 - 1.0 * p, 8.0, 2.8)), mouth + V((0, 0, -1.5)), lens=32, focus=12.0, fstop=5.6, shake=0.02)


def shot_S26():
    n = "S26"
    cam = CAMS[n]
    s, e = RANGES[n]
    T0 = (s - 1) / 24
    for f, u, p in frames(n):
        t = (f - 1) / 24
        goto(f)
        surface_defaults(f)
        op = smooth(u / 0.25)
        mouth = WH_SURF + V((0, 0, 5.2 - 2.5 * smooth((u - 0.3) / 0.7)))
        org, R = key_whale(f, mouth, yaw=math.radians(-75), pitch=math.radians(-55 + 20 * smooth(u / 0.6)), close=1.0 - 0.85 * op)
        # diver ballistic from the mouth
        tt = max(0.0, u - 0.12)
        start = mouth + V((0.0, 1.2, 0.0))
        pos = start + V((0.0, 2.6 * tt, 1.5 * tt - 4.9 * tt * tt))
        if pos.z < -0.6:
            pos.z = -0.6
        key_diver(f, pos, (0.8 + 3.0 * tt, 0.4, math.radians(-160)), poses.tumble(t))
        tl = 0.12 + (1.5 + math.sqrt(1.5 * 1.5 + 4 * 4.9 * (start.z + 0.3))) / (2 * 4.9)
        land = start + V((0.0, 2.6 * (tl - 0.12), -start.z))
        spray_key(1, f, T0 + tl, land, radius=0.5, up=4.5, out=1.5, life=1.4, size=0.7, spread=0.15)
        foam_key(1, f, land, lerp(0.5, 2.5, smooth((u - tl) / 0.5)), 1.0 if u > tl else 0.0)
        foam_key(0, f, WH_SURF, 6.5, 0.8)
        key_cam(cam, f, WH_SURF + V((10.0, 6.5 + 1.0 * p, 2.0)), WH_SURF + V((0, 1.2, 2.2)), lens=26, focus=11.0, fstop=5.6, shake=0.015)


# diver floating next to boat (boat-local units * BS) – port side is -Y
def shot_S27():
    n = "S27"
    cam = CAMS[n]
    for f, u, p in frames(n):
        t = (f - 1) / 24
        surface_defaults(f)
        bp = boat_pt(f, (0.5, -0.22, DECK_Z))
        lean = ease(u / 0.6)
        key_deck(f, bp, (0, 0, 0), poses.lean_reach(t, lean, 0.0))
        dp = boat_pt(f, (0.5, -0.5, 0.0))
        dp.z = -1.25 + 0.05 * math.sin(t * 2)
        key_diver(f, dp, (math.radians(-10), 0, math.radians(180)), poses.hauled(t, 0.0))
        tgt = boat_pt(f, (0.5, -0.4, -0.1))
        cl = dp + V((-2.6 + 0.4 * p, -2.6, 0.0))
        cl.z = S0.z + 0.75
        tg = V((tgt.x, tgt.y, S0.z + 0.15))
        key_cam(cam, f, cl, tg, lens=24, focus=(tg - cl).length, fstop=4.0, shake=0.012)


def shot_S28():
    n = "S28"
    cam = CAMS[n]
    for f, u, p in frames(n):
        t = (f - 1) / 24
        surface_defaults(f)
        k = ease(u / 1.1)
        bp = boat_pt(f, (0.5, -0.22 + 0.05 * k, DECK_Z))
        key_deck(f, bp, (0, 0, 0), poses.lean_reach(t, lerp(1.0, 0.45, k), k))
        dp0 = boat_pt(f, (0.5, -0.5, 0.0))
        dp0.z = -1.2
        dp1 = boat_pt(f, (0.5, -0.36, DECK_Z))
        dp1.z += 0.55
        dp = dp0.lerp(dp1, k)
        dp.y = lerp(dp0.y, dp1.y, smooth((k - 0.4) / 0.6))
        key_diver(f, dp, (math.radians(-10 - 35 * smooth((k - 0.5) / 0.5)), 0, math.radians(180)), poses.hauled(t, k))
        tgt = boat_pt(f, (0.5, -0.32, -0.12))
        key_cam(cam, f, tgt + V((-3.2 + 0.5 * p, -2.4, 1.0 + 0.2 * p)), tgt + V((0, 0, 0.15)), lens=26, focus=4.0, fstop=4.0, shake=0.012)


def shot_S29():
    n = "S29"
    cam = CAMS[n]
    for f, u, p in frames(n):
        t = (f - 1) / 24
        surface_defaults(f)
        M = boat_mat(f)
        dp = boat_pt(f, (0.37, 0.02, DECK_Z)) + V((0, 0, 0.13))
        key_diver(f, dp, (math.radians(-90), 0, math.radians(90)), poses.lying(t, breath=1.6))
        kp = boat_pt(f, (0.17, 0.145, DECK_Z))
        key_deck(f, kp, (0, 0, math.radians(8)), poses.kneel_tend(t))
        goto(f)
        update()
        chest = posed_point(DIV, "Spine02", V((0.0, -0.05, 1.3)))
        key_cam(cam, f, chest + V((0.4, -0.55 + 0.15 * p, lerp(3.0, 2.3, ease(p)))), chest, lens=30, focus=lerp(2.9, 2.2, ease(p)), fstop=4.0, shake=0.006)


def shot_S30():
    n = "S30"
    cam = CAMS[n]
    for f, u, p in frames(n):
        t = (f - 1) / 24
        surface_defaults(f)
        dp = boat_pt(f, (0.37, 0.02, DECK_Z)) + V((0, 0, 0.13))
        key_diver(f, dp, (math.radians(-90), 0, math.radians(90)), poses.lying(t, breath=1.2))
        kp = boat_pt(f, (0.17, 0.145, DECK_Z))
        key_deck(f, kp, (0, 0, math.radians(8)), poses.kneel_tend(t))
        # tail slipping under: whale vertical, tail up
        tail_base = S0 + V((-17.0, 4.0, 0))
        R = Matrix.Rotation(math.radians(20), 3, 'Z') @ Matrix.Rotation(math.radians(80), 3, 'X')
        sink = lerp(-4.2, -8.8, ease(u / 1.7))
        org = tail_base + V((0, 0, sink))
        lib.key_obj(WHALE, f, loc=org, rot=R.to_euler('XYZ'))
        JAW.value = 1.0
        JAW.keyframe_insert("value", frame=f)
        spray_key(2, f, (RANGES[n][0] - 1) / 24 + 0.3, tail_base, radius=1.5, up=1.5, out=1.0, life=1.2, size=0.5, spread=1.2)
        foam_key(2, f, tail_base, lerp(2.0, 4.0, p), 0.8)
        key_cam(cam, f, S0 + V((12.0 - 1.5 * p, -20.0 + 1.0 * p, 5.0 - 0.4 * p)), S0 + V((-8.0, 4.0, 1.0)), lens=24, focus=28.0, fstop=11.0, shake=0.006)


SHOT_FUNCS = {k: globals()["shot_" + k] for k in RANGES}
only = os.environ.get("ONLY_SHOTS")
for n in RANGES:
    if only and n not in only.split(","):
        continue
    SHOT_FUNCS[n]()
    log("anim", n)

lib.make_linear_all()
for w in W.values():
    sets.finalize_time_curves(w.node_tree)
for m in bpy.data.materials:
    if m.node_tree:
        sets.finalize_time_curves(m.node_tree)
for o in bpy.data.objects:
    for md in o.modifiers:
        pass
sets.finalize_time_curves(SU["ocean"])
log("keys done")


# =====================================================================  compositor grades
GRADES = {
    #        lift (add)            gamma  gain (mult)          sat   bloom(thr,str)  vignette  disp
    "uw":   ((0.0, 0.004, 0.006), 1.0, (0.96, 1.02, 1.04), 1.08, (0.9, 0.35), 0.4, 0.012),
    "dark": ((0.0, 0.0, 0.002), 1.0, (1.05, 1.0, 1.0), 1.0, (0.7, 0.5), 0.55, 0.01),
    "cold": ((0.0, 0.004, 0.01), 0.95, (0.82, 0.98, 1.15), 0.6, (0.8, 0.3), 0.35, 0.02),
    "warm": ((0.02, 0.01, 0.0), 1.05, (1.15, 1.0, 0.8), 0.9, (0.6, 0.9), 0.5, 0.008),
    "day":  ((0.0, 0.0, 0.0), 1.0, (1.03, 1.02, 0.99), 1.08, (1.0, 0.25), 0.28, 0.006),
    "xray": ((0.0, 0.003, 0.006), 1.0, (1.0, 1.02, 1.05), 1.0, (0.6, 0.8), 0.45, 0.01),
    "xsec": ((0.0, 0.0, 0.0), 1.0, (1.0, 1.0, 1.0), 1.0, (1.0, 0.2), 0.22, 0.004),
}


OUTLINE_FADE = {"S12": lambda u: ease(u / 0.35), "S13": lambda u: 1.0}
OUTLINE_PX = {"S12": 3, "S13": 4}


def add_outline(nb, ng, rl, img, scene):
    """thin warm-gold glowing outline around everything with pass_index 1 (the diver)"""
    msk = nb.math("MINIMUM", nb.math("MULTIPLY", rl.outputs["diver"], 1.0), 1.0)
    de = nb.n("CompositorNodeDilateErode")
    nb.link(msk, de.inputs["Mask"])
    de.inputs["Size"].default_value = OUTLINE_PX[scene.name]
    ring = nb.math("MAXIMUM", nb.math("SUBTRACT", de.outputs[0], msk), 0.0)
    bl = nb.n("CompositorNodeBlur")
    bl.name = "OUTLINE_BLUR"
    nb.link(ring, bl.inputs["Image"])
    bl.inputs["Size"].default_value = (9, 9)
    glow = nb.math("ADD", ring, nb.math("MULTIPLY", bl.outputs[0], 2.2))
    if scene.name == "S13":
        glow = nb.math("ADD", glow, nb.math("MULTIPLY", msk, 0.45))
    fade = nb.n("ShaderNodeValue")
    fade.name = "OUTF"
    fade.outputs[0].default_value = 1.0
    k = nb.math("MINIMUM", nb.math("MULTIPLY", glow, fade.outputs[0]), 1.0)
    mx = nb.n("ShaderNodeMix", props={"data_type": 'RGBA', "blend_type": 'MIX'})
    nb.link(k, mx.inputs[0])
    nb.link(img, mx.inputs[6])
    nb.set(mx, 7, (1.0, 0.78, 0.36, 1))
    s, e = scene.frame_start, scene.frame_end
    for f in range(s, e + 1):
        fade.outputs[0].default_value = OUTLINE_FADE[scene.name]((f - s) / 24.0)
        fade.outputs[0].keyframe_insert("default_value", frame=f)
    return mx.outputs[2]


def make_comp(scene, grade):
    lift, gamma, gain, sat, bloom, vig, disp = GRADES[grade]
    ng = bpy.data.node_groups.new("COMP_" + scene.name, 'CompositorNodeTree')
    ng.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    nb = lib.NB(ng)
    if scene.name in OUTLINE_FADE:
        a = scene.view_layers[0].aovs.add()
        a.name = "diver"
        a.type = 'VALUE'
    rl = nb.n("CompositorNodeRLayers")
    rl.scene = scene
    gl = nb.n("CompositorNodeGlare")
    gl.inputs["Type"].default_value = 'Bloom'
    gl.inputs["Threshold"].default_value = bloom[0]
    gl.inputs["Strength"].default_value = bloom[1]
    nb.link(rl.outputs["Image"], gl.inputs["Image"])
    gm = nb.n("ShaderNodeMix", props={"data_type": 'RGBA', "blend_type": 'MULTIPLY'})
    nb.set(gm, 0, 1.0)
    nb.link(gl.outputs["Image"], gm.inputs[6])
    nb.set(gm, 7, (*gain, 1))
    lm = nb.n("ShaderNodeMix", props={"data_type": 'RGBA', "blend_type": 'ADD'})
    nb.set(lm, 0, 1.0)
    nb.link(gm.outputs[2], lm.inputs[6])
    nb.set(lm, 7, (*lift, 1))
    hs = nb.n("CompositorNodeHueSat")
    nb.link(lm.outputs[2], hs.inputs["Image"])
    hs.inputs["Value"].default_value = gamma
    hs.inputs["Saturation"].default_value = sat
    # vignette
    zero = nb.n("ShaderNodeMix", props={"data_type": 'RGBA', "blend_type": 'MULTIPLY'})
    nb.set(zero, 0, 1.0)
    nb.link(hs.outputs[0], zero.inputs[6])
    nb.set(zero, 7, (0, 0, 0, 1))
    bw = nb.n("CompositorNodeRGBToBW")
    nb.link(zero.outputs[2], bw.inputs[0])
    el = nb.n("CompositorNodeEllipseMask")
    nb.link(bw.outputs[0], el.inputs["Mask"])
    el.inputs["Size"].default_value = (0.95, 0.75)
    bl = nb.n("CompositorNodeBlur")
    nb.link(el.outputs[0], bl.inputs["Image"])
    bl.inputs["Size"].default_value = (scene.render.resolution_x * 0.22, scene.render.resolution_x * 0.22)
    fac = nb.math("MULTIPLY", nb.math("SUBTRACT", 1.0, bl.outputs[0]), vig)
    vm = nb.n("ShaderNodeMix", props={"data_type": 'RGBA', "blend_type": 'MIX'})
    nb.link(fac, vm.inputs[0])
    img = hs.outputs[0]
    if scene.name in OUTLINE_FADE:
        img = add_outline(nb, ng, rl, img, scene)
    nb.link(img, vm.inputs[6])
    nb.set(vm, 7, (0.0, 0.0, 0.0, 1))
    ld = nb.n("CompositorNodeLensdist")
    ld.inputs["Dispersion"].default_value = disp
    nb.link(vm.outputs[2], ld.inputs["Image"])
    go = nb.n("NodeGroupOutput")
    nb.link(ld.outputs[0], go.inputs[0])
    scene.compositing_node_group = ng
    return ng


def setup_render(scene, samples=16):
    r = scene.render
    r.engine = 'BLENDER_EEVEE'
    r.resolution_x = 1080
    r.resolution_y = 1920
    r.resolution_percentage = 100
    r.fps = 24
    r.use_motion_blur = False
    r.image_settings.file_format = 'JPEG'
    r.image_settings.quality = 92
    r.film_transparent = False
    r.use_compositing = True
    e = scene.eevee
    e.taa_render_samples = samples
    e.use_shadows = True
    e.volumetric_tile_size = '8'
    e.volumetric_samples = 48
    e.volumetric_end = 150.0
    e.use_volumetric_shadows = True
    e.use_raytracing = True
    e.ray_tracing_options.resolution_scale = '2'
    e.use_fast_gi = True
    e.fast_gi_method = 'GLOBAL_ILLUMINATION'
    e.bokeh_max_size = 60
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception as ex:
        print("color mgmt", ex)
    r.filepath = "//frames/f_"


_aov_mats = set()
for cn in ("diver", "gear", "torch"):
    for o in C[cn].all_objects:
        if o.type in ('MESH', 'CURVE'):
            for sl in o.material_slots:
                if sl.material and sl.material.name not in _aov_mats:
                    _aov_mats.add(sl.material.name)
                    mt = sl.material
                    aov = mt.node_tree.nodes.new("ShaderNodeOutputAOV")
                    aov.aov_name = "diver"
                    aov.inputs["Value"].default_value = 1.0
log("aov materials", sorted(_aov_mats))
# hide rocks that a camera would fly through
_hidden = set()
for n, (s, e) in RANGES.items():
    if "uw" not in SHOT_SPEC[n][0]:
        continue
    cam = CAMS[n]
    for f in range(s, e + 1, 3):
        MASTER.frame_set(f)
        pcam = cam.matrix_world.translation.copy()
        for o in C["uw"].objects:
            if not o.name.startswith("rock") or o.name in _hidden:
                continue
            r = max(o.dimensions) * 0.6 + 0.4
            if (o.matrix_world.translation - pcam).length < r:
                o.hide_render = True
                _hidden.add(o.name)
log("hidden rocks", sorted(_hidden))
for n, (s, e) in RANGES.items():
    cols, world, grade = SHOT_SPEC[n]
    sc = bpy.data.scenes.new(n)
    sc.frame_start = s
    sc.frame_end = e
    sc.frame_current = s
    for cn in cols:
        sc.collection.children.link(C[cn])
    sc.collection.children.link(SHOT_COLL[n])
    sc.camera = CAMS[n]
    sc.world = W[world]
    setup_render(sc)
    make_comp(sc, grade)

# master scene: everything visible for inspection, uses S01 camera
setup_render(MASTER)
MASTER.camera = CAMS["S01"]
MASTER.world = W["uw"]
MASTER.frame_start = 1
MASTER.frame_end = LAST_FRAME
MASTER.frame_set(1)
out = os.path.join(lib.ROOT, "scene.blend")   # `run.mjs build` -> stills / render / final
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
log("saved", out)
