"""Shared helpers for the whale short: import, posing, materials, procedural meshes, GN builder."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Quaternion, Matrix, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
TMP = os.path.join(ROOT, "tmp")
FPS = 24
V = Vector


def sec2f(t):
    return int(round(t * FPS)) + 1


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ease(x):
    x = max(0.0, min(1.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def lerp(a, b, t):
    return a + (b - a) * t


def vlerp(a, b, t):
    return Vector(a).lerp(Vector(b), t)


# ---------------------------------------------------------------- collections
def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        if parent is not None:
            parent.children.link(c)
    return c


def put(obj, c):
    for uc in list(obj.users_collection):
        uc.objects.unlink(obj)
    c.objects.link(obj)
    return obj


def new_obj(name, data, c):
    o = bpy.data.objects.new(name, data)
    c.objects.link(o)
    return o


# ---------------------------------------------------------------- materials
def nodes_clear(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return nt


def mat_basic(name, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, emit=None, emit_str=0.0, alpha=1.0,
              sss=0.0, spec=0.5, transmission=0.0, ior=1.45, coat=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    b.inputs["IOR"].default_value = ior
    b.inputs["Transmission Weight"].default_value = transmission
    b.inputs["Coat Weight"].default_value = coat
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_str
    nt.links.new(b.outputs[0], out.inputs[0])
    if alpha < 1.0 or transmission > 0:
        m.surface_render_method = 'BLENDED' if alpha < 1.0 else 'DITHERED'
    return m


def mat_emit(name, color, strength=1.0, alpha=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = nodes_clear(m)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*color, 1)
    e.inputs[1].default_value = strength
    if alpha is None:
        nt.links.new(e.outputs[0], out.inputs[0])
    else:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader")
        mx.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(e.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
        m.surface_render_method = 'BLENDED'
    return m


def assign(obj, mat, slot_all=True):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


# ---------------------------------------------------------------- shader node builder
class NB:
    """Tiny node-graph builder for shader / geometry / compositor trees."""

    def __init__(self, nt):
        self.nt = nt

    def n(self, typ, inputs=None, props=None, **kw):
        node = self.nt.nodes.new(typ)
        for k, v in (props or {}).items():
            setattr(node, k, v)
        for k, v in (inputs or {}).items():
            self.set(node, k, v)
        return node

    def set(self, node, key, v):
        sock = node.inputs[key]
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif isinstance(v, bpy.types.Node):
            self.nt.links.new(v.outputs[0], sock)
        else:
            try:
                sock.default_value = v
            except (TypeError, ValueError):
                if hasattr(v, "__len__") and len(v) == 3:
                    sock.default_value = (*v, 1.0)
                else:
                    raise

    def link(self, a, b):
        if isinstance(a, bpy.types.Node):
            a = a.outputs[0]
        self.nt.links.new(a, b)

    # shader math shortcuts
    def math(self, op, a, b=0.0, c=0.0, clamp=False):
        node = self.n("ShaderNodeMath", props={"operation": op, "use_clamp": clamp})
        self.set(node, 0, a)
        self.set(node, 1, b)
        if len(node.inputs) > 2:
            self.set(node, 2, c)
        return node.outputs[0]

    def vmath(self, op, a, b=(0, 0, 0)):
        node = self.n("ShaderNodeVectorMath", props={"operation": op})
        self.set(node, 0, a)
        self.set(node, 1, b)
        return node.outputs[0] if op not in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else node.outputs["Value"]

    def mix(self, fac, a, b, dtype='RGBA', blend='MIX'):
        node = self.n("ShaderNodeMix", props={"data_type": dtype, "blend_type": blend})
        if dtype == 'RGBA':
            self.set(node, 0, fac)
            self.set(node, 6, a)
            self.set(node, 7, b)
            return node.outputs[2]
        elif dtype == 'FLOAT':
            self.set(node, 0, fac)
            self.set(node, 2, a)
            self.set(node, 3, b)
            return node.outputs[0]
        else:
            self.set(node, 0, fac)
            self.set(node, 4, a)
            self.set(node, 5, b)
            return node.outputs[1]

    def ramp(self, fac, stops, interp='LINEAR'):
        node = self.n("ShaderNodeValToRGB")
        cr = node.color_ramp
        cr.interpolation = interp
        while len(cr.elements) > 1:
            cr.elements.remove(cr.elements[-1])
        cr.elements[0].position = stops[0][0]
        cr.elements[0].color = (*stops[0][1], 1) if len(stops[0][1]) == 3 else stops[0][1]
        for p, c in stops[1:]:
            e = cr.elements.new(p)
            e.color = (*c, 1) if len(c) == 3 else c
        self.set(node, 0, fac)
        return node.outputs[0]


def mat_new(name):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    nt = nodes_clear(m)
    return m, NB(nt)


# ---------------------------------------------------------------- characters
_char_cache = {}


def import_glb(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ASSETS, name + ".glb"))
    new = [o for o in bpy.data.objects if o not in before]
    for o in list(new):
        if o.name.startswith("Icosphere"):
            new.remove(o)
            bpy.data.objects.remove(o, do_unlink=True)
    return new


def import_char(kind, name, c):
    """Import (or duplicate) a rigged character; returns (armature, mesh)."""
    if kind not in _char_cache:
        objs = import_glb(kind)
        arm = [o for o in objs if o.type == 'ARMATURE'][0]
        mesh = [o for o in objs if o.type == 'MESH'][0]
        _char_cache[kind] = (arm, mesh)
        arm.name = name
        mesh.name = name + "_body"
        put(arm, c)
        put(mesh, c)
        arm.animation_data_clear()
        mesh.animation_data_clear()
        arm.rotation_mode = 'XYZ'
        for pb in arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.location = (0, 0, 0)
            pb.scale = (1, 1, 1)
        rest_info(arm)
        return arm, mesh
    a0, m0 = _char_cache[kind]
    arm = a0.copy()
    arm.animation_data_clear()
    arm.rotation_mode = 'XYZ'
    arm.name = name
    mesh = m0.copy()
    mesh.name = name + "_body"
    c.objects.link(arm)
    c.objects.link(mesh)
    mesh.parent = arm
    for md in mesh.modifiers:
        if md.type == 'ARMATURE':
            md.object = arm
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    return arm, mesh


CHAIN_CHILD = {
    "Hips": "Spine02", "Spine02": "Spine01", "Spine01": "Spine", "Spine": "neck", "neck": "Head", "Head": "head_end",
    "LeftShoulder": "LeftArm", "LeftArm": "LeftForeArm", "LeftForeArm": "LeftHand",
    "RightShoulder": "RightArm", "RightArm": "RightForeArm", "RightForeArm": "RightHand",
    "LeftUpLeg": "LeftLeg", "LeftLeg": "LeftFoot", "LeftFoot": "LeftToeBase",
    "RightUpLeg": "RightLeg", "RightLeg": "RightFoot", "RightFoot": "RightToeBase",
}


def rest_info(arm):
    """Rest direction (armature space) for every bone, stored per armature data."""
    d = {}
    for b in arm.data.bones:
        ch = CHAIN_CHILD.get(b.name)
        if ch and ch in arm.data.bones:
            v = arm.data.bones[ch].head_local - b.head_local
        else:
            v = b.tail_local - b.head_local
        d[b.name] = v.normalized()
    return d


_rest_cache = {}


def rest_dirs(arm):
    k = arm.data.name
    if k not in _rest_cache:
        _rest_cache[k] = rest_info(arm)
    return _rest_cache[k]


def bone_order(arm):
    out = []

    def rec(b):
        out.append(b)
        for c in b.children:
            rec(c)
    for b in arm.data.bones:
        if b.parent is None:
            rec(b)
    return out


def pose(arm, spec, frame=None, twist=None):
    """spec: bone -> desired direction (character frame: +X = his left, -Y = forward, +Z = up).
    Bones not in spec keep their parent's orientation (rest relative). twist: bone -> degrees about its direction."""
    rd = rest_dirs(arm)
    twist = twist or {}
    W = {}
    for b in bone_order(arm):
        pb = arm.pose.bones[b.name]
        Wp = W[b.parent.name] if b.parent else Quaternion()
        if b.name in spec and spec[b.name] is not None:
            D = Vector(spec[b.name]).normalized()
            v = Wp @ rd[b.name]
            R = v.rotation_difference(D)
            Wb = R @ Wp
        else:
            Wb = Wp.copy()
        if b.name in twist:
            axis = Wb @ rd[b.name]
            Wb = Quaternion(axis, math.radians(twist[b.name])) @ Wb
        W[b.name] = Wb
        M = b.matrix_local.to_quaternion()
        q = M.inverted() @ Wp.inverted() @ Wb @ M
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = q
        if frame is not None:
            pb.keyframe_insert("rotation_quaternion", frame=frame)
    return W


def dir_from(yaw=0.0, pitch=0.0):
    """Unit vector from angles in degrees: yaw around Z from -Z(down)?  helper: pitch from horizontal."""
    y, p = math.radians(yaw), math.radians(pitch)
    return Vector((math.cos(p) * math.sin(y), -math.cos(p) * math.cos(y), math.sin(p)))


def key_obj(o, frame, loc=None, rot=None, scale=None):
    if loc is not None:
        o.location = loc
        o.keyframe_insert("location", frame=frame)
    if rot is not None:
        o.rotation_mode = 'XYZ'
        o.rotation_euler = rot
        o.keyframe_insert("rotation_euler", frame=frame)
    if scale is not None:
        o.scale = scale if hasattr(scale, "__len__") else (scale,) * 3
        o.keyframe_insert("scale", frame=frame)


def all_linear(idblock):
    ad = idblock.animation_data
    if ad and ad.action:
        for fc in fcurves_of(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'


def fcurves_of(action):
    # Blender 4.4+ layered actions
    if hasattr(action, "layers") and len(action.layers):
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
        return out
    return list(action.fcurves)


def make_linear_all():
    for a in bpy.data.actions:
        for fc in fcurves_of(a):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'


# ---------------------------------------------------------------- procedural meshes
def loft(name, sections, c, ring=16, cap=True, smooth_shade=True):
    """sections: list of (x, y, z, ry, rz) – ellipse rings perpendicular to X axis centred at (x,y,z)."""
    bm = bmesh.new()
    rings = []
    for (x, y, z, ry, rz) in sections:
        r = []
        for i in range(ring):
            a = 2 * math.pi * i / ring
            r.append(bm.verts.new((x, y + ry * math.cos(a), z + rz * math.sin(a))))
        rings.append(r)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(ring):
            j = (i + 1) % ring
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    o = new_obj(name, me, c)
    if smooth_shade:
        for p in me.polygons:
            p.use_smooth = True
    return o


def prim(kind, name, c, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), **kw):
    fn = {"cube": bpy.ops.mesh.primitive_cube_add, "sphere": bpy.ops.mesh.primitive_uv_sphere_add,
          "ico": bpy.ops.mesh.primitive_ico_sphere_add, "cyl": bpy.ops.mesh.primitive_cylinder_add,
          "cone": bpy.ops.mesh.primitive_cone_add, "plane": bpy.ops.mesh.primitive_plane_add,
          "torus": bpy.ops.mesh.primitive_torus_add, "grid": bpy.ops.mesh.primitive_grid_add}[kind]
    fn(**kw)
    o = bpy.context.active_object
    o.name = name
    o.location = loc
    o.rotation_euler = rot
    o.scale = scale
    put(o, c)
    return o


def shade_smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True


def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    oe = o.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(oe)
    o.modifiers.clear()
    old = o.data
    o.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    return o


def text_obj(name, body, c, size=1.0, font=None, extrude=0.0, align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = 'CENTER'
    if font:
        cu.font = font
    return new_obj(name, cu, c)


# ---------------------------------------------------------------- GN builder
class GB:
    def __init__(self, name):
        ng = bpy.data.node_groups.get(name)
        if ng:
            bpy.data.node_groups.remove(ng)
        ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
        self.ng = ng
        ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
        ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
        self.inp = ng.nodes.new("NodeGroupInput")
        self.out = ng.nodes.new("NodeGroupOutput")
        self.b = NB(ng)

    def n(self, typ, inputs=None, props=None):
        return self.b.n(typ, inputs, props)

    def link(self, a, b):
        self.b.link(a, b)

    def set(self, node, key, v):
        self.b.set(node, key, v)

    def math(self, op, a, b=0.0, c=0.0):
        node = self.n("ShaderNodeMath", props={"operation": op})
        self.set(node, 0, a)
        self.set(node, 1, b)
        self.set(node, 2, c)
        return node.outputs[0]

    def vmath(self, op, a, b=(0, 0, 0), scale=None):
        node = self.n("ShaderNodeVectorMath", props={"operation": op})
        self.set(node, 0, a)
        self.set(node, 1, b)
        if scale is not None:
            self.set(node, "Scale", scale)
        if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE"):
            return node.outputs["Value"]
        return node.outputs["Vector"]

    def combine(self, x, y, z):
        node = self.n("ShaderNodeCombineXYZ")
        self.set(node, 0, x)
        self.set(node, 1, y)
        self.set(node, 2, z)
        return node.outputs[0]

    def sep(self, v):
        node = self.n("ShaderNodeSeparateXYZ")
        self.set(node, 0, v)
        return node.outputs

    def rnd(self, lo, hi, seed=0, dtype='FLOAT', id_=None):
        node = self.n("FunctionNodeRandomValue", props={"data_type": dtype})
        st = 'VALUE' if dtype == 'FLOAT' else 'VECTOR'
        mn = [s for s in node.inputs if s.name == "Min" and s.type == st][0]
        mx = [s for s in node.inputs if s.name == "Max" and s.type == st][0]
        mn.default_value = lo
        mx.default_value = hi
        out = [s for s in node.outputs if s.type == st][0]
        node.inputs["Seed"].default_value = seed
        if id_ is not None:
            self.link(id_, node.inputs["ID"])
        return out

    def time(self):
        return self.n("GeometryNodeInputSceneTime").outputs["Seconds"]

    def index(self):
        return self.n("GeometryNodeInputIndex").outputs[0]

    def finish(self, geo):
        self.link(geo, self.out.inputs[0])
        return self.ng


def add_gn(obj, ng, name="GN"):
    md = obj.modifiers.new(name, 'NODES')
    md.node_group = ng
    return md


# ---------------------------------------------------------------- whale
def whale_jaw_shape(obj, up_deg=30.0, low_deg=22.0, hinge=(-0.42, 0.19), mid_deg=19.0):
    """Adds shape key 'close' that rotates upper jaw down / lower jaw up about a lateral hinge (mesh units)."""
    me = obj.data
    if not me.shape_keys:
        obj.shape_key_add(name="Basis")
    sk = obj.shape_key_add(name="close", from_mix=False)
    hy, hz = hinge
    for i, v in enumerate(me.vertices):
        x, y, z = v.co
        f = -(y - hy)
        h = z - hz
        wy = smooth((-(y) - 0.36) / (0.52 - 0.36))
        if wy <= 0:
            continue
        a = math.degrees(math.atan2(h, f))
        s = smooth((a - (mid_deg - 6)) / 12.0)
        d = math.radians(wy * (s * (-up_deg) + (1 - s) * low_deg))
        cf, ch = math.cos(d), math.sin(d)
        f2 = f * cf - h * ch
        h2 = f * ch + h * cf
        sk.data[i].co = (x, hy - f2, hz + h2)
    return sk
