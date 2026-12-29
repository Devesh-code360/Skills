# SensBlox Style (free Claude Code skill)

The name describes the look. This skill is not made by or affiliated with SensBlox, and it ships none of their videos, characters or art: everything in the example was made for this skill.

Narrated Roblox-style story shorts (9:16), made in Blender on your own computer. Blocky avatars with drawn faces
that change expression, big moody worlds lit like a modern Roblox game (sunset, fog, lanterns, night), fast cuts and
one word at a time on screen. Claude writes the story and the Blender code, the narration and the music are made on
your computer, Blender renders every frame and the captions are burned in.

The worked example is **Never Let Your Lantern Go Out** (31 s): in our town the fog takes anything that isn't in
the light, and tonight my lantern went out.

## Install
Paste the install prompt (`INSTALL PROMPT (paste into Claude Code).txt` in the Drive folder) into Claude Code.
It copies this folder to `~/.claude/skills/sensblox-style/` and runs

    node ~/.claude/skills/sensblox-style/scripts/run.mjs setup

until it prints `All set`, then

    node ~/.claude/skills/sensblox-style/scripts/run.mjs selftest

until it prints `SELFTEST PASSED`. You need **Blender 5** (free, blender.org, tested on 5.2 LTS), **ffmpeg** and
**Node**. The first setup downloads about 1.2 GB into `~/.cache/shorts3d-kit` (a private Python, the Kokoro voice)
and `~/.cache/huggingface` (Whisper for word timings). Zelva Style and Zack D. Films Style use the same folder.

## Use
Start a new Claude Code session and say:

    make me a SensBlox Style story about <your idea>

Claude shows you the script first, then the cast it needs, builds the world, shows you test frames, renders and
makes the video. On a 16 GB Apple-silicon Mac the example renders at about 5 s a frame: a 30 s short in 1–1.5 hours.

**New avatars cost Higgsfield credits** (a picture, then image-to-3D: about 46 credits each). Claude tells you the
price and waits for your yes. The example's hero, his sister and the lantern are included and free to reuse; the
faces, the town, the houses, the fog and the music are made in code for free.

## Credits and licences
- Code in this folder: MIT (see `LICENSE`), Final Phase.
- The look is inspired by Roblox story channels like SensBlox. This is its own code; no frames or assets of theirs
  are included. Not affiliated with Roblox.
- The example's hero, sister and lantern were made for this skill with Higgsfield (Nano Banana 2.1, Meshy 7). You
  may use them in your own videos.
- Voice: Kokoro-82M (Apache-2.0) through kokoro-onnx (MIT). Word timings: faster-whisper (MIT) with Whisper small.en (MIT).
- Font: Montserrat, SIL Open Font License 1.1 (`assets/fonts/OFL-Montserrat.txt`).
- Python packages (numpy, scipy, soundfile, Pillow, PyAV) come from PyPI under their own licences; uv (Apache-2.0/MIT)
  gets the private Python.
