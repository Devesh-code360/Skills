# The Lantern example, file by file (`template/scene/`)

How it runs: `run.mjs build <project>` starts Blender headless with `scene/build.py`; it builds everything, keys
every frame and saves `<project>/scene.blend` (about a minute). `stills`, `render` and `final` work from that file.
It is **one Blender scene with one camera** whose position, aim, lens and focus are keyed on every frame; the shot
names are timeline markers. Frames = seconds × 24 + 1 (`F(t)` in `lib.py`). Note: in `build.py`, `G` is the
**ground height** (2.0 m, from `town.py`), not a time.

## The files
| file | what is in it | for a new story |
|---|---|---|
| `lib.py` | `ROOT`/`A` (the project and `assets/` paths), timing (`F`, `T`), easing (`smooth`, `ease_in_out`, `lerp`, `vlerp`), `Noise1D` (handheld shake), mesh builders (`box`, `cyl`, `sphere`, `plane`, `instance`), `KeyBuffer` (collects keys and writes them in bulk: much faster than `keyframe_insert`), `mat_basic`, and **`Character`** | keep |
| `Character(name, faces, face_rect, mask_rect, scale, coll)` | imports `assets/<name>.glb`, deletes `Icosphere`, sets the armature scale, projects `assets/faces/<name>/<face>.png` onto the front of the head through `face_rect`, chained by an `expr` value; `root_frame(f, loc, yaw, pitch, roll)`, `pose_frame(f, pose)`, `face(f, name)`, `flush()` | keep |
| `poses.py` | Roblox poses as `{bone: (x, y, z) degrees}` in character space: `stand(t)`, `walk(t)`, `run(t)`, `flashlight(t, aim_pitch, aim_yaw)`, `sit_floor()`, plus `add` and `blend` to combine them. Limbs: −X swings forward; spine / head: +X leans / looks down; Z yaw: + turns to the character's left | keep, add poses |
| `mats.py` | procedural materials (plaster, cobble, stone, roof, wood, painted, window glow, lantern glow, grass, rock, sea, iron) and `gp_group()`: shared parameters (`win`, `lant`, `night`, `time`) every material reads, so one key changes every window at once; `fog_density` / `M_volume` = the fog | keep, add materials |
| `town.py` | `Town`: terrain, shoreline, sea, quay, a street of houses with porches and lantern hooks, a pier, boats, trees | replace with your world (or reuse it for a seaside story) |
| `interior.py` | `Interior`: the entry hall with the front door, and the bedroom | replace / reuse |
| `scene.py` | `make_world()` (a real sky that mixes to night), `make_haze()`, `make_lights()`, `LanternKit` (imports `lantern.glb`, makes a flame and a light per lantern), `key_lantern`, `setup_render()` (EEVEE, samples, 1080×1920, JPEG), `setup_compositor()` (glare = bloom) | keep |
| `build.py` | sets -> characters -> camera -> the registry -> looks -> shots -> the per-frame loop -> save | rewrite the story parts |

## build.py, in order
1. **Sets:** `Town`, `Interior`, fog banks (`fog_box`), the lanterns, lights (`light(...)`), the props.
2. **Characters:** `hero = Character('hero', HF, (-0.2, 0.2, 1.3, 1.7), (-0.185, 0.185, 1.33, 1.68, -0.11))`,
   the sister the same at `scale=0.75`. `hand_attach(obj, char, bone)` sticks a prop (flashlight, match) to a hand.
3. **The registry:** `reg(name, datablock, path, index, default)` names every value a shot may animate: sky
   strength, night mix, sun elevation, key light, window and lantern glow, haze, fog density / front / top, the door
   rotation, prop positions… Anything you want to animate, register it.
4. **`LOOKS`:** named sets of registered values: `sunset`, `dusk`, `night`, `interior`. Every shot starts from one.
5. **Shots:**
   ```python
   @shot('porches', 1.70, 3.35, 'sunset')          # name, start s, end s, look
   def s02(st, u, t):                              # u = 0..1 through the shot, t = seconds since the shot started
       st['cam'] = dict(pos=vlerp(A, B, ease_in_out(u)), tgt=(5.0, 8.0, G + 2.0), lens=20,
                        fstop=5.6, focus=6.0, shake=0.25, roll=-2.0)   # also: focus_pt, kick=(time, amp), kicks
       st['hero'] = dict(loc=..., yaw=..., pose=PS.run(t), face='shock')  # None = parked out of sight
       st['lan']['lan_hero'] = (lit, flicker)       # a lantern by name: 0..1 lit, flicker multiplier
       st['fs_dens'] = 0.02                         # any registered value
   ```
   Shots must cover the film end to end; cut 2–3 per line. Read the times from `data/narration.sentences.json`
   and `data/words.json` (e.g. a shock face from the word "out" on).
6. **The loop** walks every frame of every shot: starts the state from the registry defaults + the look, calls the
   shot function, then keys every registered value, the lanterns, the hero (or parks him), the sister, and the
   camera (aim from `pos` -> `tgt`, handshake from `Noise1D` × `shake`, a kick on a shock, focus distance).
7. **Flush and save:** all `KeyBuffer`s write their keys (LINEAR), markers are added, `scene.blend` is saved.

## Making the acting read
- Every shot has motion: the hero breathes (`stand`), the camera drifts (`shake` 0.2–0.4), a push-in on a reaction.
- Change the face exactly on the word, blink every 2–4 s (`face(f, 'blink')` for 3 frames).
- Keep him readable: a close-up has the head filling a third of the frame; wides keep him against light (a window,
  a lantern) so the silhouette reads.
- Light tells the time: sunset key from a low warm sun, dusk = blue with warm windows, night = moon + lanterns + fog.
