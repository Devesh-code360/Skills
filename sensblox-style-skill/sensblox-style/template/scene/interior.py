"""Inside the house (entry hall with the front door) and the sister's bedroom.
   Hall local frame: door wall at y=0 (outside is y<0), room y in [0,7], x in [-3,3], +x is the left side when
   looking at the door from inside."""
import bpy, math, random
from mathutils import Vector, Matrix, Euler
from lib import *
import mats as MT
from mats import NB

IX = Vector((4000.0, 0.0, 0.0))
BX = Vector((4000.0, 40.0, 0.0))

RW, RD, RH = 3.0, 7.0, 3.0      # half-width, depth, height
DOOR_W, DOOR_H = 1.1, 2.15
WIN_X0, WIN_X1, WIN_Z0, WIN_Z1 = -2.45, -1.35, 0.95, 2.3


def M_wallpaper(name, c1, c2, stripes=14.0):
    m = new_mat(name)
    nb = NB(m.node_tree)
    p = nb.n['Principled BSDF']
    tc = nb.node('ShaderNodeTexCoord')
    w = nb.node('ShaderNodeTexWave', Scale=stripes, Distortion=0.0, _wave_type='BANDS', _bands_direction='X', _wave_profile='SIN')
    sep = nb.node('ShaderNodeSeparateXYZ')
    nb.link(tc.outputs['Object'], sep.inputs[0])
    u = nb.math('ADD', sep.outputs['X'], sep.outputs['Y'])
    cx = nb.n.new('ShaderNodeCombineXYZ')
    nb.link(u, cx.inputs[0])
    nb.link(cx.outputs[0], w.inputs['Vector'])
    col = nb.ramp(w.outputs['Fac'], [(0.45, c1), (0.55, c2)])
    nz = nb.node('ShaderNodeTexNoise', Scale=3.0, Detail=4.0)
    nb.link(tc.outputs['Object'], nz.inputs['Vector'])
    dirt = nb.maprange(nz.outputs['Fac'], 0.3, 0.7, 0.85, 1.0)
    cc = nb.n.new('ShaderNodeCombineColor')
    for i in range(3):
        nb.link(dirt, cc.inputs[i])
    col = nb.mix(1.0, col, cc.outputs[0], blend='MULTIPLY')
    nb.link(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.85
    return m


def M_rug():
    m = new_mat("rug")
    nb = NB(m.node_tree)
    p = nb.n['Principled BSDF']
    tc = nb.node('ShaderNodeTexCoord')
    sep = nb.node('ShaderNodeSeparateXYZ')
    nb.link(tc.outputs['Generated'], sep.inputs[0])
    ax = nb.math('ABSOLUTE', nb.math('SUBTRACT', sep.outputs['X'], 0.5))
    ay = nb.math('ABSOLUTE', nb.math('SUBTRACT', sep.outputs['Y'], 0.5))
    d = nb.math('MAXIMUM', ax, ay)
    band = nb.math('FRACT', nb.math('MULTIPLY', d, 7.0))
    col = nb.ramp(band, [(0.0, (0.35, 0.05, 0.05)), (0.5, (0.55, 0.32, 0.12)), (0.75, (0.12, 0.10, 0.22))], 'CONSTANT')
    nb.link(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.95
    return m


def M_backdrop(name):
    """emissive outside view (fog/sky) keyed via value nodes 'r','g','b','str'"""
    m = new_mat(name)
    nt = m.node_tree
    nt.nodes.clear()
    nb = NB(nt)
    out = nb.node('ShaderNodeOutputMaterial')
    em = nb.node('ShaderNodeEmission')
    tc = nb.node('ShaderNodeTexCoord')
    g = MT.gp_node(nb)
    v = nb.vmath('ADD', tc.outputs['Object'], nb.vmath('SCALE', (0.6, 0.0, 0.1), scale=g.outputs['time']))
    nz = nb.node('ShaderNodeTexNoise', Scale=0.9, Detail=5.0)
    nb.link(v, nz.inputs['Vector'])
    sep = nb.node('ShaderNodeSeparateXYZ')
    nb.link(tc.outputs['Object'], sep.inputs[0])
    vals = {}
    for nm, dv in (('r', 0.1), ('g', 0.14), ('b', 0.22), ('str', 1.0), ('r2', 0.03), ('g2', 0.05), ('b2', 0.1)):
        vn = nb.node('ShaderNodeValue')
        vn.name = nm
        vn.outputs[0].default_value = dv
        vals[nm] = vn.outputs[0]
    c1 = nb.n.new('ShaderNodeCombineColor')
    c2 = nb.n.new('ShaderNodeCombineColor')
    for i, k in enumerate('rgb'):
        nb.link(vals[k], c1.inputs[i])
        nb.link(vals[k + '2'], c2.inputs[i])
    # vertical gradient (horizon brighter) + fog noise
    gz = nb.maprange(sep.outputs['Z'], -1.0, 2.5)
    f = nb.math('MULTIPLY', nb.math('ADD', nb.math('MULTIPLY', nz.outputs['Fac'], 0.8), 0.6), nb.math('SUBTRACT', 1.0, nb.math('MULTIPLY', gz, 0.6)))
    col = nb.mix(gz, c1.outputs[0], c2.outputs[0])
    col = nb.mix(1.0, col, nb.ramp(f, [(0.0, (0.3, 0.3, 0.3)), (1.0, (1.3, 1.3, 1.3))]), blend='MULTIPLY')
    nb.link(col, em.inputs[0])
    nb.link(vals['str'], em.inputs[1])
    nb.link(em.outputs[0], out.inputs[0])
    return m


class Interior:
    def __init__(self, coll):
        self.coll = coll
        m = self.m = {}
        m['floor'] = MT.M_wood("floorboards", (0.13, 0.07, 0.035), (0.30, 0.17, 0.08), 4.0, 'X')
        m['wainscot'] = MT.M_wood("wainscot", (0.16, 0.09, 0.05), (0.28, 0.16, 0.09), 1.5, 'Z')
        m['paper'] = M_wallpaper("wallpaper", (0.20, 0.30, 0.33), (0.26, 0.37, 0.40))
        m['paper2'] = M_wallpaper("wallpaper_pink", (0.62, 0.42, 0.48), (0.70, 0.52, 0.56), 18.0)
        m['ceiling'] = mat_basic("ceiling", (0.75, 0.74, 0.70), rough=0.9)
        m['trim'] = mat_basic("trim_in", (0.78, 0.75, 0.68), rough=0.5)
        m['door'] = MT.M_wood("door_wood", (0.18, 0.08, 0.035), (0.34, 0.16, 0.07), 2.0, 'Z')
        m['brass'] = mat_basic("brass", (0.75, 0.55, 0.22), rough=0.3, metal=1.0)
        m['rug'] = M_rug()
        m['dark'] = mat_basic("darkwood", (0.07, 0.04, 0.025), rough=0.5)
        m['backdrop'] = M_backdrop("outside_view")
        m['glass'] = mat_basic("glass", (0.6, 0.7, 0.8), rough=0.05)
        g = m['glass']
        g.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.12
        g.surface_render_method = 'BLENDED'
        m['frame'] = mat_basic("frame", (0.85, 0.83, 0.78), rough=0.45)
        m['picture'] = MT.M_painted("pictures", [(0.25, 0.35, 0.5), (0.6, 0.45, 0.2), (0.3, 0.45, 0.3)], 0.6)
        m['gapglow'] = mat_emit("gapglow", (0.6, 0.7, 0.9), 3.0)
        m['iron'] = bpy.data.materials.get("iron") or MT.M_iron()
        m['fabric'] = mat_basic("coat", (0.45, 0.12, 0.08), rough=0.9)
        m['plant'] = mat_basic("plant", (0.08, 0.2, 0.06), rough=0.8)
        m['pot'] = mat_basic("pot", (0.55, 0.25, 0.12), rough=0.7)

    def build_hall(self):
        m = self.m
        mb = MB()
        O = IX
        # floor / ceiling
        mb.box(O + Vector((0, RD / 2, -0.05)), (2 * RW + 0.4, RD + 0.4, 0.1), m['floor'])
        mb.box(O + Vector((0, RD / 2, RH + 0.05)), (2 * RW + 0.4, RD + 0.4, 0.1), m['ceiling'])
        T = 0.2

        # walls: helper splitting into wainscot (z<1.0) + paper
        def wall(c, s):
            c = Vector(c)
            s = Vector(s)
            z0 = c.z - s.z / 2
            z1 = c.z + s.z / 2
            if z0 < 1.0:
                zz1 = min(1.0, z1)
                mb.box(O + Vector((c.x, c.y, (z0 + zz1) / 2)), (s.x, s.y, zz1 - z0), m['wainscot'])
            if z1 > 1.0:
                zz0 = max(1.0, z0)
                mb.box(O + Vector((c.x, c.y, (zz0 + z1) / 2)), (s.x, s.y, z1 - zz0), m['paper'])

        # back wall, side walls
        wall((0, RD + T / 2, RH / 2), (2 * RW, T, RH))
        wall((RW + T / 2, RD / 2, RH / 2), (T, RD, RH))
        wall((-RW - T / 2, RD / 2, RH / 2), (T, RD, RH))
        # door wall (y in [-T, 0]) with door + window holes
        dx = DOOR_W / 2
        wall(((RW + dx) / 2, -T / 2, RH / 2), (RW - dx, T, RH))              # left of door (x>0)
        wall((0, -T / 2, (DOOR_H + RH) / 2), (DOOR_W, T, RH - DOOR_H))      # above door
        # right of door (x<0) has the window
        wall(((-dx + WIN_X1) / 2, -T / 2, RH / 2), (WIN_X1 + dx if False else (-dx - WIN_X1), T, RH))
        wall(((WIN_X0 - RW) / 2, -T / 2, RH / 2), (WIN_X0 + RW, T, RH))
        wx = (WIN_X0 + WIN_X1) / 2
        ww = WIN_X1 - WIN_X0
        wall((wx, -T / 2, WIN_Z0 / 2), (ww, T, WIN_Z0))
        wall((wx, -T / 2, (WIN_Z1 + RH) / 2), (ww, T, RH - WIN_Z1))
        # chair rail + baseboards
        for (c, s) in (((0, RD - 0.02, 1.0), (2 * RW, 0.06, 0.06)), ((RW - 0.02, RD / 2, 1.0), (0.06, RD, 0.06)),
                       ((-RW + 0.02, RD / 2, 1.0), (0.06, RD, 0.06)),
                       ((0, RD - 0.02, 0.08), (2 * RW, 0.04, 0.16)), ((RW - 0.02, RD / 2, 0.08), (0.04, RD, 0.16)),
                       ((-RW + 0.02, RD / 2, 0.08), (0.04, RD, 0.16)),
                       (((RW + dx) / 2, 0.02, 0.08), (RW - dx, 0.04, 0.16)), (((-RW - dx) / 2, 0.02, 0.08), (RW - dx, 0.04, 0.16)),
                       (((RW + dx) / 2, 0.02, 1.0), (RW - dx, 0.05, 0.06)), (((-dx + WIN_X1) / 2, 0.02, 1.0), (-dx - WIN_X1, 0.05, 0.06)),
                       (((WIN_X0 - RW) / 2, 0.02, 1.0), (WIN_X0 + RW, 0.05, 0.06)),
                       ((0, RD / 2, RH - 0.06), (2 * RW, RD, 0.12))):
            mb.box(O + Vector(c), s, m['trim'])
        # door frame (casing)
        for sx in (-1, 1):
            mb.box(O + Vector((sx * (dx + 0.06), 0.03, DOOR_H / 2)), (0.12, 0.06, DOOR_H + 0.05), m['trim'])
        mb.box(O + Vector((0, 0.03, DOOR_H + 0.06)), (DOOR_W + 0.36, 0.06, 0.14), m['trim'])
        # window casing, sill, mullions, glass
        for sx in (WIN_X0 - 0.05, WIN_X1 + 0.05):
            mb.box(O + Vector((sx, 0.03, (WIN_Z0 + WIN_Z1) / 2)), (0.1, 0.06, WIN_Z1 - WIN_Z0 + 0.1), m['trim'])
        mb.box(O + Vector((wx, 0.06, WIN_Z0 - 0.03)), (ww + 0.3, 0.14, 0.06), m['trim'])
        mb.box(O + Vector((wx, 0.03, WIN_Z1 + 0.05)), (ww + 0.2, 0.06, 0.1), m['trim'])
        mb.box(O + Vector((wx, -0.1, (WIN_Z0 + WIN_Z1) / 2)), (0.05, 0.05, WIN_Z1 - WIN_Z0), m['frame'])
        for z in (WIN_Z0 + (WIN_Z1 - WIN_Z0) / 3, WIN_Z0 + 2 * (WIN_Z1 - WIN_Z0) / 3):
            mb.box(O + Vector((wx, -0.1, z)), (ww, 0.05, 0.05), m['frame'])
        # curtains (simple folded boxes)
        cz = (WIN_Z0 - 0.3 + RH - 0.25) / 2
        ch = RH - 0.25 - WIN_Z0 + 0.3
        for k in range(6):
            for xx in (WIN_X1 + 0.12 + k * 0.07, WIN_X0 - 0.12 - k * 0.07):
                mb.box(O + Vector((xx, 0.12 + 0.03 * (k % 2), cz)), (0.08, 0.06, ch), m['fabric'])
        mb.box(O + Vector((wx, 0.14, RH - 0.25)), (ww + 1.2, 0.03, 0.03), m['brass'])
        # stairs on the left wall (x>0) going up towards +y
        n = 11
        for i in range(n):
            y = 2.4 + i * 0.36
            z = (i + 1) * (RH / (n + 0.5))
            mb.box(O + Vector((RW - 0.55, y + 0.18, z / 2)), (1.1, 0.36, z), m['dark'] if i % 2 else m['dark'])
            mb.box(O + Vector((RW - 0.55, y + 0.18, z + 0.02)), (1.16, 0.40, 0.04), m['door'])
            mb.box(O + Vector((RW - 1.15, y + 0.18, z + 0.45)), (0.04, 0.04, 0.9), m['trim'])
        mb.box(O + Vector((RW - 1.15, 2.4, 0.55)), (0.12, 0.12, 1.1), m['dark'])
        L = math.hypot(n * 0.36, RH)
        ang = math.atan2(RH / (n + 0.5) * n, n * 0.36)
        mb.box(O + Vector((RW - 1.15, 2.4 + n * 0.18, 0.95 + RH / 2 * 0.95)), (0.07, L, 0.07), m['dark'], rx=ang)
        # rug
        rug = plane("rug", self.coll, 1.6, 2.6, O + Vector((0.0, 2.6, 0.006)), m['rug'])
        # console table + lamp + picture on the right wall (x<0)
        mb.box(O + Vector((-RW + 0.25, 2.2, 0.8)), (0.45, 1.2, 0.05), m['dark'])
        for yy in (1.7, 2.7):
            for xx in (-RW + 0.08, -RW + 0.42):
                mb.box(O + Vector((xx, yy, 0.4)), (0.05, 0.05, 0.8), m['dark'])
        mb.cyl(O + Vector((-RW + 0.25, 2.4, 0.95)), 0.08, 0.25, m['pot'], seg=12)
        mb.sphere(O + Vector((-RW + 0.25, 2.4, 1.2)), 0.18, m['plant'], seg=8, ring=6)
        mb.box(O + Vector((-RW + 0.03, 2.2, 1.7)), (0.04, 0.8, 0.6), m['brass'])
        mb.box(O + Vector((-RW + 0.05, 2.2, 1.7)), (0.04, 0.7, 0.5), m['picture'])
        # pictures on the back wall
        for i, x in enumerate((-1.2, 0.4)):
            mb.box(O + Vector((x, RD - 0.03, 1.75)), (0.6, 0.04, 0.45), m['brass'])
            mb.box(O + Vector((x, RD - 0.05, 1.75)), (0.5, 0.04, 0.35), m['picture'])
        # coat rack left of the door
        mb.cyl(O + Vector((1.25, 0.35, 0.9)), 0.03, 1.8, m['dark'], seg=8)
        mb.cyl(O + Vector((1.25, 0.35, 0.02)), 0.22, 0.04, m['dark'], seg=12)
        mb.box(O + Vector((1.25, 0.35, 1.35)), (0.32, 0.22, 0.6), m['fabric'])
        mb.sphere(O + Vector((1.25, 0.35, 1.82)), 0.13, m['door'], seg=8, ring=6, sz=0.6)
        # ceiling lamp (off)
        mb.cyl(O + Vector((0, 3.0, RH - 0.05)), 0.22, 0.08, m['brass'], seg=16)
        mb.cyl(O + Vector((0, 3.0, RH - 0.12)), 0.18, 0.08, m['trim'], seg=16)
        hall = mb.build("hall", self.coll)
        # door (hinged at x=+dx, inside edge)
        dmb = MB()
        dw = DOOR_W - 0.04
        dmb.box((-dw / 2, -0.06, DOOR_H / 2 + 0.015), (dw, 0.06, DOOR_H - 0.03), m['door'])
        for zc, hh in ((0.55, 0.65), (1.5, 0.85)):
            for sx in (-1, 1):
                dmb.box((-dw / 2 + sx * 0.22, -0.025, zc), (0.34, 0.03, hh), m['door'])
        dmb.cyl((-dw + 0.1, 0.0, 1.0), 0.035, 0.08, m['brass'], seg=10, rx=math.pi / 2)
        dmb.sphere((-dw + 0.1, 0.05, 1.0), 0.045, m['brass'])
        dmb.box((-dw + 0.1, -0.03, 1.0), (0.07, 0.02, 0.2), m['brass'])
        for z in (0.3, 1.9):
            dmb.box((-0.02, -0.02, z), (0.03, 0.03, 0.12), m['brass'])
        door = dmb.build("door", self.coll)
        door.location = O + Vector((dx - 0.02, 0.0, 0.0))
        self.door = door
        # light glow seen under the door + outside view
        plane("gap_glow", self.coll, DOOR_W, 0.5, O + Vector((0, -0.45, 0.002)), m['gapglow'])
        bd = plane("outside_view", self.coll, 9.0, 5.0, O + Vector((-0.5, -2.2, 1.5)), m['backdrop'], rot=(math.pi / 2, 0, 0))
        plane("porch_out", self.coll, 3.0, 2.0, O + Vector((0, -1.2, -0.01)), self.m['floor'])
        self.hall = hall
        return self

    def build_bedroom(self, feet_y=0.97):
        m = self.m
        mb = MB()
        O = BX
        W, D, H = 2.2, 2.4, 2.7
        mb.box(O + Vector((0, 0, -0.05)), (2 * W + 0.4, 2 * D + 0.4, 0.1), m['floor'])
        mb.box(O + Vector((0, 0, H + 0.05)), (2 * W + 0.4, 2 * D + 0.4, 0.1), m['ceiling'])
        for c, s in (((0, D + 0.1, H / 2), (2 * W, 0.2, H)), ((0, -D - 0.1, H / 2), (2 * W, 0.2, H)),
                     ((W + 0.1, 0, H / 2), (0.2, 2 * D, H))):
            mb.box(O + Vector(c), s, m['paper2'])
        # wall with window at x=-W
        wy0, wy1, wz0, wz1 = -0.3, 0.9, 1.0, 2.1
        for c, s in (((-W - 0.1, (-D + wy0) / 2, H / 2), (0.2, wy0 + D, H)), ((-W - 0.1, (wy1 + D) / 2, H / 2), (0.2, D - wy1, H)),
                     ((-W - 0.1, (wy0 + wy1) / 2, wz0 / 2), (0.2, wy1 - wy0, wz0)), ((-W - 0.1, (wy0 + wy1) / 2, (wz1 + H) / 2), (0.2, wy1 - wy0, H - wz1))):
            mb.box(O + Vector(c), s, m['paper2'])
        mb.box(O + Vector((-W + 0.05, (wy0 + wy1) / 2, wz0 - 0.03)), (0.16, wy1 - wy0 + 0.2, 0.06), m['trim'])
        mb.box(O + Vector((-W - 0.08, (wy0 + wy1) / 2, (wz0 + wz1) / 2)), (0.04, 0.04, wz1 - wz0), m['frame'])
        mb.box(O + Vector((-W - 0.08, (wy0 + wy1) / 2, (wz0 + wz1) / 2)), (0.04, wy1 - wy0, 0.04), m['frame'])
        for k in range(5):
            for y0 in (wy0 - 0.12 - k * 0.07, wy1 + 0.12 + k * 0.07):
                mb.box(O + Vector((-W + 0.1 + 0.03 * (k % 2), y0, (wz0 - 0.2 + H - 0.2) / 2)), (0.05, 0.08, H - wz0), m['fabric'])
        # baseboards
        mb.box(O + Vector((0, D - 0.02, 0.07)), (2 * W, 0.04, 0.14), m['trim'])
        mb.box(O + Vector((W - 0.02, 0, 0.07)), (0.04, 2 * D, 0.14), m['trim'])
        # bed: head at +y, against the back wall, centred x=0.4
        bx, by0, by1 = 0.5, -0.6, D - 0.05
        self.bed_x = bx
        mb.box(O + Vector((bx, (by0 + by1) / 2, 0.22)), (1.15, by1 - by0, 0.24), m['door'])        # frame
        mb.box(O + Vector((bx, by1 - 0.04, 0.6)), (1.25, 0.08, 1.2), m['door'])                      # headboard
        mb.box(O + Vector((bx, by0 + 0.03, 0.4)), (1.25, 0.06, 0.62), m['door'])                     # footboard
        mb.box(O + Vector((bx, (by0 + by1) / 2, 0.42)), (1.05, by1 - by0 - 0.1, 0.18), m['trim'])     # mattress
        self.mattress_top = 0.51
        self.bed_y0, self.bed_y1 = by0, by1
        # pillow
        mb.sphere(O + Vector((bx, by1 - 0.32, 0.6)), 0.3, m['trim'], seg=12, ring=8, sz=0.35)
        # nightstand + lamp + teddy
        mb.box(O + Vector((bx + 0.95, by1 - 0.3, 0.3)), (0.5, 0.45, 0.6), m['dark'])
        mb.cyl(O + Vector((bx + 0.95, by1 - 0.3, 0.7)), 0.07, 0.2, m['brass'], seg=10)
        nl = mb
        mb.sphere(O + Vector((bx - 0.95, by1 - 0.4, 0.25)), 0.2, m['pot'], seg=10, ring=6)
        mb.sphere(O + Vector((bx - 0.95, by1 - 0.4, 0.55)), 0.15, m['pot'], seg=10, ring=6)
        for sx in (-1, 1):
            mb.sphere(O + Vector((bx - 0.95 + sx * 0.1, by1 - 0.4, 0.68)), 0.05, m['pot'], seg=6, ring=4)
        # rug
        mb.box(O + Vector((bx - 0.3, 0.0, 0.005)), (1.6, 1.2, 0.01), m['rug'])
        # pictures/stars on wall
        for i, y in enumerate((-1.2, 0.2)):
            mb.box(O + Vector((W - 0.03, y, 1.7)), (0.04, 0.5, 0.4), m['brass'])
            mb.box(O + Vector((W - 0.05, y, 1.7)), (0.04, 0.42, 0.32), m['picture'])
        room = mb.build("bedroom", self.coll)
        # nightlight glow
        lampshade = sphere("nightlamp", self.coll, 0.12, O + Vector((bx + 0.95, by1 - 0.3, 0.88)), mat_emit("nightlamp_mat", (1.0, 0.6, 0.3), 4.0))
        lampshade.scale = (1, 1, 0.8)
        # blanket: draped grid
        bm = bmesh.new()
        nx, ny = 28, 30
        x0, x1 = -0.62, 0.62
        y0b, y1b = by0 + 0.05, by1 - 0.5
        verts = []
        for j in range(ny + 1):
            row = []
            for i in range(nx + 1):
                x = x0 + (x1 - x0) * i / nx
                y = y0b + (y1b - y0b) * j / ny
                z = self.mattress_top + 0.02
                ax = abs(x)
                # drape over mattress edge
                if ax > 0.5:
                    z -= (ax - 0.5) * 2.4
                # body bump
                yy = (y - y0b) / (y1b - y0b)
                body = smooth(1 - clamp((ax - 0.27) / 0.2)) * (0.30 + 0.05 * smooth(clamp((yy - 0.6) / 0.3))) * smooth(clamp((y - feet_y + 0.1) / 0.3))
                z += body
                # folded top edge
                if j == ny:
                    z += 0.02
                row.append(bm.verts.new(O + Vector((bx + x, y, z))))
            verts.append(row)
        for j in range(ny):
            for i in range(nx):
                f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
                f.smooth = True
        qm = new_mat("quilt")
        nb = NB(qm.node_tree)
        p = nb.n['Principled BSDF']
        tc = nb.node('ShaderNodeTexCoord')
        ch = nb.node('ShaderNodeTexChecker', Scale=6.0)
        ch.inputs['Color1'].default_value = (0.55, 0.30, 0.55, 1)
        ch.inputs['Color2'].default_value = (0.70, 0.50, 0.70, 1)
        nb.link(tc.outputs['Generated'], ch.inputs['Vector'])
        nb.link(ch.outputs['Color'], p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = 0.9
        bl = mesh_obj("blanket", bm, self.coll, qm)
        sol = bl.modifiers.new("sol", 'SOLIDIFY')
        sol.thickness = 0.04
        sub = bl.modifiers.new("sub", 'SUBSURF')
        sub.levels = 1
        sub.render_levels = 1
        self.blanket = bl
        # outside view through the bedroom window
        plane("bed_outside", self.coll, 4.0, 3.0, O + Vector((-W - 1.0, 0.3, 1.6)), m['backdrop'], rot=(math.pi / 2, 0, -math.pi / 2))
        return self
