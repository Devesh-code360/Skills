"""Seaside town set: terrain, sea, quay, houses with porches, lanterns, pier, boats."""
import bpy, math, random
from mathutils import Vector, Matrix, Euler
from lib import *
import mats as MT

G = 2.0  # ground height (sea level is z=0)

STREET_YS = [0.0, 9.5, 19.0, 28.5, 38.0, 47.5, 57.0]
HERO_HOUSE = ('R', 38.0)          # right side of main street
HOUSE_X = 7.0                    # facade distance from street centre


def terrain_h(x, y):
    """ground height of the town / hills (above sea z=0)"""
    h = G
    if y > 62:
        h += (y - 62) * 0.22
    ax = abs(x)
    if ax > 150:
        h += (ax - 150) * 0.18
    return h


def shoreline(x):
    ax = abs(x)
    return -10.0 - max(0.0, ax - 170) * 0.55


class Town:
    def __init__(self, coll):
        self.coll = coll
        self.m = {}
        m = self.m
        m['plaster'] = MT.M_plaster()
        m['trim'] = MT.M_trim()
        m['roof'] = MT.M_roof()
        m['wood'] = MT.M_wood("deck", (0.16, 0.09, 0.05), (0.32, 0.19, 0.10), 2.5, 'X')
        m['woodv'] = MT.M_wood("post", (0.20, 0.12, 0.07), (0.36, 0.23, 0.13), 2.0, 'Z')
        m['door'] = MT.M_painted("doorpaint", [(0.08, 0.22, 0.14), (0.40, 0.06, 0.05), (0.06, 0.12, 0.30), (0.30, 0.18, 0.09), (0.05, 0.25, 0.28)])
        m['shutter'] = MT.M_painted("shutter", [(0.10, 0.30, 0.22), (0.12, 0.25, 0.45), (0.45, 0.30, 0.12), (0.30, 0.38, 0.40), (0.55, 0.18, 0.12)], 0.55)
        m['window'] = MT.M_window()
        m['glow'] = MT.M_lantern_glow()
        m['iron'] = MT.M_iron()
        m['cobble'] = MT.M_cobble()
        m['stone'] = MT.M_stone()
        m['grass'] = MT.M_grass()
        m['rock'] = MT.M_rock()
        m['sea'] = MT.M_sea()
        m['plinth'] = MT.M_cobble(scale=1.3, c1=(0.25, 0.24, 0.22), c2=(0.45, 0.43, 0.40))
        m['plinth'].name = "plinth"
        m['pave'] = MT.M_cobble(scale=1.0, c1=(0.30, 0.29, 0.27), c2=(0.45, 0.43, 0.40))
        m['pave'].name = "pavement"
        m['leaf'] = mat_basic("leaf", (0.06, 0.13, 0.04), rough=0.8)
        m['trunk'] = mat_basic("trunk", (0.12, 0.07, 0.04), rough=0.9)
        m['flower'] = MT.M_painted("flowers", [(0.7, 0.1, 0.12), (0.8, 0.6, 0.1), (0.75, 0.3, 0.5), (0.9, 0.9, 0.85)], 0.6)
        m['hull'] = MT.M_painted("hull", [(0.6, 0.08, 0.06), (0.1, 0.25, 0.5), (0.85, 0.85, 0.8), (0.1, 0.4, 0.3)], 0.4)
        self.house_meshes = []
        self.lantern_points = []   # (world hook point, house object)

    # --------------------------------------------------------------- house
    def house_mesh(self, name, W, D, H, porch=True, glow=True, floors=2, lantern_side=1):
        m = self.m
        mb = MB()
        # body + plinth + cornice
        mb.box((0, D / 2, H / 2), (W, D, H), m['plaster'])
        mb.box((0, D / 2, 0.25), (W + 0.12, D + 0.12, 0.5), m['plinth'])
        mb.box((0, D / 2, H + 0.08), (W + 0.3, D + 0.3, 0.16), m['trim'])
        # roof, ridge along X
        a = math.radians(30)
        half = D / 2 + 0.55
        L = half / math.cos(a)
        rise = half * math.tan(a)
        for s in (1, -1):
            cy = D / 2 - s * half / 2
            cz = H + 0.16 + rise / 2
            mb.box((0, cy, cz), (W + 0.7, L, 0.2), m['roof'], rx=s * a)
        # gable triangles
        gz = H + 0.16
        gr = (D / 2) * math.tan(a)
        for sx in (-1, 1):
            x0 = sx * W / 2
            pts = [(x0, 0, gz), (x0, D / 2, gz + gr - 0.05), (x0, D, gz)]
            bm = mb.bm
            v1 = [bm.verts.new(Vector(p)) for p in pts]
            v2 = [bm.verts.new(Vector((p[0] - sx * 0.2, p[1], p[2]))) for p in pts]
            fs = [bm.faces.new(v1), bm.faces.new(list(reversed(v2)))]
            for i in range(3):
                j = (i + 1) % 3
                fs.append(bm.faces.new([v1[i], v1[j], v2[j], v2[i]]))
            for f in fs:
                f.material_index = mb.mi(m['plaster'])
            bmesh.ops.recalc_face_normals(bm, faces=fs)
        # chimney
        mb.box((W * 0.28, D * 0.65, H + rise + 0.6), (0.7, 0.7, 2.0), m['plinth'])
        mb.box((W * 0.28, D * 0.65, H + rise + 1.65), (0.85, 0.85, 0.12), m['trim'])

        # windows
        def window(x, z, face='front', w=0.95, h=1.35):
            if face == 'front':
                y = 0.0
                mb.box((x, y - 0.03, z), (w, 0.06, h), m['window'])
                mb.box((x, y - 0.06, z - h / 2 - 0.06), (w + 0.25, 0.16, 0.1), m['trim'])   # sill
                mb.box((x, y - 0.04, z + h / 2 + 0.06), (w + 0.2, 0.1, 0.12), m['trim'])
                for sx in (-1, 1):
                    mb.box((x + sx * (w / 2 + 0.05), y - 0.04, z), (0.08, 0.1, h + 0.1), m['trim'])
                    mb.box((x + sx * (w / 2 + 0.33), y - 0.05, z), (0.42, 0.06, h), m['shutter'])
                mb.box((x, y - 0.055, z), (0.05, 0.04, h), m['trim'])
                mb.box((x, y - 0.055, z + 0.1), (w, 0.04, 0.05), m['trim'])
                # flower box
                mb.box((x, y - 0.2, z - h / 2 - 0.2), (w, 0.28, 0.22), m['woodv'])
                for k in range(4):
                    mb.sphere((x - w / 2 + 0.15 + k * (w - 0.3) / 3, y - 0.2, z - h / 2 - 0.05), 0.12, m['flower'], seg=6, ring=4)
            else:
                sx = 1 if face == 'right' else -1
                xx = sx * W / 2
                mb.box((xx + sx * 0.03, x, z), (0.06, w, h), m['window'])
                mb.box((xx + sx * 0.05, x, z - h / 2 - 0.06), (0.14, w + 0.2, 0.1), m['trim'])
                mb.box((xx + sx * 0.05, x, z + h / 2 + 0.06), (0.1, w + 0.2, 0.12), m['trim'])

        z1 = 1.75
        z2 = 4.4
        cols = [-W / 2 + 1.25, W / 2 - 1.25]
        for cx in cols:
            window(cx, z1)
        for cx in [-W / 2 + 1.25, 0.0, W / 2 - 1.25]:
            window(cx, z2)
        if floors >= 3:
            for cx in [-W / 2 + 1.25, 0.0, W / 2 - 1.25]:
                window(cx, z2 + 2.6)
        for side in ('left', 'right'):
            for y in (D * 0.3, D * 0.7):
                window(y, z2, side)
                window(y, z1, side)
            for y in (D * 0.3, D * 0.7):
                pass
        # back windows (seen from hills)
        # door + frame
        mb.box((0, -0.04, 0.35 + 1.1), (1.15, 0.1, 2.2), m['door'])
        mb.box((0, -0.07, 0.35 + 1.1 + 0.25), (0.7, 0.04, 0.5), m['door'])
        mb.box((0, -0.07, 0.35 + 0.65), (0.7, 0.04, 0.7), m['door'])
        mb.sphere((0.42, -0.12, 0.35 + 1.05), 0.045, m['iron'])
        mb.box((0, -0.06, 0.35 + 2.3), (1.45, 0.14, 0.18), m['trim'])
        for sx in (-1, 1):
            mb.box((sx * 0.66, -0.06, 0.35 + 1.15), (0.14, 0.14, 2.3), m['trim'])
        if porch:
            pd = 2.0
            mb.box((0, -pd / 2, 0.175), (4.2, pd, 0.35), m['wood'])
            mb.box((0, -pd - 0.22, 0.09), (1.5, 0.45, 0.18), m['wood'])
            for sx in (-1, 1):
                mb.box((sx * 1.95, -pd + 0.15, 0.35 + 1.3), (0.16, 0.16, 2.6), m['woodv'])
                # side railing
                mb.box((sx * 1.95, -pd / 2, 0.35 + 0.9), (0.08, pd - 0.2, 0.08), m['woodv'])
                for k in range(4):
                    mb.box((sx * 1.95, -pd + 0.35 + k * 0.42, 0.35 + 0.45), (0.05, 0.05, 0.9), m['woodv'])
            # front beam + roof
            mb.box((0, -pd + 0.15, 0.35 + 2.62), (4.25, 0.18, 0.22), m['woodv'])
            ra = math.radians(14)
            mb.box((0, -pd / 2 + 0.05, 0.35 + 2.62 + 0.12 + (pd / 2) * math.tan(ra) * 0.5), (4.6, pd + 0.6, 0.12), m['roof'], rx=ra)
            # lantern hook (iron arm) and glow placeholder for background houses
            lx = lantern_side * 1.25
            mb.box((lx, -pd + 0.15, 0.35 + 2.5), (0.04, 0.04, 0.2), m['iron'])
            if glow:
                hz = 0.35 + 2.4 - 0.2
                mb.box((lx, -pd + 0.15, hz), (0.2, 0.2, 0.28), m['glow'])
                mb.box((lx, -pd + 0.15, hz + 0.17), (0.26, 0.26, 0.06), m['iron'])
                mb.box((lx, -pd + 0.15, hz - 0.16), (0.24, 0.24, 0.05), m['iron'])
        o = mb.build(name, self.coll)
        for p in o.data.polygons:
            p.use_smooth = False
        return o

    def place_house(self, src, name, loc, rz, color):
        o = bpy.data.objects.new(name, src.data)
        self.coll.objects.link(o)
        o.location = loc
        o.rotation_euler = (0, 0, rz)
        o.color = (*color, 1)
        return o

    # --------------------------------------------------------------- build
    def build(self):
        m = self.m
        rnd = random.Random(7)
        palette = [(0.85, 0.62, 0.45), (0.92, 0.82, 0.62), (0.80, 0.45, 0.35), (0.62, 0.72, 0.78), (0.90, 0.88, 0.80),
                   (0.70, 0.78, 0.62), (0.95, 0.70, 0.55), (0.82, 0.55, 0.50), (0.60, 0.65, 0.80), (0.93, 0.85, 0.55)]
        # house variants: with real lantern hook (no glow) for the main street, with glow for background
        self.var_main = [self.house_mesh("H_main%d" % i, *wdh, porch=True, glow=False, floors=fl)
                         for i, (wdh, fl) in enumerate((((7.0, 7.5, 6.2), 2), ((6.6, 8.0, 6.0), 2), ((7.4, 7.0, 8.6), 3)))]
        self.var_bg = [self.house_mesh("H_bg%d" % i, *wdh, porch=True, glow=True, floors=fl)
                       for i, (wdh, fl) in enumerate((((7.0, 7.5, 6.2), 2), ((6.6, 8.0, 6.0), 2), ((7.4, 7.0, 8.6), 3), ((6.2, 7.0, 5.8), 2)))]
        for v in self.var_main + self.var_bg:
            v.location = (0, 0, -500)
            v.hide_render = True
            v.hide_viewport = True
        self.street_houses = {}
        k = 0
        for side, sx in (('R', 1), ('L', -1)):
            for i, y in enumerate(STREET_YS):
                src = self.var_main[(i + (0 if side == 'R' else 1)) % 3]
                if (side, y) == HERO_HOUSE:
                    src = self.var_main[0]
                rz = -math.pi / 2 if side == 'R' else math.pi / 2
                col = palette[(k * 3 + 1) % len(palette)]
                if (side, y) == HERO_HOUSE:
                    col = (0.62, 0.74, 0.82)
                o = self.place_house(src, "house_%s%d" % (side, i), (sx * HOUSE_X, y, G), rz, col)
                k += 1
                self.street_houses[(side, y)] = o
                # lantern hook point (local (1.25, -1.85, 0.35+2.4))
                hook = o.matrix_world @ Vector((1.25, -2.0 + 0.15, 0.35 + 2.4))
                self.lantern_points.append((hook, o, side, y))
        bpy.context.view_layer.update()
        for i, (hk, o, side, y) in enumerate(self.lantern_points):
            self.lantern_points[i] = (o.matrix_world @ Vector((1.25, -2.0 + 0.15, 0.35 + 2.4)), o, side, y)

        # background houses
        bg = []
        for row, y0 in enumerate([-1.0, 12, 25, 38, 51, 64, 78, 92, 107, 122, 138]):
            x = 17.0 + rnd.uniform(0, 3)
            while x < 260:
                for sx in (1, -1):
                    xx = sx * x
                    yy = y0 + rnd.uniform(-1.5, 1.5)
                    if rnd.random() < 0.18:
                        continue
                    if yy < shoreline(xx) + 6:
                        continue
                    src = self.var_bg[rnd.randrange(4)]
                    rz = rnd.choice([0, 0, 0, math.radians(rnd.uniform(-8, 8))])
                    o = self.place_house(src, "bgh", (xx, yy, terrain_h(xx, yy) - 0.1), rz, palette[rnd.randrange(len(palette))])
                    bg.append(o)
                x += rnd.uniform(9.0, 11.5)
        # side streets houses along the main street behind the first row (facing street)
        self.bg_houses = bg

        # ---------------------------------------------------------------- ground
        mb = MB()
        xs = [x * 10.0 for x in range(-80, 81)]
        ys = [-400 + 20 * i for i in range(0, 20)] + [-15, -10.6, -10.0, -5, 0] + [10 * i for i in range(1, 90)]
        bm = mb.bm
        grid = []
        nz = Noise1D(3)
        for y in ys:
            row = []
            for x in xs:
                sy = shoreline(x)
                if y >= sy:
                    z = terrain_h(x, y) - 0.02
                    if abs(x) > 150 or y > 62:
                        z += (nz(x * 0.05 + y * 0.031) * 3.0 + nz(y * 0.07 - x * 0.02 + 50) * 2.0) * clamp((max(abs(x) - 150, y - 62)) / 40.0)
                else:
                    z = -4.0
                row.append(bm.verts.new((x, y, z)))
            grid.append(row)
        for j in range(len(ys) - 1):
            for i in range(len(xs) - 1):
                f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
                f.material_index = mb.mi(m['grass'])
                f.smooth = True
        self.ground = mb.build("ground", self.coll)
        # town paving over flat part (so the town floor is not grass)
        p = plane("town_floor", self.coll, 340, 72, (0, 26, G + 0.005), m['pave'])
        # main street (cobbles) + sidewalks
        plane("street", self.coll, 8.0, 140, (0, 60, G + 0.02), m['cobble'])
        for sx in (1, -1):
            box("curb", self.coll, (1.6, 140, 0.16), (sx * 4.8, 60, G + 0.08), m['plinth'])
        # coastal road along the quay
        plane("quay_road", self.coll, 400, 9.5, (0, -5.2, G + 0.015), m['cobble'])
        # quay wall
        box("quay", self.coll, (360, 2.0, 6.5), (0, -11.0, G - 3.0), m['stone'])
        box("quay_cap", self.coll, (360, 2.3, 0.3), (0, -10.6, G + 0.15), m['plinth'])
        # bollards + railing posts along the quay
        mb = MB()
        for x in range(-170, 171, 6):
            mb.cyl((x, -10.3, G + 0.6), 0.09, 0.9, m['iron'], seg=8)
        for x in range(-170, 170, 6):
            mb.box((x + 3, -10.3, G + 1.05), (6.0, 0.06, 0.06), m['iron'])
            mb.box((x + 3, -10.3, G + 0.6), (6.0, 0.04, 0.04), m['iron'])
        rail = mb.build("quay_rail", self.coll)
        # street lamps? (iron posts with glow) along the quay road
        mb = MB()
        for x in range(-160, 161, 24):
            if abs(x) < 8:
                continue
            mb.cyl((x, -9.6, G + 2.0), 0.08, 4.0, m['iron'], seg=8)
            mb.box((x, -9.6, G + 4.05), (0.34, 0.34, 0.45), m['glow'])
            mb.box((x, -9.6, G + 4.32), (0.44, 0.44, 0.1), m['iron'])
        mb.build("quay_lamps", self.coll)

        # sea
        sea = plane("sea", self.coll, 8000, 8000, (0, -3000, 0.0), m['sea'])
        self.sea = sea
        # pier
        mb = MB()
        px = 34.0
        mb.box((px, -40, G - 0.15), (4.0, 60, 0.3), m['wood'])
        for y in range(-68, -10, 5):
            for sx in (-1, 1):
                mb.cyl((px + sx * 1.9, y, G - 2.0), 0.16, 4.6, m['woodv'], seg=8)
                mb.cyl((px + sx * 1.9, y, G + 0.5), 0.06, 1.0, m['woodv'], seg=6)
        mb.box((px + 1.9, -40, G + 0.95), (0.08, 60, 0.08), m['woodv'])
        mb.box((px - 1.9, -40, G + 0.95), (0.08, 60, 0.08), m['woodv'])
        mb.build("pier", self.coll)
        # boats
        for i, (bx, by, rz) in enumerate(((28, -30, 0.1), (41, -45, -0.15), (26, -55, 0.2), (-20, -24, 1.4), (-38, -30, 1.7))):
            mb = MB()
            mb.box((0, 0, 0.45), (2.2, 6.5, 1.0), m['hull'])
            mb.box((0, 3.4, 0.55), (1.4, 1.0, 0.8), m['hull'], rz=math.radians(45))
            mb.box((0, -0.5, 1.15), (1.6, 2.0, 0.9), m['trim'])
            mb.box((0, -0.5, 1.65), (1.9, 2.3, 0.12), m['hull'])
            mb.cyl((0, 1.5, 3.0), 0.06, 4.5, m['woodv'], seg=6)
            b = mb.build("boat%d" % i, self.coll)
            b.location = (bx, by, -0.2)
            b.rotation_euler = (0, 0, rz)
            b.color = (rnd.random(), 0, 0, 1)

        # lighthouse on the west headland
        mb = MB()
        lhx, lhy = -235.0, -60.0
        lhz = terrain_h(lhx, lhy)
        mb.cyl((lhx, lhy, lhz + 11), 3.0, 22, m['trim'], seg=20, r2=2.3)
        for k in range(3):
            mb.cyl((lhx, lhy, lhz + 4 + k * 7), 2.95 - k * 0.24, 2.6, m['door'], seg=20)
        mb.cyl((lhx, lhy, lhz + 23.5), 2.0, 3.0, m['glow'], seg=16)
        mb.cyl((lhx, lhy, lhz + 25.6), 2.4, 1.2, m['iron'], seg=16, r2=0.4)
        lh = mb.build("lighthouse", self.coll)
        lh.color = (0.5, 0, 0, 1)
        # rocky headlands blobs
        mb = MB()
        for k in range(26):
            sx = rnd.choice((-1, 1))
            x = sx * rnd.uniform(185, 330)
            y = shoreline(x) + rnd.uniform(-8, 4)
            mb.sphere((x, y, rnd.uniform(-1, 1)), rnd.uniform(4, 9), m['rock'], seg=7, ring=5, sz=0.6)
        mb.build("rocks", self.coll)

        # trees on the hills
        mb1 = MB()
        mb1.cyl((0, 0, 1.5), 0.3, 3.0, m['trunk'], seg=6)
        mb1.sphere((0, 0, 4.2), 2.4, m['leaf'], seg=8, ring=6, sz=1.1)
        mb1.sphere((0.6, 0.3, 5.8), 1.7, m['leaf'], seg=8, ring=6)
        tree1 = mb1.build("tree_src1", self.coll)
        mb2 = MB()
        mb2.cyl((0, 0, 1.2), 0.25, 2.4, m['trunk'], seg=6)
        mb2.cyl((0, 0, 4.5), 2.2, 5.5, m['leaf'], seg=8, r2=0.05, smooth=False)
        tree2 = mb2.build("tree_src2", self.coll)
        for t in (tree1, tree2):
            t.location = (0, 0, -500)
            t.hide_render = True
            t.hide_viewport = True
        for k in range(320):
            x = rnd.uniform(-420, 420)
            y = rnd.uniform(70, 560)
            if abs(x) < 150 and y < 150 and rnd.random() < 0.6:
                continue
            src = tree1 if rnd.random() < 0.5 else tree2
            s = rnd.uniform(0.9, 1.6)
            o = bpy.data.objects.new("tree", src.data)
            self.coll.objects.link(o)
            o.location = (x, y, terrain_h(x, y) - 0.3)
            o.scale = (s, s, s * rnd.uniform(0.9, 1.2))
            o.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
        # far mountains
        for k, (x, y, r, h) in enumerate(((-500, 900, 380, 260), (150, 1100, 450, 330), (650, 850, 330, 220), (-1100, 600, 400, 200), (1100, 500, 380, 180))):
            o = cyl("mount%d" % k, self.coll, r, h, (x, y, h / 2 - 10), m['rock'], seg=9, r2=r * 0.12)
            o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
            mod = o.modifiers.new("sub", 'SUBSURF')
            mod.levels = 2
            mod.render_levels = 2
            d = o.modifiers.new("disp", 'DISPLACE')
            tx = bpy.data.textures.new("mtex%d" % k, 'CLOUDS')
            tx.noise_scale = 0.6
            d.texture = tx
            d.strength = 60
        return self
