"""Environment builders for the whale short."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler, noise
import lib
from lib import NB, GB, coll, new_obj, prim, mat_new, put, shade_smooth

V = Vector
SURF_Z = 13.7          # 45 ft
MOUTH0 = V((1000, 0, 0))
SHARK0 = V((0, 2000, 0))
MEM0 = V((0, -2000, 0))
SURF0 = V((2000, 0, 0))
XSEC0 = V((-2000, 0, 0))


# ------------------------------------------------------------------ time value for shaders
def time_node(nb):
    """Value node keyed so that value == seconds (frame-1)/24, linear extrapolation."""
    n = nb.n("ShaderNodeValue")
    n.outputs[0].default_value = 0.0
    n.outputs[0].keyframe_insert("default_value", frame=1)
    n.outputs[0].default_value = 100.0
    n.outputs[0].keyframe_insert("default_value", frame=1 + 2400)
    return n.outputs[0]


def finalize_time_curves(idblock):
    ad = idblock.animation_data
    if ad and ad.action:
        for fc in lib.fcurves_of(ad.action):
            for k in fc.keyframe_points:
                k.interpolation = 'LINEAR'
            fc.extrapolation = 'LINEAR'


# ------------------------------------------------------------------ worlds
def world_grad(name, stops, strength=1.0, vol=None):
    w = bpy.data.worlds.new(name)
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    nb = NB(nt)
    out = nb.n("ShaderNodeOutputWorld")
    tc = nb.n("ShaderNodeTexCoord")
    sep = nb.n("ShaderNodeSeparateXYZ")
    nb.link(tc.outputs["Generated"], sep.inputs[0])
    fac = nb.math("MULTIPLY_ADD", sep.outputs[2], 0.5, 0.5)
    col = nb.ramp(fac, stops)
    bg = nb.n("ShaderNodeBackground", {"Color": col, "Strength": strength})
    bg.name = "BG"
    nb.link(bg.outputs[0], out.inputs["Surface"])
    if vol:
        scn = nb.n("ShaderNodeVolumeScatter", {"Color": vol["color"], "Density": vol["density"],
                                                "Anisotropy": vol.get("aniso", 0.6)})
        scn.name = "SCAT"
        ab = nb.n("ShaderNodeVolumeAbsorption", {"Color": vol["abs_color"], "Density": vol["abs_density"]})
        ab.name = "ABS"
        add = nb.n("ShaderNodeAddShader")
        nb.link(scn.outputs[0], add.inputs[0])
        nb.link(ab.outputs[0], add.inputs[1])
        nb.link(add.outputs[0], out.inputs["Volume"])
    return w


def make_worlds():
    W = {}
    uw_stops = [(0.0, (0.004, 0.035, 0.05)), (0.42, (0.01, 0.08, 0.1)), (0.55, (0.03, 0.2, 0.24)),
                (0.8, (0.1, 0.42, 0.48)), (1.0, (0.3, 0.72, 0.78))]
    W["uw"] = world_grad("W_uw", uw_stops, 1.0)
    W["close"] = world_grad("W_close", uw_stops, 1.0)
    W["dark"] = world_grad("W_dark", [(0.0, (0.0, 0.0, 0.0)), (1.0, (0.006, 0.003, 0.003))], 1.0)
    W["xray"] = world_grad("W_xray", [(0.0, (0.0, 0.008, 0.014)), (0.5, (0.004, 0.035, 0.05)),
                                      (1.0, (0.03, 0.17, 0.21))], 1.0)
    W["shark"] = world_grad("W_shark", [(0.0, (0.0, 0.004, 0.01)), (0.48, (0.01, 0.04, 0.07)),
                                        (0.62, (0.04, 0.12, 0.18)), (1.0, (0.2, 0.42, 0.55))], 1.0)
    W["memory"] = world_grad("W_memory", [(0.0, (0.25, 0.16, 0.08)), (0.5, (1.0, 0.62, 0.32)),
                                          (0.56, (1.0, 0.75, 0.48)), (1.0, (0.45, 0.55, 0.75))], 1.0)
    W["sky"] = world_grad("W_sky", [(0.0, (0.03, 0.1, 0.14)), (0.5, (0.62, 0.76, 0.9)),
                                    (0.53, (0.45, 0.65, 0.9)), (0.7, (0.2, 0.42, 0.8)), (1.0, (0.1, 0.27, 0.65))], 1.0)
    W["xsec"] = world_grad("W_xsec", [(0.0, (0.3, 0.5, 0.7)), (0.5, (0.45, 0.68, 0.92)),
                                      (1.0, (0.15, 0.38, 0.8))], 1.0)
    return W


def mat_volume(name, scol, sden, acol, aden, aniso=0.6):
    m, nb = mat_new(name)
    out = nb.n("ShaderNodeOutputMaterial")
    sc_ = nb.n("ShaderNodeVolumeScatter", {"Color": scol, "Density": sden, "Anisotropy": aniso})
    ab = nb.n("ShaderNodeVolumeAbsorption", {"Color": acol, "Density": aden})
    add = nb.n("ShaderNodeAddShader")
    nb.link(sc_.outputs[0], add.inputs[0])
    nb.link(ab.outputs[0], add.inputs[1])
    nb.link(add.outputs[0], out.inputs["Volume"])
    return m


def volume_box(name, c, center, size, mat):
    o = prim("cube", name, c, loc=center, scale=(size[0] / 2, size[1] / 2, size[2] / 2))
    o.data.materials.append(mat)
    o.visible_shadow = False
    return o


# ------------------------------------------------------------------ materials
def mat_sand(name="sand", caustics=True, scale=1.0):
    m, nb = mat_new(name)
    out = nb.n("ShaderNodeOutputMaterial")
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Roughness": 0.92})
    tc = nb.n("ShaderNodeTexCoord")
    pos = tc.outputs["Object"]
    n1 = nb.n("ShaderNodeTexNoise", {"Vector": pos, "Scale": 0.35 * scale, "Detail": 6, "Roughness": 0.6})
    n2 = nb.n("ShaderNodeTexNoise", {"Vector": pos, "Scale": 6.0 * scale, "Detail": 3})
    c = nb.mix(n1.outputs[0], (0.25, 0.24, 0.17), (0.41, 0.39, 0.28))
    c = nb.mix(nb.math("MULTIPLY", n2.outputs[0], 0.5), c, (0.26, 0.24, 0.18), blend='MULTIPLY')
    # pebbles
    vo = nb.n("ShaderNodeTexVoronoi", {"Vector": pos, "Scale": 14.0 * scale})
    peb = nb.math("LESS_THAN", vo.outputs["Distance"], 0.12)
    c = nb.mix(nb.math("MULTIPLY", peb, 0.6), c, (0.15, 0.14, 0.12))
    if caustics:
        t = time_node(nb)
        cv = nb.n("ShaderNodeCombineXYZ")
        sp = nb.n("ShaderNodeSeparateXYZ", {"Vector": pos})
        cv_vec = nb.n("ShaderNodeVectorMath", props={"operation": "MULTIPLY"})
        nb.set(cv_vec, 0, pos)
        nb.set(cv_vec, 1, (0.9, 0.9, 0.9))
        v1 = nb.n("ShaderNodeTexVoronoi", props={"voronoi_dimensions": '4D', "feature": 'SMOOTH_F1'},
                  inputs={"Vector": cv_vec.outputs[0], "W": nb.math("MULTIPLY", t, 0.55), "Scale": 1.6})
        v2 = nb.n("ShaderNodeTexVoronoi", props={"voronoi_dimensions": '4D', "feature": 'DISTANCE_TO_EDGE'},
                  inputs={"Vector": cv_vec.outputs[0], "W": nb.math("MULTIPLY", t, 0.45), "Scale": 1.1})
        e1 = nb.math("POWER", nb.math("SUBTRACT", 1.0, nb.math("MINIMUM", nb.math("MULTIPLY", v2.outputs["Distance"], 7.0), 1.0)), 3.0)
        ca = nb.math("MULTIPLY", e1, 1.25)
        c = nb.mix(1.0, c, nb.math("ADD", 1.0, ca), blend='MULTIPLY')
    nb.link(c, bs.inputs["Base Color"])
    # ripples bump
    wv = nb.n("ShaderNodeTexWave", {"Vector": pos, "Scale": 1.6 * scale, "Distortion": 5.0, "Detail": 3})
    wv.bands_direction = 'X'
    bmp = nb.n("ShaderNodeBump", {"Strength": 0.35, "Height": nb.math("ADD", wv.outputs[1], nb.math("MULTIPLY", n2.outputs[0], 0.6))})
    nb.link(bmp.outputs[0], bs.inputs["Normal"])
    nb.link(bs.outputs[0], out.inputs[0])
    return m


def mat_rock(name="rock"):
    m, nb = mat_new(name)
    out = nb.n("ShaderNodeOutputMaterial")
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Roughness": 0.8})
    tc = nb.n("ShaderNodeTexCoord")
    n1 = nb.n("ShaderNodeTexNoise", {"Vector": tc.outputs["Object"], "Scale": 3.0, "Detail": 8, "Roughness": 0.65})
    c = nb.ramp(n1.outputs[0], [(0.3, (0.07, 0.07, 0.065)), (0.55, (0.18, 0.17, 0.15)), (0.75, (0.3, 0.28, 0.24))])
    geo = nb.n("ShaderNodeNewGeometry")
    sp = nb.n("ShaderNodeSeparateXYZ", {"Vector": geo.outputs["Normal"]})
    alg = nb.math("MULTIPLY", nb.math("SMOOTH_MIN", 1.0, nb.math("MULTIPLY", nb.math("SUBTRACT", sp.outputs[2], 0.35), 2.5), 0.1), 1.0, clamp=True)
    n2 = nb.n("ShaderNodeTexNoise", {"Vector": tc.outputs["Object"], "Scale": 8.0, "Detail": 4})
    algc = nb.mix(n2.outputs[0], (0.1, 0.14, 0.05), (0.22, 0.2, 0.07))
    c = nb.mix(alg, c, algc)
    nb.link(c, bs.inputs["Base Color"])
    bmp = nb.n("ShaderNodeBump", {"Strength": 0.6, "Height": n1.outputs[0]})
    nb.link(bmp.outputs[0], bs.inputs["Normal"])
    nb.link(bs.outputs[0], out.inputs[0])
    return m


def mat_kelp():
    m, nb = mat_new("kelp")
    out = nb.n("ShaderNodeOutputMaterial")
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Roughness": 0.45, "Subsurface Weight": 0.3,
                                            "Subsurface Radius": (0.2, 0.15, 0.05)})
    tc = nb.n("ShaderNodeTexCoord")
    n1 = nb.n("ShaderNodeTexNoise", {"Vector": tc.outputs["UV"], "Scale": 6.0})
    c = nb.mix(n1.outputs[0], (0.12, 0.1, 0.02), (0.3, 0.24, 0.05))
    nb.link(c, bs.inputs["Base Color"])
    tr = nb.n("ShaderNodeBsdfTranslucent", {"Color": (0.25, 0.2, 0.03)})
    mx = nb.n("ShaderNodeMixShader", {"Fac": 0.35})
    nb.link(bs.outputs[0], mx.inputs[1])
    nb.link(tr.outputs[0], mx.inputs[2])
    nb.link(mx.outputs[0], out.inputs[0])
    return m


def mat_shaft(name="shaft", color=(0.6, 0.92, 1.0), strength=0.22):
    m, nb = mat_new(name)
    out = nb.n("ShaderNodeOutputMaterial")
    lw = nb.n("ShaderNodeLayerWeight", {"Blend": 0.5})
    face = nb.math("POWER", nb.math("SUBTRACT", 1.0, lw.outputs["Facing"]), 5.0)
    tc = nb.n("ShaderNodeTexCoord")
    sp = nb.n("ShaderNodeSeparateXYZ", {"Vector": tc.outputs["Generated"]})
    zf = nb.math("POWER", sp.outputs[2], 2.2)
    ob = nb.n("ShaderNodeObjectInfo")
    k = nb.math("MULTIPLY", nb.math("MULTIPLY", face, zf), nb.math("ADD", nb.math("MULTIPLY", ob.outputs["Random"], 0.8), 0.2))
    em = nb.n("ShaderNodeEmission", {"Color": color, "Strength": nb.math("MULTIPLY", k, strength)})
    tr = nb.n("ShaderNodeBsdfTransparent")
    add = nb.n("ShaderNodeAddShader")
    nb.link(em.outputs[0], add.inputs[0])
    nb.link(tr.outputs[0], add.inputs[1])
    nb.link(add.outputs[0], out.inputs[0])
    m.surface_render_method = 'BLENDED'
    m.use_backface_culling = False
    return m


def mat_surface_under(name="surf_under"):
    m, nb = mat_new(name)
    out = nb.n("ShaderNodeOutputMaterial")
    tc = nb.n("ShaderNodeTexCoord")
    t = time_node(nb)
    n1 = nb.n("ShaderNodeTexNoise", props={"noise_dimensions": '4D'},
              inputs={"Vector": tc.outputs["Object"], "W": nb.math("MULTIPLY", t, 0.25), "Scale": 0.12, "Detail": 3})
    n2 = nb.n("ShaderNodeTexNoise", props={"noise_dimensions": '4D'},
              inputs={"Vector": tc.outputs["Object"], "W": nb.math("MULTIPLY", t, 0.5), "Scale": 0.6, "Detail": 2})
    k = nb.math("ADD", nb.math("MULTIPLY", n1.outputs[0], 0.6), nb.math("MULTIPLY", n2.outputs[0], 0.35))
    em = nb.n("ShaderNodeEmission", {"Color": (0.45, 0.85, 0.92), "Strength": nb.math("MULTIPLY", k, 2.2)})
    em.name = "EM"
    nb.link(em.outputs[0], out.inputs[0])
    return m


def mat_bubble():
    m, nb = mat_new("bubble")
    out = nb.n("ShaderNodeOutputMaterial")
    lw = nb.n("ShaderNodeLayerWeight", {"Blend": 0.35})
    gl = nb.n("ShaderNodeBsdfGlossy", {"Roughness": 0.05, "Color": (1, 1, 1)})
    em = nb.n("ShaderNodeEmission", {"Color": (0.75, 0.95, 1.0), "Strength": 0.18})
    tr = nb.n("ShaderNodeBsdfTransparent")
    add = nb.n("ShaderNodeAddShader")
    nb.link(gl.outputs[0], add.inputs[0])
    nb.link(em.outputs[0], add.inputs[1])
    mx = nb.n("ShaderNodeMixShader")
    nb.link(nb.math("MULTIPLY", nb.math("POWER", lw.outputs["Facing"], 2.2), 0.85), mx.inputs[0])
    nb.link(tr.outputs[0], mx.inputs[1])
    nb.link(add.outputs[0], mx.inputs[2])
    nb.link(mx.outputs[0], out.inputs[0])
    m.surface_render_method = 'BLENDED'
    return m


def mat_fish():
    m, nb = mat_new("fish")
    out = nb.n("ShaderNodeOutputMaterial")
    at = nb.n("ShaderNodeAttribute", props={"attribute_name": "fz"})
    c = nb.ramp(at.outputs["Fac"], [(0.0, (0.75, 0.78, 0.8)), (0.55, (0.55, 0.62, 0.66)), (0.75, (0.12, 0.2, 0.28)), (1.0, (0.05, 0.1, 0.16))])
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Metallic": 0.85, "Roughness": 0.28,
                                            "Coat Weight": 0.3})
    nb.link(bs.outputs[0], out.inputs[0])
    return m


def mat_snow():
    m, nb = mat_new("snow")
    out = nb.n("ShaderNodeOutputMaterial")
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Base Color": (0.8, 0.85, 0.8), "Roughness": 0.6,
                                            "Emission Color": (0.6, 0.8, 0.8), "Emission Strength": 0.25})
    nb.link(bs.outputs[0], out.inputs[0])
    return m


def mat_lobster():
    m, nb = mat_new("lobster")
    out = nb.n("ShaderNodeOutputMaterial")
    tc = nb.n("ShaderNodeTexCoord")
    n1 = nb.n("ShaderNodeTexNoise", {"Vector": tc.outputs["Object"], "Scale": 30.0, "Detail": 5})
    c = nb.ramp(n1.outputs[0], [(0.35, (0.06, 0.05, 0.03)), (0.6, (0.18, 0.09, 0.04)), (0.8, (0.32, 0.12, 0.05))])
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": 0.35, "Coat Weight": 0.6, "Coat Roughness": 0.1})
    bmp = nb.n("ShaderNodeBump", {"Strength": 0.3, "Height": n1.outputs[0]})
    nb.link(bmp.outputs[0], bs.inputs["Normal"])
    nb.link(bs.outputs[0], out.inputs[0])
    return m


# ------------------------------------------------------------------ floor helpers
def floor_h(x, y):
    return 0.45 * noise.noise(V((x / 11.0, y / 11.0, 0.3))) + 0.1 * noise.noise(V((x / 2.5, y / 2.5, 3.1)))


def make_floor(name, c, size=150, sub=260, center=(0, 0, 0), hfunc=floor_h, mat=None):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=sub, y_segments=sub, size=size / 2)
    for v in bm.verts:
        v.co.z = hfunc(v.co.x + center[0], v.co.y + center[1])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = new_obj(name, me, c)
    o.location = center
    for p in me.polygons:
        p.use_smooth = True
    if mat:
        me.materials.append(mat)
    return o


def rock_mesh(name, seed):
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    off = V((rnd.random() * 10, rnd.random() * 10, rnd.random() * 10))
    sx, sy, sz = 1.0, 0.65 + rnd.random() * 0.4, 0.45 + rnd.random() * 0.35
    for v in bm.verts:
        p = v.co.copy()
        r = 1 + 0.3 * noise.noise(p * 1.2 + off) + 0.1 * noise.noise(p * 3.5 + off) + 0.04 * noise.noise(p * 9 + off)
        v.co = V((p.x * r * sx, p.y * r * sy, p.z * r * sz))
        if v.co.z < -0.15:
            v.co.z = -0.15 + (v.co.z + 0.15) * 0.3
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def kelp_mesh(name, seed, height=2.5, width=0.12, segs=22):
    rnd = random.Random(seed)
    bm = bmesh.new()
    rows = []
    bend = rnd.uniform(-0.3, 0.3)
    tw = rnd.uniform(-1.5, 1.5)
    uvl = []
    for i in range(segs + 1):
        f = i / segs
        z = f * height
        w = width * (0.35 + 0.65 * math.sin(math.pi * min(1, f * 1.2 + 0.1))) * (1 + 0.15 * math.sin(f * 20 + seed))
        a = tw * f
        cx = bend * f * f * height
        dx, dy = math.cos(a) * w / 2, math.sin(a) * w / 2
        rows.append((bm.verts.new((cx - dx, -dy, z)), bm.verts.new((cx + dx, dy, z))))
        uvl.append(f)
    for i in range(segs):
        bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = (0.0 if l.vert in [r[0] for r in rows] else 1.0, l.vert.co.z / height)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def gn_sway():
    g = GB("GN_sway")
    ng = g.ng
    s = ng.interface.new_socket("Phase", in_out='INPUT', socket_type='NodeSocketFloat')
    a = ng.interface.new_socket("Amp", in_out='INPUT', socket_type='NodeSocketFloat')
    a.default_value = 0.15
    pos = g.n("GeometryNodeInputPosition").outputs[0]
    sx, sy, sz = g.sep(pos)
    t = g.time()
    ph = g.inp.outputs["Phase"]
    amp = g.inp.outputs["Amp"]
    arg = g.math("ADD", g.math("ADD", g.math("MULTIPLY", t, 1.1), ph), g.math("MULTIPLY", sz, 1.1))
    ox = g.math("MULTIPLY", g.math("MULTIPLY", g.math("SINE", arg), amp), sz)
    arg2 = g.math("ADD", g.math("ADD", g.math("MULTIPLY", t, 0.8), g.math("MULTIPLY", ph, 1.7)), g.math("MULTIPLY", sz, 0.7))
    oy = g.math("MULTIPLY", g.math("MULTIPLY", g.math("SINE", arg2), g.math("MULTIPLY", amp, 0.6)), sz)
    sp = g.n("GeometryNodeSetPosition", {"Geometry": g.inp.outputs[0], "Offset": g.combine(ox, oy, 0.0)})
    return g.finish(sp.outputs[0])


# ------------------------------------------------------------------ lobster
def make_lobster(name, c):
    parts = []
    # body along +X (head at +X). length ~0.35
    secs = [(-0.16, 0, 0.0, 0.012, 0.006), (-0.15, 0, 0.004, 0.03, 0.01), (-0.12, 0, 0.012, 0.03, 0.02),
            (-0.06, 0, 0.018, 0.034, 0.026), (0.0, 0, 0.024, 0.04, 0.034), (0.07, 0, 0.03, 0.042, 0.038),
            (0.12, 0, 0.03, 0.034, 0.03), (0.15, 0, 0.026, 0.016, 0.014), (0.17, 0, 0.026, 0.004, 0.004)]
    parts.append(lib.loft(name + "_body", secs, c, ring=14))
    # tail fan
    fan = lib.loft(name + "_fan", [(-0.2, 0, 0.0, 0.05, 0.004), (-0.17, 0, 0.0, 0.03, 0.005), (-0.155, 0, 0.002, 0.014, 0.005)], c, ring=10)
    parts.append(fan)
    for side in (1, -1):
        # arm segments + claw
        a1 = lib.loft(name + "_arm", [(0.1, side * 0.03, 0.02, 0.01, 0.01), (0.16, side * 0.07, 0.025, 0.012, 0.011), (0.2, side * 0.08, 0.03, 0.011, 0.01)], c, ring=8)
        parts.append(a1)
        cl = [(0.2, side * 0.08, 0.03, 0.018, 0.014), (0.24, side * 0.085, 0.032, 0.03, 0.02), (0.29, side * 0.085, 0.032, 0.03, 0.018), (0.32, side * 0.08, 0.03, 0.015, 0.012)]
        parts.append(lib.loft(name + "_claw", cl, c, ring=10))
        parts.append(lib.loft(name + "_f1", [(0.32, side * 0.088, 0.03, 0.011, 0.008), (0.37, side * 0.09, 0.03, 0.007, 0.005), (0.4, side * 0.086, 0.03, 0.002, 0.002)], c, ring=6))
        parts.append(lib.loft(name + "_f2", [(0.32, side * 0.07, 0.03, 0.01, 0.007), (0.36, side * 0.066, 0.03, 0.006, 0.005), (0.385, side * 0.064, 0.03, 0.002, 0.002)], c, ring=6))
        # legs
        for k in range(4):
            x0 = 0.07 - k * 0.025
            parts.append(lib.loft(name + "_leg", [(x0, side * 0.03, 0.01, 0.003, 0.003), (x0 + 0.01, side * 0.07, 0.02, 0.003, 0.003),
                                                   (x0 + 0.005, side * 0.09, -0.004, 0.002, 0.002)], c, ring=5))
        # antennae
        parts.append(lib.loft(name + "_ant", [(0.16, side * 0.01, 0.03, 0.003, 0.003), (0.3, side * 0.06, 0.06, 0.002, 0.002), (0.45, side * 0.14, 0.05, 0.001, 0.001)], c, ring=4))
    o = lib.join(parts, name)
    # tail segments slight bulge with ridges: just shade smooth
    shade_smooth(o)
    o.data.materials.clear()
    o.data.materials.append(bpy.data.materials.get("lobster") or mat_lobster())
    return o


# ------------------------------------------------------------------ GN: points-based effects
def gn_snow(name="GN_snow", count=2500, box=(40, 40, 14), drift=0.04):
    g = GB(name)
    pts = g.n("GeometryNodePoints", {"Count": count})
    idx = g.index()
    t = g.time()
    r = g.rnd((-0.5, -0.5, 0.0), (0.5, 0.5, 1.0), seed=4, dtype='FLOAT_VECTOR', id_=idx)
    base = g.vmath("MULTIPLY", r, box)
    ph = g.rnd(0, 6.28, seed=5, id_=idx)
    off = g.combine(g.math("MULTIPLY", g.math("SINE", g.math("ADD", g.math("MULTIPLY", t, 0.4), ph)), 0.15),
                    g.math("MULTIPLY", g.math("COSINE", g.math("ADD", g.math("MULTIPLY", t, 0.3), ph)), 0.15),
                    g.math("MULTIPLY", t, -drift))
    sp = g.n("GeometryNodeSetPosition", {"Geometry": pts.outputs[0], "Position": g.vmath("ADD", base, off)})
    ico = g.n("GeometryNodeMeshIcoSphere", {"Radius": 1.0, "Subdivisions": 1})
    sc = g.rnd(0.004, 0.014, seed=6, id_=idx)
    inst = g.n("GeometryNodeInstanceOnPoints", {"Points": sp.outputs[0], "Instance": ico.outputs[0], "Scale": sc})
    sm = g.n("GeometryNodeSetMaterial", {"Geometry": inst.outputs[0], "Material": bpy.data.materials["snow"]})
    return g.finish(sm.outputs[0])


def fish_mesh():
    secs = [(-0.07, 0, 0, 0.002, 0.012), (-0.055, 0, 0, 0.003, 0.004), (-0.04, 0, 0, 0.005, 0.008), (-0.01, 0, 0.001, 0.008, 0.012),
            (0.02, 0, 0.001, 0.009, 0.013), (0.045, 0, 0.0, 0.007, 0.009), (0.06, 0, -0.001, 0.003, 0.004), (0.066, 0, -0.001, 0.0005, 0.0005)]
    o = lib.loft("fish_src", secs, bpy.context.scene.collection, ring=8)
    me = o.data
    a = me.attributes.new("fz", 'FLOAT', 'POINT')
    for i, v in enumerate(me.vertices):
        a.data[i].value = max(0.0, min(1.0, (v.co.z + 0.013) / 0.026))
    # tail fin flare (first ring is wide vertically)
    me.materials.append(bpy.data.materials["fish"])
    bpy.context.scene.collection.objects.unlink(o)
    return o


def gn_school(name, fish, count=2500, box=(14.0, 7.0, 5.0), speed=1.4, swirl=0.5):
    g = GB(name)
    ng = g.ng
    sp_in = ng.interface.new_socket("Speed", in_out='INPUT', socket_type='NodeSocketFloat')
    sp_in.default_value = speed
    ct_in = ng.interface.new_socket("Density", in_out='INPUT', socket_type='NodeSocketFloat')
    ct_in.default_value = 1.0
    pts = g.n("GeometryNodePoints", {"Count": count})
    idx = g.index()
    t = g.time()
    Lx, Ly, Lz = box
    # clustered distribution: random in an ellipsoid-ish blob (power on radius)
    r = g.rnd((-0.5, -0.5, -0.5), (0.5, 0.5, 0.5), seed=11, dtype='FLOAT_VECTOR', id_=idx)
    base = g.vmath("MULTIPLY", r, box)
    bx, by, bz = g.sep(base)
    spd = g.math("MULTIPLY", g.inp.outputs["Speed"], g.rnd(0.85, 1.15, seed=12, id_=idx))
    xx = g.math("ADD", bx, g.math("MULTIPLY", t, spd))
    xw = g.math("SUBTRACT", g.math("MULTIPLY", g.math("FRACT", g.math("ADD", g.math("DIVIDE", xx, Lx), 0.5)), Lx), Lx / 2)
    ph = g.rnd(0, 6.283, seed=13, id_=idx)
    a1 = g.math("ADD", g.math("ADD", g.math("MULTIPLY", t, 1.3), ph), g.math("MULTIPLY", xw, 0.45))
    yy = g.math("ADD", by, g.math("MULTIPLY", g.math("SINE", a1), swirl))
    a2 = g.math("ADD", g.math("ADD", g.math("MULTIPLY", t, 1.05), g.math("MULTIPLY", ph, 1.3)), g.math("MULTIPLY", xw, 0.3))
    zz = g.math("ADD", bz, g.math("MULTIPLY", g.math("COSINE", a2), swirl * 0.6))
    setp = g.n("GeometryNodeSetPosition", {"Geometry": pts.outputs[0], "Position": g.combine(xw, yy, zz)})
    yaw = g.math("MULTIPLY", g.math("COSINE", a1), 0.35)
    pitch = g.math("MULTIPLY", g.math("SINE", a2), -0.2)
    rot = g.n("FunctionNodeEulerToRotation")
    g.link(g.combine(0.0, pitch, yaw), rot.inputs[0])
    oi = g.n("GeometryNodeObjectInfo", {"As Instance": True})
    oi.inputs["Object"].default_value = fish
    scl = g.rnd(0.8, 1.25, seed=14, id_=idx)
    # density: hide fraction of fish
    keep = g.math("LESS_THAN", g.rnd(0.0, 1.0, seed=15, id_=idx), g.inp.outputs["Density"])
    inst = g.n("GeometryNodeInstanceOnPoints", {"Points": setp.outputs[0], "Instance": oi.outputs["Geometry"],
                                                "Rotation": rot.outputs[0], "Scale": g.math("MULTIPLY", scl, keep)})
    return g.finish(inst.outputs[0])


def gn_bubbles(name="GN_bubbles", rate=55.0, life=2.6, cycle=3.6, exhale=1.3):
    g = GB(name)
    ng = g.ng
    ng.interface.new_socket("Emitter", in_out='INPUT', socket_type='NodeSocketObject')
    d = ng.interface.new_socket("Drift", in_out='INPUT', socket_type='NodeSocketVector')
    on = ng.interface.new_socket("On", in_out='INPUT', socket_type='NodeSocketFloat')
    on.default_value = 1.0
    N = int(rate * life)
    pts = g.n("GeometryNodePoints", {"Count": N})
    idx = g.index()
    t = g.time()
    tr = g.math("MULTIPLY", t, rate)
    k = g.math("FLOORED_MODULO", g.math("SUBTRACT", tr, idx), float(N))
    age = g.math("DIVIDE", k, rate)
    birth = g.math("SUBTRACT", t, age)
    bid = g.math("FLOOR", g.math("MULTIPLY", birth, rate))
    cyc = g.math("FRACT", g.math("DIVIDE", birth, cycle))
    vis = g.math("LESS_THAN", cyc, exhale / cycle)
    oi = g.n("GeometryNodeObjectInfo", props={"transform_space": 'RELATIVE'})
    g.link(g.inp.outputs["Emitter"], oi.inputs["Object"])
    E = oi.outputs["Location"]
    jit = g.rnd((-1, -1, -0.3), (1, 1, 0.3), seed=21, dtype='FLOAT_VECTOR', id_=bid)
    rise = g.math("ADD", g.math("MULTIPLY", age, 0.45), g.math("MULTIPLY", g.math("MULTIPLY", age, age), 0.22))
    wob = g.math("MULTIPLY", g.math("SINE", g.math("ADD", g.math("MULTIPLY", age, 11.0), bid)), g.math("MULTIPLY", age, 0.025))
    spread = g.vmath("SCALE", jit, scale=g.math("ADD", 0.01, g.math("MULTIPLY", age, 0.07)))
    off = g.vmath("ADD", spread, g.combine(wob, g.math("MULTIPLY", wob, 0.7), rise))
    drift = g.vmath("SCALE", g.inp.outputs["Drift"], scale=age)
    pos = g.vmath("SUBTRACT", g.vmath("ADD", E, off), drift)
    setp = g.n("GeometryNodeSetPosition", {"Geometry": pts.outputs[0], "Position": pos})
    sz = g.math("MULTIPLY", g.rnd(0.003, 0.014, seed=22, id_=bid), g.math("ADD", 1.0, g.math("MULTIPLY", age, 0.6)))
    sz = g.math("MULTIPLY", g.math("MULTIPLY", sz, vis), g.inp.outputs["On"])
    sz = g.math("MULTIPLY", sz, g.math("MINIMUM", g.math("MULTIPLY", age, 12.0), 1.0))
    ico = g.n("GeometryNodeMeshIcoSphere", {"Radius": 1.0, "Subdivisions": 2})
    inst = g.n("GeometryNodeInstanceOnPoints", {"Points": setp.outputs[0], "Instance": ico.outputs[0],
                                                "Scale": g.combine(sz, sz, g.math("MULTIPLY", sz, 0.7))})
    sm = g.n("GeometryNodeSetMaterial", {"Geometry": inst.outputs[0], "Material": bpy.data.materials["bubble"]})
    return g.finish(sm.outputs[0])


def gn_spray(name="GN_spray", count=9000):
    """Burst of droplets from a ring. Inputs: T0 (s), Radius, Up, Out, Life."""
    g = GB(name)
    ng = g.ng
    for nm, dv in [("T0", 0.0), ("Radius", 3.0), ("Up", 7.0), ("Out", 3.0), ("Life", 2.0), ("Size", 1.0), ("Spread", 0.6)]:
        s = ng.interface.new_socket(nm, in_out='INPUT', socket_type='NodeSocketFloat')
        s.default_value = dv
    I = g.inp.outputs
    pts = g.n("GeometryNodePoints", {"Count": count})
    idx = g.index()
    t = g.time()
    delay = g.math("MULTIPLY", g.rnd(0.0, 1.0, seed=31, id_=idx), I["Spread"])
    age = g.math("SUBTRACT", g.math("SUBTRACT", t, I["T0"]), delay)
    ang = g.rnd(0.0, 6.2832, seed=32, id_=idx)
    rr = g.math("MULTIPLY", I["Radius"], g.rnd(0.3, 1.0, seed=33, id_=idx))
    cx, cy = g.math("COSINE", ang), g.math("SINE", ang)
    vout = g.math("MULTIPLY", I["Out"], g.rnd(0.3, 1.3, seed=34, id_=idx))
    vup = g.math("MULTIPLY", I["Up"], g.rnd(0.35, 1.15, seed=35, id_=idx))
    x = g.math("MULTIPLY", cx, g.math("ADD", rr, g.math("MULTIPLY", vout, age)))
    y = g.math("MULTIPLY", cy, g.math("ADD", rr, g.math("MULTIPLY", vout, age)))
    z = g.math("SUBTRACT", g.math("MULTIPLY", vup, age), g.math("MULTIPLY", g.math("MULTIPLY", age, age), 4.9))
    setp = g.n("GeometryNodeSetPosition", {"Geometry": pts.outputs[0], "Position": g.combine(x, y, z)})
    alive = g.math("MULTIPLY", g.math("GREATER_THAN", age, 0.0), g.math("LESS_THAN", age, I["Life"]))
    above = g.math("GREATER_THAN", z, -0.3)
    sz = g.math("MULTIPLY", g.math("POWER", g.rnd(0.0, 1.0, seed=36, id_=idx), 3.5), g.math("MULTIPLY", I["Size"], 0.03))
    sz = g.math("MULTIPLY", g.math("MULTIPLY", sz, alive), above)
    ico = g.n("GeometryNodeMeshIcoSphere", {"Radius": 1.0, "Subdivisions": 2})
    smo = g.n("GeometryNodeSetShadeSmooth", {"Geometry": ico.outputs[0]})
    # streak each droplet along its velocity (reads as fast spray without motion blur)
    vx = g.math("MULTIPLY", cx, vout)
    vy = g.math("MULTIPLY", cy, vout)
    vz = g.math("SUBTRACT", vup, g.math("MULTIPLY", age, 9.8))
    vel = g.combine(vx, vy, vz)
    al = g.n("FunctionNodeAlignRotationToVector")
    al.axis = 'Z'
    g.link(vel, al.inputs["Vector"])
    vlen = g.n("ShaderNodeVectorMath", props={"operation": 'LENGTH'})
    g.link(vel, vlen.inputs[0])
    stretch = g.math("ADD", 1.0, g.math("MULTIPLY", vlen.outputs["Value"], 0.25))
    inst = g.n("GeometryNodeInstanceOnPoints", {"Points": setp.outputs[0], "Instance": smo.outputs[0],
                                                "Rotation": al.outputs[0],
                                                "Scale": g.combine(sz, sz, g.math("MULTIPLY", sz, stretch))})
    sm = g.n("GeometryNodeSetMaterial", {"Geometry": inst.outputs[0], "Material": bpy.data.materials["spray"]})
    return g.finish(sm.outputs[0])


def mat_spray():
    m, nb = mat_new("spray")
    out = nb.n("ShaderNodeOutputMaterial")
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Base Color": (0.92, 0.96, 0.98), "Roughness": 0.35,
                                            "Emission Color": (0.85, 0.92, 0.95), "Emission Strength": 0.25,
                                            "Alpha": 0.45, "Transmission Weight": 0.3})
    nb.link(bs.outputs[0], out.inputs[0])
    m.surface_render_method = 'DITHERED'
    return m


# ------------------------------------------------------------------ underwater set
def build_underwater(C):
    c = C["uw"]
    mat_sand()
    mat_rock()
    mat_kelp()
    mat_shaft()
    mat_surface_under()
    floor = make_floor("seafloor", c, mat=bpy.data.materials["sand"])
    # rocks
    rnd = random.Random(7)
    rmeshes = [rock_mesh(f"rockmesh{i}", 100 + i) for i in range(7)]
    for m in rmeshes:
        m.materials.append(bpy.data.materials["rock"])
    rocks = []
    spots = [(1.4, -2.4, 0.55), (-1.6, -3.2, 0.7), (2.6, 0.8, 0.8), (-2.4, 1.5, 0.6), (0.9, -3.9, 0.4), (-0.9, -1.2, 0.25),
             (3.8, -3.0, 1.3), (-4.2, -0.6, 1.5), (-3.0, -6.0, 1.0), (4.5, 3.5, 1.6), (-5.5, 4.0, 2.0), (6.5, -6.5, 2.2),
             (0.5, 2.6, 0.5), (1.9, 3.8, 0.7), (-7.5, -4.0, 2.4), (8.0, 1.5, 2.0), (-1.5, 6.0, 1.4), (3.0, -8.0, 1.8),
             (0.2, -2.6, 0.22), (0.7, -1.6, 0.18), (-0.5, -2.2, 0.3)]
    for i in range(40):
        a = rnd.uniform(0, 6.28)
        d = rnd.uniform(8, 35)
        spots.append((math.cos(a) * d, math.sin(a) * d, rnd.uniform(0.6, 3.0)))
    for i, (x, y, s) in enumerate(spots):
        o = new_obj(f"rock{i}", rmeshes[i % len(rmeshes)], c)
        o.location = (x, y, floor_h(x, y) - 0.05 * s)
        o.rotation_euler = (rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), rnd.uniform(0, 6.28))
        o.scale = (s, s * rnd.uniform(0.8, 1.2), s * rnd.uniform(0.8, 1.2))
        rocks.append(o)
    # kelp
    sway = gn_sway()
    kmat = bpy.data.materials["kelp"]
    kspots = []
    for (x, y, s) in spots[:21]:
        for j in range(rnd.randint(2, 6)):
            kspots.append((x + rnd.uniform(-0.6, 0.6) * s, y + rnd.uniform(-0.6, 0.6) * s))
    for j in range(60):
        a = rnd.uniform(0, 6.28)
        d = rnd.uniform(5, 25)
        kspots.append((math.cos(a) * d, math.sin(a) * d))
    for j, (x, y) in enumerate(kspots):
        if abs(x) < 4.0 and -24.0 < y < 16.0:
            continue
        me = kelp_mesh(f"kelp{j}", j, height=rnd.uniform(1.0, 3.2), width=rnd.uniform(0.08, 0.18))
        me.materials.append(kmat)
        o = new_obj(f"kelp{j}", me, c)
        o.location = (x, y, floor_h(x, y) - 0.05)
        o.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
        md = lib.add_gn(o, sway)
        md.properties.inputs.Socket_2.value = rnd.uniform(0, 6.28)
    # lobsters on the floor
    mat_lobster()
    lob_main = make_lobster("lobster_main", c)
    lob_main.location = (0.55, -1.85, floor_h(0.55, -1.85) + 0.005)
    lob_main.rotation_euler = (0, 0, 2.2)
    for k, (x, y, r) in enumerate([(1.8, -2.0, 0.4), (-1.2, -2.9, 3.0), (2.3, 0.2, 1.2)]):
        lo = new_obj(f"lobster_{k}", lob_main.data, c)
        lo.location = (x, y, floor_h(x, y) + 0.005)
        lo.rotation_euler = (0, 0, r)
    # sun + shafts
    sun = new_obj("uw_sun", bpy.data.lights.new("uw_sun", 'SUN'), c)
    sun.data.energy = 7.0
    sun.data.color = (0.85, 0.97, 1.0)
    sun.data.angle = math.radians(3)
    sun.rotation_euler = (math.radians(14), math.radians(-9), 0)
    sdir = sun.matrix_world.to_3x3() @ V((0, 0, -1))
    smat = bpy.data.materials["shaft"]
    shafts = []
    for i in range(34):
        a = rnd.uniform(0, 6.28)
        d = rnd.uniform(3.0, 26) if i > 5 else rnd.uniform(2.5, 8.0)
        px, py = math.cos(a) * d, math.sin(a) * d
        r = rnd.uniform(0.6, 2.2)
        L = SURF_Z + 2
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r * 1.6, radius2=r * 0.5, depth=L, end_fill_type='NOTHING')
        o = bpy.context.active_object
        o.name = f"shaft{i}"
        put(o, c)
        top = V((px, py, SURF_Z))
        o.location = top + sdir * (L / 2)
        o.rotation_euler = sdir.to_track_quat('-Z', 'Y').to_euler()
        o.data.materials.append(smat)
        o.visible_shadow = False
        shafts.append(o)
    vmat = mat_volume("uw_volume", (0.25, 0.72, 0.8), 0.04, (0.3, 0.78, 0.86), 0.045, 0.65)
    volume_box("uw_volbox", c, (0, 0, (SURF_Z - 1.5) / 2), (260, 260, SURF_Z + 1.5), vmat)
    # surface underside
    bpy.ops.mesh.primitive_plane_add(size=400)
    su = bpy.context.active_object
    su.name = "surface_under"
    put(su, c)
    su.location = (0, 0, SURF_Z)
    su.data.materials.append(bpy.data.materials["surf_under"])
    su.visible_shadow = False
    # marine snow
    mat_snow()
    sn = gn_snow()
    me = bpy.data.meshes.new("snow_pts")
    so = new_obj("uw_snow", me, c)
    so.location = (0, 0, 0)
    lib.add_gn(so, sn)
    return {"floor": floor, "sun": sun, "lobster": lob_main, "rocks": rocks, "shafts": shafts, "snow": so}


# ------------------------------------------------------------------ mouth interior set
def mat_flesh(name, base=(0.55, 0.2, 0.22), dark=(0.25, 0.07, 0.08), rough=0.28, ridge=0.0, scale=1.0):
    m, nb = mat_new(name)
    out = nb.n("ShaderNodeOutputMaterial")
    tc = nb.n("ShaderNodeTexCoord")
    pos = tc.outputs["Object"]
    n1 = nb.n("ShaderNodeTexNoise", {"Vector": pos, "Scale": 1.2 * scale, "Detail": 6, "Roughness": 0.55})
    n2 = nb.n("ShaderNodeTexNoise", {"Vector": pos, "Scale": 9.0 * scale, "Detail": 4})
    c = nb.mix(n1.outputs[0], dark, base)
    vo = nb.n("ShaderNodeTexVoronoi", {"Vector": pos, "Scale": 5.0 * scale})
    c = nb.mix(nb.math("MULTIPLY", vo.outputs["Distance"], 0.5), c, (0.7, 0.35, 0.36))
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": rough, "Subsurface Weight": 0.35,
                                            "Subsurface Radius": (0.3, 0.08, 0.06), "Subsurface Scale": 0.05,
                                            "Coat Weight": 0.7, "Coat Roughness": 0.08})
    h = nb.math("ADD", n2.outputs[0], nb.math("MULTIPLY", vo.outputs["Distance"], 0.6))
    if ridge:
        wv = nb.n("ShaderNodeTexWave", {"Vector": pos, "Scale": ridge, "Distortion": 2.0})
        h = nb.math("ADD", h, nb.math("MULTIPLY", wv.outputs[1], 1.2))
    bmp = nb.n("ShaderNodeBump", {"Strength": 0.45, "Height": h})
    nb.link(bmp.outputs[0], bs.inputs["Normal"])
    nb.link(bs.outputs[0], out.inputs[0])
    return m


def mat_baleen():
    m, nb = mat_new("baleen")
    out = nb.n("ShaderNodeOutputMaterial")
    tc = nb.n("ShaderNodeTexCoord")
    uv = nb.n("ShaderNodeSeparateXYZ", {"Vector": tc.outputs["UV"]})
    # u: 0 outer .. 1 inner fringe ; v: 0 top .. 1 tip
    wv = nb.n("ShaderNodeTexWave", {"Vector": tc.outputs["UV"], "Scale": 9.0, "Distortion": 1.5, "Detail": 4})
    wv.bands_direction = 'X'
    ob = nb.n("ShaderNodeObjectInfo")
    c = nb.mix(wv.outputs[1], (0.03, 0.03, 0.032), (0.12, 0.11, 0.1))
    stripe = nb.n("ShaderNodeTexNoise", {"Vector": tc.outputs["UV"], "Scale": 3.0})
    c = nb.mix(nb.math("GREATER_THAN", stripe.outputs[0], 0.62), c, (0.32, 0.29, 0.24))
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": 0.42, "Coat Weight": 0.3})
    # fringe alpha near inner edge
    fr = nb.n("ShaderNodeTexWave", {"Vector": tc.outputs["UV"], "Scale": 160.0, "Distortion": 6.0})
    fr.bands_direction = 'Y'
    edge = nb.math("SMOOTHSTEP" if False else "GREATER_THAN", uv.outputs[0], 0.78)
    hair = nb.math("GREATER_THAN", fr.outputs[1], 0.45)
    alpha = nb.math("SUBTRACT", 1.0, nb.math("MULTIPLY", edge, nb.math("SUBTRACT", 1.0, hair)))
    nb.link(alpha, bs.inputs["Alpha"])
    bmp = nb.n("ShaderNodeBump", {"Strength": 0.4, "Height": wv.outputs[1]})
    nb.link(bmp.outputs[0], bs.inputs["Normal"])
    nb.link(bs.outputs[0], out.inputs[0])
    m.surface_render_method = 'DITHERED'
    return m


def baleen_row(name, c, side, x0=-3.5, x1=3.5, gum_y=1.7, gum_z=3.0, step=0.07, inner=0.5, length=1.6, seed=3):
    rnd = random.Random(seed)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    x = x0
    while x < x1:
        L = length * rnd.uniform(0.85, 1.1) * (0.75 + 0.25 * math.sin(math.pi * (x - x0) / (x1 - x0)))
        w = inner * rnd.uniform(0.85, 1.1)
        th = 0.004
        # plate in YZ plane at this x: outer top (gum_y), inner top (gum_y - w), tip (gum_y - 0.05, gum_z - L)
        yo = side * gum_y
        yi = side * (gum_y - w)
        yt = side * (gum_y - 0.08)
        lean = rnd.uniform(-0.02, 0.02)
        pts = [(x, yo, gum_z), (x, yi, gum_z), (x + lean, yt + side * (-0.04), gum_z - L)]
        uvs = [(0.0, 0.0), (1.0, 0.0), (0.85, 1.0)]
        # subdivide plate into a strip for some bend
        rows = 6
        verts = []
        for r_ in range(rows + 1):
            f = r_ / rows
            a = V(pts[0]).lerp(V(pts[2]), f)
            b = V(pts[1]).lerp(V(pts[2]), f)
            bend = side * 0.06 * math.sin(math.pi * f)
            a.y += bend
            b.y += bend
            verts.append((bm.verts.new(a), bm.verts.new(b), f))
        for r_ in range(rows):
            va, vb, f0 = verts[r_]
            vc, vd, f1 = verts[r_ + 1]
            fc = bm.faces.new((va, vb, vd, vc))
            for l in fc.loops:
                if l.vert is va: l[uv].uv = (0.0, f0)
                elif l.vert is vb: l[uv].uv = (1.0 - 0.15 * f0, f0)
                elif l.vert is vd: l[uv].uv = (1.0 - 0.15 * f1, f1)
                else: l[uv].uv = (0.0, f1)
        x += step * rnd.uniform(0.85, 1.15)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = new_obj(name, me, c)
    me.materials.append(bpy.data.materials["baleen"])
    return o


def build_mouth(C):
    c = C["mouth"]
    M = MOUTH0
    mat_flesh("tongue", base=(0.62, 0.25, 0.27), dark=(0.33, 0.1, 0.12), rough=0.22)
    mat_flesh("palate", base=(0.32, 0.12, 0.13), dark=(0.08, 0.03, 0.035), rough=0.35, ridge=2.0)
    mat_baleen()

    def tongue_h(x, y):
        ax = (x - M.x)
        ay = (y - M.y)
        return (0.35 * math.exp(-(ay / 1.6) ** 2) - 0.15 + 0.08 * noise.noise(V((ax / 1.3, ay / 1.3, 1.0)))
                + 0.03 * noise.noise(V((ax * 2.5, ay * 2.5, 5.0))) + 0.25 * max(0, abs(ay) - 1.6) ** 2)
    tongue = make_floor("tongue", c, size=12, sub=150, center=(M.x, M.y, M.z), hfunc=tongue_h,
                        mat=bpy.data.materials["tongue"])
    # palate / walls: a flattened tube around X axis, normals inward
    bm = bmesh.new()
    segs, rings = 48, 40
    vs = []
    for i in range(rings + 1):
        x = -6 + 12 * i / rings
        row = []
        for j in range(segs):
            a = 2 * math.pi * j / segs
            p = V((x, 2.6 * math.cos(a), 0.9 + 2.6 * math.sin(a)))
            p += V((0, 0, 0)) + 0.12 * noise.noise(p * 0.8) * V((0, math.cos(a), math.sin(a)))
            row.append(bm.verts.new(p))
        vs.append(row)
    for i in range(rings):
        for j in range(segs):
            k = (j + 1) % segs
            bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][k], vs[i][k]))
    me = bpy.data.meshes.new("palate")
    bm.to_mesh(me)
    bm.free()
    pal = new_obj("palate", me, c)
    pal.location = M
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(bpy.data.materials["palate"])
    # baleen rows
    bl = baleen_row("baleen_L", c, 1, seed=3)
    br = baleen_row("baleen_R", c, -1, seed=4)
    for o in (bl, br):
        o.location = M
    # dim interior fill light (pinkish)
    fill = new_obj("mouth_fill", bpy.data.lights.new("mouth_fill", 'POINT'), c)
    fill.data.energy = 200.0
    fill.data.color = (1.0, 0.42, 0.42)
    fill.data.shadow_soft_size = 1.5
    fill.location = M + V((3.0, 0.5, 1.6))
    fill2 = new_obj("mouth_fill2", bpy.data.lights.new("mouth_fill2", 'POINT'), c)
    fill2.data.energy = 120.0
    fill2.data.color = (1.0, 0.5, 0.48)
    fill2.data.shadow_soft_size = 1.5
    fill2.location = M + V((-3.0, -0.6, 1.2))
    volume_box("mouth_volbox", c, M + V((0, 0, 1.0)), (12, 6, 5.5), mat_volume("mouth_volume", (0.85, 0.9, 0.95), 0.07, (0.75, 0.85, 0.9), 0.04, 0.5))
    snow = new_obj("mouth_snow", bpy.data.meshes.new("msnow"), c)
    snow.location = M + V((0, 0, -0.5))
    md = lib.add_gn(snow, bpy.data.node_groups["GN_snow_mouth"])
    return {"tongue": tongue, "palate": pal, "baleen": (bl, br), "fill": fill}


# ------------------------------------------------------------------ shark
def make_shark(c):
    # length 3.2 along +X (head at +X)
    S = []
    prof = [(-1.6, 0.02, 0.02), (-1.45, 0.06, 0.08), (-1.2, 0.12, 0.15), (-0.8, 0.2, 0.25), (-0.3, 0.27, 0.33),
            (0.2, 0.3, 0.36), (0.7, 0.28, 0.33), (1.1, 0.22, 0.25), (1.4, 0.13, 0.15), (1.55, 0.05, 0.07), (1.6, 0.01, 0.02)]
    secs = [(x, 0, 0.02 * math.sin(x), ry, rz) for (x, ry, rz) in prof]
    body = lib.loft("shark_body", secs, c, ring=20)
    S.append(body)

    def fin(name, pts, thick=0.03):
        bm = bmesh.new()
        vt = [bm.verts.new(p) for p in pts]
        vb = [bm.verts.new((p[0], p[1] + thick, p[2])) for p in pts]
        bm.faces.new(vt)
        bm.faces.new(list(reversed(vb)))
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((vt[i], vt[j], vb[j], vb[i]))
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        return new_obj(name, me, c)
    S.append(fin("shark_dorsal", [(0.25, -0.015, 0.3), (-0.35, -0.015, 0.25), (-0.15, -0.015, 0.95)]))
    S.append(fin("shark_tailU", [(-1.45, -0.015, 0.05), (-1.6, -0.015, 0.0), (-2.05, -0.015, 0.85), (-1.9, -0.015, 0.85)]))
    S.append(fin("shark_tailL", [(-1.45, -0.015, 0.0), (-1.6, -0.015, 0.0), (-1.85, -0.015, -0.55), (-1.75, -0.015, -0.55)]))
    for side in (1, -1):
        p = fin(f"shark_pec{side}", [(0.55, 0, -0.15), (0.15, 0, -0.18), (-0.05, side * 0.9, -0.6)], thick=0.02)
        p.rotation_euler = (math.radians(90 if side > 0 else -90), 0, 0)
        p.location = (0, side * 0.2, 0)
        p.rotation_euler = (0, 0, 0)
        S.append(p)
    o = lib.join(S, "shark")
    shade_smooth(o)
    m, nb = mat_new("shark")
    out = nb.n("ShaderNodeOutputMaterial")
    tc = nb.n("ShaderNodeTexCoord")
    sp = nb.n("ShaderNodeSeparateXYZ", {"Vector": tc.outputs["Object"]})
    c2 = nb.ramp(nb.math("MULTIPLY_ADD", sp.outputs[2], 2.0, 0.5), [(0.35, (0.75, 0.78, 0.8)), (0.55, (0.25, 0.3, 0.34)), (1.0, (0.12, 0.15, 0.18))])
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Base Color": c2, "Roughness": 0.4})
    nb.link(bs.outputs[0], out.inputs[0])
    o.data.materials.append(m)
    # jaw: dark mouth gap + teeth rows (imagined shark)
    mouth = lib.loft("shark_mouth", [(1.05, 0, -0.16, 0.2, 0.08), (1.35, 0, -0.12, 0.12, 0.06), (1.45, 0, -0.1, 0.05, 0.03)], c, ring=14)
    mouth.data.materials.append(lib.mat_basic("shark_mouth_m", (0.08, 0.02, 0.025), rough=0.5))
    teeth = []
    for i in range(14):
        a = math.pi * (i / 13.0)
        x = 1.12 + 0.28 * math.sin(a) ** 0.5
        y = 0.17 * math.cos(a)
        t = prim("cone", "tooth", c, loc=(x, y, -0.1), rot=(math.pi, 0, 0), scale=(0.012, 0.012, 0.03), vertices=6)
        teeth.append(t)
    tt = lib.join(teeth, "shark_teeth")
    tt.data.materials.append(lib.mat_basic("tooth_m", (0.85, 0.83, 0.75), rough=0.4))
    mouth.parent = o
    tt.parent = o
    return o


def build_shark(C):
    c = C["shark"]
    sh = make_shark(c)
    sun = new_obj("shark_sun", bpy.data.lights.new("shark_sun", 'SUN'), c)
    sun.data.energy = 3.0
    sun.data.color = (0.75, 0.88, 1.0)
    sun.rotation_euler = (math.radians(20), math.radians(10), 0)
    volume_box("shark_volbox", c, SHARK0 + V((0, 0, 0)), (80, 80, 30), mat_volume("shark_volume", (0.3, 0.5, 0.7), 0.012, (0.35, 0.55, 0.8), 0.06, 0.3))
    rim = new_obj("shark_rim", bpy.data.lights.new("shark_rim", 'AREA'), c)
    rim.data.energy = 400
    rim.data.size = 3
    rim.data.color = (0.6, 0.8, 1.0)
    rim.location = SHARK0 + V((0, 6, 5))
    rim.rotation_euler = (math.radians(-130), 0, 0)
    return {"shark": sh, "sun": sun}


# ------------------------------------------------------------------ memory set
def person(name, c, h=1.65, dress=True, hair=(0.25, 0.15, 0.08), cloth=(0.9, 0.85, 0.75), skin=(0.75, 0.55, 0.42)):
    s = h / 1.65
    parts = []
    if dress:
        body = lib.loft(name + "_b", [(0.0, 0, 0, 0.2 * s, 0.2 * s), (0.35 * s, 0, 0, 0.16 * s, 0.14 * s), (0.75 * s, 0, 0, 0.13 * s, 0.1 * s),
                                      (1.05 * s, 0, 0, 0.16 * s, 0.11 * s), (1.32 * s, 0, 0, 0.18 * s, 0.1 * s), (1.4 * s, 0, 0, 0.07 * s, 0.06 * s)], c, ring=16)
    else:
        body = lib.loft(name + "_b", [(0.0, 0, 0, 0.13 * s, 0.1 * s), (0.5 * s, 0, 0, 0.12 * s, 0.09 * s), (0.75 * s, 0, 0, 0.14 * s, 0.1 * s),
                                      (1.05 * s, 0, 0, 0.15 * s, 0.1 * s), (1.32 * s, 0, 0, 0.17 * s, 0.1 * s), (1.4 * s, 0, 0, 0.07 * s, 0.06 * s)], c, ring=16)
    body.rotation_euler = (0, -math.pi / 2, 0)
    lib.apply_mods(body)
    bpy.context.view_layer.update()
    body.data.transform(body.matrix_basis)
    body.matrix_basis = Matrix()
    body.data.materials.append(lib.mat_basic(name + "_cloth", cloth, rough=0.7))
    head = prim("sphere", name + "_h", c, loc=(0, 0, 1.53 * s), scale=(0.095 * s, 0.1 * s, 0.12 * s), segments=24, ring_count=12)
    head.data.materials.append(lib.mat_basic(name + "_skin", skin, rough=0.5, sss=0.2))
    hr = prim("sphere", name + "_hair", c, loc=(0, 0.02 * s, 1.56 * s), scale=(0.105 * s, 0.11 * s, 0.13 * s), segments=24, ring_count=12)
    hr.data.materials.append(lib.mat_basic(name + "_hairm", hair, rough=0.6))
    arms = []
    for side in (1, -1):
        a = lib.loft(name + f"_arm{side}", [(0, 0, 0, 0.04 * s, 0.04 * s), (0.6 * s, 0, 0, 0.032 * s, 0.032 * s)], c, ring=10)
        a.rotation_euler = (0, math.radians(100), math.radians(90) * side * 0 + (0.15 * side))
        a.location = (side * 0.19 * s, 0, 1.34 * s)
        a.data.materials.append(bpy.data.materials[name + "_skin"])
        arms.append(a)
    for o in [head, hr]:
        shade_smooth(o)
    root = bpy.data.objects.new(name, None)
    c.objects.link(root)
    for o in [body, head, hr] + arms:
        o.parent = root
    return root, arms


def build_memory(C):
    c = C["memory"]
    M = MEM0
    # ground: grassy dune
    m, nb = mat_new("grass")
    out = nb.n("ShaderNodeOutputMaterial")
    tc = nb.n("ShaderNodeTexCoord")
    n1 = nb.n("ShaderNodeTexNoise", {"Vector": tc.outputs["Object"], "Scale": 2.0, "Detail": 8})
    col = nb.mix(n1.outputs[0], (0.25, 0.3, 0.08), (0.6, 0.5, 0.2))
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": 0.85})
    nb.link(bs.outputs[0], out.inputs[0])
    g = make_floor("mem_ground", c, size=120, sub=60, center=(M.x, M.y, M.z),
                   hfunc=lambda x, y: 0.4 * noise.noise(V((x / 8, y / 8, 0.5))), mat=m)
    sun = new_obj("mem_sun", bpy.data.lights.new("mem_sun", 'SUN'), c)
    sun.data.energy = 4.5
    sun.data.color = (1.0, 0.7, 0.42)
    sun.data.angle = math.radians(4)
    sun.rotation_euler = (math.radians(80), 0, math.radians(180))  # low sun from +Y (behind figures)
    fill = new_obj("mem_fill", bpy.data.lights.new("mem_fill", 'AREA'), c)
    fill.data.energy = 150
    fill.data.size = 6
    fill.data.color = (1.0, 0.85, 0.7)
    fill.location = M + V((0, -6, 3))
    fill.rotation_euler = (math.radians(70), 0, 0)
    wife, wa = person("wife", c, 1.66, dress=True, hair=(0.35, 0.2, 0.08), cloth=(0.95, 0.9, 0.82))
    kid1, k1a = person("kid1", c, 1.15, dress=False, hair=(0.4, 0.25, 0.1), cloth=(0.35, 0.55, 0.85))
    kid2, k2a = person("kid2", c, 0.95, dress=True, hair=(0.6, 0.42, 0.18), cloth=(0.95, 0.55, 0.45))
    wife.location = M + V((0, 4.0, 0.0))
    kid1.location = M + V((-0.8, 3.7, 0.0))
    kid2.location = M + V((0.75, 3.4, 0.0))
    # bokeh lights far behind
    bk = lib.mat_emit("bokeh", (1.0, 0.75, 0.4), 6.0)
    rnd = random.Random(9)
    for i in range(26):
        o = prim("ico", f"bokeh{i}", c, loc=M + V((rnd.uniform(-9, 9), rnd.uniform(20, 30), rnd.uniform(0.5, 5))),
                 scale=(0.07,) * 3, subdivisions=1)
        o.data.materials.append(bk)
    return {"wife": wife, "kid1": kid1, "kid2": kid2, "arms": (wa, k1a, k2a), "ground": g}


# ------------------------------------------------------------------ surface set
def mat_water():
    m, nb = mat_new("water")
    out = nb.n("ShaderNodeOutputMaterial")
    lw = nb.n("ShaderNodeLayerWeight", {"Blend": 0.3})
    tc = nb.n("ShaderNodeTexCoord")
    n1 = nb.n("ShaderNodeTexNoise", {"Vector": tc.outputs["Object"], "Scale": 0.6, "Detail": 6})
    base = nb.mix(n1.outputs[0], (0.004, 0.035, 0.06), (0.01, 0.07, 0.1))
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Base Color": base, "Roughness": 0.06, "IOR": 1.33,
                                            "Specular IOR Level": 0.6, "Subsurface Weight": 0.0})
    ob = nb.n("ShaderNodeObjectInfo")
    bmp_n = nb.n("ShaderNodeTexNoise", props={"noise_dimensions": '4D'},
                 inputs={"Vector": tc.outputs["Object"], "Scale": 3.0, "Detail": 4, "W": nb.math("MULTIPLY", time_node(nb), 0.5)})
    bmp = nb.n("ShaderNodeBump", {"Strength": 0.12, "Height": bmp_n.outputs[0]})
    nb.link(bmp.outputs[0], bs.inputs["Normal"])
    nb.link(bs.outputs[0], out.inputs[0])
    return m


def mat_foam():
    m, nb = mat_new("foam")
    out = nb.n("ShaderNodeOutputMaterial")
    tc = nb.n("ShaderNodeTexCoord")
    ob = nb.n("ShaderNodeObjectInfo")
    n1 = nb.n("ShaderNodeTexNoise", {"Vector": tc.outputs["Object"], "Scale": 2.5, "Detail": 8, "Roughness": 0.7})
    vo = nb.n("ShaderNodeTexVoronoi", {"Vector": tc.outputs["Object"], "Scale": 5.0})
    sp = nb.n("ShaderNodeSeparateXYZ", {"Vector": tc.outputs["Object"]})
    r = nb.vmath("LENGTH", tc.outputs["Object"])
    radial = nb.math("SUBTRACT", 1.0, nb.math("POWER", nb.math("MINIMUM", r, 1.0), 2.0))
    f = nb.math("GREATER_THAN", nb.math("ADD", n1.outputs[0], nb.math("MULTIPLY", vo.outputs["Distance"], 0.4)), nb.math("SUBTRACT", 0.85, nb.math("MULTIPLY", radial, 0.5)))
    sepc = nb.n("ShaderNodeSeparateColor", {"Color": ob.outputs["Color"]})
    alpha = nb.math("MULTIPLY", nb.math("MULTIPLY", nb.math("ADD", nb.math("MULTIPLY", f, 0.85), 0.15), radial), ob.outputs["Alpha"])
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Base Color": (0.92, 0.95, 0.96), "Roughness": 0.6, "Alpha": alpha,
                                            "Emission Color": (0.8, 0.85, 0.88), "Emission Strength": 0.15})
    nb.link(bs.outputs[0], out.inputs[0])
    m.surface_render_method = 'BLENDED'
    return m


def build_surface(C):
    c = C["surface"]
    S0 = SURF0
    mat_water()
    mat_foam()
    bpy.ops.mesh.primitive_plane_add(size=2)
    oc = bpy.context.active_object
    oc.name = "ocean"
    put(oc, c)
    oc.location = S0
    md = oc.modifiers.new("ocean", 'OCEAN')
    md.geometry_mode = 'GENERATE'
    md.resolution = 12
    md.spatial_size = 50
    md.size = 1.0
    md.repeat_x = 4
    md.repeat_y = 4
    md.wave_scale = 0.55
    md.choppiness = 0.9
    md.wind_velocity = 7.0
    md.random_seed = 3
    md.use_normals = True
    md.time = 0.0
    md.keyframe_insert("time", frame=1)
    md.time = 100.0
    md.keyframe_insert("time", frame=2401)
    oc.data.materials.append(bpy.data.materials["water"])
    for p in oc.data.polygons:
        p.use_smooth = True
    # far sea
    bpy.ops.mesh.primitive_plane_add(size=6000)
    far = bpy.context.active_object
    far.name = "ocean_far"
    put(far, c)
    far.location = S0 + V((0, 0, -0.25))
    far.data.materials.append(bpy.data.materials["water"])
    sun = new_obj("day_sun", bpy.data.lights.new("day_sun", 'SUN'), c)
    sun.data.energy = 4.2
    sun.data.color = (1.0, 0.95, 0.86)
    sun.data.angle = math.radians(1.5)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    # foam patches (animated via object color alpha)
    foams = []
    for i in range(3):
        bpy.ops.mesh.primitive_circle_add(vertices=48, radius=1.0, fill_type='NGON')
        f = bpy.context.active_object
        f.name = f"foam{i}"
        put(f, c)
        f.data.materials.append(bpy.data.materials["foam"])
        f.color = (1, 1, 1, 0)
        f.visible_shadow = False
        foams.append(f)
    mat_spray()
    gsp = gn_spray()
    sprays = []
    for i in range(3):
        o = new_obj(f"spray{i}", bpy.data.meshes.new(f"spray{i}"), c)
        md = lib.add_gn(o, gsp)
        sprays.append(o)
    return {"ocean": oc, "sun": sun, "foams": foams, "sprays": sprays}


# ------------------------------------------------------------------ cross-section set
def build_xsec(C):
    c = C["xsec"]
    X0 = XSEC0
    W, D = 26.0, 10.0
    # water volume box
    m, nb = mat_new("xs_water")
    out = nb.n("ShaderNodeOutputMaterial")
    sc_ = nb.n("ShaderNodeVolumeScatter", {"Color": (0.35, 0.8, 0.85), "Density": 0.05, "Anisotropy": 0.3})
    ab = nb.n("ShaderNodeVolumeAbsorption", {"Color": (0.25, 0.7, 0.78), "Density": 0.06})
    add = nb.n("ShaderNodeAddShader")
    nb.link(sc_.outputs[0], add.inputs[0])
    nb.link(ab.outputs[0], add.inputs[1])
    nb.link(add.outputs[0], out.inputs["Volume"])
    box = prim("cube", "xs_waterbox", c, loc=X0 + V((0, D / 2, SURF_Z / 2)), scale=(W / 2, D / 2, SURF_Z / 2))
    box.data.materials.append(m)
    box.visible_shadow = False
    # back wall gradient
    m2, nb = mat_new("xs_back")
    out = nb.n("ShaderNodeOutputMaterial")
    tc = nb.n("ShaderNodeTexCoord")
    sp = nb.n("ShaderNodeSeparateXYZ", {"Vector": tc.outputs["Generated"]})
    col = nb.ramp(sp.outputs[1], [(0.0, (0.004, 0.04, 0.055)), (0.55, (0.03, 0.2, 0.24)), (1.0, (0.2, 0.6, 0.65))])
    em = nb.n("ShaderNodeEmission", {"Color": col, "Strength": 1.0})
    nb.link(em.outputs[0], out.inputs[0])
    bw = prim("plane", "xs_back", c, loc=X0 + V((0, D, SURF_Z / 2)), rot=(math.pi / 2, 0, 0), scale=(W / 2, SURF_Z / 2, 1))
    bw.data.materials.append(m2)
    # side walls (dark gradient so the slice reads as a block)
    for sx in (-1, 1):
        sw = prim("plane", f"xs_side{sx}", c, loc=X0 + V((sx * W / 2, D / 2, SURF_Z / 2)), rot=(math.pi / 2, 0, math.pi / 2), scale=(D / 2, SURF_Z / 2, 1))
        sw.data.materials.append(m2)
    # floor slab with strata
    m3, nb = mat_new("xs_strata")
    out = nb.n("ShaderNodeOutputMaterial")
    tc = nb.n("ShaderNodeTexCoord")
    sp = nb.n("ShaderNodeSeparateXYZ", {"Vector": tc.outputs["Object"]})
    n1 = nb.n("ShaderNodeTexNoise", {"Vector": tc.outputs["Object"], "Scale": 1.5, "Detail": 6})
    zz = nb.math("ADD", sp.outputs[2], nb.math("MULTIPLY", n1.outputs[0], 0.25))
    col = nb.ramp(zz, [(0.0, (0.12, 0.09, 0.06)), (0.35, (0.3, 0.24, 0.16)), (0.55, (0.42, 0.36, 0.25)), (0.75, (0.25, 0.2, 0.13)), (0.9, (0.55, 0.48, 0.34)), (1.0, (0.62, 0.55, 0.4))])
    geo = nb.n("ShaderNodeNewGeometry")
    gz = nb.n("ShaderNodeSeparateXYZ", {"Vector": geo.outputs["Normal"]})
    col = nb.mix(nb.math("GREATER_THAN", gz.outputs[2], 0.6), col, (0.55, 0.5, 0.36))
    bs = nb.n("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": 0.9})
    bmp = nb.n("ShaderNodeBump", {"Strength": 0.5, "Height": n1.outputs[0]})
    nb.link(bmp.outputs[0], bs.inputs["Normal"])
    nb.link(bs.outputs[0], out.inputs[0])
    slab = prim("cube", "xs_slab", c, loc=X0 + V((0, D / 2, -1.5)), scale=(W / 2, D / 2, 1.5))
    slab.data.materials.append(m3)
    # a few rocks on the slab
    rnd = random.Random(5)
    for i in range(9):
        me = bpy.data.meshes.get(f"rockmesh{i % 7}")
        o = new_obj(f"xs_rock{i}", me, c)
        o.location = X0 + V((rnd.uniform(-11, 11), rnd.uniform(1.0, 8), 0.0))
        s = rnd.uniform(0.4, 1.1)
        o.scale = (s, s, s)
        o.rotation_euler = (0, 0, rnd.uniform(0, 6))
    # water surface: thin slab with water material + bright edge line
    top = prim("plane", "xs_surface", c, loc=X0 + V((0, D / 2, SURF_Z)), scale=(W / 2, D / 2, 1))
    top.data.materials.append(bpy.data.materials["water"])
    edge = prim("cube", "xs_edge", c, loc=X0 + V((0, 0.0, SURF_Z - 0.04)), scale=(W / 2, 0.02, 0.06))
    edge.data.materials.append(lib.mat_emit("xs_edge_m", (0.75, 0.95, 1.0), 2.5))
    sun = new_obj("xs_sun", bpy.data.lights.new("xs_sun", 'SUN'), c)
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(30), math.radians(-12), math.radians(-20))
    # ruler (I-beam) – built at origin with unit height (z 0..1) so it can be scaled
    rm = lib.mat_emit("ruler_m", (1.0, 1.0, 1.0), 1.6)
    bar = prim("cube", "ruler_bar", c, loc=(0, 0, 0.5), scale=(0.07, 0.07, 0.5))
    capT = prim("cube", "ruler_capT", c, loc=(0, 0, 1.0), scale=(0.55, 0.07, 0.07))
    capB = prim("cube", "ruler_capB", c, loc=(0, 0, 0.0), scale=(0.55, 0.07, 0.07))
    for o in (bar, capT, capB):
        o.data.materials.append(rm)
        o.data.transform(Matrix.Diagonal((*o.scale, 1.0)))
        o.scale = (1, 1, 1)
    bar.data.transform(Matrix.Translation(V((0, 0, 0.5))))
    font = bpy.data.fonts.load(lib.os.path.join(lib.ASSETS, "fonts", "Montserrat-ExtraBold.ttf"))
    txt = lib.text_obj("ruler_text", "45 Feet", c, size=1.25, font=font, extrude=0.03, align='LEFT')
    txt.rotation_euler = (math.radians(90), 0, 0)
    txt.data.materials.append(rm)
    return {"box": box, "bar": bar, "capT": capT, "capB": capB, "text": txt, "sun": sun}
