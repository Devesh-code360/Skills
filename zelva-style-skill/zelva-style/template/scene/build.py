"""Petrov 1983, the whole 34 s short. Built from Higgsfield parts: Nano Banana 2.1 pictures -> Meshy 7 rigged 3D ->
Blender, the Zelva Style drawn look, drawn expressions (Seedream edits of his face) projected onto the head.
  node <skill>/scripts/run.mjs build <project>        -> <project>/scene.blend (then: stills, render, final)
  Blender -b -P scene/build.py -- [--still 20,300] [--frames 1-816] [--pct 100] [--samples 12] [--out DIR] [--debug]
The first 7 s section ("Just after midnight..." -> "...nuclear missile.") was made first and is built in its own frames
1-166 and then shifted to start at global frame 95 (3.9 s); everything else is keyed in global frames.

Shots (global frame = seconds * 24 + 1):
  W    1- 94  wide, the bunker; he reads                      "A bunker outside Moscow. 1983."
  A   95-163  over his shoulder at the map; the alarm          "Just after midnight, the alarm goes off."
  B  164-208  his face: shock -> fear                          "The satellites say America has launched"
  C  209-260  his hand takes the phone to his ear              "a nuclear missile."
  M  261-297  the map: four more red arcs                      "Then four more."
  E  298-388  on the phone, slow push                          "Officer Stanislav Petrov is supposed to report it."
  F  389-451  the map: Moscow fires back, flash                "If he does, Moscow could fire back."
  G  452-511  ground radar: the sweep finds nothing            "But the ground radar shows nothing."
  H  512-588  his face: doubt                                  "So he decides not to believe the computer."
  I  589-643  he says it into the phone                        "He calls it a false alarm."
  J  644-690  wide from behind: he hangs up, lights die,       "And waits. Nothing"
              the arcs fade from the map
  K  691-719  relief                                           "comes."
  S  720-816  space: the satellite over sunlit clouds, glints  "It was sunlight, bouncing off the clouds."
"""
import sys, os, math, random
SKILL = os.environ.get("KIT_SKILL") or os.path.join(os.path.expanduser("~"), ".claude", "skills", "zelva-style")
sys.path.insert(0, os.path.join(SKILL, "blender"))          # bs.py (scene toolkit) + toon.py (the drawn look)
import bs, bpy, bmesh, toon
from mathutils import Vector, Matrix, Quaternion

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the project folder (this file is in scene/)
OUT = opt("--out", os.path.join(H, "review", "film_test"))
FPS, NF = 24, 166                       # the original section, in its own frames
OFF, NT = 94, 816                       # ...starts at global frame 95; the short is 34 s
F_ALARM, CUT_B, CUT_C, GRAB, EAR = 55, 70, 115, 128, 152
D = math.radians
G = lambda t: int(round(t * FPS)) + 1   # seconds -> global frame
random.seed(7)

bs.reset()
sc = bs.setup(frames=NT, fps=FPS, samples=int(opt("--samples", 12)), transparent=False, motion_blur=False, raytrace=False)
toon.look(world="#10122A")


def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(H, "assets", path))
    return [o for o in bpy.data.objects if o not in before]


def tex_of(ob):
    return next(n.image for n in ob.data.materials[0].node_tree.nodes if n.bl_idname == "ShaderNodeTexImage")


def toonify(ob, line=0.006, rim="#FFC27A", band=0.30):
    m = toon.material(ob.name + "_toon", tex=tex_of(ob), rim=rim, band=band)
    ob.data.materials.clear(); ob.data.materials.append(m)
    if line:
        toon.outline(ob, line)


def split(ob, keep, name):
    """Cut the faces whose vertices all pass keep(co) into a new object (e.g. the phone off the desk)."""
    bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bm = bmesh.from_edit_mesh(ob.data)
    for f in bm.faces:
        f.select = all(keep(v.co) for v in f.verts)
    bmesh.update_edit_mesh(ob.data); bpy.ops.mesh.separate(type="SELECTED"); bpy.ops.object.mode_set(mode="OBJECT")
    new = [o for o in bpy.context.selected_objects if o != ob][0]; new.name = name
    return new


def place(ob, scale, rot_z, loc):
    ob.rotation_mode = "XYZ"                        # glTF imports use quaternions: euler would be ignored
    ob.scale = (scale,) * 3; ob.rotation_euler = (0, 0, D(rot_z)); ob.location = loc


def emit(name, hexc, strength=1.0):
    m = toon.material(name, emit=hexc, emit_strength=strength)
    return m, next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeEmission").inputs["Strength"]


def key_val(sock, f, v, interp=None):
    sock.default_value = v; sock.keyframe_insert("default_value", frame=f)


# ------------------------------------------------------------------ Petrov: Higgsfield picture -> Meshy rigged mesh
new = imp("glb/petrov.glb")
for o in new:
    if o.name.startswith("Icosphere"):
        bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); arm.name = "PetrovRig"
body = next(o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)); body.name = "Petrov"
arm.animation_data_clear()
bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = arm; arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for par, ch in (("LeftArm", "LeftForeArm"), ("LeftForeArm", "LeftHand"), ("RightArm", "RightForeArm"), ("RightForeArm", "RightHand"),
                ("LeftUpLeg", "LeftLeg"), ("LeftLeg", "LeftFoot"), ("RightUpLeg", "RightLeg"), ("RightLeg", "RightFoot")):
    eb = arm.data.edit_bones; eb[par].tail = eb[ch].head.copy()
bpy.ops.object.mode_set(mode="OBJECT")
for pb in arm.pose.bones:
    pb.rotation_mode = "XYZ"
bpy.context.view_layer.update()

# ---- where his left ear and mouth are, in the Head bone's own space (so the handset can follow his head)
REST_HEAD = arm.matrix_world @ arm.pose.bones["Head"].bone.matrix_local
vs = [body.matrix_world @ v.co for v in body.data.vertices]
earv = [p for p in vs if p.x > 0.10 and 1.52 < p.z < 1.61]
EAR_C = Vector((max(p.x for p in earv), sum(p.y for p in earv) / len(earv), sum(p.z for p in earv) / len(earv)))
mouthv = [p for p in vs if abs(p.x) < 0.03 and 1.455 < p.z < 1.495]
MOUTH = Vector((0.0, min(p.y for p in mouthv), 1.475))
inv = REST_HEAD.inverted()
L_EAR = inv @ (EAR_C + Vector((float(opt("--earx", 0.03)), 0.0, 0.0)))     # ear cup centre, just off the ear
L_MOUTH = inv @ (MOUTH + Vector((float(opt("--mouthx", 0.06)), -0.02, -0.01)))
L_OUT = inv @ (EAR_C + Vector((0.12, 0.0, 0.0)))
print("EAR", EAR_C, "MOUTH", MOUTH)

# ---- drawn expressions projected onto the front of the head
BOX = (-0.16, 0.16, 1.40, 1.72)
mw, mw3 = body.matrix_world, body.matrix_world.to_3x3()
me = body.data
orig_uv = me.uv_layers.active.name
fuv = me.uv_layers.new(name="faceproj"); me.uv_layers[orig_uv].active = True; me.uv_layers[orig_uv].active_render = True
face_polys = []
for poly in me.polygons:
    c = mw @ poly.center; n = (mw3 @ poly.normal).normalized()
    if BOX[0] < c.x < BOX[1] and BOX[2] + 0.04 < c.z < BOX[3] - 0.02 and n.y < -0.35:
        face_polys.append(poly.index)
for li, loop in enumerate(me.loops):
    co = mw @ me.vertices[loop.vertex_index].co
    fuv.data[li].uv = ((co.x - BOX[0]) / (BOX[1] - BOX[0]), (co.z - BOX[2]) / (BOX[3] - BOX[2]))
atlas = toon.material("Petrov_toon", tex=tex_of(body), rim="#FFC27A", band=0.30)
face = toon.material("Petrov_face", tex=bpy.data.images.load(os.path.join(H, "assets", "faces", "neutral.png")), rim="#FFC27A", band=0.30)
nt = face.node_tree
t0 = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeTexImage")
uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "faceproj"; nt.links.new(uvn.outputs[0], t0.inputs["Vector"])
dest = [l.to_socket for l in t0.outputs["Color"].links]
cur, EXPR = t0.outputs["Color"], {}
for name in ("shock", "fear", "doubt", "talk", "relief", "blink"):          # blink last: it covers any face
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(H, "assets", "faces", f"{name}.png"))
    nt.links.new(uvn.outputs[0], t.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["Factor"].default_value = 0.0
    nt.links.new(cur, mx.inputs[6]); nt.links.new(t.outputs["Color"], mx.inputs[7]); cur = mx.outputs[2]; EXPR[name] = mx
for sk in dest:
    nt.links.new(cur, sk)
body.data.materials.clear(); body.data.materials.append(atlas); body.data.materials.append(face)
for i in face_polys:
    me.polygons[i].material_index = 1
toon.outline(body, 0.0055)


def expression(f, name):
    for k, mx in EXPR.items():
        if k != "blink":
            mx.inputs["Factor"].default_value = 1.0 if k == name else 0.0
            mx.inputs["Factor"].keyframe_insert("default_value", frame=f)


def blink(f, n=3):
    mx = EXPR["blink"].inputs["Factor"]
    for fr, v in ((f - 1, 0.0), (f, 1.0), (f + n, 0.0)):
        mx.default_value = v; mx.keyframe_insert("default_value", frame=fr)


HIP_Y, HIP_Z = 0.30, 0.52
arm.location = (0, HIP_Y - 0.07, HIP_Z - 0.94)

# ------------------------------------------------------------------ the set
desk = imp("glb/desk.glb")[0]; desk.name = "desk"
phone = split(desk, lambda c: c.x > 0.30 and c.z > 0.185, "phone")
pz = [v.co.z for v in phone.data.vertices]; z0, z1 = min(pz), max(pz)
recv = split(phone, lambda c: c.z > z0 + 0.62 * (z1 - z0), "receiver")
for o in (desk, phone, recv):
    toonify(o, 0.005)
    place(o, 0.8, 0, (0, -0.43, 0.78 * 0.8))
for o in (phone, recv):
    o.location.y += 0.34
bpy.context.view_layer.update()
rb = [recv.matrix_world @ Vector(c) for c in recv.bound_box]
RC = Vector(((min(p.x for p in rb) + max(p.x for p in rb)) / 2, (min(p.y for p in rb) + max(p.y for p in rb)) / 2, min(p.z for p in rb)))
bpy.data.objects.remove(recv)
M0 = {"beige": toon.material("beige", "#E9DDB8", shadow="#8C86B8", rim="#FFC27A")}
bpy.ops.mesh.primitive_cube_add(size=1, location=(RC.x, RC.y, RC.z - 0.004)); cr = bpy.context.active_object
cr.name = "cradle"; cr.scale = (0.24, 0.12, 0.012); cr.data.materials.append(M0["beige"]); toon.outline(cr, 0.003)
parts = []
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.017, depth=0.15, location=(RC.x, RC.y, RC.z + 0.045), rotation=(0, D(90), 0)); parts.append(bpy.context.active_object)
for dx in (-0.085, 0.085):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.032, depth=0.04, location=(RC.x + dx, RC.y, RC.z + 0.028)); parts.append(bpy.context.active_object)
bpy.ops.object.select_all(action="DESELECT")
for o_ in parts:
    o_.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); recv = bpy.context.active_object; recv.name = "receiver"
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
recv.data.materials.clear(); recv.data.materials.append(M0["beige"]); toon.outline(recv, 0.004)
recv.rotation_mode = "XYZ"
R0 = recv.location.copy()                                       # handle centre, lying on the cradle
cons = imp("glb/console.glb")[0]; cons.name = "console"
toonify(cons, 0.006)
place(cons, 1.45, 90, (-2.15, -0.9, 0.43 * 1.45))
for nm, rz, loc in (("c2", -90, (2.15, -0.9)), ("c3", 0, (-1.3, 2.5)), ("c4", 0, (1.3, 2.5))):
    c_ = cons.copy(); c_.data = cons.data; c_.name = nm; bpy.context.scene.collection.objects.link(c_); place(c_, 1.45, rz, (*loc, 0.43 * 1.45))

M = {"floor": toon.material("floor", "#34407A", shadow="#191C40", rim=None),
     "wall": toon.material("wall", "#3D4C8C", shadow="#1E2352", rim=None),
     "chair": toon.material("chair", "#3A2C3A", shadow="#1A1426", rim="#FF8A5A"),
     "frame": toon.material("frame", "#2B2F45", shadow="#151628", rim="#FF8A5A"),
     "lampRed": toon.material("lampRed", emit="#FF3A26", emit_strength=1.0)}


def box(name, size, loc, m, line=0.0, rot=(0, 0, 0)):
    o = bs.box(name, size=size, loc=loc, material=M[m] if isinstance(m, str) else m, bevel=0.01); o.rotation_euler = [D(a) for a in rot]
    if line:
        toon.outline(o, line)
    return o


box("floor", (12, 14, 0.1), (0, 0, -0.05), "floor")
box("ceiling", (12, 14, 0.1), (0, 0, 3.05), "wall")
box("frontwall", (12, 0.2, 3.2), (0, -2.9, 1.6), "wall")
box("backwall", (12, 0.2, 3.2), (0, 4.2, 1.6), "wall")
box("leftwall", (0.2, 14, 3.2), (-2.7, 0, 1.6), "wall")
box("rightwall", (0.2, 14, 3.2), (2.7, 0, 1.6), "wall")
box("seat", (0.48, 0.46, 0.06), (0, HIP_Y + 0.04, 0.47), "chair", 0.005)
box("seatpost", (0.06, 0.06, 0.44), (0, HIP_Y + 0.04, 0.22), "chair", 0.004)
box("chairback", (0.44, 0.05, 0.36), (0, HIP_Y + 0.27, 0.72), "chair", 0.005, rot=(-8, 0, 0))
box("mapframe", (3.7, 0.12, 2.15), (0, -2.78, 1.75), "frame", 0.01)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -2.71, 1.75), rotation=(D(90), 0, 0))
scr = bpy.context.active_object; scr.name = "mapscreen"; scr.scale = (3.5, 1.97, 1)
mm = bpy.data.materials.new("map"); mm.use_nodes = True; nt = mm.node_tree; nt.nodes.clear()
ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(os.path.join(H, "assets", "img", "map.png"))
em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0; out = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(ti.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0]); scr.data.materials.append(mm)
MAP_STRENGTH = em.inputs["Strength"]

# ------------------------------------------------------------------ light
bs.light("SPOT", loc=(-0.5, -0.42, 1.2), aim=(0, HIP_Y - 0.05, 1.12), energy=200, color="#FFB45A", size=0.03, name="lampKey")
bpy.data.objects["lampKey"].data.spot_size = D(85); bpy.data.objects["lampKey"].data.spot_blend = 0.6
bs.light("AREA", loc=(0, -2.5, 1.75), aim=(0, 0.3, 1.2), energy=160, color="#5FD8F0", size=3.0, name="mapGlow")
beacons = []
for k, x in enumerate((-1.6, 1.6)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.09, depth=0.16, location=(x, -1.6, 2.92))
    cap = bpy.context.active_object; cap.data.materials.append(M["lampRed"]); toon.outline(cap, 0.006)
    beacons.append(bs.light("POINT", loc=(x, -1.4, 2.6), energy=0, color="#FF2A1A", size=0.1, name=f"beacon{k}"))
beacons.append(bs.light("AREA", loc=(0.9, 1.6, 2.0), aim=(0, HIP_Y, 1.25), energy=0, color="#FF3A1E", size=1.0, name="alarmRim"))
peak = {"beacon0": 320, "beacon1": 320, "alarmRim": 480}

# ------------------------------------------------------------------ acting, original section (its own frames 1..166)
def P(f, d):
    bs.pose(arm, f, d)


for s, sx in (("Left", 0.13), ("Right", -0.13)):
    ft = bs.handle(f"foot{s}", (sx, HIP_Y - 0.42, 0.09)); kn = bs.handle(f"knee{s}", (sx, HIP_Y - 1.2, 0.55))
    bs.ik(arm, f"{s}Leg", ft, chain=2, pole=kn)
hR = bs.handle("handR", (-0.22, -0.12, 0.80)); hL = bs.handle("handL", (0.22, -0.12, 0.80))
eR = bs.handle("elbowR", (-0.7, 0.9, 0.7)); eL = bs.handle("elbowL", (0.7, 0.9, 0.7))
bs.ik(arm, "RightForeArm", hR, chain=2, pole=eR); bs.ik(arm, "LeftForeArm", hL, chain=2, pole=eL)
for b in ("RightForeArm", "LeftForeArm", "RightLeg", "LeftLeg"):
    arm.pose.bones[b].constraints[-1].pole_angle = D(-90)
bs.key(hR, 1, location=(-0.22, -0.12, 0.80)); bs.key(hR, 26, location=(-0.16, -0.18, 0.81)); bs.key(hR, 40, location=(-0.20, -0.14, 0.80))
bs.key(hR, F_ALARM, location=(-0.20, -0.14, 0.80)); bs.key(hR, F_ALARM + 6, location=(-0.24, -0.08, 0.80))
P(1, {"Spine02": (6, 0, 0), "Spine01": (5, 0, 0), "Spine": (4, 0, 0), "neck": (10, 0, 0), "Head": (-18, 0, -3)})
P(30, {"Head": (-19, 0, 3)}); P(F_ALARM, {"Head": (-18, 0, 4), "neck": (10, 0, 0)})
P(F_ALARM + 6, {"Head": (8, 0, 2), "neck": (-4, 0, 0)})
P(CUT_C - 4, {"Spine02": (10, 0, 0), "Spine01": (8, 0, 0), "Head": (6, 0, 0)})
P(GRAB, {"Head": (-6, 0, 10), "neck": (2, 6, 0)})
P(EAR + 4, {"Head": (4, 0, -5), "neck": (0, 0, 0), "Spine02": (6, 0, 0), "Spine01": (5, 0, 0)})
P(NF, {"Head": (5, 0, -6)})
expression(1, "neutral"); blink(18); blink(44)
expression(F_ALARM + 2, "shock")
blink(99); expression(100, "fear")
blink(146)

# ---- the handset: lying on the cradle -> in his hand -> held against his left cheek (ear cup on the ear, mouth cup
# by the mouth). Its "hold" pose is computed from his head every frame, so it stays on his face when he moves.
W_LOCAL = Vector(tuple(float(x) for x in opt("--wrist", "0.09,0.0,0.05").split(",")))   # wrist, in handset space


def hold_now():
    Mh = arm.matrix_world @ arm.pose.bones["Head"].matrix
    pe, pm, po = Mh @ L_EAR, Mh @ L_MOUTH, Mh @ L_OUT
    a = (pm - pe).normalized()                                   # handset long axis: ear -> mouth
    n = po - pe; n = (n - a * n.dot(a)).normalized()              # outward from his cheek
    R = Matrix((a, n.cross(a), n)).transposed()
    org = pe + a * 0.085 + n * 0.017
    return org, R


POLE = Vector(tuple(float(x) for x in opt("--pole", "0.25,-0.25,-0.60").split(",")))


def elbow_for(org, R):                              # elbow straight below the wrist (a bit out and forward):
    return org + R @ W_LOCAL + POLE                 # the forearm stands up, the hand lies along the handset


hAim = bs.handle("handAim", (0.0, -0.12, 0.80))
dt = arm.pose.bones["LeftHand"].constraints.new("DAMPED_TRACK"); dt.target = hAim; dt.track_axis = "TRACK_Y"; dt.name = "aimHand"
dt.influence = 0.0


def key_handset(f, org, R, prev=None):
    hAim.location = org - R.col[0] * 0.10 + R.col[2] * 0.03         # fingers toward the far (ear) end
    hAim.keyframe_insert("location", frame=f)
    recv.location = org
    recv.rotation_euler = R.to_euler("XYZ", prev) if prev is not None else R.to_euler("XYZ")
    recv.keyframe_insert("location", frame=f); recv.keyframe_insert("rotation_euler", frame=f)
    hL.location = org + R @ W_LOCAL; hL.keyframe_insert("location", frame=f)
    return recv.rotation_euler.copy()


I3 = Matrix.Identity(3)
sc.frame_set(EAR); bpy.context.view_layer.update()
ORG_E, R_E = hold_now()
q_e = R_E.to_quaternion()
R_LIFT = Quaternion().slerp(q_e, 0.5).to_matrix()
ORG_LIFT = (R0 + ORG_E) / 2 + Vector((0.05, -0.10, 0.07))
bs.key(hL, 1, location=(0.22, -0.12, 0.80)); bs.key(hL, 104, location=(0.22, -0.12, 0.80))
bs.key(hL, 118, location=tuple(R0 + W_LOCAL + Vector((-0.03, 0.05, 0.10))))
e0 = key_handset(1, R0, I3); key_handset(GRAB, R0, I3, e0)
hL.keyframe_delete("location", frame=1)                           # the hand rests until it reaches
for f, v in ((112, 0.0), (GRAB - 2, 1.0)):
    dt.influence = v; arm.keyframe_insert('pose.bones["LeftHand"].constraints["aimHand"].influence', frame=f)
e1 = key_handset(GRAB + 5, R0 + Vector((0, 0, 0.05)), Quaternion((0, 1, 0), D(-8)).to_matrix(), e0)
e2 = key_handset(140, ORG_LIFT, R_LIFT, e1)
key_handset(EAR, ORG_E, R_E, e2)
bs.key(eL, GRAB, location=(0.7, 0.9, 0.7)); bs.key(eL, 140, location=tuple(elbow_for(ORG_LIFT, R_LIFT)))
bs.key(eL, EAR, location=tuple(elbow_for(ORG_E, R_E)))

# ---- cameras of the original section
def head_at(f, up=0.06):
    sc.frame_set(f); return Vector(tuple(arm.matrix_world @ arm.pose.bones["Head"].head + Vector((0, 0, up))))


camA = bs.camera("camA", lens=28, loc=(-0.6, 1.3, 1.8), aim=(1.0, -1.6, 1.4), fstop=4.0)
bs.move(camA, 1, loc=(-0.6, 1.3, 1.8), aim=(1.0, -1.6, 1.4), lens=28)
bs.move(camA, CUT_B, loc=(-0.5, 1.08, 1.74), aim=(0.95, -1.6, 1.42), lens=30)
hb, hb2 = head_at(CUT_B + 4), head_at(CUT_C - 2)
camB = bs.camera("camB", lens=50, loc=tuple(hb + Vector((-0.10, -1.05, -0.06))), aim=tuple(hb), fstop=2.0)
bs.move(camB, CUT_B, loc=tuple(hb + Vector((-0.10, -1.05, -0.06))), aim=tuple(hb), lens=50)
bs.move(camB, CUT_C, loc=tuple(hb2 + Vector((-0.08, -0.9, -0.05))), aim=tuple(hb2), lens=52)
he = head_at(EAR, up=0.0)
camC = bs.camera("camC", lens=38, loc=(0.42, -0.98, 1.12), aim=tuple(RC), fstop=2.4)
bs.move(camC, CUT_C, loc=(0.42, -0.98, 1.12), aim=tuple(RC), lens=38)
bs.move(camC, GRAB + 2, loc=(0.42, -0.98, 1.12), aim=tuple(RC + Vector((0, 0.03, 0.02))), lens=38)
mid = (RC + he) / 2
bs.move(camC, EAR + 2, loc=(0.5, -0.95, 1.22), aim=tuple(mid + Vector((0, 0, 0.12))), lens=34)
bs.move(camC, NF, loc=(0.49, -0.93, 1.23), aim=tuple(mid + Vector((0, 0, 0.13))), lens=35)
bs.cut(1, camA); bs.cut(CUT_B, camB); bs.cut(CUT_C, camC)

# ================================================================== shift the original section to 3.9 s
for act in bpy.data.actions:
    for fc in bs._fcurves(act):
        for kp in fc.keyframe_points:
            kp.co.x += OFF; kp.handle_left.x += OFF; kp.handle_right.x += OFF
        fc.update()
for mk in sc.timeline_markers:
    mk.frame += OFF
EAR_G = EAR + OFF                                    # 246: the handset reaches his ear

# ================================================================== everything else, in global frames
# ---- intro: he reads (before the shifted keys start at 95)
P(1, {"Spine02": (6, 0, 0), "Spine01": (5, 0, 0), "Spine": (4, 0, 0), "neck": (10, 0, 0), "Head": (-17, 0, 4)})
P(48, {"Head": (-20, 0, -2)})
bs.key(hR, 1, location=(-0.20, -0.14, 0.80)); bs.key(hR, 40, location=(-0.15, -0.19, 0.81)); bs.key(hR, 62, location=(-0.22, -0.12, 0.80))
blink(28); blink(76)

# ---- on the phone (his head keeps moving; the handset is baked onto it below)
P(G(12.5), {"Head": (2, 0, -4), "neck": (0, 0, 0), "Spine02": (7, 0, 0)})
P(G(14.2), {"Head": (0, 0, -9)})
P(G(15.6), {"Head": (-7, 0, -5)})                                 # "...report it": eyes down
blink(G(14.0)); blink(G(15.9))
P(G(18.6), {"Head": (-2, 0, -16), "neck": (0, -4, 0)})            # turned to the radar on his right
P(G(20.6), {"Head": (-4, 0, -14)})
P(G(22.4), {"Head": (-3, 0, -4), "neck": (0, 0, 0)})              # back, thinking
P(G(23.6), {"Head": (-1, 0, -2)})
blink(G(21.25)); expression(G(21.3), "doubt")
P(G(24.5), {"Head": (3, 0, 2), "Spine02": (8, 0, 0)})             # "He calls it a false alarm."
P(G(26.4), {"Head": (1, 0, 1)})
for f in (G(24.54), G(24.72), G(24.98), G(25.28), G(25.58), G(25.86), G(26.05)):   # lip flap on the syllables
    expression(f, "talk"); expression(f + 3, "doubt")
expression(G(26.3), "doubt")
HANG = G(27.0)                                                    # 649: "And waits." -> he hangs up
P(HANG, {"Head": (-10, 0, 6), "Spine02": (8, 0, 0)})
P(HANG + 22, {"Head": (-15, 0, 1), "Spine02": (12, 0, 0), "Spine01": (8, 0, 0)})
P(G(28.4), {"Head": (-16, 0, 0)})
blink(HANG + 26); expression(HANG + 27, "neutral")
K0 = G(28.76)                                                     # "comes." relief
P(K0, {"Head": (6, 0, 0), "Spine02": (6, 0, 0), "Spine01": (4, 0, 0)})
P(G(29.9), {"Head": (9, 0, -2)})
expression(K0 - 1, "relief")

# ---- bake: the handset rides his head from the ear frame until he hangs up; the wrist and elbow follow
prev = None
for f in range(EAR_G, HANG + 1, 2):
    sc.frame_set(f)
    org, R = hold_now()
    prev = key_handset(f, org, R, prev)
    eL.location = elbow_for(org, R); eL.keyframe_insert("location", frame=f)
ORG_H, R_H = org, R
q_h = R_H.to_quaternion()
R_L2 = Quaternion().slerp(q_h, 0.5).to_matrix()
ORG_L2 = (R0 + ORG_H) / 2 + Vector((0.04, -0.10, 0.06))
p2 = key_handset(HANG + 9, ORG_L2, R_L2, prev)
p3 = key_handset(HANG + 17, R0 + Vector((0, 0, 0.03)), I3, p2)
key_handset(HANG + 20, R0, I3, p3)
bs.key(eL, HANG + 9, location=tuple(elbow_for(ORG_L2, R_L2))); bs.key(eL, HANG + 20, location=(0.7, 0.9, 0.7))
bs.key(hL, HANG + 32, location=(0.22, -0.12, 0.80))
for f, v in ((HANG + 22, 1.0), (HANG + 30, 0.0)):
    dt.influence = v; arm.keyframe_insert('pose.bones["LeftHand"].constraints["aimHand"].influence', frame=f)
for ob in (recv, hL, eL, hAim):
    bs._interp(ob, "BEZIER")

# ---- alarm beacons: from the alarm until he hangs up; faster on "Then four more"
for L_ in beacons:
    d = L_.data; d.energy = 0; d.keyframe_insert("energy", frame=F_ALARM + OFF - 1)
    f = F_ALARM + OFF
    while f < HANG:
        step = 8 if G(10.9) <= f < G(12.4) else 12
        d.energy = peak[L_.name]; d.keyframe_insert("energy", frame=f)
        d.energy = peak[L_.name] * 0.25; d.keyframe_insert("energy", frame=f + step // 2 + 1)
        f += step
    d.energy = 0; d.keyframe_insert("energy", frame=HANG + 2)

# ---- the map: red arcs (incoming) and orange arcs (Moscow fires back)
P00 = P10 = P01 = None
for poly in scr.data.polygons:
    for li in poly.loop_indices:
        uv = scr.data.uv_layers.active.data[li].uv; co = scr.matrix_world @ scr.data.vertices[scr.data.loops[li].vertex_index].co
        if uv.x < 0.5 and uv.y < 0.5: P00 = co
        elif uv.x > 0.5 and uv.y < 0.5: P10 = co
        elif uv.x < 0.5 and uv.y > 0.5: P01 = co


def map_pt(u, v, lift=0.012):                     # image coordinates (u right, v down) -> on the screen
    return P00 + (P10 - P00) * u + (P01 - P00) * (1 - v) + Vector((0, lift, 0))


def arc(name, a, b, h, mat, f0, dur=10, r=0.011):
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 2 * h)
    pts = []
    for i in range(33):
        t = i / 32
        u = (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * mid[0] + t ** 2 * b[0]
        v = (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * mid[1] + t ** 2 * b[1]
        pts.append(map_pt(u, v))
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2
    cu.use_fill_caps = True; cu.bevel_factor_mapping_end = "SPLINE"
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p_, co in zip(sp.points, pts):
        p_.co = (*co, 1)
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob); cu.materials.append(mat)
    cu.bevel_factor_end = 0.0; cu.keyframe_insert("bevel_factor_end", frame=f0)
    cu.bevel_factor_end = 1.0; cu.keyframe_insert("bevel_factor_end", frame=f0 + dur)
    bpy.ops.mesh.primitive_circle_add(vertices=24, radius=0.035, fill_type="NGON", location=pts[0], rotation=(D(90), 0, 0))
    dot = bpy.context.active_object; dot.name = name + "_dot"; dot.data.materials.append(mat)
    bs.key(dot, f0 - 1, scale=0.001); bs.key(dot, f0 + 2, scale=1.3); bs.key(dot, f0 + 6, scale=1.0)
    return ob, dot


RED, RED_S = emit("arcRed", "#FF2D2D", 2.4)
ORA, ORA_S = emit("arcOrange", "#FFB43C", 2.4)
F4 = G(11.1)
incoming = [arc("in1", (0.215, 0.565), (0.700, 0.420), 0.20, RED, F4),
            arc("in2", (0.250, 0.605), (0.745, 0.470), 0.18, RED, F4 + 3),
            arc("in3", (0.195, 0.500), (0.640, 0.330), 0.20, RED, F4 + 6),
            arc("in4", (0.270, 0.640), (0.790, 0.540), 0.16, RED, F4 + 10)]
FB = G(17.1)
counter = [arc("out1", (0.720, 0.450), (0.240, 0.580), 0.24, ORA, FB, 14),
           arc("out2", (0.760, 0.500), (0.280, 0.660), 0.22, ORA, FB + 3, 14),
           arc("out3", (0.680, 0.400), (0.200, 0.520), 0.26, ORA, FB + 6, 14)]
FIRE = G(17.72)
for f, v in ((FIRE - 1, 1.0), (FIRE, 5.0), (FIRE + 3, 2.0), (FIRE + 9, 1.0)):
    key_val(MAP_STRENGTH, f, v)
for ob, dot in counter:                                       # it only happens in his head: gone after the shot
    for o_ in (ob, dot):
        o_.hide_render = False; o_.keyframe_insert("hide_render", frame=FB - 2)
        o_.hide_render = True; o_.keyframe_insert("hide_render", frame=G(18.75))
NOTHING = G(28.2)                                            # "Nothing": the incoming arcs fade off the map
key_val(RED_S, NOTHING, 2.4); key_val(RED_S, NOTHING + 10, 0.0)

# ---- the ground radar: a round scope on the wall to his right, the sweep finds nothing
SC0 = Vector((-2.54, -0.9, 1.95))
GRN, _ = emit("scopeGreen", "#5CFF8A", 1.6)
DGR, _ = emit("scopeDark", "#0A3A22", 1.0)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.44, depth=0.10, location=SC0, rotation=(0, D(90), 0))
bez = bpy.context.active_object; bez.name = "scopeBezel"; bez.data.materials.append(M["frame"]); toon.outline(bez, 0.008)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.37, depth=0.01, location=SC0 + Vector((0.053, 0, 0)), rotation=(0, D(90), 0))
bpy.context.active_object.data.materials.append(DGR)
for rr in (0.12, 0.245, 0.36):
    bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.004, major_segments=64, minor_segments=6,
                                     location=SC0 + Vector((0.06, 0, 0)), rotation=(0, D(90), 0))
    bpy.context.active_object.data.materials.append(GRN)
for sz in ((0.006, 0.72, 0.006), (0.006, 0.006, 0.72)):
    o_ = bs.box("scopeCross", size=sz, loc=tuple(SC0 + Vector((0.06, 0, 0))), material=GRN, bevel=0.0)
sweep = bpy.data.objects.new("sweep", None); sc.collection.objects.link(sweep); sweep.location = SC0 + Vector((0.063, 0, 0))
for k, (a0, a1, s) in enumerate(((0, 1.6, 2.2), (1.6, 12, 0.55), (12, 34, 0.22))):
    mt, _ = emit(f"sweep{k}", "#5CFF8A", s)
    bm = bmesh.new(); c0 = bm.verts.new((0, 0, 0)); ring = []
    for i in range(9):
        ang = D(a0 + (a1 - a0) * i / 8); ring.append(bm.verts.new((0, 0.355 * math.cos(ang), 0.355 * math.sin(ang))))
    for i in range(8):
        bm.faces.new((c0, ring[i], ring[i + 1]))
    mesh = bpy.data.meshes.new(f"sweep{k}"); bm.to_mesh(mesh); bm.free(); mesh.materials.append(mt)
    w_ = bpy.data.objects.new(f"sweep{k}", mesh); sc.collection.objects.link(w_); w_.parent = sweep; w_.location = (0.001 * k, 0, 0)
sweep.rotation_mode = "XYZ"
bs.key(sweep, G(18.0), interp="LINEAR", rotation=(0, 0, 0)); bs.key(sweep, G(21.5), interp="LINEAR", rotation=(-840, 0, 0))
bs.light("POINT", loc=tuple(SC0 + Vector((0.5, 0, 0))), energy=25, color="#5CFF8A", size=0.2, name="scopeGlow")

# ---- space: the satellite over the clouds, sunlight glinting off them (far above the bunker)
Z0 = 400.0
SKY_F = G(29.96) - 1
sea = bs.box("sea", size=(4000, 4000, 1), loc=(0, 0, Z0 - 42), material=toon.material("sea", "#1F4C9A", shadow="#0F2250", rim=None), bevel=0)
CL = toon.material("cloud", "#F6F2FF", shadow="#7F86C9", rim="#FFD7A0", rim_width=0.2, band=0.38)
bm = bmesh.new()
for i in range(230):
    far = i >= 150
    cx, cy = random.uniform(-90, 90) if not far else random.uniform(-220, 220), random.uniform(-10, 150) if not far else random.uniform(150, 420)
    for j in range(random.randint(3, 6)):
        r = random.uniform(2.5, 6.5) * (2.0 if far else 1.0)
        mat_ = Matrix.Translation((cx + random.uniform(-6, 6) * (2 if far else 1), cy + random.uniform(-5, 5) * (2 if far else 1),
                                   Z0 - 30 + random.uniform(-1, 2.5))) @ Matrix.Diagonal((r, r, r * 0.5, 1))
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=mat_)
cmesh = bpy.data.meshes.new("clouds"); bm.to_mesh(cmesh); bm.free()
for p_ in cmesh.polygons:
    p_.use_smooth = True
clouds = bpy.data.objects.new("clouds", cmesh); sc.collection.objects.link(clouds); cmesh.materials.append(CL); toon.outline(clouds, 0.12)
sun = bs.light("SUN", loc=(-160, -60, Z0 + 140), aim=(0, 30, Z0 - 30), energy=0, color="#FFE2B4", name="sun", angle=2.0)
sun.data.keyframe_insert("energy", frame=SKY_F - 1); sun.data.energy = 3.2; sun.data.keyframe_insert("energy", frame=SKY_F)
camS = bs.camera("camS", lens=24, loc=(-3.0, -7.0, Z0 + 2.0), aim=(2.0, 26.0, Z0 - 17.0))
camS.data.clip_start, camS.data.clip_end = 0.3, 5000
bs.move(camS, SKY_F, loc=(-3.0, -7.0, Z0 + 2.0), aim=(2.0, 26.0, Z0 - 17.0), lens=24)
bs.move(camS, NT, loc=(-2.2, -4.6, Z0 + 1.4), aim=(2.6, 27.0, Z0 - 17.5), lens=26)
sc.frame_set(SKY_F); bpy.context.view_layer.update()
SAT = camS.matrix_world @ Vector((0.9, 2.6, -10.5))
gold = toon.material("satGold", "#E2B044", shadow="#7A4E7E", rim="#FFF0B0")
blue = toon.material("satPanel", "#2F63DA", shadow="#16245A", rim="#9FD0FF")
white = toon.material("satWhite", "#EDEBF5", shadow="#7C80B8", rim="#FFE2B4")
sat = bpy.data.objects.new("satellite", None); sc.collection.objects.link(sat); sat.location = SAT
for nm, size, loc, mt in (("satBody", (0.8, 0.8, 1.3), (0, 0, 0), gold), ("panelL", (2.6, 0.05, 0.95), (-1.85, 0, 0.1), blue),
                          ("panelR", (2.6, 0.05, 0.95), (1.85, 0, 0.1), blue), ("boom", (1.0, 0.06, 0.06), (0, 0, 0.1), white)):
    o_ = bs.box(nm, size=size, loc=(0, 0, 0), material=mt, bevel=0.02); o_.parent = sat; o_.location = loc; toon.outline(o_, 0.02)
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.55, radius2=0.08, depth=0.32, location=(0, 0, 0))
dish = bpy.context.active_object; dish.name = "dish"; dish.data.materials.append(white); toon.outline(dish, 0.02)
dish.parent = sat; dish.location = (0, 0, -0.85); dish.rotation_euler = (D(180), 0, 0)
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.02, depth=0.9, location=(0, 0, 0))
ant = bpy.context.active_object; ant.data.materials.append(white); ant.parent = sat; ant.location = (0.25, 0.2, 1.05)
sat.rotation_mode = "XYZ"
bs.key(sat, SKY_F, rotation=(18, -10, 30)); bs.key(sat, NT, rotation=(18, -8, 38))
STAR, _ = emit("glint", "#FFF4D6", 6.0)
for i in range(44):
    bm = bmesh.new(); c0 = bm.verts.new((0, 0, 0)); tips = []
    for k in range(8):
        ang = k * math.pi / 4; rr = 1.0 if k % 2 == 0 else 0.16
        tips.append(bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), 0)))
    for k in range(8):
        bm.faces.new((c0, tips[k], tips[(k + 1) % 8]))
    mesh = bpy.data.meshes.new("glint"); bm.to_mesh(mesh); bm.free(); mesh.materials.append(STAR)
    g_ = bpy.data.objects.new(f"glint{i}", mesh); sc.collection.objects.link(g_)
    g_.location = (random.uniform(-16, 20), random.uniform(14, 80), Z0 - 26.0 + random.uniform(0, 1.5))
    tc = g_.constraints.new("TRACK_TO"); tc.target = camS; tc.track_axis, tc.up_axis = "TRACK_Z", "UP_Y"
    sz = random.uniform(1.6, 3.2) * (g_.location.y / 40)
    f0 = random.randint(G(30.15), NT - 14)
    bs.key(g_, f0 - 1, scale=0.001); bs.key(g_, f0 + 4, scale=sz); bs.key(g_, f0 + 11, scale=0.001)
    if f0 + 30 < NT:
        bs.key(g_, f0 + 29, scale=0.001); bs.key(g_, f0 + 34, scale=sz * 0.8); bs.key(g_, min(NT, f0 + 41), scale=0.001)

# ---- the new cameras (global frames)
def cam(name, f0, f1, loc0, aim0, lens0, loc1, aim1, lens1, fstop=None):
    c_ = bs.camera(name, lens=lens0, loc=tuple(loc0), aim=tuple(aim0), fstop=fstop)
    bs.move(c_, f0, loc=tuple(loc0), aim=tuple(aim0), lens=lens0); bs.move(c_, f1, loc=tuple(loc1), aim=tuple(aim1), lens=lens1)
    bs.cut(f0, c_)
    return c_


V = lambda *a: Vector(a)
camW = cam("camW", 1, 94, V(1.65, -2.15, 2.35), V(0.0, 0.15, 1.05), 24, V(1.2, -1.6, 2.0), V(0.0, 0.2, 1.1), 27, 4.0)
camM = cam("camM", 261, 297, V(-0.15, -1.0, 1.9), V(-0.12, -2.71, 1.98), 16, V(-0.12, -1.1, 1.9), V(-0.1, -2.71, 1.98), 18)
hE = head_at(G(13.0), 0.0)
camE = cam("camE", 298, 388, hE + V(0.62, -1.25, -0.10), hE + V(0.06, 0, -0.10), 38, hE + V(0.50, -1.02, -0.06), hE + V(0.06, 0, -0.07), 44, 2.8)
camF = cam("camF", 389, 451, V(0.35, -1.05, 1.95), V(0.1, -2.71, 1.98), 17, V(0.3, -1.15, 1.95), V(0.08, -2.71, 1.98), 19.5)
camG = cam("camG", 452, 511, SC0 + V(1.25, 0.42, -0.08), SC0 + V(0, 0, 0), 32, SC0 + V(1.05, 0.30, -0.05), SC0 + V(0, 0, 0), 34)
hH = head_at(G(22.6), 0.02)
camH = cam("camH", 512, 588, hH + V(-0.22, -0.98, -0.05), hH, 50, hH + V(-0.18, -0.80, -0.04), hH, 54, 2.0)
hI = head_at(G(25.2), 0.0)
camI = cam("camI", 589, 643, hI + V(0.42, -0.92, -0.10), hI + V(0.05, 0, -0.04), 44, hI + V(0.36, -0.82, -0.08), hI + V(0.05, 0, -0.04), 47, 2.4)
camJ = cam("camJ", 644, 690, V(1.15, 1.75, 2.35), V(-0.15, -2.2, 1.35), 22, V(1.0, 1.5, 2.25), V(-0.15, -2.2, 1.4), 23.5)
hK = head_at(G(29.0), 0.02)
camK = cam("camK", 691, 719, hK + V(0.04, -0.86, -0.04), hK, 50, hK + V(0.03, -0.76, -0.03), hK, 53, 2.0)
bs.cut(G(29.96), camS)
# Moscow fires back: the picture jolts on "fire"
for f, dz in ((FIRE - 1, 0.0), (FIRE, 0.03), (FIRE + 2, -0.025), (FIRE + 4, 0.012), (FIRE + 7, 0.0)):
    camF.location.z = 1.95 + dz; camF.keyframe_insert("location", index=2, frame=f)
for cm in (camA, camB, camC, camW, camM, camE, camF, camG, camH, camI, camJ, camK, camS):
    bs.shake(cm, strength=0.003)

# expressions: hard switches
act = face.node_tree.animation_data.action
for fc in bs._fcurves(act):
    for kp in fc.keyframe_points:
        kp.interpolation = "CONSTANT"

sc.camera = camW
if "--debug" in argv:
    sc.timeline_markers.clear(); dbg = bs.camera("dbg", lens=24, loc=tuple(float(x) for x in opt("--dbgcam", "1.6,-2.4,2.4").split(",")), aim=(0.3, 0, 0.9)); sc.camera = dbg
sc.frame_set(1)

bs.save(os.path.join(H, "scene.blend"))
print("saved", os.path.join(H, "scene.blend"))
if not (opt("--still") or opt("--frames")):
    sys.exit(0)                         # `run.mjs build` stops here; stills / render / final take it from scene.blend
os.makedirs(OUT, exist_ok=True)
im = sc.render.image_settings; im.file_format = "JPEG"; im.quality = 93
sc.render.resolution_percentage = int(opt("--pct", 40))
stills, rng = opt("--still"), opt("--frames")
if stills:
    frames = [int(x) for x in stills.split(",")]
elif rng:
    a_, b_ = rng.split("-"); frames = range(int(a_), int(b_) + 1)
else:
    frames = range(1, NT + 1)
for f in frames:
    if "--skip" in argv and os.path.exists(os.path.join(OUT, f"{f:04d}.jpg")):
        continue
    sc.frame_set(f); sc.render.filepath = os.path.join(OUT, f"{f:04d}")
    bpy.ops.render.render(write_still=True)
print("FILM DONE", len(list(frames)))
