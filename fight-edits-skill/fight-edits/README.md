# Fight Edits

**Install in one line** (after unzipping): `node fight-edits/scripts/fight.mjs install --app claude`
(or `--app codex`, `antigravity`, `gemini`, `opencode`, `cursor`, `agents`): it copies the skill into that app's skills folder.

A free AI-agent skill that turns a fighter's training clips, a fight and a song into a **35-45 second fight edit** (boxing, MMA, kickboxing, any combat sport):

- a calm **black-and-white opening** with a spoken line and red-and-white **kinetic lettering** on every word;
- the drop: **one huge red word** with the fighter cut out in front of it;
- a **training montage** on the beat: white silhouette flashes, strips, panels, clones, stepped wipes, whips, a teal grade;
- **the punch** at real speed, then again as a speed ramp;
- optional **cinema mode**: time freezes and the camera flies around the punch and the victory shout. You make those 1-4 short clips with an AI
  video model; the skill exports the exact start frames, writes the prompts and drops the clips back in. Without them it uses frozen real frames;
- shutters, impacts and whooshes on the beat, mastered to -14 LUFS.

It runs on your own computer for **$0** (only cinema-mode clips cost credits on the AI video site you choose). No API keys, no GPU.

## Use it

In a new session of your AI app:

> make me a fight edit from these clips: <training video or link>, <fight video or link>, with this song: <song file or ncs.io link>

You get `~/FightEdits/<name>/out/final.mp4` (1080p; 9:16 on request), a 720p copy and a check report.

**From your phone:** upload `fight-edits-skill.zip` as a skill in your AI app (for example claude.ai -> Skills), start a cloud coding session with network
access on, and send YouTube or Google Drive links.

## Setup by hand

1. `node <skills folder>/fight-edits/scripts/fight.mjs setup` until it prints "All set" (its own Python in `~/.fight-edits`, about 250 MB to download, 500 MB on disk; the speech model,
   145 MB, downloads the first time you add a spoken line).
2. `node <skills folder>/fight-edits/scripts/fight.mjs selftest` once: a made-up test edit, prints SELFTEST OK.

You need Node 18+, Python 3.9+ and ffmpeg. Setup prints the exact command for anything missing:
- Windows: `winget install Gyan.FFmpeg OpenJS.NodeJS.LTS Python.Python.3.12` (then open a new terminal)
- Mac: `brew install ffmpeg node python@3.12`
- Linux: `sudo apt-get install -y ffmpeg nodejs python3 python3-venv`

## Rights

Use footage, songs and lines you have the rights to: fight broadcasts and film audio can be claimed on YouTube. For music, NoCopyrightSounds
(https://ncs.io) is free for your videos with their credit line: give the skill a song page link and it writes the credit for you.
No footage, songs or film audio ship with this skill.

## Credits

Structure inspired by sports "cinema mode" edits. Everything is built in code.
- Fonts: Anton (The Anton Project Authors) and Allura (The Allura Project Authors), SIL Open Font License 1.1, licences in `assets/fonts`.
- Sounds in `assets/sfx`: recorded and made by the author of this skill, free to use in your own videos. Impacts, whooshes and risers are made in code.
- Cut-outs: Robust Video Matting (GPL-3.0, Peter Lin et al., downloaded by setup, not included).
- Word timings: faster-whisper (MIT). Text check: RapidOCR (Apache-2.0). NumPy, SciPy, OpenCV, Pillow, ONNX Runtime, soundfile, yt-dlp: their own licences, installed by setup.

## License

MIT, see `LICENSE`. The fonts, models and libraries keep their own licences.
