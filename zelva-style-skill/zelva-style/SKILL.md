---
name: zelva-style
description: "Zelva Style: narrated vertical (9:16) faceless 3D shorts that look hand-drawn, like a prestige 2D animated short (the look of channels like Zelva Studio): hard two-tone cel shading, thick ink outlines, flat colours, one warm lamp against navy shadows, light film grain. The characters are real rigged 3D models (one Higgsfield picture -> image-to-3D) that sit, turn, reach and hold things in Blender, with drawn expressions swapped on their faces. Rendered headless in Blender on the user's own computer, with a local narrator voice, a score made in code and yellow 2-3 word captions. Worked example: 'Petrov, 1983' (34 s). Use whenever the user says Zelva Style, asks for a drawn / cel-shaded / toon / 2D-animated-looking 3D short, an animated history or true story in this look, or a Zelva-style video."
---

# Zelva Style

Short true stories (25–40 s, 1080×1920, 24 fps) told by a narrator, acted by 3D characters that look drawn.
Everything is built in code: Claude writes the script and a Blender Python file, Blender renders every frame
headless, and the voice, word timings, music and captions are made on this computer. The user never opens Blender.

The worked example is in `template/`: **Petrov, 1983** — a Soviet officer in a bunker, a false missile alarm, he
decides not to believe the computer. Run `selftest` to see the whole chain work on it in about a minute.

## The look (keep all of it, it is the style)
- **Real 3D acting, never 2.5D.** Characters are rigged meshes that sit, turn their head, reach, pick things up.
  A flat picture wobbling in front of a camera is a slideshow, not this style.
- **Drawn, not rendered** (`blender/toon.py` does it): 2 hard light bands (lit / shadow, no gradients); the lit side
  takes the light's colour (the alarm turns him red); one fixed shadow tone (violet or navy); a thick dark ink
  outline (inverted hull, 0.0055–0.006); red blush on cheeks, nose and ears; Standard view transform; grain 7.
- **Palette:** skin `#E8857F`, skin shadow `#B04E66`, navy rooms `#1E2352` / `#3D4C8C`, warm lamp `#FFB45A`,
  ink `#1E1A2A`, world `#10122A`. One warm light on the face from one side; the rest of the world falls to navy.
- **Faces are drawn pictures** projected onto the front of the head, swapped per beat (neutral, shock, fear, doubt,
  talk, relief) with a blink now and then. Hard switches, no blending.
- **One camera per sentence**, cut 2 frames before the line's first word, with one slow move inside each shot
  (push in, drift, settle). Mix: a wide for where we are, a close-up for what he feels, an insert of the hands for
  what he does. Let the camera rest on the wides.
- **Actions land on words:** the alarm on "off", the jaw drops on "satellites", he grabs the phone on "launched".
- **Depth:** something close to the camera, the character in the middle, haze or a dark room behind.
- **Captions:** yellow `#F7C942` Montserrat ExtraBold 76 px, dark outline, 2–3 words at a time, lower middle
  (y ≈ 1325). Already set in `scripts/caption_style.json`.

## Commands
`node ~/.claude/skills/zelva-style/scripts/run.mjs <command> <project folder>` (on Windows the same with
`%USERPROFILE%\.claude\skills\zelva-style\scripts\run.mjs`). Projects live in `~/zelva-style/<name>/`.

| command | what it does |
|---|---|
| `setup` | checks Blender 5, ffmpeg, Node; makes the private Python, downloads the voice and Whisper. Ends with `All set` |
| `selftest` | the whole chain on the example, small and fast. Ends with `SELFTEST PASSED` |
| `new <dir>` | a new project: the example's scene code and cast, an empty `data/` |
| `voice <dir>` / `words <dir>` | `script.json` -> `data/narration.wav` + sentence times / every word's time |
| `music <dir>` | the `sound` block of `shots.json` -> `build/mix.wav` (score made in code, voice on top) |
| `build <dir>` | runs `scene/build.py` in Blender -> `scene.blend` |
| `stills <dir> 40,200,330` | test frames at 30 % -> `review/stills/` + `review/review_stills_sheet.jpg` |
| `render <dir>` | every frame, resume-safe -> `renders/frames/` (stop any time, run again to go on) |
| `progress <dir>` | frames done, seconds a frame, time left |
| `final <dir>` | frames + captions + mix -> `out/final.mp4` and `out/final_share.mp4`. `--from 0 --to 12 --name preview` for a part |
| `face-canvas <dir> <glb> --name petrov` | the flat front of a character's head, the canvas for drawn expressions |
| `face-align <dir>/assets/faces/petrov shock fear` | lines Higgsfield expression edits up with that canvas |

## Making a video (in this order)
1. **The story.** Ask for the idea if there is none. Write `script.json` (format and voices: `reference/sound.md`):
   9–14 short lines, numbers written as they are said. Show it to the user and **wait for a yes**. Changing the
   script later means redoing the voice, the timings and the shots.
2. `new ~/zelva-style/<name>`, put the script in, then `voice` and `words`. Listen to `data/narration.wav`.
3. **The shot list.** One shot per line: what we see, the camera (wide / close / insert, the move), and which word
   triggers which action or expression. Write it as the docstring at the top of `scene/build.py`, like the example.
4. **Cast and props.** Reuse the example's when they fit. New ones come from Higgsfield: a picture, then a rigged
   3D model (`reference/assets.md`, with the exact prompts, settings and credits). Higgsfield costs credits: tell
   the user what you will make and the price, and get a yes before generating. Small things (walls, boxes,
   screens, lamps, a satellite) are built in code; flat things (a map, a poster) can be one picture used as a texture.
5. **Faces.** `face-canvas`, one Higgsfield edit per expression, `face-align` (`reference/assets.md`).
6. **The scene code.** Start from the example (`reference/example.md` explains every part). Keep the helpers
   (character import, toon look, face projection, `cam()`, `bs.pose`, `bs.cut`); replace the set, the acting and the
   cameras. Read every time from `data/narration.sentences.json` and `data/words.json`, never guess them.
7. `build`, then `stills` with 2–3 frames of **every** shot. **Open the contact sheet and look at it.** Check:
   the character is in frame and readable, the face shows the right expression, the outline is there, nothing
   pokes through anything, the lit side has the light's colour, each shot reads in one second. Fix and repeat.
   Never call a frame good without looking at it.
8. Write the `sound` block in `shots.json` (`reference/sound.md`) and run `music`. Listen.
9. `render` in the background, `progress` to see how long. While it runs you can make a preview of the part
   that is done: `final <dir> --name preview --from 0 --to 10`.
10. `final`. Give the user `out/final.mp4` (full quality) and `out/final_share.mp4` (small, for a phone).

## This computer
- **One Blender at a time.** Never start a second render, stills or build while one is running (two at once can
  run a 16 GB computer out of memory). On macOS / Linux start long renders with `nice -n 10 node ...`.
- EEVEE, 12 samples (`bs.setup(samples=12)`), no motion blur, JPEG frames. Frames are about 150 KB each: a 34 s
  short is ~816 frames, ~130 MB. Check free disk before a render; delete `renders/` once `final` is done and the
  user has the video.
- Speed measured on a 16 GB Apple-silicon MacBook Air: the example renders at **about 3 s a frame** at full size,
  so a 30 s short takes 40–60 minutes. Heavier sets cost more; `progress` tells the truth after a few frames.
- A stopped render leaves empty placeholder files; `render` cleans them and goes on.

## When something goes wrong
- `selftest` or `build` fails with a Python error in Blender: the error is printed; fix `scene/build.py`.
- The character is huge, tiny or lying down: Meshy models come in an A-pose facing −Y with feet at z = 0 at the
  height you asked for (`reference/assets.md`). Props come about 1.9 m long: scale them.
- A drawn face slides or looks pasted on: the box given to `face-canvas` must be the same box the build projects
  through (`BOX` in `build.py`); `face-canvas` writes the one it used to `assets/faces/<name>/box.txt`.
- No yellow captions: the words file is missing (`words <dir>`) or `data/captions.json` is empty.
- Voice or Whisper missing: run `setup` again.

## Files
- `scripts/` run.mjs (every command), voice.py, words.py, score.py + sfx_lib.py (music), finish.py (captions + mp4),
  face_align.py, caption_style.json.
- `blender/` toon.py (the drawn look), bs.py (scene toolkit: setup, lights, camera moves, cuts, posing),
  shots.py, stills.py, render_anim.py, face_canvas.py.
- `template/` the Petrov example: `scene/build.py`, `assets/glb/` (petrov, desk, console), `assets/faces/`,
  `assets/img/map.png`, `assets/refs/` (the Higgsfield pictures they came from), `script.json`, `shots.json`, `data/`.
- `reference/` sound.md (voice, music, captions), assets.md (Higgsfield recipe), example.md (the example's code).
