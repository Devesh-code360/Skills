# Zelva Style (free Claude Code skill)

The name describes the look. This skill is not made by or affiliated with Zelva Studio, and it ships none of their videos, characters or art: everything in the example was made for this skill.

Narrated vertical shorts (9:16) that look hand-drawn, made in Blender on your own computer. The characters are real
3D models that act (sit, turn, reach, pick up a phone), shaded to look like a 2D animated film: flat colours, ink
outlines, one warm lamp against navy shadows. Claude writes the story and the Blender code, the narration and the
music are made on your computer, Blender renders every frame and the captions are burned in.

The worked example is **Petrov, 1983** (34 s): the night a Soviet officer decided not to believe the computer.

## Install
Paste the install prompt (`INSTALL PROMPT (paste into Claude Code).txt` in the Drive folder) into Claude Code.
It copies this folder to `~/.claude/skills/zelva-style/` and runs

    node ~/.claude/skills/zelva-style/scripts/run.mjs setup

until it prints `All set`, then

    node ~/.claude/skills/zelva-style/scripts/run.mjs selftest

until it prints `SELFTEST PASSED`. You need **Blender 5** (free, blender.org, tested on 5.2 LTS), **ffmpeg** and
**Node**. The first setup downloads about 1.2 GB into `~/.cache/shorts3d-kit` (a private Python, the Kokoro voice)
and `~/.cache/huggingface` (Whisper for word timings). SensBlox Style and Zack D. Films Style use the same folder, so installing
them too downloads nothing more.

## Use
Start a new Claude Code session and say:

    make me a Zelva Style short about <a true story>

Claude shows you the script first, then the cast it needs, builds the scene, shows you test frames, renders and
makes the video. On a 16 GB Apple-silicon Mac the example renders at about 3 s a frame: a 30 s short in under an hour.

**New characters cost Higgsfield credits** (a picture, then image-to-3D: about 46 credits a character). Claude
tells you the price and waits for your yes. The example's officer, desk and console are included and free to reuse.

## Credits and licences
- Code in this folder: MIT (see `LICENSE`), Final Phase.
- The look is inspired by the drawn-3D animated shorts of channels like Zelva Studio. This is its own code; no frames
  or assets of theirs are included.
- The example's officer, desk, console, map and faces were made for this skill with Higgsfield (Nano Banana 2.1,
  Meshy 7, Seedream 5.5). You may use them in your own videos.
- Voice: Kokoro-82M (Apache-2.0) through kokoro-onnx (MIT). Word timings: faster-whisper (MIT) with Whisper small.en (MIT).
- Font: Montserrat, SIL Open Font License 1.1 (`assets/fonts/OFL-Montserrat.txt`).
- Python packages (numpy, scipy, soundfile, Pillow, PyAV) come from PyPI under their own licences; uv (Apache-2.0/MIT)
  gets the private Python.
