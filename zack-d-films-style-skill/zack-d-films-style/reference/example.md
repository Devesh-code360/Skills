# The Whale example, file by file (`template/scene/`)

How it runs: `run.mjs build <project>` starts Blender headless with `scene/build.py`; it builds every set, keys every
shot and saves `<project>/scene.blend`. Unlike a one-camera film, this file holds **one Blender scene per shot**
(`S01`…`S30`), each with its own frame range, camera, world and colour grade, sharing the same objects through
collections. `render` renders every shot scene in order into one frames folder (`blender/shots.py` finds them by
name or by a `kit_shot` property), and `stills <dir> 300` renders frame 300 from whichever shot contains it.
Frames = seconds × 24 + 1 (`lib.sec2f`).

## The files
| file | what is in it | for a new story |
|---|---|---|
| `lib.py` | `ROOT` / `ASSETS` paths, timing and easing (`sec2f`, `smooth`, `ease`, `lerp`, `vlerp`), collections (`coll`, `put`), materials (`mat_basic`, `mat_emit`, `NB` node builder, `mat_new`), `import_glb`, `import_char` (a Meshy rig, cached so it can be duplicated), **`pose(arm, spec)`**, `key_obj`, mesh builders (`loft`, `prim`, `join`), `text_obj` (3D text for labels) | keep |
| `poses.py` | the pose library as **bone directions**: `swim(t)`, `reach`, `kneel_look_back`, `curled`, `tumble`, `lying`, `hauled`, `lean_reach`, `kneel_tend` | keep, add poses |
| `sets.py` | `make_worlds()` (one gradient world per mood), materials (sand with caustics, rock, kelp, light shafts, the underside of the surface, bubbles, fish, flesh, baleen…), Geometry Nodes (`gn_school` fish, `gn_bubbles`, `gn_spray`, `gn_snow`, `gn_sway` kelp), and one builder per set: `build_underwater`, `build_mouth`, `build_shark`, `build_memory`, `build_surface`, `build_xsec` (the cross-section with the ruler and its "45 Feet" label) | replace the builders, reuse the materials and GN |
| `build.py` | collections -> sets -> whale (+ an x-ray copy) -> boat -> characters and their gear -> the shot table -> `shot_SNN()` functions -> grades and compositing -> one scene per shot -> save | rewrite the story parts |

## build.py, in order
1. **Collections** (`NAMES`): one per set and per actor (`uw`, `mouth`, `xsec`, `surface`, `diver`, `gear`,
   `whale`, `whale_xray`, `boat`, `outline`…). A shot scene links only the collections it needs.
2. **Actors:** the whale (scaled to 14 m, an x-ray copy with a glowing see-through material, `key_whale` opens and
   closes its jaw and points its mouth), the boat (`key_boat` bobs it on the swell), the diver and the deckhand
   (`import_char`), the diver's gear built in code and parented to bones (mask, regulator, fins, bubbles, a dive
   light), and **the gold outline**: an inverted-hull copy of the diver with an emissive gold material, faded in by
   `OUTLINE_FADE` in the shots where he matters.
3. **The shot table:**
   ```python
   CUTS = [("S01", 0.0), ("S02", 0.8), ("S03", 1.7), ...]          # name, start in seconds (next start = end)
   SHOT_SPEC = {"S03": (["xsec", "diver", "gear"], "xsec", "xsec"),  # collections, world, grade
                ...}
   ```
   Read the cut times from `data/captions.json` / `data/words.json`: one shot per caption phrase.
4. **Shot functions:** one `shot_SNN()` per shot. `for f, u, p in frames(n):` walks its frames (`u` = seconds into
   the shot, `p` = 0..1), and keys `key_cam(cam, f, loc, target, lens, focus, fstop, roll, shake)`, the actors
   (`key_diver(f, loc, rot, poses.swim(t))`, `key_deck`, `key_whale`, `key_boat`), the fish school, bubbles, lights
   (`shot_light`), colours. Keep the camera moving a little in every shot (`shake` 0.004–0.01, a slow push).
5. **Grades:** `GRADES[name] = (lift, gamma, gain, saturation, (bloom threshold, strength), vignette, dispersion)`;
   `make_comp(scene, grade)` builds each shot's compositor (bloom, grade, vignette, a little lens dispersion).
   The colour theme of the story lives here.
6. **One scene per shot:** each gets its frame range, linked collections, camera, world, render settings
   (`setup_render`: EEVEE, 16 samples, 1080×1920, JPEG) and compositor. `MASTER` keeps everything for inspection.

## Posing a character here
`lib.pose(arm, {bone: direction})`: each bone points along a direction in the **character's** frame (+X = his
left, −Y = forward / his face, +Z = up); bones you leave out keep their parent's orientation. `twist={bone: deg}`
turns a bone about its own axis. So "arm straight forward" is `"RightArm": (0, -1, 0)`; "looking up" is
`"Head": (0, -0.3, 1)`. Combine with the character's root rotation (`key_diver(f, loc, rot, spec)`): a swimmer is
the whole armature rotated 90° about X. Always check a new pose with a still.

## Making it feel like the style
- Cut on the caption phrases; most shots last 0.6–1.5 s, a reveal or a wide may hold 2–3 s.
- Alternate scales: extreme close-up (eye, hand, bubbles) -> medium -> a wide or an explaining shot.
- Depth of field on close-ups (fstop 1.8–2.8), haze or volumes behind; sun rays from above underwater.
- The explaining shot is clean: a plain gradient world, the cut-away object, the ruler growing to its length, the
  label in white.
