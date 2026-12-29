# The Petrov example, part by part (`template/scene/build.py`)

How it runs: `run.mjs build <project>` starts Blender headless with `scene/build.py`. The script builds everything,
saves `<project>/scene.blend` and exits. `stills`, `render` and `final` all work from that saved file. It is **one
Blender scene**; the cameras switch on timeline markers (`bs.cut(frame, cam)`). Global frame = seconds × 24 + 1
(`G(t)` in the script). The docstring at the top is the shot list: keep that habit for every new story.

The example has one quirk you should not copy: its first 7 s section was made first, keyed in its own frames 1–166
and then shifted to start at frame 95. Key new stories directly in global frames.

## The parts, top to bottom
| section | what it does | keep / change for a new story |
|---|---|---|
| header | `SKILL` path, `sys.path` to `blender/`, imports `bs` and `toon`; `H` = the project folder | keep |
| `bs.reset()`, `bs.setup(...)`, `toon.look(world=...)` | empty scene, 1080×1920, fps, EEVEE samples, Standard colours, world colour | keep; frames = film length |
| helpers `imp`, `tex_of`, `toonify`, `split`, `place`, `emit`, `key_val` | import a GLB from `assets/`, give a mesh the toon material + outline, cut a part off a mesh by position, place / scale, emission material, key a socket | keep |
| **Petrov: picture -> Meshy rigged mesh** | imports the GLB, deletes `Icosphere`, straightens limb bones to their children, rotation mode XYZ | keep, change the file name |
| ear / mouth points | finds his ear and mouth on the mesh in the Head bone's space, so a phone handset can follow his head | only if someone holds a phone or eats/drinks |
| **drawn expressions** | `BOX`, a `faceproj` UV made by projecting the face polygons straight from the front through `BOX`, a face material with one image per expression chained through Mix nodes (`EXPR`), `expression(f, name)` and `blink(f)` | keep; set `BOX` and the face folder; list your expressions |
| the set | `desk.glb` (the phone is split off it and rebuilt from cylinders so the receiver can be picked up), `console.glb`, walls and floor as boxes, the map screen with `map.png` | replace with your set |
| light | warm spot = the desk lamp (`#FFB45A`), a cyan area light = the map's glow, red alarm beacons keyed on and off | keep the idea: one warm key, cool fill, story lights keyed on words |
| acting | `P(f, {bone: (x, y, z)})` = `bs.pose`: rotations in degrees from the rest pose, keyed at frame f; IK handles for the feet and hands (`bs.handle`, `bs.ik`) | rewrite for your story |
| the handset | lies on the cradle -> in his hand -> baked to his head from the "ear" frame until he hangs up | example only |
| map arcs, radar, space | missile arcs drawn as emission curves on the screen; a radar sweep; a satellite over sunlit clouds for the last line | example only: shows how to build small things in code |
| **cameras** | `cam(name, f0, f1, loc0, aim0, lens0, loc1, aim1, lens1, fstop)`: a camera with a start and an end key and a cut at f0. `head_at(f)` = where his head is at frame f, so close-ups follow him. `bs.shake(cam, 0.003)` on every camera | keep the helper; one `cam()` per line |
| expressions CONSTANT | turns the face keys into hard switches | keep |
| save | `bs.save(<project>/scene.blend)`, then exits unless `--still` / `--frames` were given | keep |

## Timing from the narration (do this instead of typing seconds)
```python
import json
S = json.load(open(os.path.join(H, "data", "narration.sentences.json")))["sentences"]   # [{"text","start","end"}, ...]
WD = json.load(open(os.path.join(H, "data", "words.json")))                              # [{"w","s","e"}, ...]
def word(w, line=None):
    """start time of a spoken word, optionally inside line N (1-based): word("launched"), word("nothing", 11)"""
    k = 0
    for i, s in enumerate(S):
        n = len(s["text"].split())
        for x in WD[k:k + n]:
            if x["w"].lower().strip(".,!?;:'\"") == w.lower() and (line is None or line == i + 1):
                return max(x["s"], s["start"])
        k += n
    raise ValueError(w)
LINE = [G(s["start"]) - 2 for s in S]        # the cut for each line: 2 frames before its first word
```

## bs.py and toon.py in one breath
- `bs.setup`, `bs.light(kind, loc, aim, energy, color, size, name)`, `bs.camera(name, lens, loc, aim, fstop)`,
  `bs.move(cam, frame, loc, aim, lens)`, `bs.cut(frame, cam)`, `bs.shake(obj, strength)`, `bs.key(obj, frame,
  location=..., rotation=(deg), scale=...)`, `bs.pose(arm, frame, {bone: (x, y, z)})`, `bs.handle`, `bs.ik`,
  `bs.box(name, size, loc, material)`, `bs.save(path)`.
  (`bs.prop`, `bs.texture_material` and `bs.human` need asset packs you download yourself; the example does not use them.)
- `toon.look(world)`, `toon.material(name, color or tex=image, shadow, rim, band)`, `toon.outline(obj, thickness)`,
  `toon.blush(body)`, `toon.lineart(objs)` for drawn crease lines.

## Moving a Meshy character
Bone rotations are degrees in each bone's own rest frame, so test a pose with a still before keying a whole shot.
On the example's rig: `Head` / `neck` X = nod (negative looks up), Z = turn; `Spine02` / `Spine01` / `Spine` X =
lean forward; arms are easiest with IK handles (`bs.handle` + `bs.ik`, pole angle −90°). Seat him by moving the
armature (`arm.location`) and bending `UpLeg` / `Leg` with foot IK. Keep each pose change at least 6–8 frames long
and let the head move a little in every shot: a perfectly still character reads as a picture.
