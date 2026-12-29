"""The canvas for drawn expressions: the front of a character's head, rendered flat (its own texture, no light)
in an orthographic view, 1024 x 1024.   node scripts/run.mjs face-canvas <project> <character.glb> [--name hero]
                                                                         [--box x0 x1 z0 z1]
Edit that picture in Higgsfield once per expression (reference/assets.md), line the edits up with face-align,
and the build projects them back onto the head through the SAME box (lib: the face decal), so they fit exactly.
Without --box the box is found from the model: a square from the Head bone's base to the top of the head."""
import bpy, os, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
P, GLB = os.path.abspath(argv[0]), os.path.abspath(argv[1])
name = argv[argv.index("--name") + 1] if "--name" in argv else os.path.splitext(os.path.basename(GLB))[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
for o in list(bpy.data.objects):
    if o.name.startswith("Icosphere"):
        bpy.data.objects.remove(o)                                     # Meshy's stray helper object
arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
if arm:
    arm.animation_data_clear()
    for pb in arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
body = next((o for o in meshes if any(m.type == "ARMATURE" for m in o.modifiers)), max(meshes, key=lambda o: len(o.data.vertices)))
bpy.context.view_layer.update()
if "--box" in argv:
    i = argv.index("--box"); BOX = tuple(float(v) for v in argv[i + 1:i + 5])
else:
    dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg)
    zs = [(ev.matrix_world @ v.co).z for v in ev.data.vertices]; top = max(zs)
    hb = next((b for b in arm.data.bones if b.name.lower() == "head"), None) if arm else None
    base = (arm.matrix_world @ hb.head_local).z if hb else top - 0.13 * (top - min(zs))
    s = (top - base) * 1.08
    BOX = (round(-s / 2, 3), round(s / 2, 3), round(top - s + 0.01, 3), round(top + 0.01, 3))
img = None
for m in body.data.materials:
    if m and m.node_tree:
        img = next((n.image for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage" and n.image), None)
        if img: break
m = bpy.data.materials.new("flat"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = img
em = nt.nodes.new("ShaderNodeEmission"); out = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(ti.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
for o in meshes:
    o.data.materials.clear(); o.data.materials.append(m)
sc = bpy.context.scene
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in eng else "BLENDER_EEVEE"
sc.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.5, 0.5, 1)
cd = bpy.data.cameras.new("ortho"); cd.type = "ORTHO"; cd.ortho_scale = BOX[1] - BOX[0]
cam = bpy.data.objects.new("ortho", cd); sc.collection.objects.link(cam)
cam.location = ((BOX[0] + BOX[1]) / 2, -3.0, (BOX[2] + BOX[3]) / 2); cam.rotation_euler = (1.5707963, 0, 0)
sc.camera = cam; sc.render.resolution_x = sc.render.resolution_y = 1024; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
D = os.path.join(P, "assets", "faces", name); os.makedirs(D, exist_ok=True)
sc.render.filepath = os.path.join(D, "neutral.png"); bpy.ops.render.render(write_still=True)
open(os.path.join(D, "box.txt"), "w").write(" ".join(str(v) for v in BOX) + "\n")
print(f"FACE CANVAS {sc.render.filepath}\nbox (x0 x1 z0 z1, metres, model as imported): {BOX}  -> also in {D}/box.txt")
