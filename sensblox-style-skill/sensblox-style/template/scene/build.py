"""The Lantern example ("Never Let Your Lantern Go Out", 31 s): builds everything into <project>/scene.blend.
   node <skill>/scripts/run.mjs build <project>      (then stills / render / final)
   SHOTS are the @shot(name, t0, t1, look) functions below: each one fills a state dict for every frame
   (camera, hero, lanterns, any registered parameter) and the loop at the end keys it all."""
import bpy, sys, math, random, time
import os
SCR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCR)
from mathutils import Vector, Quaternion, Euler, Matrix
from lib import *
import mats as MT, town as TW, scene as SC, interior as IN, poses as PS

T0 = time.time()
G = TW.G
R = math.radians
NFR = 752

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.frame_start = 1
sc.frame_end = NFR
sc.render.fps = 24

C_town = new_coll("Town")
C_int = new_coll("Interior")
C_chr = new_coll("Characters")
C_fx = new_coll("FX")

# ------------------------------------------------------------------ sets
world = SC.make_world()
sky = world.node_tree.nodes['sky']
SUN_AZ = 188.0
sky.sun_rotation = R(SUN_AZ)
tw = TW.Town(C_town).build()
lk = SC.LanternKit(C_town)
street_lan = {}
for (hook, house, side, y) in tw.lantern_points:
    if (side, y) == TW.HERO_HOUSE:
        continue
    street_lan[(side, y)] = lk.make("lan_%s%d" % (side, int(y)), hook)
hh = tw.street_houses[TW.HERO_HOUSE]
bpy.context.view_layer.update()
hookA = hh.matrix_world @ Vector((1.25, -1.85, 0.35 + 2.4))
hookB = hh.matrix_world @ Vector((-1.25, -1.85, 0.35 + 2.4))
LH = lk.make("lan_hero", hookA, chain=0.42)
LH2 = lk.make("lan_hero2", hookB, chain=0.42)
LH2_home = LH2['root'].location.copy()
moon, keyl = SC.make_lights(C_fx)
moon.data.volume_factor = 3.0
# fog + haze: ONE volume object per set (EEVEE mis-renders overlapping volumes around the camera)
def fog_box(name, c, s, mat, coll=C_fx):
    mb = MB()
    mb.box(c, s, mat)
    o = mb.build(name, coll)
    o.visible_shadow = False
    return o

out_m = MT.M_volume("outdoor_vol", [('t_', 4), ('s_', 0)], haze_range=(-50.0, 450.0))
outvol = fog_box("OutdoorVolume", (0, 300, 200), (3000, 3000, 500), out_m)
haze_mat = out_m

# the fog bank: a billowy wall mesh (soft-edged) that rolls in over the sea
fb_m = new_mat("fogbank")
nbf = MT.NB(fb_m.node_tree)
pf = nbf.n['Principled BSDF']
pf.inputs['Roughness'].default_value = 1.0
pf.inputs['Specular IOR Level'].default_value = 0.0
tcf = nbf.node('ShaderNodeTexCoord')
nzf = nbf.node('ShaderNodeTexNoise', Scale=0.045, Detail=6.0, Roughness=0.62)
nbf.link(tcf.outputs['Object'], nzf.inputs['Vector'])
nz2 = nbf.node('ShaderNodeTexNoise', Scale=0.16, Detail=4.0, Roughness=0.55)
nbf.link(tcf.outputs['Object'], nz2.inputs['Vector'])
sepf = nbf.node('ShaderNodeSeparateXYZ')
nbf.link(tcf.outputs['Object'], sepf.inputs[0])
hf = nbf.maprange(sepf.outputs['Z'], -10.0, 60.0)
shade = nbf.math('ADD', nbf.math('MULTIPLY', hf, 0.55), nbf.math('MULTIPLY', nbf.maprange(nzf.outputs['Fac'], 0.3, 0.72), 0.6))
colf = nbf.ramp(shade, [(0.0, (0.16, 0.19, 0.27)), (0.45, (0.42, 0.47, 0.58)), (0.85, (0.72, 0.76, 0.86)), (1.1, (0.82, 0.84, 0.9))])
nbf.link(colf, pf.inputs['Base Color'])
nbf.link(colf, pf.inputs['Emission Color'])
fbg = nbf.node('ShaderNodeValue')
fbg.name = "glow"
fbg.outputs[0].default_value = 0.35
nbf.link(fbg.outputs[0], pf.inputs['Emission Strength'])
lw = nbf.node('ShaderNodeLayerWeight', Blend=0.5)
edgea = nbf.maprange(lw.outputs['Facing'], 0.25, 0.85, 1.0, 0.0)
noisea = nbf.maprange(nz2.outputs['Fac'], 0.3, 0.62, 0.15, 1.0)
nbf.link(nbf.math('MULTIPLY', edgea, nbf.math('ADD', noisea, nbf.math('MULTIPLY', nbf.math('SUBTRACT', 1.0, hf), 0.6)), clamp=True), pf.inputs['Alpha'])
fb_m.surface_render_method = 'DITHERED'
rnd_fb = random.Random(5)
fbm = MB()
for i in range(70):
    x = -520 + i * 15 + rnd_fb.uniform(-5, 5)
    fbm.sphere((x, rnd_fb.uniform(-12, 12), rnd_fb.uniform(-6, 18)), rnd_fb.uniform(20, 36), fb_m, seg=36, ring=18)
for i in range(110):
    x = rnd_fb.uniform(-520, 520)
    fbm.sphere((x, rnd_fb.uniform(-8, 14), rnd_fb.uniform(24, 40)), rnd_fb.uniform(12, 20), fb_m, seg=28, ring=14)
fogbank = fbm.build("FogBank", C_fx)
fogbank.visible_shadow = False
dmod = fogbank.modifiers.new("disp", 'DISPLACE')
ftex = bpy.data.textures.new("fogbank_tex", 'CLOUDS')
ftex.noise_scale = 14.0
dmod.texture = ftex
dmod.strength = 6.0
dmod.texture_coords = 'GLOBAL'
fogbank.location = (0, -2000, -500)

# props: ball + bike
ball_m = MT.NB  # placeholder to keep linter calm
bm_ball = new_mat("ball")
nb = MT.NB(bm_ball.node_tree)
p = nb.n['Principled BSDF']
tc = nb.node('ShaderNodeTexCoord')
sepb = nb.node('ShaderNodeSeparateXYZ')
nb.link(tc.outputs['Object'], sepb.inputs[0])
nb.link(nb.ramp(nb.math('MULTIPLY', sepb.outputs['Z'], sepb.outputs['X']), [(0.0, (0.8, 0.05, 0.04)), (0.5, (0.95, 0.9, 0.85))], 'CONSTANT'), p.inputs['Base Color'])
p.inputs['Roughness'].default_value = 0.35
ball = sphere("ball", C_town, 0.24, (0.8, 14.0, G + 0.24), bm_ball, seg=20, ring=12)
bike = bpy.data.objects.new("bike", None)
C_town.objects.link(bike)
bmb = MB()
red = mat_basic("bikepaint", (0.05, 0.25, 0.6), rough=0.35)
blk = mat_basic("tyre", (0.02, 0.02, 0.02), rough=0.8)
for yy in (-0.52, 0.52):
    bmb.cyl((0, yy, 0.33), 0.33, 0.05, blk, seg=20, ry=math.pi / 2)
    bmb.cyl((0, yy, 0.33), 0.05, 0.07, red, seg=8, ry=math.pi / 2)
bmb.box((0, 0, 0.55), (0.05, 0.9, 0.06), red, rx=R(-8))
bmb.box((0, -0.15, 0.45), (0.05, 0.75, 0.05), red, rx=R(30))
bmb.box((0, 0.3, 0.7), (0.05, 0.05, 0.45), red)
bmb.box((0, 0.3, 0.93), (0.12, 0.25, 0.06), blk)
bmb.box((0, -0.45, 0.8), (0.05, 0.05, 0.5), red, rx=R(-15))
bmb.box((0, -0.5, 1.05), (0.55, 0.05, 0.05), blk)
bike_mesh = bmb.build("bike_mesh", C_town)
bike_mesh.parent = bike
bike.location = (-2.6, 11.8, G)

# interior
inn = IN.Interior(C_int)
inn.build_hall()
SIS_FEET_Y = 0.97
inn.build_bedroom(SIS_FEET_Y)
IX, BX = IN.IX, IN.BX
door = inn.door
hall_m = MT.M_volume("hall_vol", [('u_', 0)], color=(0.85, 0.9, 1.0), aniso=0.45)
hallvol = fog_box("HallVolume", IX + Vector((0, 3.45, 1.5)), (6.0, 7.1, 3.0), hall_m, C_int)
hall_haze_m = hall_m
bed_m = MT.M_volume("bed_vol", [], aniso=0.4)
bed_m.node_tree.nodes['haze'].outputs[0].default_value = 0.03
bedvol = fog_box("BedVolume", BX + Vector((0, 0, 1.35)), (4.4, 4.8, 2.7), bed_m, C_int)
for nm, dv in (('top', 0.32), ('nscale', 2.2), ('soft', 0.6)):
    hall_m.node_tree.nodes['u_' + nm].outputs[0].default_value = dv
out_m.node_tree.nodes['t_base'].outputs[0].default_value = G

# interior lights
def light(name, typ, loc, energy, color, coll, size=0.1, rot=None, spot=None, blend=0.3, shadow=True):
    d = bpy.data.lights.new(name, typ)
    d.energy = energy
    d.color = color
    d.use_shadow = shadow
    if typ in ('POINT', 'SPOT'):
        d.shadow_soft_size = size
    if typ == 'AREA':
        d.size = size
    if typ == 'SPOT':
        d.spot_size = spot or R(45)
        d.spot_blend = blend
    o = bpy.data.objects.new(name, d)
    coll.objects.link(o)
    o.location = loc
    if rot is not None:
        o.rotation_euler = rot
    return o

def aim(o, target):
    d = Vector(target) - o.location
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

wx = (IN.WIN_X0 + IN.WIN_X1) / 2
winspot = light("WinSpot", 'SPOT', IX + Vector((wx - 0.6, -3.5, 3.6)), 400, (0.5, 0.62, 1.0), C_int, size=0.3, spot=R(30), blend=0.15)
winspot.data.volume_factor = 3.0
aim(winspot, IX + Vector((wx + 0.4, 2.2, 0.0)))
hallfill = light("HallFill", 'AREA', IX + Vector((0, 3.5, 2.9)), 15, (0.45, 0.55, 1.0), C_int, size=4.0, rot=(0, 0, 0), shadow=False)
facefill = light("FaceFill", 'POINT', IX + Vector((0.0, 0.6, 1.4)), 0, (1.0, 0.85, 0.7), C_int, size=0.5, shadow=False)
facefill.data.use_custom_distance = True
facefill.data.cutoff_distance = 4.0
doorglow = light("DoorGlow", 'AREA', IX + Vector((0, -0.6, 1.2)), 60, (0.55, 0.65, 1.0), C_int, size=1.2, rot=(R(-90), 0, 0))
bedmoon = light("BedMoon", 'SPOT', BX + Vector((-3.6, 0.4, 2.6)), 900, (0.5, 0.62, 1.0), C_int, size=0.2, spot=R(40), blend=0.3)
aim(bedmoon, BX + Vector((0.5, 1.4, 0.5)))
nlamp = light("NightLamp", 'POINT', BX + Vector((inn.bed_x + 0.95, 2.05, 0.95)), 20, (1.0, 0.55, 0.25), C_int, size=0.1)
nlamp.location = BX + Vector((inn.bed_x + 0.95, 2.05, 0.95))
bedfill = light("BedFill", 'AREA', BX + Vector((0.5, 0.5, 2.6)), 25, (0.5, 0.6, 1.0), C_int, size=3.0, shadow=False)

# ------------------------------------------------------------------ characters
HF = ['neutral', 'shock', 'fear', 'doubt', 'determined', 'relief', 'blink']
hero = Character('hero', HF, (-0.2, 0.2, 1.3, 1.7), (-0.185, 0.185, 1.33, 1.68, -0.11), coll=C_chr)
sis = Character('sister', ['neutral', 'asleep'], (-0.25, 0.25, 1.12, 1.62), (-0.24, 0.24, 1.13, 1.61, -0.13), scale=0.75, coll=C_chr)
for ch in (hero, sis):
    ch.arm.rotation_mode = 'XYZ'

def hand_attach(obj, char, bone):
    c = obj.constraints.new('CHILD_OF')
    c.target = char.arm
    c.subtarget = bone
    Ms = Matrix.Diagonal((char.base_scale,) * 3 + (1.0,))
    c.inverse_matrix = (Ms @ char.arm.data.bones[bone].matrix_local).inverted()
    c.set_inverse_pending = False

# flashlight (rest-pose placement along the right forearm direction)
rh = hero.arm.data.bones['RightHand']
rfa = hero.arm.data.bones['RightForeArm']
Ms = 0.01
h_head = rh.head_local * Ms
fa_head = rfa.head_local * Ms
adir = (h_head - fa_head).normalized()
flash = bpy.data.objects.new("Flashlight", None)
C_chr.objects.link(flash)
fmb = MB()
fm_body = mat_basic("flash_body", (0.03, 0.03, 0.035), rough=0.35, metal=0.6)
fm_lens = mat_emit("flash_lens", (1.0, 0.95, 0.85), 30.0)
fmb.cyl((0, 0, 0.0), 0.022, 0.2, fm_body, seg=12)
fmb.cyl((0, 0, -0.12), 0.034, 0.06, fm_body, seg=12, r2=0.024)
fmb.cyl((0, 0, -0.152), 0.03, 0.004, fm_lens, seg=12)
fbody = fmb.build("flash_body", C_chr)
fbody.parent = flash
fspot = light("FlashSpot", 'SPOT', (0, 0, -0.16), 0, (1.0, 0.93, 0.8), C_chr, size=0.02, spot=R(28), blend=0.35)
fspot.parent = flash
fspot.data.use_custom_distance = True
fspot.data.cutoff_distance = 20.0
fspot.data.volume_factor = 5.0
flash.location = h_head + adir * 0.07
flash.rotation_euler = adir.to_track_quat('-Z', 'Y').to_euler()
hand_attach(flash, hero, 'RightHand')
# match (for lighting the lantern)
match = bpy.data.objects.new("Match", None)
C_chr.objects.link(match)
mmb = MB()
mmb.box((0, 0, 0), (0.01, 0.01, 0.09), mat_basic("matchwood", (0.8, 0.65, 0.4)))
mmb.sphere((0, 0, -0.05), 0.008, mat_basic("matchhead", (0.5, 0.05, 0.03)))
mobj = mmb.build("match_stick", C_chr)
mobj.parent = match
mflame = sphere("match_flame", C_chr, 0.012, (0, 0, -0.07), lk.flame_mat, seg=8, ring=6)
mflame.scale = (1, 1, 2.0)
mflame.parent = match
mflame.color = (0, 0, 0, 1)
mlight = light("MatchLight", 'POINT', (0, 0, -0.08), 0, (1.0, 0.55, 0.2), C_chr, size=0.02)
mlight.parent = match
match.location = h_head + adir * 0.06
match.rotation_euler = adir.to_track_quat('-Z', 'Y').to_euler()
hand_attach(match, hero, 'RightHand')

# ------------------------------------------------------------------ camera
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
C_fx.objects.link(cam)
sc.camera = cam
cam.rotation_mode = 'QUATERNION'
cam.data.sensor_fit = 'AUTO'
cam.data.sensor_width = 36
cam.data.clip_start = 0.03
cam.data.clip_end = 6000
cam.data.dof.use_dof = True

SC.setup_render(sc)
SC.setup_compositor(sc)
print("sets built", time.time() - T0)

# ------------------------------------------------------------------ registry of animated params
GP = MT.gp_group()
REG = {}

def reg(name, idb, path, index=-1, default=0.0):
    REG[name] = (idb, path, index, default)

wn = world.node_tree
reg('skystr', wn, 'nodes["skystr"].outputs[0].default_value', default=1.0)
reg('nightmix', wn, 'nodes["nightmix"].outputs[0].default_value')
reg('nightstr', wn, 'nodes["nightstr"].outputs[0].default_value', default=1.0)
reg('sun_el', wn, 'nodes["sky"].sun_elevation', default=R(1.6))
reg('key_e', keyl.data, 'energy')
for i, c in enumerate('rgb'):
    reg('key_' + c, keyl.data, 'color', i, (1.0, 0.5, 0.25)[i])
reg('moon_e', moon.data, 'energy')
for nm in ('win', 'lant', 'night', 'time'):
    reg(nm, GP, 'nodes["%s"].outputs[0].default_value' % nm)
reg('haze', out_m.node_tree, 'nodes["haze"].outputs[0].default_value', default=0.0012)
reg('glow', out_m.node_tree, 'nodes["glow"].outputs[0].default_value', default=0.3)
reg('uglow', hall_m.node_tree, 'nodes["glow"].outputs[0].default_value', default=0.4)
for pre, mm, npre in (('fs_', out_m, 's_'), ('ft_', out_m, 't_'), ('fu_', hall_m, 'u_')):
    for k, dv in (('dens', 0.0), ('front', -1000.0), ('top', 20.0), ('safe', 0.0), ('nscale', 0.05), ('soft', 6.0)):
        if pre == 'fu_' and k in ('top', 'nscale', 'soft'):
            dv = {'top': 0.24, 'nscale': 1.2, 'soft': 0.5}[k]
        reg(pre + k, mm.node_tree, 'nodes["%s%s"].outputs[0].default_value' % (npre, k), default=dv)
for i in range(4):
    for j, ax in enumerate('xyz'):
        reg('safe%d_%d' % (i, j), out_m.node_tree, 'nodes["t_s%d%s"].outputs[0].default_value' % (i, ax), -1, (0, 0, -1000)[j])
reg('hallhaze', hall_m.node_tree, 'nodes["haze"].outputs[0].default_value', default=0.05)
bd = inn.m['backdrop'].node_tree
for k, dv in (('r', 0.1), ('g', 0.14), ('b', 0.22), ('str', 1.0), ('r2', 0.03), ('g2', 0.05), ('b2', 0.1)):
    reg('bd_' + k, bd, 'nodes["%s"].outputs[0].default_value' % k, default=dv)
reg('winspot_e', winspot.data, 'energy', default=900)
for i, c in enumerate('rgb'):
    reg('winspot_' + c, winspot.data, 'color', i, (0.5, 0.62, 1.0)[i])
reg('hallfill_e', hallfill.data, 'energy', default=40)
reg('facefill_e', facefill.data, 'energy')
reg('doorglow_e', doorglow.data, 'energy', default=40)
reg('flash_e', fspot.data, 'energy')
reg('door_rz', door, 'rotation_euler', 2)
reg('door_x', door, 'location', 0, door.location.x)
reg('door_y', door, 'location', 1, door.location.y)
for j in range(3):
    reg('ball_%d' % j, ball, 'location', j, ball.location[j])
    reg('ballr_%d' % j, ball, 'rotation_euler', j)
    reg('balls_%d' % j, ball, 'scale', j, 1.0)
    reg('bike_%d' % j, bike, 'location', j, bike.location[j])
    reg('biker_%d' % j, bike, 'rotation_euler', j)
    reg('bikes_%d' % j, bike, 'scale', j, 1.0)
    reg('flash_s%d' % j, flash, 'scale', j, 0.0)
    reg('match_s%d' % j, match, 'scale', j, 0.0)
    reg('lh2_%d' % j, LH2['root'], 'location', j, (LH2_home + Vector((0, 0, -50)))[j])
reg('mflame', mflame, 'color', 0)
for j in range(3):
    reg('fb_%d' % j, fogbank, 'location', j, (0, -2000, -500)[j])
reg('fb_glow', fb_m.node_tree, 'nodes["glow"].outputs[0].default_value', default=0.35)
reg('mlight', mlight.data, 'energy')

LANTERNS = list(lk.all)

# ------------------------------------------------------------------ looks
LOOKS = {
    'sunset': dict(skystr=1.0, nightmix=0.0, sun_el=R(1.0), key_e=5.5, key_r=1.0, key_g=0.5, key_b=0.24, moon_e=0.0,
                   win=0.45, lant=1.0, haze=0.0007, night=0.0, glow=0.5),
    'dusk': dict(skystr=1.0, nightmix=0.72, nightstr=1.6, sun_el=R(-0.6), key_e=0.0, moon_e=0.6, win=0.95, lant=1.0, haze=0.0016,
                 night=0.6, glow=0.4),
    'night': dict(skystr=1.0, nightmix=0.93, nightstr=1.0, sun_el=R(-3.0), key_e=0.0, moon_e=0.45, win=1.0, lant=1.0, haze=0.0018,
                  night=1.0, glow=0.3),
    'interior': dict(skystr=0.2, nightmix=1.0, nightstr=0.7, sun_el=R(-3.0), key_e=0.0, moon_e=0.0, win=1.0, lant=1.0, haze=0.0,
                     night=1.0),
}

# key light direction from the sun azimuth/elevation
def sun_rot(az, el):
    d = Vector((math.sin(R(az)) * math.cos(R(el)), math.cos(R(az)) * math.cos(R(el)), math.sin(R(el))))
    return (-d).to_track_quat('-Z', 'Y').to_euler()
keyl.rotation_euler = sun_rot(SUN_AZ, 6.0)
moon.rotation_euler = sun_rot(140.0, 38.0)

# ------------------------------------------------------------------ shots
SHOTS = []

def shot(name, t0, t1, look):
    def deco(fn):
        SHOTS.append(dict(name=name, t0=t0, t1=t1, look=look, fn=fn, f0=F(t0), f1=F(t1) - 1))
        return fn
    return deco

def hero_pos_on_porch():
    return Vector((5.85, 36.5, G + 0.35))

def yaw_to(src, dst):
    d = Vector(dst) - Vector(src)
    return math.degrees(math.atan2(d.x, -d.y))

def flicker(t, seed=0, amt=0.12):
    n = Noise1D(100 + seed)
    return 1.0 + amt * n.fbm(t * 9.0, 3)

def lanterns_default(st, t):
    for i, L in enumerate(LANTERNS):
        st['lan'][L['name']] = (1.0, flicker(t, i))
    st['lan']['lan_hero'] = (0.0, 1.0)
    st['lan']['lan_hero2'] = (0.0, 1.0)

# --- 1. town at sunset ----------------------------------------------------
@shot('aerial', 0.0, 1.70, 'sunset')
def s01(st, u, t):
    e = ease_in_out(u)
    st['cam'] = dict(pos=vlerp((-30, -84, 26), (-25, -70, 21), e), tgt=vlerp((6, 24, 7), (6, 24, 6), e), lens=21,
                     fstop=22, focus=150, shake=0.12)

@shot('porches', 1.70, 3.35, 'sunset')
def s02(st, u, t):
    e = u
    st['cam'] = dict(pos=vlerp((4.0, 53.0, G + 2.4), (4.1, 47.5, G + 2.3), e), tgt=(5.0, 8.0, G + 2.0), lens=20,
                     fstop=5.6, focus=6.0, shake=0.25, roll=-2.0)

# --- 2. the fog wall -------------------------------------------------------
@shot('fogwall', 3.35, 4.45, 'dusk')
def s03(st, u, t):
    by = lerp(-175, -150, u)
    st['fb_0'], st['fb_1'], st['fb_2'] = 0.0, by, 0.0
    st['fs_dens'] = 0.03
    st['fs_front'] = by + 30
    st['fs_top'] = 45
    st['fs_nscale'] = 0.02
    st['fs_soft'] = 15
    st['cam'] = dict(pos=vlerp((10, -4.0, G + 9.0), (9.5, -6.5, G + 8.4), ease_in_out(u)), tgt=(-4, -170, 30), lens=19,
                     fstop=22, focus=60, shake=0.2)

@shot('fogclose', 4.45, 5.60, 'dusk')
def s03b(st, u, t):
    by = lerp(-122, -108, u)
    st['fb_0'], st['fb_1'], st['fb_2'] = 0.0, by, -6.0
    st['fs_dens'] = 0.035
    st['fs_front'] = by + 26
    st['fs_top'] = 30
    st['fs_nscale'] = 0.03
    st['fs_soft'] = 10
    st['cam'] = dict(pos=vlerp((32.5, -62, G + 0.7), (32.3, -64.0, G + 0.5), u), tgt=vlerp((22, -120, G + 14), (22, -120, G + 20), ease_in_out(u)),
                     lens=18, fstop=16, focus=30, shake=0.35, roll=3.0)

# --- 3. the fog takes things -----------------------------------------------
SAFE_PTS = [(5.15, 17.75, G + 2.2), (-5.15, 20.25, G + 2.2), (5.15, 8.25, G + 2.2), (-5.15, 10.75, G + 2.2)]

@shot('ball', 5.60, 6.95, 'night')
def s04(st, u, t):
    front = lerp(1.0, 17.5, u)
    st.update(ft_dens=0.55, ft_front=front, ft_top=4.0, ft_safe=1.0, ft_nscale=0.16, ft_soft=3.5)
    for i, ptn in enumerate(SAFE_PTS):
        for j in range(3):
            st['safe%d_%d' % (i, j)] = ptn[j]
    # the ball gets pulled into the fog when the front reaches it
    tb = clamp((t - 0.55) / 0.55)
    pull = tb * tb * 6.0
    st['ball_1'] = 14.0 - pull
    st['ballr_0'] = -pull / 0.24
    tk = clamp((t - 0.35) / 0.35)
    st['biker_1'] = R(-75) * smooth(tk)
    st['bike_1'] = 11.8 - 4.5 * clamp((t - 0.6) / 0.6) ** 2
    st['bike_2'] = G
    st['cam'] = dict(pos=vlerp((1.5, 17.9, G + 0.4), (1.4, 17.2, G + 0.4), u), tgt=(0.4, 5.0, G + 1.1), lens=24,
                     fstop=4.0, focus=3.5, shake=0.3)

@shot('safe', 6.95, 8.25, 'night')
def s05(st, u, t):
    st.update(ft_dens=0.7, ft_front=200.0, ft_top=5.5, ft_safe=1.0, ft_nscale=0.16, ft_soft=3.0)
    for i, ptn in enumerate(SAFE_PTS):
        for j in range(3):
            st['safe%d_%d' % (i, j)] = ptn[j]
    st['ball_2'] = -50
    st['bike_2'] = -50
    e = ease_in_out(u)
    st['cam'] = dict(pos=vlerp((-2.0, 26.0, G + 15.5), (-1.6, 24.5, G + 13.5), e), tgt=(1.2, 14.0, G + 0.5), lens=24,
                     fstop=11, focus=14, shake=0.15)

# --- 4. the hero runs home ---------------------------------------------------
RUN_Y0, RUN_Y1 = 19.5, 29.0

@shot('run', 8.25, 9.95, 'dusk')
def s06(st, u, t):
    y = lerp(RUN_Y0, RUN_Y1, u)
    pose, bounce = PS.run(t, 1.0, lean=14)
    st['hero'] = dict(loc=(2.0, y, G + bounce), yaw=180.0, pose=pose, face='fear')
    st.update(ft_dens=0.5, ft_front=y - 16.0, ft_top=7.5, ft_safe=0.0, ft_nscale=0.12, ft_soft=5.0)
    st['ball_2'] = -50
    st['bike_2'] = -50
    cy = y + lerp(3.4, 2.7, u)
    st['cam'] = dict(pos=(1.25, cy, G + 0.7), tgt=(2.0, y, G + 1.3), lens=26, fstop=2.8, focus=(cy - y), shake=0.7)

# --- 5. lighting the lantern ------------------------------------------------
T_IGNITE = 10.38

def lighting_pose(t, reach):
    p = PS.stand(t)
    PS.add(p, 'RightArm', -140 * reach, 8 * reach, 10 * reach)
    PS.add(p, 'RightForeArm', -20 * reach)
    PS.add(p, 'Head', -18 * reach, 0, 0)
    PS.add(p, 'Spine02', -4 * reach)
    return p

@shot('light', 9.95, 10.95, 'dusk')
def s07(st, u, t):
    T = 9.95 + t
    reach = smooth((T - 9.95) / 0.35) * (1 - smooth((T - 10.7) / 0.35) * 0.5)
    hp = hero_pos_on_porch()
    yaw = yaw_to(hp, LH['root'].location)
    st['hero'] = dict(loc=hp, yaw=yaw, pose=lighting_pose(T, reach), face='determined' if T < 10.6 else 'neutral')
    for j in range(3):
        st['match_s%d' % j] = 1.0
    st['mflame'] = 1.0
    st['mlight'] = 8.0 * flicker(T, 7, 0.2)
    lit = smooth((T - T_IGNITE) / 0.18)
    st['lan']['lan_hero'] = (lit, flicker(T, 3, 0.25))
    st.update(ft_dens=0.45, ft_front=12.0 + t * 3, ft_top=6.0, ft_nscale=0.12)
    st['cam'] = dict(pos=vlerp((3.75, 37.95, G + 1.2), (3.9, 37.8, G + 1.3), u), tgt=(5.5, 36.62, G + 1.85), lens=22,
                     fstop=2.8, focus=None, focus_pt=LH['root'].location, shake=0.4)

@shot('flicker', 10.95, 12.45, 'dusk')
def s08(st, u, t):
    T = 10.95 + t
    hp = hero_pos_on_porch()
    yaw = yaw_to(hp, LH['root'].location)
    reach = 0.5 * (1 - smooth((T - 11.0) / 0.4))
    p = lighting_pose(T, reach)
    shock = smooth((T - 11.5) / 0.12)
    PS.add(p, 'Head', -6 * shock, 0, 0)
    PS.add(p, 'Spine02', -5 * shock)
    PS.add(p, 'LeftArm', -15 * shock, -6 * shock)
    PS.add(p, 'RightArm', -15 * shock, 6 * shock)
    face = 'neutral' if T < 11.5 else 'shock'
    if 11.22 < T < 11.3:
        face = 'blink'
    st['hero'] = dict(loc=hp + Vector((0.06 * shock, -0.05 * shock, 0)), yaw=yaw, pose=p, face=face)
    # flicker then die
    if T < 11.48:
        n = Noise1D(55)
        k = clamp((T - 10.95) / 0.5)
        fl = clamp(1.0 + (0.9 * k) * n(T * 22.0) - 0.4 * k, 0.05, 1.3)
        st['lan']['lan_hero'] = (1.0, fl)
    else:
        st['lan']['lan_hero'] = (0.0, 1.0)
    st.update(ft_dens=0.45, ft_front=15.0 + t * 3, ft_top=6.0, ft_nscale=0.12)
    lan = LH['root'].location
    face_pt = hp + Vector((0, 0, 1.52))
    rack = smooth((T - 11.5) / 0.3)
    campos = vlerp((4.62, 37.15, G + 2.05), (4.75, 36.95, G + 2.0), ease_in_out(u))
    fpt = vlerp(lan, face_pt, rack)
    st['cam'] = dict(pos=campos, tgt=vlerp(lan.lerp(face_pt, 0.45), face_pt.lerp(lan, 0.25), rack), lens=lerp(38, 46, ease_in_out(u)),
                     fstop=2.0, focus=None, focus_pt=fpt, shake=0.35, kick=(11.52, 0.8))

# --- 6. fog swallows the street ------------------------------------------------
@shot('swallow', 12.45, 14.45, 'night')
def s09(st, u, t):
    front = lerp(-6.0, 66.0, u)
    st.update(ft_dens=0.75, ft_front=front, ft_top=15.0, ft_safe=0.0, ft_nscale=0.07, ft_soft=7.0)
    for L in LANTERNS:
        y = L['root'].location.y
        if abs(L['root'].location.x) > 50:
            continue
        lit = 1.0 - smooth((front - (y + 1.0)) / 3.0)
        st['lan'][L['name']] = (lit, flicker(t, hash(L['name']) % 50))
    st['lan']['lan_hero'] = (0.0, 1.0)
    st['lant'] = 1.0
    e = ease_in_out(u)
    st['cam'] = dict(pos=vlerp((-16, 96, G + 38), (-14.5, 91, G + 35), e), tgt=(3, 22, G + 1.0), lens=24, fstop=22,
                     focus=60, shake=0.12)

# --- interior helpers -----------------------------------------------------------
def H(x, y, z=0.0):
    return IX + Vector((x, y, z))

def interior_base(st):
    st['flash_s0'] = st['flash_s1'] = st['flash_s2'] = 1.0

HERO_IN = (0.12, 2.45)

def beam_pose(t, aim_pitch=8.0, shake=1.0):
    p = PS.stand(t)
    q = PS.flashlight(t, aim_pitch=aim_pitch, shake=shake)
    for k, v in q.items():
        p[k] = v
    PS.add(p, 'Head', 4, 0, 0)
    return p

# --- 7. ran inside -------------------------------------------------------------
@shot('inside', 14.45, 15.55, 'interior')
def s10(st, u, t):
    T = 14.45 + t
    interior_base(st)
    # run in
    if T < 14.95:
        k = (T - 14.45) / 0.5
        y = lerp(-1.6, 1.55, k)
        pose, b = PS.run(T, 1.1, lean=14)
        st['hero'] = dict(loc=H(0.05, y, b), yaw=180.0, pose=pose, face='fear')
    else:
        k = smooth((T - 14.95) / 0.2)
        push = smooth((T - 15.12) / 0.16) * (1 - smooth((T - 15.38) / 0.15))
        p = PS.stand(T)
        PS.add(p, 'RightArm', -75 * push, 10 * push)
        PS.add(p, 'LeftArm', -75 * push, -10 * push)
        PS.add(p, 'Spine02', 10 * push)
        y = 1.55 - 0.35 * push
        st['hero'] = dict(loc=H(0.05, y, 0), yaw=lerp(180.0, 360.0, k), pose=p, face='fear')
    # door: open, slams shut at 15.33
    st['door_rz'] = R(-100) * (1 - smooth((T - 15.1) / 0.23) ** 2)
    st['flash_s0'] = st['flash_s1'] = st['flash_s2'] = 1.0
    st['doorglow_e'] = 60 * (1 - smooth((T - 15.15) / 0.2)) + 8
    st['cam'] = dict(pos=H(-1.25, 3.7, 1.5), tgt=H(0.05, 0.4, 1.15), lens=22, fstop=4.0, focus=None,
                     focus_pt=H(0.05, min(1.4, lerp(-1.0, 1.4, u * 2)), 1.2), shake=0.6, kick=(15.33, 1.4))

@shot('beam', 15.55, 16.55, 'interior')
def s11(st, u, t):
    T = 15.55 + t
    interior_base(st)
    raise_ = smooth((T - 15.6) / 0.35)
    p = PS.stand(T)
    q = beam_pose(T)
    p = PS.blend(p, q, raise_)
    st['hero'] = dict(loc=H(*HERO_IN), yaw=0.0, pose=p, face='fear')
    on = 1.0 if T > 16.08 else 0.0
    st['flash_e'] = 110.0 * on
    st['facefill_e'] = 8.0 * on
    st['cam'] = dict(pos=vlerp(H(-0.5, 3.45, 1.72), H(-0.42, 3.25, 1.7), ease_in_out(u)), tgt=H(0.05, 0.0, 1.1), lens=27,
                     fstop=2.8, focus=None, focus_pt=H(0.0, 0.0, 1.1), shake=0.45)

@shot('fear', 16.55, 17.60, 'interior')
def s12(st, u, t):
    T = 16.55 + t
    interior_base(st)
    st['hero'] = dict(loc=H(*HERO_IN), yaw=0.0, pose=beam_pose(T, shake=1.5), face='fear')
    st['flash_e'] = 110.0
    st['facefill_e'] = 12.0
    face = H(HERO_IN[0], HERO_IN[1], 1.53)
    e = ease_out(u)
    st['cam'] = dict(pos=vlerp(H(0.75, 1.3, 1.5), H(0.62, 1.55, 1.52), e), tgt=face, lens=lerp(36, 48, e), fstop=2.0,
                     focus=None, focus_pt=face, shake=0.5)

KNOCKS = (17.95, 18.27, 18.66)

def knock_env(T):
    v = 0.0
    for k in KNOCKS:
        if T >= k:
            d = T - k
            v += math.exp(-d * 18.0) * math.cos(d * 70.0)
    return v

@shot('knock', 17.60, 18.45, 'interior')
def s13(st, u, t):
    T = 17.60 + t
    interior_base(st)
    st['hero'] = dict(loc=H(*HERO_IN), yaw=0.0, pose=beam_pose(T, shake=1.6), face='fear')
    st['flash_e'] = 110.0
    st['facefill_e'] = 12.0
    st['door_rz'] = R(0.9) * knock_env(T)
    st['door_y'] = IX.y - 0.012 * knock_env(T)
    st['cam'] = dict(pos=vlerp(H(-0.75, 2.35, 1.38), H(-0.62, 2.0, 1.35), ease_in_out(u)), tgt=H(0.0, 0.0, 1.12), lens=26,
                     fstop=4.0, focus=None, focus_pt=H(0, 0, 1.1), shake=0.4, kicks=KNOCKS[:2])

@shot('knock2', 18.45, 19.50, 'interior')
def s13b(st, u, t):
    T = 18.45 + t
    interior_base(st)
    st['hero'] = dict(loc=H(*HERO_IN), yaw=0.0, pose=beam_pose(T, shake=1.6), face='fear')
    st['flash_e'] = 110.0
    st['facefill_e'] = 12.0
    st['door_rz'] = R(1.3) * knock_env(T)
    st['door_y'] = IX.y - 0.016 * knock_env(T)
    st['fu_dens'] = 0.0
    st['cam'] = dict(pos=vlerp(H(0.45, 1.0, 0.75), H(0.4, 0.85, 0.75), u), tgt=H(-0.08, 0.0, 1.35), lens=20,
                     fstop=2.8, focus=None, focus_pt=H(-0.2, 0.0, 1.1), shake=0.4, kicks=(KNOCKS[2],), kick_amp=2.0)

def fog_under(st, T, start=19.45, speed=0.95, maxf=2.2):
    k = clamp((T - start) * speed / maxf)
    st['fu_dens'] = 9.0
    st['fu_front'] = 0.05 + maxf * ease_out(k) if T > start else -1.0

@shot('under', 19.50, 20.45, 'interior')
def s14(st, u, t):
    T = 19.50 + t
    interior_base(st)
    st['hero'] = dict(loc=H(*HERO_IN), yaw=0.0, pose=beam_pose(T, aim_pitch=14, shake=1.4), face='fear')
    st['flash_e'] = 110.0
    st['facefill_e'] = 12.0
    fog_under(st, T)
    st['cam'] = dict(pos=vlerp(H(0.55, 1.9, 1.1), H(0.45, 1.6, 0.95), ease_in_out(u)), tgt=H(-0.05, 0.0, 0.55), lens=26,
                     fstop=2.8, focus=None, focus_pt=H(0, 0.1, 0.4), shake=0.35)

@shot('under2', 20.45, 21.55, 'interior')
def s14b(st, u, t):
    T = 20.45 + t
    interior_base(st)
    st['hero'] = dict(loc=H(*HERO_IN), yaw=0.0, pose=beam_pose(T, aim_pitch=20, shake=1.4), face='fear')
    st['flash_e'] = 110.0
    st['facefill_e'] = 12.0
    fog_under(st, T)
    st['cam'] = dict(pos=vlerp(H(0.35, 1.85, 0.34), H(0.3, 1.45, 0.3), u), tgt=H(-0.02, 0.0, 0.3), lens=22,
                     fstop=2.0, focus=None, focus_pt=H(0.1, 0.5, 0.1), shake=0.3)

# --- 10. sister's voice: doubt and the reach ---------------------------------------
REACH_POS = (-0.68, 0.72)

@shot('doubt', 21.55, 23.25, 'interior')
def s15(st, u, t):
    T = 21.55 + t
    interior_base(st)
    fog_under(st, T)
    walk_k = smooth((T - 22.25) / 0.55)
    x = lerp(HERO_IN[0] - 0.4, REACH_POS[0], walk_k)
    y = lerp(HERO_IN[1] - 0.3, REACH_POS[1], walk_k)
    p = PS.stand(T)
    low = PS.flashlight(T, aim_pitch=-48, both=False, shake=0.5)
    for k_, v in low.items():
        p[k_] = v
    if 22.25 < T < 22.8:
        wp, b = PS.walk(T - 22.25, 1.2)
        p = PS.blend(p, wp, 0.6)
    reach = smooth((T - 22.55) / 0.5)
    PS.add(p, 'LeftArm', -75 * reach, -18 * reach, 0)
    PS.add(p, 'LeftForeArm', -10 * reach)
    PS.add(p, 'Head', 8 * reach - 6 * (1 - reach), 0, -10 * (1 - reach) + 6 * math.sin(T * 2.0) * (1 - reach))
    PS.add(p, 'Head', 0, 7 * (1 - reach), 0)
    face = 'doubt'
    if 21.9 < T < 21.98:
        face = 'blink'
    st['hero'] = dict(loc=H(x, y, 0), yaw=8.0 * (1 - walk_k), pose=p, face=face)
    st['flash_e'] = 110.0
    st['facefill_e'] = 8.0
    face_pt = H(x, y, 1.52)
    handle = H(-0.43, 0.02, 1.0)
    st['cam'] = dict(pos=vlerp(H(0.95, 0.38, 1.38), H(0.88, 0.45, 1.36), u), tgt=face_pt.lerp(handle, 0.3), lens=20,
                     fstop=2.8, focus=None, focus_pt=face_pt, shake=0.35)

# --- 11. sister asleep upstairs ---------------------------------------------------
SIS_ROOT = BX + Vector((0.5, SIS_FEET_Y, inn.mattress_top + 0.15))

@shot('sister', 23.25, 24.60, 'interior')
def s16(st, u, t):
    T = 23.25 + t
    face = BX + Vector((0.5, 2.0, 0.84))
    e = ease_in_out(u)
    st['cam'] = dict(pos=vlerp(BX + Vector((-0.75, 0.9, 1.85)), BX + Vector((-0.35, 1.45, 1.55)), e), tgt=face + Vector((0, -0.15, 0.0)),
                     lens=lerp(26, 34, e), fstop=2.8, focus=None, focus_pt=face, shake=0.15)

@shot('terror', 24.60, 25.55, 'interior')
def s17(st, u, t):
    T = 24.60 + t
    interior_base(st)
    fog_under(st, T)
    back = smooth((T - 24.65) / 0.35)
    x = lerp(REACH_POS[0], REACH_POS[0] + 0.15, back)
    y = lerp(REACH_POS[1], REACH_POS[1] + 0.45, back)
    p = PS.stand(T)
    reach = 1 - back
    q = PS.flashlight(T, aim_pitch=lerp(-48, 6, back), both=False, shake=1.5)
    for k_, v in q.items():
        p[k_] = v
    PS.add(p, 'LeftArm', -75 * reach, -18 * reach, 0)
    PS.add(p, 'LeftArm', -20 * back, 10 * back, 0)
    PS.add(p, 'Spine02', -6 * back)
    PS.add(p, 'Head', -4 * back)
    st['hero'] = dict(loc=H(x, y, 0), yaw=0.0, pose=p, face='fear')
    st['flash_e'] = 110.0
    st['facefill_e'] = 12.0
    face_pt = H(x, y, 1.52)
    e = ease_out(u)
    st['cam'] = dict(pos=vlerp(H(-0.25, 0.22, 1.52), H(-0.32, 0.3, 1.53), e), tgt=face_pt, lens=lerp(30, 52, e), fstop=2.0,
                     focus=None, focus_pt=face_pt, shake=0.5)

# --- 12. held the light until sunrise -------------------------------------------------
SIT = (0.05, 3.0)

def sit_pose(T, shake=0.6, droop=0.0):
    p = PS.stand(T)
    q = PS.flashlight(T, aim_pitch=-14 + 8 * droop, shake=shake)
    for k_, v in q.items():
        p[k_] = v
    PS.sit_floor(p)
    PS.add(p, 'Spine02', -6 + 4 * droop)
    PS.add(p, 'Head', 6 + 6 * droop)
    return p

def sunrise_k(T):
    return smooth((T - 26.95) / 1.0)

def interior_sunrise(st, k):
    st['bd_r'] = lerp(0.10, 1.6, k)
    st['bd_g'] = lerp(0.14, 0.75, k)
    st['bd_b'] = lerp(0.22, 0.25, k)
    st['bd_r2'] = lerp(0.03, 0.9, k)
    st['bd_g2'] = lerp(0.05, 0.55, k)
    st['bd_b2'] = lerp(0.10, 0.45, k)
    st['bd_str'] = lerp(1.0, 3.0, k)
    st['winspot_e'] = lerp(900, 9000, k)
    st['winspot_r'] = lerp(0.5, 1.0, k)
    st['winspot_g'] = lerp(0.62, 0.62, k)
    st['winspot_b'] = lerp(1.0, 0.25, k)
    st['hallfill_e'] = lerp(40, 60, k)
    st['hallhaze'] = lerp(0.05, 0.09, k)

@shot('hold', 25.55, 26.90, 'interior')
def s18(st, u, t):
    T = 25.55 + t
    interior_base(st)
    fog_under(st, T)
    st['hero'] = dict(loc=H(SIT[0], SIT[1], 0.0), yaw=0.0, pose=sit_pose(T), face='determined' if not (26.3 < T < 26.38) else 'blink')
    st['flash_e'] = 110.0
    st['facefill_e'] = 8.0
    e = ease_in_out(u)
    st['cam'] = dict(pos=vlerp(H(-2.3, 4.5, 0.85), H(-2.15, 4.3, 0.85), e), tgt=H(-0.1, 2.3, 0.7), lens=22, fstop=4.0,
                     focus=None, focus_pt=H(SIT[0], SIT[1], 0.8), shake=0.2)

@shot('sunrise', 26.90, 28.20, 'interior')
def s19(st, u, t):
    T = 26.90 + t
    interior_base(st)
    k = sunrise_k(T)
    interior_sunrise(st, k)
    st['fu_dens'] = 9.0 * (1 - k)
    st['fu_front'] = 0.05 + 2.2 * (1 - k * 0.8)
    st['hero'] = dict(loc=H(SIT[0], SIT[1], 0.0), yaw=0.0, pose=sit_pose(T, shake=0.4, droop=smooth((T - 27.6) / 0.5)), face='relief')
    st['flash_e'] = 110.0 * (1 - 0.5 * k)
    st['facefill_e'] = 1.0
    e = ease_in_out(u)
    st['cam'] = dict(pos=vlerp(H(0.75, 5.1, 0.85), H(0.65, 4.7, 0.85), e), tgt=H(-0.55, 0.0, 1.2), lens=22, fstop=5.6,
                     focus=None, focus_pt=H(-0.5, 0.3, 1.2), shake=0.18)

# --- 13. next night: two lanterns ----------------------------------------------------
@shot('two', 28.20, 29.80, 'dusk')
def s20(st, u, t):
    T = 28.20 + t
    hp = Vector((6.05, 38.0, G + 0.35))
    p = PS.stand(T)
    look = 1 - smooth((T - 28.75) / 0.45)
    PS.add(p, 'Head', -12 * look, 0, 25 * look * (1 if (T % 1.0) < 2 else 1))
    st['hero'] = dict(loc=hp, yaw=-90.0, pose=p, face='relief' if T > 28.7 else 'neutral')
    for j in range(3):
        st['lh2_%d' % j] = LH2_home[j]
    st['lan']['lan_hero'] = (1.0, flicker(T, 3))
    st['lan']['lan_hero2'] = (1.0, flicker(T, 4))
    st.update(ft_dens=0.45, ft_front=6.0, ft_top=6.0, ft_safe=0.0, ft_nscale=0.12, ft_soft=5.0)
    e = ease_in_out(u)
    st['cam'] = dict(pos=vlerp((3.1, 42.3, G + 0.9), (3.5, 41.3, G + 1.05), e), tgt=(6.0, 37.8, G + 1.8), lens=22, fstop=4.0,
                     focus=None, focus_pt=hp + Vector((0, 0, 1.3)), shake=0.25)

@shot('relief', 29.80, 31.34, 'dusk')
def s21(st, u, t):
    T = 29.80 + t
    hp = Vector((6.05, 38.0, G + 0.35))
    p = PS.stand(T)
    PS.add(p, 'Head', -3, 3, -18)
    face = 'relief'
    if 30.55 < T < 30.63:
        face = 'blink'
    st['hero'] = dict(loc=hp, yaw=-90.0, pose=p, face=face)
    for j in range(3):
        st['lh2_%d' % j] = LH2_home[j]
    st['lan']['lan_hero'] = (1.0, flicker(T, 3))
    st['lan']['lan_hero2'] = (1.0, flicker(T, 4))
    st.update(ft_dens=0.45, ft_front=6.0, ft_top=6.0, ft_safe=0.0, ft_nscale=0.12, ft_soft=5.0)
    fpt = hp + Vector((0, 0, 1.52))
    e = ease_in_out(u)
    st['cam'] = dict(pos=vlerp(Vector((3.6, 40.2, G + 1.95)), Vector((3.85, 39.95, G + 1.92)), e), tgt=fpt + Vector((0, 0.12, 0.02)), lens=40, fstop=1.8,
                     focus=None, focus_pt=fpt, shake=0.2)

# ------------------------------------------------------------------ evaluate every frame
SHOTS.sort(key=lambda s: s['f0'])
for a, b in zip(SHOTS, SHOTS[1:]):
    assert a['f1'] + 1 == b['f0'], (a['name'], b['name'])
SHOTS[-1]['f1'] = NFR
print([(s['name'], s['f0'], s['f1']) for s in SHOTS])

kbs = {}

def kb(idb):
    key_ = idb.as_pointer()
    k = kbs.get(key_)
    if k is None:
        k = kbs[key_] = KeyBuffer(idb)
    return k

cam_kb = KeyBuffer(cam)
camd_kb = KeyBuffer(cam.data)
lan_kb = {}
prev_q = None
park = Vector((0, 0, -300))
sis_noise = Noise1D(5)

for s in SHOTS:
    for f in range(s['f0'], s['f1'] + 1):
        t = (f - s['f0']) / 24.0
        u = (f - s['f0']) / max(1, (s['f1'] - s['f0']))
        T = (f - 1) / 24.0
        st = {k: v[3] for k, v in REG.items()}
        st.update(LOOKS[s['look']])
        st['time'] = T
        st['lan'] = {}
        lanterns_default(st, T)
        st['hero'] = None
        s['fn'](st, u, t)
        # params
        for k, (idb, path, idx, dv) in REG.items():
            kb(idb).add(path, idx, f, st.get(k, dv))
        # lanterns
        for L in LANTERNS:
            lit, fl = st['lan'].get(L['name'], (1.0, 1.0))
            v = lit * fl
            for part in ('body', 'candle', 'flame'):
                kb(L[part]).add('color', 0, f, v)
            kb(L['light'].data).add('energy', -1, f, L['energy'] * v)
            sfl = (0.3 + 0.7 * min(1.0, fl)) if lit > 0.02 else 0.0
            kb(L['flame']).add_vec('scale', f, (sfl, sfl, 2.4 * sfl * (0.85 + 0.3 * fl)))
        # hero
        h = st['hero']
        if h is None:
            hero.root_frame(f, park, 0)
            hero.pose_frame(f, {})
            hero.face(f, 'neutral')
        else:
            hero.root_frame(f, h['loc'], h['yaw'])
            hero.pose_frame(f, h['pose'])
            hero.face(f, h['face'])
        # sister always in bed
        sp = PS.stand(T, arms=31.0)
        PS.add(sp, 'Head', -12, 0, 4)
        sis.root_frame(f, SIS_ROOT + Vector((0, 0, 0.0)), 180.0 * 0, pitch_deg=-90.0)
        sis.pose_frame(f, sp)
        sis.face(f, 'asleep')
        # camera
        c = st['cam']
        pos = Vector(c['pos'])
        tgt = Vector(c['tgt'])
        d = tgt - pos
        q = d.to_track_quat('-Z', 'Y')
        amp = c.get('shake', 0.3)
        n1, n2, n3 = Noise1D(201), Noise1D(202), Noise1D(203)
        rx = amp * n1.fbm(T * 1.7, 3) * 1.4
        ry = amp * n2.fbm(T * 1.5, 3) * 1.4
        rz = R(c.get('roll', 0.0)) + R(amp * n3.fbm(T * 1.3, 2) * 0.8)
        kick = 0.0
        ks = list(c.get('kicks', ()))
        if 'kick' in c:
            ks.append(c['kick'][0])
        kamp = c.get('kick_amp', c['kick'][1] if 'kick' in c else 1.2)
        for k0 in ks:
            if T >= k0:
                dd = T - k0
                kick += kamp * math.exp(-dd * 14.0) * math.sin(dd * 60.0)
        qn = Euler((R(rx + kick), R(ry + kick * 0.6), rz)).to_quaternion()
        q = q @ qn
        if prev_q is not None and prev_q.dot(q) < 0:
            q = -q
        prev_q = q.copy()
        cam_kb.add_vec('location', f, pos)
        cam_kb.add_vec('rotation_quaternion', f, q)
        camd_kb.add('lens', -1, f, c['lens'])
        fp = c.get('focus_pt')
        fd = (Vector(fp) - pos).length if fp is not None else (c.get('focus') or d.length)
        # focus distance along view axis
        if fp is not None:
            fwd = q @ Vector((0, 0, -1))
            fd = max(0.05, (Vector(fp) - pos).dot(fwd))
        camd_kb.add('dof.focus_distance', -1, f, fd)
        camd_kb.add('dof.aperture_fstop', -1, f, c.get('fstop', 5.6))

print("evaluated", time.time() - T0)
for k in kbs.values():
    k.flush('LINEAR')
cam_kb.flush('LINEAR')
camd_kb.flush('LINEAR')
hero.flush()
sis.flush()
# shot markers
for s in SHOTS:
    m = sc.timeline_markers.new(s['name'], frame=s['f0'])
print("keyed", time.time() - T0)

bpy.ops.wm.save_as_mainfile(filepath=ROOT + "scene.blend", compress=True)   # `run.mjs build` -> stills / render / final
print("saved", ROOT + "scene.blend", time.time() - T0)
