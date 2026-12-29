---
name: fight-edits
description: "Fight Edits: turns a fighter's training clips, a fight and a song into a 35-45 second boxing / MMA / combat sport edit, 16:9 or 9:16: a calm black-and-white opening with a spoken line and red-and-white kinetic lettering, the drop with one huge red word behind the cut-out fighter, a training montage on the beat (white silhouette flashes, strips, panels, clones, teal grade), THE punch at real speed and as a ramp, then optional 'cinema mode': frozen-time 360 shots made with an AI video model from the exact real frame, and the victory shout. Finds the beat, the drop and the logos, writes the AI prompts, drops the clips back in, mixes and checks. Runs locally for free on Mac, Windows and Linux with any AI agent. Use whenever someone says fight edit, boxing edit, MMA edit, UFC edit, Muay Thai or kickboxing edit, knockout edit, fighter hype video, cinema mode, frozen punch, or 'make me a fight edit from these clips'."
---

# Fight Edits

You are the editor. The tools find shots, beats and cut-outs, place everything on the beat, render, mix and measure. You choose the
moments by LOOKING at contact sheets, and you look at your own result before you call it done.

- `FE` = `node "<this skill folder>/scripts/fight.mjs"`. The same command on Windows, Mac and Linux. Never write .sh or .bat files. In
  PowerShell, quote every path.
- Projects go in `~/FightEdits/<name>/` unless the user says otherwise (`P` below). Tools live in `~/.fight-edits`.
- One heavy job at a time, 2 render workers. A full-size edit needs about 1.5 GB of free disk while you work (`FE clean P` frees it).

## Before the first edit

`FE doctor`. Anything MISSING: `FE setup` until it prints "All set" (its own Python, about 250 MB once). If it asks for ffmpeg, Node or
Python, show the user the one line it prints and run it after they say yes. Then once: `FE selftest` must print **SELFTEST OK**.
No local files (a cloud session started from a phone)? Ask for YouTube or Google Drive links ("Anyone with the link").

## What you need from the user (one message, then get going)

1. **Training clips** of the fighter: one or more files, YouTube or Google Drive links.
2. **The fight:** highlights are ideal, because replays are close and clean.
3. **The song:** a file, or an ncs.io page link (free for YouTube with the credit line; phonk works best).
4. Optional: a **spoken line** (their own voice, or a line they supply), about 3-8 seconds. Ask for the exact words.
5. Optional: the **word** on the drop (default PRECISION), and whether they want **cinema mode** (they make 1-4 short AI clips; it costs
   credits on the AI video site, everything else is free).

Say once, calmly: "Use footage, songs and lines you have the rights to: fight broadcasts and film audio can be claimed on YouTube."

## The steps

**1. Footage.** `FE get <training> P --as training`, then `FE get <fight> P --as fight` (more clips: `--as gym2`). Get the fight too before you
plan: the edit runs at the fight's own frame rate. Open EVERY sheet in `P/work/sheets/`. Each cell is a shot with its number and seconds.

**2. Song.** `FE song <file or ncs.io link> P`. Open `work/sheets/song.png`: the red block must start where the song hits. If not, pick one of
the "next best drops" with `--drop <s>`. The blue block (under the frozen part) should be quiet, the green one (the win) loud: `--bed`, `--win`.

**3. Voice (optional).** `FE voice <file> P --from 12.0 --to 18.5 --text "the exact line"`. Compare every word with what the user gave you: small speech
models mishear ("stream" for "dream"), and `--text` fixes that. The line ends right before the drop by itself.
No voice but they want words? Put `"lines": "EVERY DAY COUNTS"` in picks.json: they land on the beats of the quiet build.

**4. Find the moments.** `FE look P training --shots 12,40` (six frames of a shot), `FE look P training@84.5,93.6` (single frames),
`FE look P fight --step 164.6,165.4` (every frame between two times). Write down:
- **THE punch:** the exact frame where the glove first presses the face. Step through every frame. Pick a shot where both fighters are big, the
  attacker's face is visible and the punch extends across the frame. A replay angle usually wins.
- **The win:** the frame where the victory shout (or the raised arms) peaks, face visible. The 12 frames before it are "the turn".
- **The reaction (optional):** a frame with the referee or the opponent's corner in view, near the finish.
- **Two exchanges** where a punch really lands, with the second it lands (`"hit"`).
- **20+ training moments:** punches on the bag, rope, wraps, sitting spent, wide low angles, details. Alternate wide / close and action / rest.
  Flashes, strips and the title need a clearly visible person.
- **Four calm opening shots** (wraps, gloves being laced, an empty wide gym). Shot 2 carries the stacked words: the fighter on the left third,
  the right side empty (or `"side": "left"`).

**5. Clean the picture.** No TV logo, scorebug, lower third, subtitle or title card may survive. Small corner logos: `FE logos P fight --boxes
"0.91,0.03,0.05,0.09"` (left, top, width, height, 0-1), then look at `work/sheets/logos.jpg`. Big marks: crop them away with `"z"` and `"c"`. Text across
the middle: another shot. Keep crops under about 1.4.

**6. Write `P/picks.json`** (all fields below), then `FE plan P`. Look at key moments before the full render:
`FE render P --preview --frames 3.5,b0+6f,b8+10f,b15+6f,b38` and open `work/sheets/frames.jpg`.

**7. Cinema mode (optional, the signature).** `FE frames P` exports the clean start frames, `FE prompts P` writes `P/ai/PROMPTS.md`. Look at
`start_frames.jpg` first: a bad frame wastes credits. Then either the user makes the clips on the website with those prompts, or, if you have
the Higgsfield MCP and the user agrees to the price it shows, you make them (Seedance 2.6: `start_image` = the frame, omni_reference, 5-8 s, 16:9, 1080p,
no audio). Send the images and prompts exactly as written. When a clip is back: `FE clip P freeze <file>` and look at its sheet. Set in picks.json
`"cinema": {"freeze": {"from": 0, "to": 6.9, "slow_at": 4.0}}`: stop before anything melts or grimaces, and slow down where the camera passes the
glove or the face. Then `FE plan P --cinema --force`.
Do not wait for the clips: build the edit without them first (frozen real frames take their place), show it, and add them when they come.

**8. Build.** `FE build P --preview` (720p, quick) and look. Then `FE build P` (1080p): `P/out/final.mp4`, `out/final_720p.mp4`.

**9. Check with your own eyes, one to three rounds.** Read `out/CHECK.md`, open `out/sheet.jpg` and `out/moments.jpg`, and look at single frames with
`FE look P --edit 7.1,26.8`. Fix, in this order:
- text the check found: gym walls, bag brands and rope sponsors are fine; TV logos, scorebugs and subtitles are not;
- the punch: sharp, lands exactly on the frame before the freeze, no ghost gloves;
- match cuts: the last real frame and the first frozen frame look the same;
- AI faces: anything exaggerated, melting or with extra fingers goes (`"to"` earlier, or a frozen real frame instead);
- the word: readable around the fighter (move `c` on the title shot); the fighter whole in front of it;
- montage: no two similar shots in a row, no empty silhouettes, not too dark or too green (`"look": {"exposure": 0.15, "teal": 0.35}`).

**10. Deliver** `out/final.mp4` and the 720p copy, the text of `MUSIC_CREDIT.txt`, and one honest line about anything that still misses. Offer `FE clean P`.

## picks.json

A moment is `"source@seconds"` or an object: `{"at": "training@84.0", "z": [1.10, 1.19], "c": [0.56, 0.46], "hit": 84.6}`.

| Field | What |
|---|---|
| `word` | the red word on the drop, one word |
| `opening` | 3-4 calm moments; `jolt` = one glimpse of a landed punch, the last second before the drop |
| `title` | the shot behind the word: fighter waist up, moving, clear of the edges |
| `training` | 20-22 moments, in order (more for songs over 150 BPM) |
| `exchanges` | two from the fight, each with `hit` = the second a punch lands |
| `punch` | THE punch: the exact impact frame |
| `reaction` | optional; `win` = the peak of the shout; `turn` = optional other start for the 12 frames before it |
| `ending` | optional other frame for the last shot; `celebration` = up to two real clips (used without cinema mode) |
| `side`, `stack`, `lines` | side of the stacked words, how many words stack, words without a voice |
| `cinema` | per AI clip: `from`, `to`, `slow_at` (seconds of the clip), or `speed`: [[second, relative speed], ...] |
| `people` | plain words for the prompts: `fighter`, `opponent`, `reactor`, `glove`, `punch`, `arena`, `pronoun` (his / her) |
| `look` | `teal` 0-1 (default 0.52), `exposure` in stops, `grain` |

Per moment: `z` zoom (one number, or [start, end]), `c` centre [x, y] 0-1, `hit`, `flash` (frames of white silhouette, 0 = none), `device`: false,
`exposure`, `speed` (0.5 or more). `examples/picks.example.json` is a full one.

`plan.json` is the result, with times like `"b38-12f"` (12 frames before beat 38; beat 0 = the drop). You may fine-tune it by hand: move a shot,
swap a device (`vertical`, `diagonal`, `pivot`, `panels`, `rise`, `steps`, `whip`, `flicker`), or move, resize and recolour a word. `plan --force` writes it new from picks.json.

## Taste rules (they are what makes it look like the real thing)

- **Calm, then violent.** The opening is dark, slow and quiet, near silence right before the drop. Then everything hits at once.
- **Every cut on a beat or half beat.** Every shot moves or carries a device. Density in the training, air in the frozen part.
- **Real footage never goes below 50 % speed.** Slower looks like dropped frames. Real slow motion comes from the frozen AI shots.
- **Cinema mode = few, long, continuous camera moves** of 2-5 seconds, slowest at the glove and the face. Never 0.7-second cuts between AI angles.
- **Small faces.** Exaggerated AI expressions look fake. A tiny flinch of the referee beats a scream.
- **Voice loud and clear:** about -14 LUFS, 12-14 dB above everything under it, no loud effect on a word. The master is -14 LUFS.
- **Red is only for the words.** One word on the drop. No dates, no records, no titles, no "KO" unless the user confirms it is true.
- **One fighter's story.** Other athletes only briefly, faces short.
- **End on the shout**, on the strongest beat. No logo, no belt, no outro after it.

**9:16:** `FE plan P --vertical` (add `--force` to redo). The crop is narrow, so set `c` on every moment. A wide punch: `"z": 0.45` shows both fighters with a blurred
copy above and below. For cinema mode use close frames with `z` 1 or more, and run `frames` and `prompts` after the vertical plan: the clips are then made in 9:16.

More detail: `reference/STRUCTURE.md` (what happens on every beat) and `reference/CINEMA-MODE.md` (AI shots, what goes wrong, how to fix it).
