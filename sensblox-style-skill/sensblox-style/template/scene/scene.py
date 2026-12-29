"""World, lights, lanterns, render + compositor settings."""
import bpy, math
from mathutils import Vector, Euler
from lib import *
import mats as MT
from mats import NB


# ------------------------------------------------------------------ world
def make_world():
    w = bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    nb = NB(nt)
    out = nb.node('ShaderNodeOutputWorld')
    sky = nb.node('ShaderNodeTexSky')
    sky.name = "sky"
    try:
        sky.sky_type = 'MULTIPLE_SCATTERING'
    except Exception:
        sky.sky_type = 'SINGLE_SCATTERING'
    sky.sun_elevation = math.radians(3.5)
    sky.sun_rotation = math.radians(0)
    sky.altitude = 50
    sky.air_density = 1.0
    sky.aerosol_density = 2.0
    sky.ozone_density = 1.0
    sky.sun_intensity = 1.0
    sky.sun_size = math.radians(2.0)
    bgs = nb.node('ShaderNodeBackground')
    bgs.name = "bg_sky"
    hs = nb.node('ShaderNodeHueSaturation')
    hs.inputs['Saturation'].default_value = 1.5
    nb.link(sky.outputs[0], hs.inputs['Color'])
    tcs = nb.node('ShaderNodeTexCoord')
    ds = nb.vmath('NORMALIZE', tcs.outputs['Generated'])
    seps = nb.node('ShaderNodeSeparateXYZ')
    nb.link(ds, seps.inputs[0])
    tint = nb.ramp(nb.maprange(seps.outputs['Z'], -0.02, 0.45), [(0.0, (1.35, 0.72, 0.45)), (0.35, (1.1, 0.78, 0.8)), (1.0, (0.75, 0.8, 1.05))])
    tinted = nb.mix(1.0, hs.outputs[0], tint, blend='MULTIPLY')
    nb.link(tinted, bgs.inputs[0])
    sstr = nb.node('ShaderNodeValue')
    sstr.name = "skystr"
    sstr.outputs[0].default_value = 1.0
    nb.link(sstr.outputs[0], bgs.inputs[1])
    # night gradient + stars
    tc = nb.node('ShaderNodeTexCoord')
    d = nb.vmath('NORMALIZE', tc.outputs['Generated'])
    sep = nb.node('ShaderNodeSeparateXYZ')
    nb.link(d, sep.inputs[0])
    zf = nb.maprange(sep.outputs['Z'], -0.05, 0.55)
    ncol = nb.ramp(zf, [(0.0, (0.055, 0.075, 0.13)), (0.25, (0.022, 0.035, 0.08)), (1.0, (0.006, 0.010, 0.03))])
    vor = nb.node('ShaderNodeTexVoronoi', Scale=420.0)
    nb.link(d, vor.inputs['Vector'])
    st = nb.maprange(vor.outputs['Distance'], 0.06, 0.0)
    st = nb.math('POWER', st, 3.0)
    wn = nb.node('ShaderNodeTexWhiteNoise', _noise_dimensions='3D')
    nb.link(vor.outputs['Position'], wn.inputs['Vector'])
    st = nb.math('MULTIPLY', st, nb.math('GREATER_THAN', wn.outputs['Value'], 0.7))
    st = nb.math('MULTIPLY', st, nb.maprange(sep.outputs['Z'], 0.08, 0.3))
    st = nb.math('MULTIPLY', st, 1.2)
    sc = nb.n.new('ShaderNodeCombineColor')
    for i in range(3):
        nb.link(st, sc.inputs[i])
    ncol = nb.mix(1.0, ncol, sc.outputs[0], blend='ADD')
    nstr = nb.node('ShaderNodeValue')
    nstr.name = "nightstr"
    nstr.outputs[0].default_value = 1.0
    bgn = nb.node('ShaderNodeBackground')
    bgn.name = "bg_night"
    nb.link(ncol, bgn.inputs[0])
    nb.link(nstr.outputs[0], bgn.inputs[1])
    mixv = nb.node('ShaderNodeValue')
    mixv.name = "nightmix"
    mixv.outputs[0].default_value = 0.0
    ms = nb.node('ShaderNodeMixShader')
    nb.link(mixv.outputs[0], ms.inputs[0])
    nb.link(bgs.outputs[0], ms.inputs[1])
    nb.link(bgn.outputs[0], ms.inputs[2])
    nb.link(ms.outputs[0], out.inputs['Surface'])
    w.sun_threshold = 5.0
    w.use_sun_shadow = True
    w.sun_angle = math.radians(1.5)
    return w


def make_haze(coll, size=(3000, 3000, 500), loc=(0, 300, 200), dens=0.0015, name="haze"):
    m = new_mat(name + "_mat")
    nt = m.node_tree
    nt.nodes.clear()
    nb = NB(nt)
    out = nb.node('ShaderNodeOutputMaterial')
    vol = nb.node('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (0.75, 0.8, 0.9, 1)
    vol.inputs['Anisotropy'].default_value = 0.5
    hz = nb.node('ShaderNodeValue')
    hz.name = "dens"
    hz.outputs[0].default_value = dens
    # thinner with altitude
    geo = nb.node('ShaderNodeNewGeometry')
    sep = nb.node('ShaderNodeSeparateXYZ')
    nb.link(geo.outputs['Position'], sep.inputs[0])
    fall = nb.maprange(sep.outputs['Z'], loc[2] - size[2] / 2, loc[2] + size[2] / 2, 1.0, 0.15)
    nb.link(nb.math('MULTIPLY', hz.outputs[0], fall), vol.inputs['Density'])
    nb.link(vol.outputs[0], out.inputs['Volume'])
    o = box(name, coll, size, loc, m)
    o.visible_shadow = False
    return o, m


def make_lights(coll):
    moon = bpy.data.objects.new("Moon", bpy.data.lights.new("Moon", 'SUN'))
    coll.objects.link(moon)
    moon.data.color = (0.55, 0.66, 1.0)
    moon.data.energy = 0.0
    moon.data.angle = math.radians(1.0)
    moon.rotation_euler = (math.radians(52), 0, math.radians(200))
    key = bpy.data.objects.new("SunKey", bpy.data.lights.new("SunKey", 'SUN'))
    coll.objects.link(key)
    key.data.color = (1.0, 0.6, 0.35)
    key.data.energy = 0.0
    key.data.angle = math.radians(1.5)
    return moon, key


# ------------------------------------------------------------------ lanterns
class LanternKit:
    S = 0.35 / 1.9

    def __init__(self, coll):
        self.coll = coll
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=A + "lantern.glb")
        new = [o for o in bpy.data.objects if o not in before]
        src = [o for o in new if o.type == 'MESH'][0]
        for o in new:
            for c in list(o.users_collection):
                c.objects.unlink(o)
        coll.objects.link(src)
        src.name = "lantern_src"
        src.location = (0, 0, -600)
        src.hide_render = True
        src.hide_viewport = True
        self.mesh = src.data
        self._fix_material(src.material_slots[0].material)
        self.wax = self._wax()
        self.flame_mat = self._flame()
        self.iron = bpy.data.materials.get("iron") or MT.M_iron()
        self.all = []

    def _fix_material(self, mat):
        mat.name = "lantern_mat"
        nb = NB(mat.node_tree)
        p = nb.n['Principled BSDF']
        tc = nb.node('ShaderNodeTexCoord')
        sep = nb.node('ShaderNodeSeparateXYZ')
        nb.link(tc.outputs['Object'], sep.inputs[0])
        ax = nb.math('ABSOLUTE', sep.outputs['X'])
        ay = nb.math('ABSOLUTE', sep.outputs['Y'])
        mx = nb.math('MAXIMUM', ax, ay)
        g1 = nb.math('LESS_THAN', mx, 0.462)
        g2 = nb.math('GREATER_THAN', sep.outputs['Z'], -0.66)
        g3 = nb.math('LESS_THAN', sep.outputs['Z'], -0.04)
        glass = nb.math('MULTIPLY', nb.math('MULTIPLY', g1, g2), g3)
        oi = nb.node('ShaderNodeObjectInfo')
        sc = nb.node('ShaderNodeSeparateColor')
        nb.link(oi.outputs['Color'], sc.inputs[0])
        lit = sc.outputs[0]
        alpha = nb.math('SUBTRACT', 1.0, nb.math('MULTIPLY', glass, 0.82))
        nb.link(alpha, p.inputs['Alpha'])
        # warm glow on glass (soft, brighter towards the bottom-centre where the candle is)
        zc = nb.maprange(sep.outputs['Z'], -0.05, -0.6, 0.5, 1.0)
        em = nb.math('MULTIPLY', nb.math('MULTIPLY', glass, lit), nb.math('MULTIPLY', zc, 2.2))
        p.inputs['Emission Color'].default_value = (1.0, 0.55, 0.2, 1)
        nb.link(em, p.inputs['Emission Strength'])
        mat.surface_render_method = 'DITHERED'

    def _wax(self):
        m = new_mat("wax")
        nb = NB(m.node_tree)
        p = nb.n['Principled BSDF']
        p.inputs['Base Color'].default_value = (0.92, 0.86, 0.74, 1)
        p.inputs['Roughness'].default_value = 0.4
        oi = nb.node('ShaderNodeObjectInfo')
        sc = nb.node('ShaderNodeSeparateColor')
        nb.link(oi.outputs['Color'], sc.inputs[0])
        p.inputs['Emission Color'].default_value = (1.0, 0.6, 0.3, 1)
        nb.link(nb.math('MULTIPLY', sc.outputs[0], 1.2), p.inputs['Emission Strength'])
        return m

    def _flame(self):
        m = new_mat("flame")
        nt = m.node_tree
        nt.nodes.clear()
        nb = NB(nt)
        out = nb.node('ShaderNodeOutputMaterial')
        oi = nb.node('ShaderNodeObjectInfo')
        sc = nb.node('ShaderNodeSeparateColor')
        nb.link(oi.outputs['Color'], sc.inputs[0])
        tc = nb.node('ShaderNodeTexCoord')
        sep = nb.node('ShaderNodeSeparateXYZ')
        nb.link(tc.outputs['Generated'], sep.inputs[0])
        col = nb.ramp(sep.outputs['Z'], [(0.0, (0.25, 0.35, 1.0)), (0.18, (1.0, 0.75, 0.35)), (0.6, (1.0, 0.5, 0.1)), (1.0, (0.9, 0.25, 0.03))])
        em = nb.node('ShaderNodeEmission')
        nb.link(col, em.inputs[0])
        nb.link(nb.math('MULTIPLY', sc.outputs[0], 60.0), em.inputs[1])
        tr = nb.node('ShaderNodeBsdfTransparent')
        ms = nb.node('ShaderNodeMixShader')
        a = nb.math('MINIMUM', sc.outputs[0], 1.0)
        nb.link(a, ms.inputs[0])
        nb.link(tr.outputs[0], ms.inputs[1])
        nb.link(em.outputs[0], ms.inputs[2])
        nb.link(ms.outputs[0], out.inputs[0])
        m.surface_render_method = 'BLENDED'
        return m

    def make(self, name, hook, energy=30.0, chain=0.12):
        """hook = world point the lantern hangs from. Returns a dict."""
        S = self.S
        root = bpy.data.objects.new(name, None)
        self.coll.objects.link(root)
        root.location = Vector(hook) - Vector((0, 0, chain + 0.95 * S))
        root.empty_display_size = 0.2
        body = bpy.data.objects.new(name + "_body", self.mesh)
        self.coll.objects.link(body)
        body.parent = root
        body.scale = (S, S, S)
        body.visible_shadow = False
        body.color = (1, 0, 0, 1)
        ch = cyl(name + "_chain", self.coll, 0.008, chain + 0.02, (0, 0, 0.95 * S + chain / 2), self.iron, seg=6)
        ch.parent = root
        candle = cyl(name + "_candle", self.coll, 0.12 * S, 0.24 * S, (0, 0, (-0.66 + 0.12) * S), self.wax, seg=12)
        candle.parent = root
        candle.visible_shadow = False
        candle.color = (1, 0, 0, 1)
        fl = sphere(name + "_flame", self.coll, 0.05 * S, (0, 0, (-0.42 + 0.1) * S), self.flame_mat, seg=10, ring=6)
        fl.scale = (1, 1, 2.4)
        fl.parent = root
        fl.visible_shadow = False
        fl.color = (1, 0, 0, 1)
        ld = bpy.data.lights.new(name + "_light", 'POINT')
        ld.color = (1.0, 0.56, 0.24)
        ld.energy = energy
        ld.shadow_soft_size = 0.03
        ld.use_custom_distance = True
        ld.cutoff_distance = 30.0
        ld.volume_factor = 2.5
        lo = bpy.data.objects.new(name + "_light", ld)
        self.coll.objects.link(lo)
        lo.parent = root
        lo.location = (0, 0, (-0.30) * S)
        L = dict(root=root, body=body, candle=candle, flame=fl, light=lo, energy=energy, name=name)
        self.all.append(L)
        return L


def key_lantern(L, frame, lit, flick=1.0):
    """lit 0..1 ; flick multiplies flame/light for flicker"""
    v = lit * flick
    for k in ('body', 'candle', 'flame'):
        o = L[k]
        o.color = (v, 0, 0, 1)
        o.keyframe_insert('color', index=0, frame=frame)
    L['light'].data.energy = L['energy'] * v
    L['light'].data.keyframe_insert('energy', frame=frame)
    fl = L['flame']
    s = 0.25 + 0.75 * min(1.0, v) if lit > 0.01 else 0.0
    fl.scale = (s, s, 2.4 * s * (0.9 + 0.2 * flick))
    fl.keyframe_insert('scale', frame=frame)


# ------------------------------------------------------------------ render setup
def setup_render(scene, res_pct=100):
    r = scene.render
    r.engine = 'BLENDER_EEVEE'
    r.resolution_x = 1080
    r.resolution_y = 1920
    r.resolution_percentage = res_pct
    r.fps = 24
    r.use_motion_blur = False
    r.image_settings.file_format = 'JPEG'
    r.image_settings.quality = 92
    r.use_lock_interface = True
    e = scene.eevee
    e.taa_render_samples = 16
    e.use_shadows = True
    try:
        e.shadow_pool_size = '1024'
    except Exception as ex:
        print('pool', ex)
    e.shadow_ray_count = 1
    e.shadow_step_count = 6
    e.use_raytracing = True
    e.ray_tracing_method = 'SCREEN'
    try:
        e.ray_tracing_options.resolution_scale = '2'
        e.ray_tracing_options.trace_max_roughness = 0.4
    except Exception as ex:
        print("rt opts", ex)
    e.use_fast_gi = True
    e.volumetric_tile_size = '8'
    e.volumetric_samples = 128
    e.use_volume_custom_range = True
    e.volumetric_start = 0.2
    e.volumetric_end = 700.0
    e.volumetric_sample_distribution = 0.6
    e.use_volumetric_shadows = True
    e.volumetric_shadow_samples = 12
    e.bokeh_max_size = 60
    vs = scene.view_settings
    for vt in ('AgX',):
        try:
            vs.view_transform = vt
        except Exception as ex:
            print("vt", ex)
    for lk in ('AgX - Medium High Contrast', 'Medium High Contrast', 'AgX - Punchy'):
        try:
            vs.look = lk
            break
        except Exception:
            pass
    vs.exposure = 0.0


def setup_compositor(scene):
    ng = bpy.data.node_groups.new("Comp", 'CompositorNodeTree')
    scene.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new('CompositorNodeRLayers')
    gl = ng.nodes.new('CompositorNodeGlare')
    gl.inputs['Type'].default_value = 'Bloom'
    gl.inputs['Quality'].default_value = 'High'
    gl.inputs['Threshold'].default_value = 0.9
    gl.inputs['Strength'].default_value = 0.6
    gl.inputs['Size'].default_value = 0.6
    ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
    # vignette
    em = ng.nodes.new('CompositorNodeEllipseMask')
    try:
        em.inputs['Size'].default_value = (1.15, 1.05)
    except Exception:
        pass
    bl = ng.nodes.new('CompositorNodeBlur')
    try:
        bl.inputs['Size'].default_value = (200, 200)
    except Exception:
        pass
    ng.links.new(em.outputs[0], bl.inputs[0])
    mr = ng.nodes.new('CompositorNodeMapRange') if hasattr(bpy.types, 'CompositorNodeMapRange') else None
    mix = ng.nodes.new('ShaderNodeMix') if False else ng.nodes.new('CompositorNodeMixRGB') if hasattr(bpy.types, 'CompositorNodeMixRGB') else None
    out = ng.nodes.new('NodeGroupOutput')
    last = gl.outputs['Image']
    try:
        mx = ng.nodes.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        mx.blend_type = 'MULTIPLY'
        mx.inputs[0].default_value = 0.55
        ng.links.new(last, mx.inputs[6])
        # vignette factor: (1-mask) darkens edges -> mix(white, mask)
        ng.links.new(bl.outputs[0], mx.inputs[7])
        last = mx.outputs[2]
    except Exception as ex:
        print("vignette skipped", ex)
    ng.links.new(last, out.inputs[0])
    return ng
