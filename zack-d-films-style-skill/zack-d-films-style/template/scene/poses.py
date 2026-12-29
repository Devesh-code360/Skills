"""Pose library. Directions in character frame: +X = character's left, -Y = forward (face), +Z = up."""
import math
from mathutils import Vector as V


def _n(*a):
    return V(a).normalized()


def swim(t=0.0, kick=1.0, arms="hover", look=0.75):
    """Horizontal swimmer (armature rotated 90deg about X). t in seconds for the kick cycle."""
    ph = 2 * math.pi * t / 1.3
    k = math.sin(ph) * 0.28 * kick
    k2 = math.sin(ph + 0.9) * 0.25 * kick
    s = {
        "Spine02": _n(0, 0.05, 1), "Spine01": _n(0, 0.12, 1), "Spine": _n(0, 0.2, 1),
        "neck": _n(0, 0.55 * look, 1), "Head": _n(0, 1.25 * look, 1),
        "LeftUpLeg": _n(0.12, 0.12 + k, -1), "RightUpLeg": _n(-0.12, 0.12 - k, -1),
        "LeftLeg": _n(0.12, 0.45 + k2, -1), "RightLeg": _n(-0.12, 0.45 - k2, -1),
        "LeftFoot": _n(0.1, 0.9 + k2, -1), "RightFoot": _n(-0.1, 0.9 - k2, -1),
        "LeftToeBase": _n(0.05, 0.6, -1), "RightToeBase": _n(-0.05, 0.6, -1),
    }
    if arms == "hover":
        s.update({
            "LeftArm": _n(0.45, -0.75, 0.35), "LeftForeArm": _n(0.1, -0.55, 0.85), "LeftHand": _n(0.0, -0.4, 1),
            "RightArm": _n(-0.45, -0.75, 0.35), "RightForeArm": _n(-0.1, -0.55, 0.85), "RightHand": _n(0.0, -0.4, 1),
        })
    elif arms == "tucked":
        s.update({
            "LeftArm": _n(0.35, -0.5, -0.6), "LeftForeArm": _n(-0.2, -0.8, 0.3), "LeftHand": _n(-0.4, -0.6, 0.4),
            "RightArm": _n(-0.35, -0.5, -0.6), "RightForeArm": _n(0.2, -0.8, 0.3), "RightHand": _n(0.4, -0.6, 0.4),
        })
    return s


def reach(t=0.0, r=1.0):
    """Swimmer reaching his right hand down/forward to grab (r=0 hover .. 1 fully reaching)."""
    s = swim(t, kick=0.35)
    a = V((-0.45, -0.75, 0.35)).lerp(V((-0.25, -0.75, 0.6)), r).normalized()
    f = V((-0.1, -0.55, 0.85)).lerp(V((0.05, -0.55, 0.85)), r).normalized()
    s["RightArm"] = a
    s["RightForeArm"] = f
    s["RightHand"] = _n(0.05, -0.7, 0.7)
    return s


def kneel_look_back(t=0.0, turn=0.0):
    """Kneeling on the sea floor, upright, optionally turning head over the shoulder."""
    br = math.sin(t * 2 * math.pi / 3.0) * 0.02
    return {
        "Spine02": _n(0, -0.1, 1), "Spine01": _n(0, -0.15, 1), "Spine": _n(0, -0.1 + br, 1),
        "neck": _n(0.0, 0.0, 1), "Head": _n(-0.25 * turn, 0.1 * turn, 1),
        "LeftUpLeg": _n(0.15, -1, -0.15), "RightUpLeg": _n(-0.15, -1, -0.25),
        "LeftLeg": _n(0.1, 0.25, -1), "RightLeg": _n(-0.1, 0.3, -1),
        "LeftFoot": _n(0.05, 1, -0.2), "RightFoot": _n(-0.05, 1, -0.2),
        "LeftArm": _n(0.5, -0.6, -0.55), "LeftForeArm": _n(0.1, -0.95, -0.1), "LeftHand": _n(0, -1, -0.2),
        "RightArm": _n(-0.5, -0.6, -0.55), "RightForeArm": _n(-0.1, -0.95, -0.1), "RightHand": _n(0, -1, -0.2),
    }


def curled(t=0.0, breath=1.0, head_up=0.0, arm_reach=0.0):
    """Huddled inside the mouth: knees up, arms near chest; arm_reach raises right arm forward."""
    b = math.sin(t * 2 * math.pi / 3.2) * 0.04 * breath
    s = {
        "Spine02": _n(0, -0.25, 1), "Spine01": _n(0, -0.35 - b, 1), "Spine": _n(0, -0.3 - b, 1),
        "neck": _n(0, -0.25 + 0.5 * head_up, 1), "Head": _n(0, -0.25 + 0.75 * head_up, 1),
        "LeftUpLeg": _n(0.25, -1, 0.45), "RightUpLeg": _n(-0.25, -1, 0.35),
        "LeftLeg": _n(0.05, 0.1, -1), "RightLeg": _n(-0.05, 0.2, -1),
        "LeftFoot": _n(0.05, -0.4, -1), "RightFoot": _n(-0.05, -0.3, -1),
        "LeftArm": _n(0.35, -0.75, -0.4), "LeftForeArm": _n(-0.35, -0.85, 0.35), "LeftHand": _n(-0.4, -0.6, 0.5),
        "RightArm": _n(-0.35, -0.75, -0.4), "RightForeArm": _n(0.35, -0.85, 0.35), "RightHand": _n(0.4, -0.6, 0.5),
    }
    if arm_reach > 0:
        s["RightArm"] = V(s["RightArm"]).lerp(_n(-0.25, -1, 0.25), arm_reach).normalized()
        s["RightForeArm"] = V(s["RightForeArm"]).lerp(_n(-0.05, -1, 0.15), arm_reach).normalized()
        s["RightHand"] = V(s["RightHand"]).lerp(_n(0.0, -1, 0.0), arm_reach).normalized()
    return s


def tumble(t=0.0):
    """Limp, flailing pose for being spat out."""
    w = math.sin(t * 7) * 0.3
    return {
        "Spine02": _n(0, 0.15, 1), "Spine01": _n(0, 0.2, 1), "Spine": _n(0, 0.25, 1),
        "neck": _n(0, 0.3, 1), "Head": _n(0.1, 0.4, 1),
        "LeftArm": _n(1, 0.2 + w, 0.5), "LeftForeArm": _n(0.6, -0.2, 1), "LeftHand": _n(0.3, 0, 1),
        "RightArm": _n(-1, 0.1 - w, 0.6), "RightForeArm": _n(-0.6, 0.3, 1), "RightHand": _n(-0.3, 0, 1),
        "LeftUpLeg": _n(0.35, -0.4 + w, -1), "RightUpLeg": _n(-0.3, 0.2 - w, -1),
        "LeftLeg": _n(0.2, 0.4, -1), "RightLeg": _n(-0.2, 0.6, -1),
        "LeftFoot": _n(0.1, 1, -1), "RightFoot": _n(-0.1, 1, -1),
    }


def lying(t=0.0, breath=1.0):
    """On his back (armature rotated -90deg about X): relaxed, one hand on chest; chest breathing."""
    b = (0.5 + 0.5 * math.sin(t * 2 * math.pi / 2.2)) * 0.06 * breath
    return {
        "Spine02": _n(0, 0.0, 1), "Spine01": _n(0, -0.05 - b, 1), "Spine": _n(0, 0.05 + b, 1),
        "neck": _n(-0.05, 0.1, 1), "Head": _n(-0.25, 0.15, 1),
        "LeftArm": _n(0.75, 0.15, -0.65), "LeftForeArm": _n(0.45, -0.35, -0.8), "LeftHand": _n(0.3, -0.3, -0.9),
        "RightArm": _n(-0.35, -0.55, -0.75), "RightForeArm": _n(0.9, -0.4, 0.2), "RightHand": _n(0.9, -0.3, 0.3),
        "LeftUpLeg": _n(0.2, -0.35, -1), "RightUpLeg": _n(-0.12, -0.05, -1),
        "LeftLeg": _n(0.15, 0.25, -1), "RightLeg": _n(-0.12, 0.05, -1),
        "LeftFoot": _n(0.25, -0.6, -0.6), "RightFoot": _n(-0.25, -0.7, -0.5),
    }


def hauled(t=0.0, lift=0.0):
    """Diver being pulled up by the arms: arms raised overhead toward the crewmate."""
    return {
        "Spine02": _n(0, 0.1, 1), "Spine01": _n(0, 0.1, 1), "Spine": _n(0, 0.1, 1),
        "neck": _n(0, -0.1, 1), "Head": _n(0, -0.2 + 0.4 * lift, 1),
        "LeftArm": _n(0.3, -0.35, 1), "LeftForeArm": _n(0.15, -0.3, 1), "LeftHand": _n(0.1, -0.2, 1),
        "RightArm": _n(-0.3, -0.35, 1), "RightForeArm": _n(-0.15, -0.3, 1), "RightHand": _n(-0.1, -0.2, 1),
        "LeftUpLeg": _n(0.1, -0.2 - 0.6 * lift, -1), "RightUpLeg": _n(-0.1, 0.1, -1),
        "LeftLeg": _n(0.1, 0.3, -1), "RightLeg": _n(-0.1, 0.3, -1),
        "LeftFoot": _n(0.05, 0.8, -1), "RightFoot": _n(-0.05, 0.8, -1),
    }


def lean_reach(t=0.0, lean=1.0, pull=0.0):
    """Deckhand bending over the gunwale, both arms reaching down (pull=1 arms drawn back up)."""
    l = lean
    return {
        "Spine02": _n(0, -0.35 * l, 1), "Spine01": _n(0, -0.9 * l, 1), "Spine": _n(0, -1.2 * l, 1),
        "neck": _n(0, -1.0 * l, 1), "Head": _n(0, -0.6 * l - 0.3, 1),
        "LeftArm": V((0.25, -0.9, -0.9)).lerp(V((0.35, -0.6, 0.1)), pull).normalized(),
        "LeftForeArm": V((0.05, -0.7, -1)).lerp(V((-0.15, -0.9, 0.5)), pull).normalized(),
        "LeftHand": _n(0, -0.5, -1),
        "RightArm": V((-0.25, -0.9, -0.9)).lerp(V((-0.35, -0.6, 0.1)), pull).normalized(),
        "RightForeArm": V((-0.05, -0.7, -1)).lerp(V((0.15, -0.9, 0.5)), pull).normalized(),
        "RightHand": _n(0, -0.5, -1),
        "LeftUpLeg": _n(0.12, 0.25 * l, -1), "RightUpLeg": _n(-0.12, 0.35 * l, -1),
        "LeftLeg": _n(0.08, -0.05, -1), "RightLeg": _n(-0.08, 0.0, -1),
        "LeftFoot": _n(0.0, -1, -0.3), "RightFoot": _n(0.0, -1, -0.3),
    }


def kneel_tend(t=0.0):
    """Deckhand kneeling beside the diver, one hand on his chest."""
    return {
        "Spine02": _n(0, -0.3, 1), "Spine01": _n(0, -0.5, 1), "Spine": _n(0, -0.6, 1),
        "neck": _n(0, -0.7, 1), "Head": _n(0, -0.9, 1),
        "LeftUpLeg": _n(0.15, -1, -0.1), "RightUpLeg": _n(-0.15, -0.2, -1),
        "LeftLeg": _n(0.1, 0.1, -1), "RightLeg": _n(-0.1, 1, -0.15),
        "LeftFoot": _n(0, -1, -0.2), "RightFoot": _n(0, 0.3, -1),
        "LeftArm": _n(0.3, -0.7, -0.6), "LeftForeArm": _n(0.0, -0.8, -0.6), "LeftHand": _n(0, -0.6, -0.8),
        "RightArm": _n(-0.4, -0.5, -0.75), "RightForeArm": _n(-0.1, -0.7, -0.7), "RightHand": _n(0, -0.6, -0.8),
    }
