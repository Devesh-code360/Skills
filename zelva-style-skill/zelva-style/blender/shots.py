"""Which scenes make the film, and test-size settings. Shared by render_anim.py and stills.py.

A film is either ONE scene (cameras switch on timeline markers) or several shot scenes, one per shot, each with its own
frame range in film frames (scenes tagged kit_shot = True, or named S01, S02, ...). Both kinds render the same way.
"""
import bpy, re


def shot_scenes():
    tagged = [s for s in bpy.data.scenes if s.get("kit_shot")]
    named = [s for s in bpy.data.scenes if re.match(r"^S\d+", s.name)]
    scs = tagged or named or [bpy.context.scene]
    return sorted(scs, key=lambda s: (s.frame_start, s.name))


def film_range():
    scs = shot_scenes()
    return min(s.frame_start for s in scs), max(s.frame_end for s in scs)


def scene_for(f):
    for s in shot_scenes():
        if s.frame_start <= f <= s.frame_end:
            return s
    return None


def prepare(sc, pct=100, samples=None, jpeg=True):
    """Size, samples and file type for one scene. Compositor blurs are scaled with the size so tests look the same."""
    sc.render.resolution_percentage = pct
    if samples:
        sc.eevee.taa_render_samples = samples
    im = sc.render.image_settings
    if jpeg:
        im.file_format = "JPEG"; im.quality = 92
    else:
        im.file_format = "PNG"
    sc.render.use_file_extension = True
    if pct != 100:
        tree = getattr(sc, "compositing_node_group", None) or getattr(sc, "node_tree", None)
        if tree:
            for nd in tree.nodes:
                try:
                    if nd.bl_idname == "CompositorNodeBlur" and "Size" in nd.inputs:
                        v = nd.inputs["Size"].default_value
                        nd.inputs["Size"].default_value = (v[0] * pct / 100, v[1] * pct / 100)
                    elif nd.bl_idname == "CompositorNodeDilateErode" and "Size" in nd.inputs:
                        nd.inputs["Size"].default_value = max(1, round(nd.inputs["Size"].default_value * pct / 100))
                except Exception:
                    pass
