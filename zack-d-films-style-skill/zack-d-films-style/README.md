# Zack D. Films Style (free Claude Code skill)

The name describes the look. This skill is not made by or affiliated with Zack D. Films, and it ships none of their videos, characters or art: everything in the example was made for this skill.

Narrated realistic 3D true-story shorts (9:16), made in Blender on your own computer: game-engine-realistic people
and creatures, a cut about every second, cross-sections and x-ray shots with a measurement ruler, a gold glow on
the key moment, phrase captions. Claude writes the story and the Blender code, the narration and the music are
made on your computer, Blender renders every frame and the captions are burned in.

The worked example is **Swallowed By A Whale** (34 s): the lobster diver off Cape Cod who was scooped into a
humpback's mouth and spat out 30 seconds later.

## Install
Paste the install prompt (`INSTALL PROMPT (paste into Claude Code).txt` in the Drive folder) into Claude Code.
It copies this folder to `~/.claude/skills/zack-d-films-style/` and runs

    node ~/.claude/skills/zack-d-films-style/scripts/run.mjs setup

until it prints `All set`, then

    node ~/.claude/skills/zack-d-films-style/scripts/run.mjs selftest

until it prints `SELFTEST PASSED`. You need **Blender 5** (free, blender.org, tested on 5.2 LTS), **ffmpeg** and
**Node**. The first setup downloads about 1.2 GB into `~/.cache/shorts3d-kit` (a private Python, the Kokoro voice)
and `~/.cache/huggingface` (Whisper for word timings). Zelva Style and SensBlox Style use the same folder.

## Use
Start a new Claude Code session and say:

    make me a Zack D. Films Style short about <a true story>

Claude checks the facts and shows you the script first, then the cast it needs, builds the sets, shows you test
frames, renders and makes the video. This is the heaviest of the three styles: on a 16 GB Apple-silicon Mac the
example renders at about 12 s a frame, so a 30 s short takes 2.5–3 hours. Start it before bed.

**New characters cost Higgsfield credits** (a picture, then image-to-3D: about 46 credits a person). Claude tells
you the price and waits for your yes. The example's diver, deckhand, whale and boat are included and free to reuse;
the sea, the fish, the bubbles, the cross-sections and the music are made in code for free.

## Credits and licences
- Code in this folder: MIT (see `LICENSE`), Final Phase.
- The look is inspired by the realistic 3D story shorts of channels like Zack D. Films. This is its own code; no
  frames or assets of theirs are included.
- The example's diver, deckhand, whale and boat were made for this skill with Higgsfield (Nano Banana 2.1, Meshy 7).
  You may use them in your own videos. The story is the true account of a Cape Cod lobster diver (June 2021).
- Voice: Kokoro-82M (Apache-2.0) through kokoro-onnx (MIT). Word timings: faster-whisper (MIT) with Whisper small.en (MIT).
- Font: Montserrat, SIL Open Font License 1.1 (`assets/fonts/OFL-Montserrat.txt`).
- Python packages (numpy, scipy, soundfile, Pillow, PyAV) come from PyPI under their own licences; uv (Apache-2.0/MIT)
  gets the private Python.
