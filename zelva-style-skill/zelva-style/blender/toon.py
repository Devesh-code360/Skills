"""toon.py: the Zelva Style drawn look on real 3D in Blender (EEVEE). Import inside Blender.

  import toon
  toon.look()                                   # Standard colours, dark world, no AgX wash
  m = toon.material("skin", "#F2A08C", shadow="#7A4A86")
  toon.outline(obj, 0.006)                      # thick ink line around everything (inverted hull)
  toon.human(body, rig, palette)                # every MakeHuman part -> flat colours + outline

How the drawn look works: each material asks the lights how bright it is (Shader to RGB), cuts that into
2 hard bands (lit / shadow, no gradients), keeps the LIGHT'S colour on the lit side (a red alarm turns the
lit side red), paints the shadow side one cool violet tone, adds a thin warm rim where the surface turns away,
and a dark hull around the mesh draws the outline. Textures are posterised to a few flat colours with a
constant colour ramp, so fabric and skin read as large flat fills.
"""
import bpy, math


def hexrgb(h, a=1.0):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*lin, a)


def look(world="#141632", exposure=0.0):
    sc = bpy.context.scene
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
    sc.view_settings.exposure = exposure
    w = sc.world or bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = hexrgb(world); bg.inputs[1].default_value = 1.0
    e = sc.eevee
    e.use_shadows = True
    for attr, v in (("shadow_ray_count", 1), ("shadow_step_count", 6), ("use_raytracing", False)):
        if hasattr(e, attr):
            setattr(e, attr, v)


def material(name, color="#CCCCCC", shadow=None, rim="#FFB070", rim_width=0.12, band=0.30, mid=None,
             tex=None, poster=None, alpha_tex=None, emit=None, emit_strength=1.0):
    """color: lit fill. shadow: the one shadow tone (default = color x cool violet). mid: optional 3rd band.
    tex: an image whose colours replace `color`; poster: [(pos, hex), ...] constant ramp that flattens tex to fills.
    alpha_tex: image whose alpha cuts the surface (hair cards, lashes). emit: a flat glowing colour (screens)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; N = nt.nodes.new
    out = N("ShaderNodeOutputMaterial")
    if emit:
        em = N("ShaderNodeEmission"); em.inputs["Color"].default_value = hexrgb(emit)
        em.inputs["Strength"].default_value = emit_strength; L(em.outputs[0], out.inputs["Surface"]); return m
    # base colour: flat, or a texture flattened by a constant ramp
    if tex:
        ti = N("ShaderNodeTexImage"); ti.image = tex if not isinstance(tex, str) else bpy.data.images.load(tex)
        if poster:
            bw = N("ShaderNodeRGBToBW"); rp = N("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"
            els = rp.color_ramp.elements
            els[0].position, els[0].color = poster[0][0], hexrgb(poster[0][1])
            els[1].position, els[1].color = poster[1][0], hexrgb(poster[1][1])
            for pos, hx in poster[2:]:
                e = els.new(pos); e.color = hexrgb(hx)
            L(ti.outputs["Color"], bw.inputs[0]); L(bw.outputs[0], rp.inputs[0]); base = rp.outputs["Color"]
        else:
            base = ti.outputs["Color"]
    else:
        rgb = N("ShaderNodeRGB"); rgb.outputs[0].default_value = hexrgb(color); base = rgb.outputs[0]
    # light: how much and what colour
    dif = N("ShaderNodeBsdfDiffuse"); dif.inputs["Color"].default_value = (1, 1, 1, 1)
    s2r = N("ShaderNodeShaderToRGB"); L(dif.outputs[0], s2r.inputs[0])
    lum = N("ShaderNodeRGBToBW"); L(s2r.outputs["Color"], lum.inputs[0])
    ramp = N("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = band; ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    if mid:
        e = ramp.color_ramp.elements.new(band * 0.45); e.color = (mid, mid, mid, 1)
    L(lum.outputs[0], ramp.inputs[0])
    # light colour, normalised (keeps the hue of the alarm / the screen, not its brightness)
    mx = N("ShaderNodeMath"); mx.operation = "MAXIMUM"; mx.inputs[1].default_value = 0.08; L(lum.outputs[0], mx.inputs[0])
    hue = N("ShaderNodeVectorMath"); hue.operation = "DIVIDE"; L(s2r.outputs["Color"], hue.inputs[0]); L(mx.outputs[0], hue.inputs[1])
    cl = N("ShaderNodeMix"); cl.data_type = "RGBA"; cl.blend_type = "MIX"; cl.inputs["Factor"].default_value = 0.55
    cl.inputs[6].default_value = (1, 1, 1, 1); L(hue.outputs[0], cl.inputs[7])       # half white, half light hue
    lit = N("ShaderNodeMix"); lit.data_type = "RGBA"; lit.blend_type = "MULTIPLY"; lit.inputs["Factor"].default_value = 1
    L(base, lit.inputs[6]); L(cl.outputs[2], lit.inputs[7])
    sh = N("ShaderNodeMix"); sh.data_type = "RGBA"; sh.blend_type = "MULTIPLY"; sh.inputs["Factor"].default_value = 1
    L(base, sh.inputs[6]); sh.inputs[7].default_value = hexrgb(shadow) if shadow and not tex else hexrgb("#6A68B8")
    if shadow and not tex:                                           # explicit shadow colour replaces the multiply
        sh.blend_type = "MIX"; L(base, sh.inputs[6]); sh.inputs[7].default_value = hexrgb(shadow)
    mixc = N("ShaderNodeMix"); mixc.data_type = "RGBA"; L(ramp.outputs["Color"], mixc.inputs["Factor"])
    L(sh.outputs[2], mixc.inputs[6]); L(lit.outputs[2], mixc.inputs[7])
    col = mixc.outputs[2]
    if rim:                                                          # thin warm edge on the lit side
        lw = N("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
        rr = N("ShaderNodeValToRGB"); rr.color_ramp.interpolation = "CONSTANT"
        rr.color_ramp.elements[1].position = 1 - rim_width; L(lw.outputs["Facing"], rr.inputs[0])
        rm = N("ShaderNodeMath"); rm.operation = "MULTIPLY"; L(rr.outputs["Color"], rm.inputs[0]); L(ramp.outputs["Color"], rm.inputs[1])
        ra = N("ShaderNodeMix"); ra.data_type = "RGBA"; ra.blend_type = "MIX"; L(rm.outputs[0], ra.inputs["Factor"])
        L(col, ra.inputs[6]); ra.inputs[7].default_value = hexrgb(rim); col = ra.outputs[2]
    em = N("ShaderNodeEmission"); L(col, em.inputs["Color"])
    if alpha_tex:
        at = N("ShaderNodeTexImage"); at.image = alpha_tex if not isinstance(alpha_tex, str) else bpy.data.images.load(alpha_tex)
        tr = N("ShaderNodeBsdfTransparent"); mix = N("ShaderNodeMixShader")
        L(at.outputs["Alpha"], mix.inputs[0]); L(tr.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2])
        L(mix.outputs[0], out.inputs["Surface"])
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "DITHERED"
    else:
        L(em.outputs[0], out.inputs["Surface"])
    return m


_ink = {}


def ink(color="#1E1A2A"):
    if color not in _ink:
        m = bpy.data.materials.new("ink_" + color); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission")
        e.inputs["Color"].default_value = hexrgb(color); nt.links.new(e.outputs[0], o.inputs["Surface"])
        m.use_backface_culling = True
        if hasattr(m, "use_backface_culling_shadow"):
            m.use_backface_culling_shadow = True
        _ink[color] = m
    return _ink[color]


def outline(obj, thickness=0.006, color="#1E1A2A"):
    """Inverted hull: a slightly bigger, inside-out copy of the surface drawn in ink, culled from the front, so
    only a clean line shows around the silhouette and on overlaps. Goes last in the stack (after the armature)."""
    if obj.type != "MESH" or not obj.data.materials:
        return
    obj.data.materials.append(ink(color))
    s = obj.modifiers.new("outline", "SOLIDIFY")
    s.thickness = thickness; s.offset = 1.0; s.use_flip_normals = True; s.use_rim = False
    s.material_offset = len(obj.data.materials) - 1; s.use_quality_normals = True
    if hasattr(s, "material_offset_rim"):
        s.material_offset_rim = len(obj.data.materials) - 1


def _first_image(m):
    for n in m.node_tree.nodes if m and m.use_nodes else []:
        if n.bl_idname == "ShaderNodeTexImage" and n.image:
            return n.image
    return None


def human(body, rig, pal, line=0.0055):
    """MakeHuman body + its clothes/hair/eyes -> flat Zelva Style colours. pal keys: skin, skin_shadow, hair, cloth_poster
    (constant ramp for the clothes texture), shoes, brows, eyes ('tex' keeps the iris texture flat), rim."""
    rim = pal.get("rim", "#FFB070")
    kids = [o for o in rig.children_recursive if o.type == "MESH"] if rig else [body]
    for o in kids:
        nm = o.name.lower(); old = o.data.materials[0] if o.data.materials else None; img = _first_image(old)
        if o == body or nm == body.name.lower():
            m = material("skin", pal["skin"], shadow=pal["skin_shadow"], rim=rim)
        elif "eyelash" in nm:                                    # solid ink = the thick drawn upper-lid line
            m = material("lashes", "#1E1A2A", shadow="#1E1A2A", rim=None)
        elif "eyebrow" in nm:
            m = material("brows", pal.get("brows", "#2A1E1E"), shadow=pal.get("brows", "#2A1E1E"), rim=None, alpha_tex=img)
        elif "short" in nm or "hair" in nm or "long" in nm or "bob" in nm or "afro" in nm or "braid" in nm or "ponytail" in nm:
            m = material("hair", pal["hair"], shadow=pal.get("hair_shadow", "#1E1A2A"), rim=rim, alpha_tex=img)
        elif "high-poly" in nm or "eye" in nm:
            # drawn eyes: the photo texture flattened to black pupil / one iris colour / white, cornea cut away
            m = material("eyes", tex=img, rim=None, band=0.02, alpha_tex=img,
                         poster=[(0.0, "#120E1C"), (0.10, pal.get("iris", "#3E78C8")), (0.32, "#7FB0E8"), (0.42, "#FFFFFF")])
        elif "teeth" in nm or "tongue" in nm:
            m = material("teeth", "#F4EEE6", shadow="#9A90B8", rim=None)
        elif "shoe" in nm:
            m = material("shoes", pal.get("shoes", "#2A2526"), shadow="#141018", rim=rim)
        else:
            m = material("cloth_" + nm, tex=img, poster=pal["cloth_poster"], rim=rim)
        o.data.materials.clear(); o.data.materials.append(m)
        if not any(k in nm for k in ("eyebrow", "eyelash", "high-poly", "teeth", "tongue")):
            outline(o, line if o == body else line * 0.9)


# ---------------------------------------------------------------------------------------------- drawn details
def rest_coords(obj):
    """Vertex positions with the shape keys (body targets) mixed in, before the armature: the skin's own space."""
    import numpy as np
    n = len(obj.data.vertices); co = np.empty(n * 3, np.float32); obj.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    sk = obj.data.shape_keys
    if sk:
        base = np.empty(n * 3, np.float32); sk.key_blocks[0].data.foreach_get("co", base); base = base.reshape(-1, 3)
        co = base.copy()
        for kb in sk.key_blocks[1:]:
            if kb.value and not kb.mute:
                k = np.empty(n * 3, np.float32); kb.data.foreach_get("co", k); co += kb.value * (k.reshape(-1, 3) - base)
    return co


def group_center(obj, co, name):
    import numpy as np
    gi = obj.vertex_groups[name].index
    idx = [v.index for v in obj.data.vertices if any(g.group == gi and g.weight > 0.3 for g in v.groups)]
    return co[idx].mean(0) if idx else None, idx


def blush(body, cheeks=0.85, nose=0.7, ears=0.8, color="#D9405A"):
    """The Zelva Style flushed face: soft red on the cheeks, the tip of the nose and the ears, stored on the skin as a
    vertex attribute (so it moves with every expression) and mixed into the skin colour before the toon bands."""
    import numpy as np
    co = rest_coords(body)
    le, _ = group_center(body, co, "joint-l-eye"); re_, _ = group_center(body, co, "joint-r-eye")
    mo, _ = group_center(body, co, "joint-mouth"); _, ear_idx = group_center(body, co, "ears")
    # MakeHuman faces -Y in object space? find the forward axis from eyes vs head joint
    hd, _ = group_center(body, co, "joint-head")
    eyes = (le + re_) / 2; fwd = eyes - hd; fwd[2] = 0; fwd /= np.linalg.norm(fwd)
    side = le - re_; iod = np.linalg.norm(side); side /= iod
    w = np.zeros(len(co), np.float32)
    for s in (+1, -1):                                  # cheeks: below and outside each eye, on the front surface
        c = eyes + s * side * iod * 0.62 + np.array([0, 0, -1]) * iod * 0.62 + fwd * iod * 0.15
        d = np.linalg.norm(co - c, axis=1); w = np.maximum(w, cheeks * np.exp(-(d / (iod * 0.42)) ** 2))
    # nose tip: the most forward point between the eyes and the mouth
    mid = (eyes + mo) / 2; near = np.linalg.norm(co - mid, axis=1) < iod * 0.9
    tip = co[near][np.argmax(co[near] @ fwd)]
    d = np.linalg.norm(co - tip, axis=1); w = np.maximum(w, nose * np.exp(-(d / (iod * 0.28)) ** 2))
    w[ear_idx] = np.maximum(w[ear_idx], ears)
    a = body.data.attributes.get("blush") or body.data.attributes.new("blush", "FLOAT", "POINT")
    a.data.foreach_set("value", w)
    m = body.data.materials[0]; nt = m.node_tree
    rgb = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeRGB")
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "blush"
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MIX"
    nt.links.new(at.outputs["Fac"], mx.inputs["Factor"]); mx.inputs[6].default_value = rgb.outputs[0].default_value
    mx.inputs[7].default_value = hexrgb(color)
    for l in list(rgb.outputs[0].links):
        nt.links.new(mx.outputs[2], l.to_socket)
    return w


def lineart(objs, radius=0.0012, color="#1E1A2A", crease_deg=120, name="ink_lines"):
    """Drawn interior lines (nose, lips, eyelids, ears, folds) with Line Art: a Grease Pencil object that traces
    creases and contours of `objs` from the active camera every frame. Complements the inverted-hull outline."""
    col = bpy.data.collections.new(name + "_src"); bpy.context.scene.collection.children.link(col)
    for o in objs:
        col.objects.link(o)
    col.hide_render = False
    gpd = bpy.data.grease_pencils.new(name); ob = bpy.data.objects.new(name, gpd)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new(name + "_mat"); bpy.data.materials.create_gpencil_data(mat)
    mat.grease_pencil.color = hexrgb(color); gpd.materials.append(mat)
    gpd.layers.new("lines")
    m = ob.modifiers.new("lineart", "LINEART")
    m.source_type = "COLLECTION"; m.source_collection = col
    m.target_layer = "lines"; m.target_material = mat
    m.radius = radius; m.crease_threshold = math.radians(crease_deg)
    m.use_crease = True; m.use_contour = True; m.use_intersection = False; m.use_material = False
    m.use_edge_mark = False; m.use_loose = False
    return ob
