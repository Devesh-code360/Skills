---
name: sensblox-style
description: "SensBlox Style: narrated vertical (9:16) Roblox-style 3D story shorts, first-person 'in our town...' stories like the SensBlox channel: blocky plastic avatars with drawn faces that swap expressions, stiff Roblox limb swings, big realistic worlds lit like a modern Roblox game (sky, sun, fog, bloom, warm lanterns against blue night), fast cutting every 1.5-3 s with handheld moves and push-ins, one white word at a time on screen. Built and rendered headless in Blender on the user's own computer, with a local narrator voice (and an optional muffled second voice), a score made in code and the captions burned in. Worked example: 'Never Let Your Lantern Go Out' (31 s, a seaside town, a fog that takes anything not in the light). Use whenever the user says SensBlox Style, asks for a Roblox story / Roblox animation short / SensBlox-style video, or a creepy or emotional story acted by Roblox avatars."
---

# SensBlox Style

Short first-person stories (25–40 s, 1080×1920, 24 fps) acted by Roblox-style avatars in big, moody 3D worlds.
Everything is built in code: Claude writes the script and the Blender Python files, Blender renders every frame
headless, and the voice, word timings, music and captions are made on this computer. The user never opens Blender.

The worked example is in `template/`: **Never Let Your Lantern Go Out** — in a seaside town every house hangs a
lantern because the fog takes anything not in the light; tonight the narrator's lantern goes out, something knocks
with his sister's voice, and his sister is asleep upstairs. Run `selftest` to see the whole chain work in 2 minutes.

## The look (keep all of it, it is the style)
- **Roblox avatars:** blocky head, torso, arms and legs; smooth plastic, flat colours, no outlines; a drawn face on
  the front of the head (black oval eyes, short brows, a simple mouth) that switches per beat. Blink now and then.
- **Roblox-like animation:** limbs swing stiffly from the shoulder and hip, elbows and knees nearly straight, the
  head turns and tilts, the body leans and bounces a little (`scene/poses.py`: stand, walk, run, flashlight, sit).
- **The world looks real and big**, lit like a modern Roblox game: a real sky and sun, soft shadows, bloom, warm
  lantern / window light against cool blue night and fog, atmospheric haze, depth of field. Big establishing shots,
  then close-ups of the hero's face.
- **Fast editing:** a cut every 1.5–3 s (several shots per line), handheld camera, quick push-ins on reactions,
  low and high angles, a little camera kick on a shock.
- **Captions:** one word at a time, white Montserrat ExtraBold with a soft dark shadow, fairly small (84 px),
  a little below the middle (y ≈ 1110). Set in `scripts/caption_style.json`.
- **The story voice:** first person, present stakes, a rule of the world in line 1 ("In our town, every house hangs
  a lantern before sunset."), a twist near the end, a last line that changes the rule.

## Commands
`node ~/.claude/skills/sensblox-style/scripts/run.mjs <command> <project folder>` (Windows: the same path under
`%USERPROFILE%\.claude\skills\`). Projects live in `~/sensblox-style/<name>/`.

| command | what it does |
|---|---|
| `setup` | checks Blender 5, ffmpeg, Node; makes the private Python, downloads the voice and Whisper. Ends with `All set` |
| `selftest` | the whole chain on the example, small and fast. Ends with `SELFTEST PASSED` |
| `new <dir>` | a new project: the example's scene code and cast, an empty `data/` |
| `voice <dir>` / `words <dir>` | `script.json` -> `data/narration.wav` + sentence times / every word's time |
| `music <dir>` | the `sound` block of `shots.json` -> `build/mix.wav` |
| `build <dir>` | runs `scene/build.py` in Blender -> `scene.blend` (about 1 minute) |
| `stills <dir> 20,200,280` | test frames at 30 % -> `review/stills/` + `review/review_stills_sheet.jpg` |
| `render <dir>` | every frame, resume-safe -> `renders/frames/` |
| `progress <dir>` | frames done, seconds a frame, time left |
| `final <dir>` | frames + captions + mix -> `out/final.mp4` + `out/final_share.mp4` (`--from/--to/--name` for a part) |
| `face-canvas <dir> <glb> --name hero` | the flat front of a character's head -> `assets/faces/hero/neutral.png` + `box.txt` |
| `face-draw <dir>/assets/faces/hero shock fear doubt ...` | Roblox expressions drawn in code, $0 |

## Making a video (in this order)
1. **The story.** Ask for the idea if there is none. Write `script.json` (`reference/sound.md`): 10–14 short first-
   person lines. A voice through a door or a phone is a `"v": "p"` line with the `phone` voice. Show it to the user
   and **wait for a yes**.
2. `new ~/sensblox-style/<name>`, put the script in, `voice`, `words`. Listen to `data/narration.wav`.
3. **The shot list:** 2–3 shots per line. For each: start and end time (from `data/narration.sentences.json` and
   `data/words.json`), the look (sunset / dusk / night / interior), the camera, what the hero does, his face.
4. **Cast and props.** Reuse the example's hero, sister and lantern when they fit. New avatars and props come from
   Higgsfield (`reference/assets.md`: prompts, settings, credits). Tell the user what you will make and the price,
   and get a yes first. Houses, streets, rooms, doors, furniture, fog, the sea and lights are built in code
   (`town.py`, `interior.py`, `mats.py` show how).
5. **Faces:** `face-canvas` for each new avatar, then `face-draw` for its expressions (free). Put the numbers from
   `box.txt` into the `Character(...)` line (`reference/example.md`).
6. **The scene code.** Start from the example (`reference/example.md` explains every file). Keep `lib.py`,
   `mats.py`, `scene.py` and `poses.py`; replace the set, the `LOOKS` and the `@shot` functions.
7. `build`, then `stills` with 1–2 frames of **every** shot. **Open the contact sheet and look at it.** Check: the
   hero is in frame and the right size, the face reads and shows the right expression, the light tells the time of
   day, fog and bloom are there but not washing everything out, nothing pokes through a wall, each shot reads in
   one second. Fix and repeat. Never call a frame good without looking at it.
8. The `sound` block in `shots.json`, then `music`. Listen.
9. `render` in the background, `progress` for the time left; `final <dir> --name preview --from 0 --to 10` shows
   the part that is done.
10. `final`. Give the user `out/final.mp4` and `out/final_share.mp4`.

## This computer
- **One Blender at a time.** Never start a second render, stills or build while one is running. On macOS / Linux
  start long renders with `nice -n 10 node ...`.
- EEVEE, at most 16 samples, no motion blur, JPEG frames (~150 KB each: a 31 s short is ~750 frames, ~110 MB).
  Check free disk first; delete `renders/` once the user has the video.
- Speed measured on a 16 GB Apple-silicon MacBook Air: the example renders at **about 5 s a frame** at full size
  (fog and volume shots more), so a 30 s short takes about 1–1.5 hours.

## When something goes wrong
- Python error in Blender during `build`: it is printed; fix the scene files.
- An avatar is 100× too big: Meshy rigs come in centimetres under the armature. The example's `Character` class
  handles it (armature scale 0.01 × your scale); use it rather than importing by hand.
- The face is offset or stretched: the `face_rect` in `Character(...)` must be the box from `box.txt`.
- Fog swallows everything / nothing: the fog is a volume driven by registered parameters (`fs_dens`, `ft_front`…)
  set per look and per shot; see `reference/example.md`.
- Voice or Whisper missing: run `setup` again.

## Files
- `scripts/` run.mjs, voice.py, words.py, score.py + sfx_lib.py, finish.py, roblox_face.py, face_align.py, caption_style.json.
- `blender/` shots.py, stills.py, render_anim.py, face_canvas.py.
- `template/` the Lantern example: `scene/` (build, lib, mats, town, scene, interior, poses), `assets/` (hero,
  sister, lantern GLBs; `faces/hero`, `faces/sister`; `refs/` the pictures they came from), `script.json`,
  `shots.json`, `data/`.
- `reference/` sound.md (voice, music, captions), assets.md (Higgsfield recipe), example.md (the example's code).
