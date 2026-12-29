"""Procedural materials + global parameter group."""
import bpy, math
from lib import *


class NB:
    """tiny node-building helper"""

    def __init__(self, tree):
        self.t = tree
        self.n = tree.nodes
        self.l = tree.links

    def node(self, typ, **kw):
        nd = self.n.new(typ)
        for k, v in kw.items():
            if k.startswith('_'):
                setattr(nd, k[1:], v)
            else:
                nd.inputs[k.replace('__', ' ')].default_value = v
        return nd

    def link(self, a, b):
        self.l.new(a, b)

    def math(self, op, a, b=None, c=None, clamp=False):
        m = self.n.new('ShaderNodeMath')
        m.operation = op
        m.use_clamp = clamp
        for i, x in enumerate((a, b, c)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                m.inputs[i].default_value = x
            else:
                self.l.new(x, m.inputs[i])
        return m.outputs[0]

    def vmath(self, op, a, b=None, scale=None):
        m = self.n.new('ShaderNodeVectorMath')
        m.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (tuple, list)):
                m.inputs[i].default_value = x
            else:
                self.l.new(x, m.inputs[i])
        if scale is not None:
            if isinstance(scale, (int, float)):
                m.inputs['Scale'].default_value = scale
            else:
                self.l.new(scale, m.inputs['Scale'])
        return m.outputs[1] if op in ('DOT_PRODUCT', 'DISTANCE', 'LENGTH') else m.outputs[0]

    def mix(self, fac, a, b, typ='RGBA', blend='MIX'):
        m = self.n.new('ShaderNodeMix')
        m.data_type = typ
        if typ == 'RGBA':
            m.blend_type = blend
        idx = {'FLOAT': (2, 3), 'VECTOR': (4, 5), 'RGBA': (6, 7)}[typ]
        for sock, x in ((m.inputs[0], fac), (m.inputs[idx[0]], a), (m.inputs[idx[1]], b)):
            if isinstance(x, (int, float)):
                sock.default_value = x
            elif isinstance(x, (tuple, list)):
                sock.default_value = x
            else:
                self.l.new(x, sock)
        out = {'FLOAT': 0, 'VECTOR': 1, 'RGBA': 2}[typ]
        return m.outputs[out]

    def ramp(self, fac, stops, interp='LINEAR'):
        r = self.n.new('ShaderNodeValToRGB')
        r.color_ramp.interpolation = interp
        els = r.color_ramp.elements
        while len(els) < len(stops):
            els.new(0.5)
        for e, (pos, col) in zip(els, stops):
            e.position = pos
            e.color = (*col[:3], 1) if len(col) == 3 else col
        self.l.new(fac, r.inputs[0])
        return r.outputs[0]

    def maprange(self, x, a, b, c=0.0, d=1.0, interp='LINEAR'):
        m = self.n.new('ShaderNodeMapRange')
        m.interpolation_type = interp
        m.clamp = True
        self.l.new(x, m.inputs[0])
        m.inputs[1].default_value = a
        m.inputs[2].default_value = b
        m.inputs[3].default_value = c
        m.inputs[4].default_value = d
        return m.outputs[0]


def gp_group():
    """global animated parameters: night, win (window lights), lant (background lantern glow)"""
    g = bpy.data.node_groups.get("GP")
    if g:
        return g
    g = bpy.data.node_groups.new("GP", 'ShaderNodeTree')
    out = g.nodes.new('NodeGroupOutput')
    for i, name in enumerate(("night", "win", "lant", "time")):
        g.interface.new_socket(name, in_out='OUTPUT', socket_type='NodeSocketFloat')
        v = g.nodes.new('ShaderNodeValue')
        v.name = name
        v.outputs[0].default_value = 0.0
        g.links.new(v.outputs[0], out.inputs[i])
    return g


def gp_node(nb):
    n = nb.n.new('ShaderNodeGroup')
    n.node_tree = gp_group()
    return n


def bsdf(nb):
    return nb.n['Principled BSDF']


# ------------------------------------------------------------------ materials
def M_plaster():
    m = new_mat("plaster")
    nb = NB(m.node_tree)
    p = bsdf(nb)
    oi = nb.node('ShaderNodeObjectInfo')
    tc = nb.node('ShaderNodeTexCoord')
    nz = nb.node('ShaderNodeTexNoise', Scale=1.2, Detail=6.0, Roughness=0.6)
    nb.link(tc.outputs['Object'], nz.inputs['Vector'])
    dirt = nb.maprange(nz.outputs['Fac'], 0.35, 0.75, 0.78, 1.0)
    col = nb.mix(dirt, (0, 0, 0, 1), oi.outputs['Color'], blend='MULTIPLY')
    # multiply node: result = A*(1-f) + A*B*f ; simpler: use math via mix multiply with fac
    mm = nb.n.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'
    mm.inputs[0].default_value = 1.0
    nb.link(oi.outputs['Color'], mm.inputs[6])
    nb.link(nb.ramp(nz.outputs['Fac'], [(0.3, (0.72, 0.70, 0.68)), (0.7, (1, 1, 1))]), mm.inputs[7])
    nb.link(mm.outputs[2], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.88
    bump = nb.node('ShaderNodeBump', Strength=0.15, Distance=0.02)
    nz2 = nb.node('ShaderNodeTexNoise', Scale=14.0, Detail=8.0)
    nb.link(tc.outputs['Object'], nz2.inputs['Vector'])
    nb.link(nz2.outputs['Fac'], bump.inputs['Height'])
    nb.link(bump.outputs['Normal'], p.inputs['Normal'])
    return m


def M_cobble(scale=4.5, c1=(0.16, 0.15, 0.14), c2=(0.36, 0.33, 0.30)):
    m = new_mat("cobble")
    nb = NB(m.node_tree)
    p = bsdf(nb)
    tc = nb.node('ShaderNodeTexCoord')
    v = nb.node('ShaderNodeTexVoronoi', Scale=scale, _feature='DISTANCE_TO_EDGE')
    v2 = nb.node('ShaderNodeTexVoronoi', Scale=scale)
    nb.link(tc.outputs['Object'], v.inputs['Vector'])
    nb.link(tc.outputs['Object'], v2.inputs['Vector'])
    stone = nb.ramp(v2.outputs['Color'], [(0.0, c1), (1.0, c2)])
    edge = nb.maprange(v.outputs['Distance'], 0.02, 0.09)
    col = nb.mix(edge, (0.05, 0.05, 0.05, 1), stone)
    nb.link(col, p.inputs['Base Color'])
    rough = nb.maprange(v.outputs['Distance'], 0.02, 0.09, 0.95, 0.55)
    nb.link(rough, p.inputs['Roughness'])
    bump = nb.node('ShaderNodeBump', Strength=0.6, Distance=0.05)
    hb = nb.maprange(v.outputs['Distance'], 0.0, 0.18)
    nb.link(hb, bump.inputs['Height'])
    nb.link(bump.outputs['Normal'], p.inputs['Normal'])
    return m


def M_stone():
    m = M_cobble(scale=0.9, c1=(0.22, 0.21, 0.2), c2=(0.42, 0.40, 0.37))
    m.name = "stone"
    return m


def M_roof():
    m = new_mat("roof")
    nb = NB(m.node_tree)
    p = bsdf(nb)
    tc = nb.node('ShaderNodeTexCoord')
    oi = nb.node('ShaderNodeObjectInfo')
    w = nb.node('ShaderNodeTexWave', Scale=1.6, Distortion=0.4, Detail=1.0, _wave_type='BANDS', _bands_direction='Z', _wave_profile='SAW')
    nb.link(tc.outputs['Object'], w.inputs['Vector'])
    vor = nb.node('ShaderNodeTexVoronoi', Scale=2.5)
    nb.link(tc.outputs['Object'], vor.inputs['Vector'])
    base = nb.ramp(oi.outputs['Random'], [(0.0, (0.42, 0.13, 0.07)), (0.55, (0.55, 0.22, 0.10)), (0.56, (0.17, 0.20, 0.25)), (1.0, (0.12, 0.14, 0.18))], 'CONSTANT')
    var = nb.maprange(vor.outputs['Distance'], 0.0, 1.0, 0.75, 1.1)
    shade = nb.maprange(w.outputs['Fac'], 0.0, 1.0, 0.55, 1.0)
    f = nb.math('MULTIPLY', var, shade)
    mm = nb.n.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs[0].default_value = 1.0
    nb.link(base, mm.inputs[6])
    cr = nb.n.new('ShaderNodeCombineColor')
    for i in range(3):
        nb.link(f, cr.inputs[i])
    nb.link(cr.outputs[0], mm.inputs[7])
    nb.link(mm.outputs[2], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.7
    bump = nb.node('ShaderNodeBump', Strength=0.5, Distance=0.05)
    nb.link(w.outputs['Fac'], bump.inputs['Height'])
    nb.link(bump.outputs['Normal'], p.inputs['Normal'])
    return m


def M_wood(name="wood", c1=(0.20, 0.11, 0.06), c2=(0.36, 0.22, 0.12), scale=3.0, axis='X'):
    m = new_mat(name)
    nb = NB(m.node_tree)
    p = bsdf(nb)
    tc = nb.node('ShaderNodeTexCoord')
    w = nb.node('ShaderNodeTexWave', Scale=scale, Distortion=3.0, Detail=3.0, _wave_type='BANDS', _bands_direction=axis)
    nb.link(tc.outputs['Object'], w.inputs['Vector'])
    nz = nb.node('ShaderNodeTexNoise', Scale=0.8, Detail=2.0)
    nb.link(tc.outputs['Object'], nz.inputs['Vector'])
    f = nb.math('MULTIPLY', w.outputs['Fac'], nz.outputs['Fac'])
    col = nb.ramp(f, [(0.0, c1), (0.6, c2)])
    nb.link(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.62
    bump = nb.node('ShaderNodeBump', Strength=0.25, Distance=0.02)
    nb.link(w.outputs['Fac'], bump.inputs['Height'])
    nb.link(bump.outputs['Normal'], p.inputs['Normal'])
    return m


def M_painted(name, palette, rough=0.45):
    """colour picked per object from a palette"""
    m = new_mat(name)
    nb = NB(m.node_tree)
    p = bsdf(nb)
    oi = nb.node('ShaderNodeObjectInfo')
    stops = []
    n = len(palette)
    for i, c in enumerate(palette):
        stops.append((i / n, c))
    col = nb.ramp(oi.outputs['Random'], stops, 'CONSTANT')
    nb.link(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough
    return m


def M_window():
    """dark glass; warm emission when lit (per window random * GP.win)"""
    m = new_mat("window")
    nb = NB(m.node_tree)
    p = bsdf(nb)
    p.inputs['Base Color'].default_value = (0.02, 0.025, 0.03, 1)
    p.inputs['Roughness'].default_value = 0.08
    tc = nb.node('ShaderNodeTexCoord')
    oi = nb.node('ShaderNodeObjectInfo')
    cell = nb.vmath('SCALE', tc.outputs['Object'], scale=0.7)
    cell = nb.vmath('FLOOR', cell)
    cell = nb.vmath('ADD', cell, nb.vmath('SCALE', (1, 1, 1), scale=oi.outputs['Random']))
    wn = nb.node('ShaderNodeTexWhiteNoise', _noise_dimensions='3D')
    nb.link(cell, wn.inputs['Vector'])
    on = nb.math('GREATER_THAN', wn.outputs['Value'], 0.3)
    g = gp_node(nb)
    lit = nb.math('MULTIPLY', on, g.outputs['win'])
    # warm interior with a little vertical gradient (curtain feel)
    grad = nb.node('ShaderNodeTexNoise', Scale=3.0)
    nb.link(tc.outputs['Object'], grad.inputs['Vector'])
    col = nb.ramp(grad.outputs['Fac'], [(0.3, (1.0, 0.45, 0.14)), (0.7, (1.0, 0.68, 0.35))])
    nb.link(col, p.inputs['Emission Color'])
    nb.link(nb.math('MULTIPLY', lit, 4.0), p.inputs['Emission Strength'])
    return m


def M_lantern_glow():
    m = new_mat("lantern_glow")
    nb = NB(m.node_tree)
    p = bsdf(nb)
    p.inputs['Base Color'].default_value = (0.3, 0.25, 0.2, 1)
    p.inputs['Emission Color'].default_value = (1.0, 0.5, 0.16, 1)
    g = gp_node(nb)
    nb.link(nb.math('MULTIPLY', g.outputs['lant'], 25.0), p.inputs['Emission Strength'])
    return m


def M_grass():
    m = new_mat("grass")
    nb = NB(m.node_tree)
    p = bsdf(nb)
    tc = nb.node('ShaderNodeTexCoord')
    nz = nb.node('ShaderNodeTexNoise', Scale=0.03, Detail=6.0)
    nb.link(tc.outputs['Object'], nz.inputs['Vector'])
    col = nb.ramp(nz.outputs['Fac'], [(0.35, (0.07, 0.11, 0.035)), (0.5, (0.12, 0.17, 0.05)), (0.65, (0.20, 0.18, 0.10))])
    nb.link(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.95
    return m


def M_rock():
    m = new_mat("rock")
    nb = NB(m.node_tree)
    p = bsdf(nb)
    tc = nb.node('ShaderNodeTexCoord')
    nz = nb.node('ShaderNodeTexNoise', Scale=0.2, Detail=8.0)
    nb.link(tc.outputs['Object'], nz.inputs['Vector'])
    col = nb.ramp(nz.outputs['Fac'], [(0.3, (0.12, 0.11, 0.10)), (0.7, (0.30, 0.27, 0.24))])
    nb.link(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.9
    return m


def M_sea():
    m = new_mat("sea")
    nb = NB(m.node_tree)
    p = bsdf(nb)
    p.inputs['Base Color'].default_value = (0.006, 0.03, 0.045, 1)
    p.inputs['Roughness'].default_value = 0.05
    p.inputs['Specular IOR Level'].default_value = 0.6
    tc = nb.node('ShaderNodeTexCoord')
    g = gp_node(nb)
    v = nb.vmath('MULTIPLY', tc.outputs['Object'], (0.25, 0.6, 1.0))
    n1 = nb.node('ShaderNodeTexNoise', Scale=0.9, Detail=6.0, Roughness=0.55, _noise_dimensions='4D')
    nb.link(v, n1.inputs['Vector'])
    nb.link(nb.math('MULTIPLY', g.outputs['time'], 0.35), n1.inputs['W'])
    n2 = nb.node('ShaderNodeTexWave', Scale=0.05, Distortion=8.0, Detail=4.0, _wave_type='BANDS', _bands_direction='Y')
    nb.link(tc.outputs['Object'], n2.inputs['Vector'])
    nb.link(nb.math('MULTIPLY', g.outputs['time'], 1.5), n2.inputs['Phase Offset'])
    h = nb.math('ADD', n1.outputs['Fac'], nb.math('MULTIPLY', n2.outputs['Fac'], 0.5))
    bump = nb.node('ShaderNodeBump', Strength=0.35, Distance=0.3)
    nb.link(h, bump.inputs['Height'])
    nb.link(bump.outputs['Normal'], p.inputs['Normal'])
    return m


def M_iron():
    return mat_basic("iron", (0.03, 0.03, 0.032), rough=0.45, metal=0.85)


def M_trim():
    return mat_basic("trim", (0.80, 0.77, 0.70), rough=0.6)


def M_white_glossy():
    return mat_basic("whitegloss", (0.85, 0.85, 0.83), rough=0.3)


# ------------------------------------------------------------------ fog volume
def fog_density(nb, pre, pos, sep, timesock, nsafe=0):
    """density socket of one fog layer. Value nodes named pre+param:
       dens, front (fog where y < front), top (layer height), soft (edge), nscale (noise freq),
       safe (0..1 bubbles around points pre+'s%d'+xyz)."""
    vals = {}
    for nm, dv in (('dens', 0.0), ('front', -1000.0), ('top', 20.0), ('safe', 0.0), ('soft', 6.0), ('nscale', 0.05), ('base', 0.0)):
        vn = nb.node('ShaderNodeValue')
        vn.name = pre + nm
        vn.outputs[0].default_value = dv
        vals[nm] = vn.outputs[0]
    drift = nb.vmath('ADD', pos, nb.vmath('SCALE', (0.0, 1.0, 0.15), scale=nb.math('MULTIPLY', timesock, 1.8)))
    sv = nb.vmath('SCALE', drift, scale=vals['nscale'])
    nz = nb.node('ShaderNodeTexNoise', Detail=5.0, Roughness=0.6, Distortion=0.4, _noise_dimensions='4D')
    nz.inputs['Scale'].default_value = 1.0
    nb.link(sv, nz.inputs['Vector'])
    nb.link(nb.math('MULTIPLY', timesock, 0.12), nz.inputs['W'])
    n = nz.outputs['Fac']
    zrel = nb.math('SUBTRACT', sep.outputs['Z'], vals['base'])
    zw = nb.math('ADD', zrel, nb.math('MULTIPLY', nb.math('SUBTRACT', n, 0.5), nb.math('MULTIPLY', vals['top'], 1.1)))
    mr = nb.n.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.clamp = True
    nb.link(zw, mr.inputs[0])
    nb.link(nb.math('MULTIPLY', vals['top'], 0.62), mr.inputs[1])
    nb.link(vals['top'], mr.inputs[2])
    mr.inputs[3].default_value = 1.0
    mr.inputs[4].default_value = 0.0
    hmask = mr.outputs[0]
    yw = nb.math('ADD', sep.outputs['Y'], nb.math('MULTIPLY', nb.math('SUBTRACT', n, 0.5), nb.math('MULTIPLY', vals['soft'], 2.5)))
    mf = nb.n.new('ShaderNodeMapRange'); mf.interpolation_type = 'SMOOTHSTEP'; mf.clamp = True
    nb.link(yw, mf.inputs[0])
    nb.link(nb.math('SUBTRACT', vals['front'], vals['soft']), mf.inputs[1])
    nb.link(vals['front'], mf.inputs[2])
    mf.inputs[3].default_value = 1.0
    mf.inputs[4].default_value = 0.0
    dens = nb.math('MULTIPLY', hmask, mf.outputs[0])
    dens = nb.math('MULTIPLY', dens, nb.maprange(n, 0.3, 0.7, 0.25, 1.4))
    if nsafe:
        safe_total = None
        for i in range(nsafe):
            cx = nb.n.new('ShaderNodeCombineXYZ')
            for j, ax in enumerate('xyz'):
                vn = nb.node('ShaderNodeValue')
                vn.name = pre + "s%d%s" % (i, ax)
                vn.outputs[0].default_value = -1000.0 if ax == 'z' else 0.0
                nb.link(vn.outputs[0], cx.inputs[j])
            rel = nb.vmath('SUBTRACT', pos, cx.outputs[0])
            d = nb.vmath('LENGTH', nb.vmath('MULTIPLY', rel, (1.0, 1.0, 0.7)))
            d = nb.math('ADD', d, nb.math('MULTIPLY', nb.math('SUBTRACT', n, 0.5), 2.2))
            ms = nb.n.new('ShaderNodeMapRange'); ms.interpolation_type = 'SMOOTHSTEP'; ms.clamp = True
            nb.link(d, ms.inputs[0])
            ms.inputs[1].default_value = 2.2
            ms.inputs[2].default_value = 3.6
            ms.inputs[3].default_value = 0.0
            ms.inputs[4].default_value = 1.0
            safe_total = ms.outputs[0] if safe_total is None else nb.math('MULTIPLY', safe_total, ms.outputs[0])
        dens = nb.math('MULTIPLY', dens, nb.mix(vals['safe'], 1.0, safe_total, typ='FLOAT'))
    return nb.math('MULTIPLY', dens, vals['dens'])


def M_volume(name, layers, haze_range=None, color=(0.8, 0.84, 0.92), aniso=0.35):
    """one volume material = haze (value node 'haze', falls off with height) + fog layers [(prefix, nsafe)]"""
    m = new_mat(name)
    nt = m.node_tree
    nt.nodes.clear()
    nb = NB(nt)
    out = nb.node('ShaderNodeOutputMaterial')
    vol = nb.node('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (*color, 1)
    vol.inputs['Anisotropy'].default_value = aniso
    nb.link(vol.outputs[0], out.inputs['Volume'])
    g = gp_node(nb)
    geo = nb.node('ShaderNodeNewGeometry')
    pos = geo.outputs['Position']
    sep = nb.node('ShaderNodeSeparateXYZ')
    nb.link(pos, sep.inputs[0])
    hz = nb.node('ShaderNodeValue')
    hz.name = "haze"
    hz.outputs[0].default_value = 0.0
    total = hz.outputs[0]
    if haze_range:
        total = nb.math('MULTIPLY', total, nb.maprange(sep.outputs['Z'], haze_range[0], haze_range[1], 1.0, 0.15))
    fog = None
    for pre, nsafe in layers:
        fd = fog_density(nb, pre, pos, sep, g.outputs['time'], nsafe)
        fog = fd if fog is None else nb.math('ADD', fog, fd)
    if fog is not None:
        total = nb.math('ADD', total, fog)
        gl = nb.node('ShaderNodeValue')
        gl.name = "glow"
        gl.outputs[0].default_value = 0.0
        vol.inputs['Emission Color'].default_value = (0.52, 0.6, 0.78, 1)
        nb.link(nb.math('MULTIPLY', fog, gl.outputs[0]), vol.inputs['Emission Strength'])
    nb.link(total, vol.inputs['Density'])
    return m
