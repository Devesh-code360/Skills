---
name: zack-d-films-style
description: "Zack D. Films Style: narrated vertical (9:16) realistic 3D explainer shorts that retell a true, strange story in about 30 seconds, like the Zack D. Films channel: game-engine-realistic 3D (real proportions, real materials, soft light, haze, depth of field), starting mid-action on frame 1, a cut about every second, explanatory cutaways (cross-sections, x-ray views, a white measurement ruler with a label), a warm-gold glowing outline on the key object, one strong colour theme, white phrase captions. Built and rendered headless in Blender on the user's own computer, with a local narrator voice, a score made in code and the captions burned in. Worked example: 'Swallowed By A Whale' (34 s, the lobster diver scooped up by a humpback). Use whenever the user says Zack D. Films Style, asks for a Zack D. Films-style video, a realistic 3D 'what happened / true story' short, an explainer with a cross-section or x-ray, or a 3D animated true-story short."
---

# Zack D. Films Style

True, strange stories (25–40 s, 1080×1920, 24 fps) in realistic 3D with explanatory shots. Everything is built in
code: Claude writes the script and the Blender Python files, Blender renders every frame headless, and the voice,
word timings, music and captions are made on this computer. The user never opens Blender.

The worked example is in `template/`: **Swallowed By A Whale** — a lobster diver off Cape Cod, 45 feet down, scooped
into a humpback's mouth by accident and spat out at the surface 30 seconds later. Run `selftest` to see the whole
chain work in about a minute.

## The look (keep all of it, it is the style)
- **Realistic game-engine 3D**, like a modern Unreal cutscene: real human proportions, realistic materials, natural
  light with soft shadows, haze and depth of field. Never a cartoon, not a photo either.
- **Frame 1 is the middle of the action.** No title, no intro, no logo.
- **Fast cuts, about one a second:** a new shot for almost every caption phrase. The camera always moves a little
  (slow push-in, drift, orbit). Extreme close-ups of hands, eyes and objects mixed with a few wides.
- **Shots that explain:** cross-sections and cutaways (a slice of the sea from the boat down to the diver, an x-ray
  through the whale to the tiny diver inside its mouth) with a clean white I-shaped ruler and a label ("45 Feet").
- **The key thing glows:** a thin warm-gold outline on the object or person at the moment they matter.
- **One strong colour theme per story**, graded per shot (`GRADES`): here deep teal sea with sun rays, the
  near-black and pink inside of the mouth, a colder grade for an imagined moment, bright daylight at the surface.
- **Accurate:** it is a true story. Keep the facts right (in the example: the whale is gentle, no blood, no teeth —
  humpbacks have baleen). Say what is shown as imagined (a different grade).
- **Captions:** phrases, not single words or whole sentences; white Montserrat ExtraBold 64 px with a soft dark
  shadow, no box, no outline, sentence case, centred at y ≈ 1480. Set in `scripts/caption_style.json`; the phrases
  are hand-picked in `data/captions.json` (`reference/sound.md`).

## Commands
`node ~/.claude/skills/zack-d-films-style/scripts/run.mjs <command> <project folder>` (Windows: the same path under
`%USERPROFILE%\.claude\skills\`). Projects live in `~/zack-d-films-style/<name>/`.

| command | what it does |
|---|---|
| `setup` | checks Blender 5, ffmpeg, Node; makes the private Python, downloads the voice and Whisper. Ends with `All set` |
| `selftest` | the whole chain on the example, small and fast. Ends with `SELFTEST PASSED` |
| `new <dir>` | a new project: the example's scene code and cast, an empty `data/` |
| `voice <dir>` / `words <dir>` | `script.json` -> `data/narration.wav` + sentence times / every word's time |
| `music <dir>` | the `sound` block of `shots.json` -> `build/mix.wav` |
| `build <dir>` | runs `scene/build.py` in Blender -> `scene.blend` (one Blender scene per shot) |
| `stills <dir> 30,300,520` | test frames at 30 % -> `review/stills/` + `review/review_stills_sheet.jpg` |
| `render <dir>` | every frame of every shot, resume-safe -> `renders/frames/` |
| `progress <dir>` | frames done, seconds a frame, time left |
| `final <dir>` | frames + captions + mix -> `out/final.mp4` + `out/final_share.mp4` (`--from/--to/--name` for a part) |

## Making a video (in this order)
1. **The story.** Ask for the idea if there is none; it should be true and checkable. Find the facts (dates,
   numbers, what really happened) before writing. Write `script.json` (`reference/sound.md`): 8–10 lines, starting
   in the middle of the action, numbers written as they are said. Show it to the user with the facts it rests on,
   and **wait for a yes**.
2. `new ~/zack-d-films-style/<name>`, put the script in, `voice`, `words`. Listen to `data/narration.wav`.
3. **Captions:** write `data/captions.json`, the phrases with their times from `data/words.json` (2–5 words each,
   one per cut).
4. **The shot list:** one shot per phrase (~30 shots for 30 s). For each: start time, the set, the camera, what
   moves, the grade. Plan 2–3 explaining shots (cross-section, x-ray, ruler) and the glowing outline moment.
5. **Cast and props.** Reuse the example's diver, deckhand, whale and boat when they fit. New ones come from
   Higgsfield (`reference/assets.md`: prompts, settings, credits). Tell the user what you will make and the price,
   and get a yes first. Environments, water, rays, fish, bubbles, rocks, the ruler and labels are built in code
   (`sets.py` shows how).
6. **The scene code.** Start from the example (`reference/example.md` explains it). Keep `lib.py` and `poses.py`,
   the shot-table machinery, `GRADES` and `make_comp`; replace the sets and the `shot_SNN` functions.
7. `build`, then `stills` with one frame from the middle of **every** shot. **Open the contact sheet and look at
   it.** Check: each shot reads in one second, the subject is sharp and the background falls off, the cross-section
   and ruler are clean and the label is readable, the glow is on the right thing, the colours follow the theme,
   nothing pokes through anything. Fix and repeat. Never call a frame good without looking at it.
8. The `sound` block in `shots.json`, then `music`. Listen.
9. `render` in the background, `progress` for the time left; `final <dir> --name preview --from 0 --to 10` shows
   the part that is done.
10. `final`. Give the user `out/final.mp4` and `out/final_share.mp4`.

## This computer
- **One Blender at a time.** Never start a second render, stills or build while one is running. On macOS / Linux
  start long renders with `nice -n 10 node ...`.
- EEVEE, at most 16 samples, no motion blur, JPEG frames (~150 KB each: a 34 s short is ~810 frames, ~120 MB).
  Check free disk first; delete `renders/` once the user has the video.
- Speed measured on a 16 GB Apple-silicon MacBook Air: the example renders at **about 12 s a frame** at full size
  (volumes, fish schools and spray are the heavy parts), so a 30 s short takes about 2.5–3 hours. Start it early
  and make previews of the finished part while it runs.

## When something goes wrong
- Python error in Blender during `build`: it is printed; fix the scene files.
- A character points the wrong way or folds strangely: poses in this example are **bone directions** in the
  character's frame (+X his left, −Y forward, +Z up), not angles (`reference/example.md`). Test a pose with a still.
- A shot renders black or empty: its scene doesn't link the collections it needs (`SHOT_SPEC`), or the camera is
  inside a rock (the build hides rocks the cameras fly through, only in `uw` shots).
- The captions show the example's phrases: delete `data/captions.json` from the old story or write the new one.
- Voice or Whisper missing: run `setup` again.

## Files
- `scripts/` run.mjs, voice.py, words.py, score.py + sfx_lib.py, finish.py, face_align.py, caption_style.json.
- `blender/` shots.py (finds the shot scenes and their frame ranges), stills.py, render_anim.py, face_canvas.py.
- `template/` the Whale example: `scene/` (build, sets, lib, poses), `assets/` (diver, deckhand, whale, boat GLBs;
  `refs/` the pictures they came from; `fonts/` for the ruler label), `script.json`, `shots.json`, `data/`
  (narration, words, `captions.json`).
- `reference/` sound.md (voice, music, captions), assets.md (Higgsfield recipe), example.md (the example's code).
