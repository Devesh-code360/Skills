"""Roblox-style pose functions. Angles in degrees, character space (see lib.Character).
   Limbs: -X swings forward.  Spine/head: +X leans/looks down.  Z yaw: + turns to the character's left."""
import math
from lib import Noise1D, smooth, lerp, clamp

ARM = 26.0   # lower the A-pose arms to the sides


def P():
    return {}


def add(p, b, x=0.0, y=0.0, z=0.0):
    e = p.setdefault(b, [0.0, 0.0, 0.0])
    e[0] += x
    e[1] += y
    e[2] += z
    return p


def blend(a, b, t):
    out = {}
    for k in set(a) | set(b):
        va = a.get(k, [0, 0, 0])
        vb = b.get(k, [0, 0, 0])
        out[k] = [va[i] + (vb[i] - va[i]) * t for i in range(3)]
    return out


_n1 = Noise1D(11)
_n2 = Noise1D(23)
_n3 = Noise1D(37)


def stand(t, seed=0.0, arms=ARM):
    """idle: arms at the sides, breathing, small head motion"""
    p = P()
    add(p, 'LeftArm', 0, arms, 0)
    add(p, 'RightArm', 0, -arms, 0)
    b = math.sin(t * 2 * math.pi * 0.35 + seed)
    add(p, 'Spine02', 1.0 * b)
    add(p, 'Head', 2.0 * _n1(t * 0.8 + seed), 0, 4.0 * _n2(t * 0.6 + seed))
    add(p, 'LeftArm', 1.5 * b, 1.0 * b)
    add(p, 'RightArm', 1.5 * b, -1.0 * b)
    return p


def run(t, speed=1.0, lean=12.0, swing=48.0, leg=38.0, phase=0.0):
    """returns pose, vertical bounce (m)"""
    f = 2.6 * speed  # strides per second (full cycle)
    ph = 2 * math.pi * f * t + phase
    s = math.sin(ph)
    p = P()
    add(p, 'LeftArm', swing * s, ARM - 8, 0)
    add(p, 'RightArm', -swing * s, -(ARM - 8), 0)
    add(p, 'LeftForeArm', -25)
    add(p, 'RightForeArm', -25)
    add(p, 'LeftUpLeg', -leg * s - 4)
    add(p, 'RightUpLeg', leg * s - 4)
    add(p, 'LeftLeg', 20 * max(0.0, math.sin(ph + 1.2)))
    add(p, 'RightLeg', 20 * max(0.0, math.sin(ph + 1.2 + math.pi)))
    add(p, 'Spine02', lean, 0, 6 * s)
    add(p, 'Spine', 0, 0, 5 * s)
    add(p, 'Head', -lean * 0.6, 0, -8 * s)
    bounce = 0.07 * abs(math.cos(ph))
    return p, bounce


def walk(t, speed=1.0, phase=0.0):
    f = 1.7 * speed
    ph = 2 * math.pi * f * t + phase
    s = math.sin(ph)
    p = P()
    add(p, 'LeftArm', 28 * s, ARM, 0)
    add(p, 'RightArm', -28 * s, -ARM, 0)
    add(p, 'LeftUpLeg', -26 * s)
    add(p, 'RightUpLeg', 26 * s)
    add(p, 'Spine02', 3, 0, 3 * s)
    bounce = 0.035 * abs(math.cos(ph))
    return p, bounce


def flashlight(t, aim_pitch=0.0, aim_yaw=0.0, both=True, shake=1.0):
    """right arm extended forward holding the flashlight, left hand supporting."""
    p = P()
    j = 1.2 * shake
    add(p, 'RightArm', -84 - aim_pitch + j * _n1(t * 9), -34 + j * _n2(t * 8), 0 + aim_yaw + j * _n3(t * 7))
    add(p, 'RightForeArm', -4)
    if both:
        add(p, 'LeftArm', -70 - aim_pitch * 0.8, 46, 0 + aim_yaw)
        add(p, 'LeftForeArm', -30, 0, -25)
    else:
        add(p, 'LeftArm', 0, ARM, 0)
    add(p, 'Spine02', 4)
    return p


def sit_floor(p=None):
    p = p if p is not None else P()
    add(p, 'LeftUpLeg', -84, 0, 0)
    add(p, 'RightUpLeg', -84, 0, 0)
    add(p, 'LeftLeg', 0)
    add(p, 'RightLeg', 0)
    return p
