"""Shared helpers for the lantern short (Blender 5.2, EEVEE)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler, Quaternion

import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + os.sep   # the project folder (this file is in scene/)
A = ROOT + "assets" + os.sep
FPS = 24


def F(t):
    """seconds -> frame number (frame 1 == t 0)."""
    return int(round(t * FPS)) + 1


def T(f):
    return (f - 1) / FPS


# ---------------------------------------------------------------- utilities
def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    return smooth(x)


def lerp(a, b, t):
    return a + (b - a) * t


def vlerp(a, b, t):
    return Vector(a).lerp(Vector(b), t)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


class Noise1D:
    """Cheap smooth value noise for handheld camera / flicker."""

    def __init__(self, seed, n=4096):
        r = random.Random(seed)
        self.v = [r.uniform(-1, 1) for _ in range(n)]

    def __call__(self, x):
        i = int(math.floor(x))
        f = x - i
        a = self.v[i % len(self.v)]
        b = self.v[(i + 1) % len(self.v)]
        f = f * f * (3 - 2 * f)
        return a + (b - a) * f

    def fbm(self, x, oct=3):
        s, amp, fr, norm = 0.0, 1.0, 1.0, 0.0
        for k in range(oct):
            s += amp * self(x * fr + k * 37.1)
            norm += amp
            amp *= 0.5
            fr *= 2.0
        return s / norm


def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj


def new_coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def mesh_obj(name, bm, coll, mat=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    if mat:
        if isinstance(mat, (list, tuple)):
            for m in mat:
                me.materials.append(m)
        else:
            me.materials.append(mat)
    return o


def box(name, coll, size, loc=(0, 0, 0), mat=None, rot=(0, 0, 0), bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    o = mesh_obj(name, bm, coll, mat)
    o.location = loc
    o.rotation_euler = rot
    if bevel > 0:
        m = o.modifiers.new("bev", 'BEVEL')
        m.width = bevel
        m.segments = 2
        m.limit_method = 'ANGLE'
    return o


def cyl(name, coll, r, h, loc=(0, 0, 0), mat=None, rot=(0, 0, 0), seg=16, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                          radius1=r, radius2=(r if r2 is None else r2), depth=h)
    o = mesh_obj(name, bm, coll, mat)
    o.location = loc
    o.rotation_euler = rot
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return o


def sphere(name, coll, r, loc=(0, 0, 0), mat=None, seg=16, ring=8):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=r)
    o = mesh_obj(name, bm, coll, mat)
    o.location = loc
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def plane(name, coll, sx, sy, loc=(0, 0, 0), mat=None, rot=(0, 0, 0), sub=0):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=max(1, sub), y_segments=max(1, sub), size=0.5)
    bmesh.ops.scale(bm, vec=Vector((sx, sy, 1)), verts=bm.verts)
    o = mesh_obj(name, bm, coll, mat)
    o.location = loc
    o.rotation_euler = rot
    return o


def instance(src, name, coll, loc, rot=(0, 0, 0), scale=None):
    o = bpy.data.objects.new(name, src.data)
    coll.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    if scale is not None:
        o.scale = scale if hasattr(scale, '__len__') else (scale, scale, scale)
    for m in src.modifiers:
        nm = o.modifiers.new(m.name, m.type)
        for attr in ('width', 'segments', 'limit_method', 'levels', 'render_levels'):
            if hasattr(m, attr):
                setattr(nm, attr, getattr(m, attr))
    return o


# ---------------------------------------------------------------- keyframes
def key(owner, path, frame, value=None, interp='LINEAR', index=-1):
    if value is not None:
        if index >= 0:
            getattr(owner, path)[index] = value
        else:
            setattr(owner, path, value)
    owner.keyframe_insert(path, frame=frame, index=index)


def set_interp(idblock, interp='LINEAR'):
    ad = getattr(idblock, 'animation_data', None)
    if not ad or not ad.action:
        return
    for fc in iter_fcurves(ad.action):
        for kp in fc.keyframe_points:
            kp.interpolation = interp


def iter_fcurves(action):
    # Blender 5 layered actions
    if hasattr(action, 'layers') and len(action.layers):
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        yield fc
    elif hasattr(action, 'fcurves'):
        for fc in action.fcurves:
            yield fc


class KeyBuffer:
    """Collect (path,index)->[(frame,value)] and write fcurves in bulk."""

    def __init__(self, idblock):
        self.id = idblock
        self.data = {}

    def add(self, path, index, frame, value):
        self.data.setdefault((path, index), []).append((frame, value))

    def add_vec(self, path, frame, vec):
        for i, v in enumerate(vec):
            self.add(path, i, frame, v)

    def flush(self, interp='LINEAR'):
        idb = self.id
        if not self.data:
            return
        # create fcurves via keyframe_insert once, then bulk fill
        for (path, index), pts in self.data.items():
            pts.sort()
            # dedupe frames
            d = {}
            for f, v in pts:
                d[f] = v
            pts = sorted(d.items())
            idb.keyframe_insert(path, index=index, frame=pts[0][0])
            fc = None
            for c in iter_fcurves(idb.animation_data.action):
                if c.data_path == path and c.array_index == max(index, 0):
                    fc = c
                    break
            fc.keyframe_points.clear()
            fc.keyframe_points.add(len(pts))
            co = []
            for f, v in pts:
                co += [f, v]
            fc.keyframe_points.foreach_set('co', co)
            ip = {'LINEAR': 1, 'CONSTANT': 0, 'BEZIER': 2}[interp]
            fc.keyframe_points.foreach_set('interpolation', [ip] * len(pts))
            fc.update()
        self.data = {}


# ---------------------------------------------------------------- materials
def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def nodes(m):
    return m.node_tree.nodes, m.node_tree.links


def principled(m):
    return m.node_tree.nodes.get("Principled BSDF")


def mat_basic(name, color, rough=0.5, metal=0.0, emit=None, emit_strength=0.0, spec=0.5):
    m = new_mat(name)
    p = principled(m)
    p.inputs['Base Color'].default_value = (*color[:3], 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if 'Specular IOR Level' in p.inputs:
        p.inputs['Specular IOR Level'].default_value = spec
    if emit is not None:
        p.inputs['Emission Color'].default_value = (*emit[:3], 1)
        p.inputs['Emission Strength'].default_value = emit_strength
    return m


def mat_emit(name, color, strength):
    m = new_mat(name)
    nt = m.node_tree
    nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission')
    e.inputs[0].default_value = (*color[:3], 1)
    e.inputs[1].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def tex_noise_color(m, c1, c2, scale=5.0, detail=4.0, coord='Object', fac_bias=(0.3, 0.7)):
    """returns a socket with a noisy colour mix"""
    nt = m.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs[coord], n.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = fac_bias[0]
    ramp.color_ramp.elements[1].position = fac_bias[1]
    ramp.color_ramp.elements[0].color = (*c1[:3], 1)
    ramp.color_ramp.elements[1].color = (*c2[:3], 1)
    nt.links.new(n.outputs['Fac'], ramp.inputs['Fac'])
    return ramp.outputs['Color'], tc, n


# ---------------------------------------------------------------- characters
class Character:
    def __init__(self, name, faces, face_rect, mask_rect, scale=1.0, coll=None):
        """faces: list of expression names (first must be neutral)
        face_rect: (x0,x1,z0,z1) world-space area covered by the face images (rest pose)
        mask_rect: (x0,x1,z0,z1,ymax) polygons allowed to show the swapped face"""
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=A + name + ".glb")
        new = [o for o in bpy.data.objects if o not in before]
        for o in list(new):
            if o.name.startswith("Icosphere"):
                new.remove(o)
                bpy.data.objects.remove(o, do_unlink=True)
        self.arm = [o for o in new if o.type == 'ARMATURE'][0]
        self.mesh = [o for o in new if o.type == 'MESH'][0]
        self.arm.name = name + "_rig"
        self.mesh.name = name + "_body"
        if coll:
            for o in new:
                for c in list(o.users_collection):
                    c.objects.unlink(o)
                coll.objects.link(o)
        # drop the imported clip
        if self.arm.animation_data:
            self.arm.animation_data.action = None
        for pb in self.arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.location = (0, 0, 0)
            pb.scale = (1, 1, 1)
        self.base_scale = 0.01 * scale
        self.arm.scale = (self.base_scale,) * 3
        self.name = name
        self.faces = faces
        self.rest_q = {pb.name: pb.bone.matrix_local.to_quaternion() for pb in self.arm.pose.bones}
        self._setup_face(faces, face_rect, mask_rect)
        self.kb_arm = KeyBuffer(self.arm)
        self.kb_mat = KeyBuffer(self.mat.node_tree)

    def _setup_face(self, faces, rect, mrect):
        me = self.mesh.data
        M = self.mesh.matrix_world.copy()
        # rest-pose world matrix with the 0.01 import scale (character not scaled yet)
        M = Matrix.Diagonal((0.01, 0.01, 0.01, 1.0)) @ self.mesh.matrix_local
        R3 = M.to_3x3()
        x0, x1, z0, z1 = rect
        uv = me.uv_layers.new(name="FaceUV")
        mask = me.attributes.new("facemask", 'FLOAT', 'CORNER')
        mx0, mx1, mz0, mz1, ymax = mrect
        mvals = [0.0] * len(me.loops)
        uvs = [0.0] * (2 * len(me.loops))
        for p in me.polygons:
            c = M @ p.center
            n = (R3 @ p.normal).normalized()
            inside = (n.y < -0.55 and mx0 < c.x < mx1 and mz0 < c.z < mz1 and c.y < ymax)
            for li in p.loop_indices:
                v = M @ me.vertices[me.loops[li].vertex_index].co
                uvs[2 * li] = (v.x - x0) / (x1 - x0)
                uvs[2 * li + 1] = (v.z - z0) / (z1 - z0)
                mvals[li] = 1.0 if inside else 0.0
        uv.data.foreach_set('uv', uvs)
        mask.data.foreach_set('value', mvals)
        # material
        mat = self.mesh.material_slots[0].material
        mat.name = self.name + "_mat"
        self.mat = mat
        nt = mat.node_tree
        p = nt.nodes['Principled BSDF']
        base_link = [l for l in nt.links if l.to_socket == p.inputs['Base Color']][0]
        base_sock = base_link.from_socket
        uvn = nt.nodes.new('ShaderNodeUVMap')
        uvn.uv_map = "FaceUV"
        expr = nt.nodes.new('ShaderNodeValue')
        expr.name = "expr"
        expr.outputs[0].default_value = 0.0
        cur = None
        for i, fn in enumerate(faces):
            img = bpy.data.images.load(A + "faces/%s/%s.png" % (self.name, fn), check_existing=True)
            t = nt.nodes.new('ShaderNodeTexImage')
            t.image = img
            t.extension = 'EXTEND'
            t.interpolation = 'Cubic'
            nt.links.new(uvn.outputs[0], t.inputs[0])
            if cur is None:
                cur = t.outputs['Color']
                continue
            cmp = nt.nodes.new('ShaderNodeMath')
            cmp.operation = 'COMPARE'
            cmp.inputs[1].default_value = float(i)
            cmp.inputs[2].default_value = 0.25
            nt.links.new(expr.outputs[0], cmp.inputs[0])
            mix = nt.nodes.new('ShaderNodeMix')
            mix.data_type = 'RGBA'
            nt.links.new(cmp.outputs[0], mix.inputs['Factor'])
            nt.links.new(cur, mix.inputs['A'])
            nt.links.new(t.outputs['Color'], mix.inputs['B'])
            cur = mix.outputs['Result']
        att = nt.nodes.new('ShaderNodeAttribute')
        att.attribute_type = 'GEOMETRY'
        att.attribute_name = "facemask"
        fin = nt.nodes.new('ShaderNodeMix')
        fin.data_type = 'RGBA'
        nt.links.new(att.outputs['Fac'], fin.inputs['Factor'])
        nt.links.new(base_sock, fin.inputs['A'])
        nt.links.new(cur, fin.inputs['B'])
        nt.links.new(fin.outputs['Result'], p.inputs['Base Color'])
        # the baked normal map embosses the neutral features: switch it off on the face
        nm = [n for n in nt.nodes if n.type == 'NORMAL_MAP']
        if nm:
            inv = nt.nodes.new('ShaderNodeMath')
            inv.operation = 'SUBTRACT'
            inv.inputs[0].default_value = 1.0
            nt.links.new(att.outputs['Fac'], inv.inputs[1])
            nt.links.new(inv.outputs[0], nm[0].inputs['Strength'])
        # a touch less glossy plastic, Roblox-like
        self.expr_node = expr

    # ---- expressions
    def face(self, frame, name):
        idx = self.faces.index(name)
        self.kb_mat.add('nodes["expr"].outputs[0].default_value', -1, frame, float(idx))

    # ---- posing: rotations given as Euler degrees in character space
    #   x: +pitch forward for spine/head (look down), limbs: -x swings forward
    #   y: roll; z: yaw (+ = turn to character's left)
    def pose_frame(self, frame, pose):
        """pose: dict bone -> (rx,ry,rz) degrees in character (armature) space."""
        for pb in self.arm.pose.bones:
            e = pose.get(pb.name)
            if e is None:
                q = Quaternion((1, 0, 0, 0))
            else:
                R = Euler((math.radians(e[0]), math.radians(e[1]), math.radians(e[2])), 'YXZ').to_quaternion()
                B = self.rest_q[pb.name]
                q = B.inverted() @ R @ B
            path = 'pose.bones["%s"].rotation_quaternion' % pb.name
            for i in range(4):
                self.kb_arm.add(path, i, frame, q[i])

    def root_frame(self, frame, loc, yaw_deg=0.0, pitch_deg=0.0, roll_deg=0.0):
        self.kb_arm.add_vec('location', frame, loc)
        self.kb_arm.add_vec('rotation_euler', frame,
                            (math.radians(pitch_deg), math.radians(roll_deg), math.radians(yaw_deg)))

    def flush(self):
        self.kb_arm.flush('LINEAR')
        self.kb_mat.flush('CONSTANT')


# --------------------------------------------------------------- pose library
def base_pose(arm_down=24.0):
    return {
        'LeftArm': [0, arm_down, 0], 'RightArm': [0, -arm_down, 0],
    }


def addp(pose, bone, rx=0, ry=0, rz=0):
    p = pose.setdefault(bone, [0, 0, 0])
    p[0] += rx
    p[1] += ry
    p[2] += rz
    return pose


# --------------------------------------------------------------- mesh builder
class MB:
    """accumulate many primitives into one mesh with material slots"""

    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _finish(self, verts, mat, smooth=False):
        faces = set()
        for v in verts:
            faces.update(v.link_faces)
        idx = self.mi(mat)
        for f in faces:
            f.material_index = idx
            f.smooth = smooth

    def box(self, c, s, mat, rx=0.0, ry=0.0, rz=0.0):
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        vs = ret['verts']
        bmesh.ops.scale(self.bm, vec=Vector(s), verts=vs)
        if rx or ry or rz:
            bmesh.ops.rotate(self.bm, cent=(0, 0, 0), matrix=Euler((rx, ry, rz)).to_matrix(), verts=vs)
        bmesh.ops.translate(self.bm, vec=Vector(c), verts=vs)
        self._finish(vs, mat)

    def cyl(self, c, r, h, mat, seg=12, rx=0.0, ry=0.0, rz=0.0, r2=None, smooth=True):
        ret = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg,
                                    radius1=r, radius2=(r if r2 is None else r2), depth=h)
        vs = ret['verts']
        if rx or ry or rz:
            bmesh.ops.rotate(self.bm, cent=(0, 0, 0), matrix=Euler((rx, ry, rz)).to_matrix(), verts=vs)
        bmesh.ops.translate(self.bm, vec=Vector(c), verts=vs)
        self._finish(vs, mat, smooth)

    def sphere(self, c, r, mat, seg=12, ring=6, sz=1.0):
        ret = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=ring, radius=r)
        vs = ret['verts']
        if sz != 1.0:
            bmesh.ops.scale(self.bm, vec=Vector((1, 1, sz)), verts=vs)
        bmesh.ops.translate(self.bm, vec=Vector(c), verts=vs)
        self._finish(vs, mat, True)

    def poly(self, pts, mat):
        vs = [self.bm.verts.new(Vector(p)) for p in pts]
        f = self.bm.faces.new(vs)
        f.material_index = self.mi(mat)
        return f

    def prism(self, pts2d, y0, y1, mat, axis='y'):
        """extrude a polygon given in (x,z) between y0..y1"""
        a = [self.bm.verts.new(Vector((p[0], y0, p[1]))) for p in pts2d]
        b = [self.bm.verts.new(Vector((p[0], y1, p[1]))) for p in pts2d]
        idx = self.mi(mat)
        n = len(pts2d)
        fs = [self.bm.faces.new(list(reversed(a))), self.bm.faces.new(b)]
        for i in range(n):
            j = (i + 1) % n
            fs.append(self.bm.faces.new([a[i], a[j], b[j], b[i]]))
        for f in fs:
            f.material_index = idx
        bmesh.ops.recalc_face_normals(self.bm, faces=fs)

    def build(self, name, coll):
        me = bpy.data.meshes.new(name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
        return o
