# NextPhase Screenshare — long-form YouTube editing skill for Claude Code

Turn a plain talking-head recording into a long-form YouTube video that looks
like you hopped on a call with the viewer and shared your screen — **without
recording your screen.**

## What it makes

- **The camera travels, it never cuts.** Full frame → a tall card beside a real
  interface → a small square in the corner while the interface goes big → back.
  Every move is a smooth, measured 11–14-frame glide.
- **Played screen shares.** Every "open this, click that, type this" you say
  becomes a rebuilt app screen with a cursor doing exactly that, timed to your
  words. Every website you mention is the real page, captured and scrolled.
- **A measured rhythm.** About 16% full-frame camera, 39% half screen, 35% demo,
  a layout change every ~8 seconds — the mix that keeps long-form viewers
  watching.
- **Your look.** Bright paper, dark, or plain white ground with a slow
  "breathing" dot field; your accent colour; your font feel. Captions locked in
  one place (or off), quiet transition sounds (or off), optional music.
- **Free.** Everything runs on your computer: the open-source HyperFrames
  renderer, ffmpeg, Python. No API keys, no credits, no watermark.

## What you need

- **Claude Code** (any plan that runs it)
- **macOS or Linux** (Windows: run it inside WSL)
- **Node.js 22+**, **ffmpeg**, **Python 3.9+** — the setup checks these and tells
  Claude how to install anything missing, the free official way
- About 1.5 GB of free disk for the renderer, its browser and the speech model
- A talking-head recording (16:9, plain background, decent light)

## Install (about 5 minutes)

1. **Download** `NextPhase-Screenshare-LongForm.zip` and leave it in Downloads.
2. **Open Claude Code** in any folder.
3. **Paste the whole of `SETUP-PROMPT.txt`** and press Enter.

Claude installs the skill, sets up the free tools, asks you 8 quick questions
(channel and niche, bright or dark, accent colour, font, how much research it
should do for you, how many tokens to spend, captions/sound/music, camera side),
then renders a 13-second preview in your colours. Start a new Claude Code
session afterwards so the skill loads.

## Then use it

- "Edit ~/Desktop/my-video.mov with nextphase-screenshare"
- "Re-theme nextphase-screenshare: dark ground, green accent, condensed font"
- "Edit my latest recording with nextphase-screenshare, lean token mode"

Claude transcribes, cuts the dead air, **shows you a plan of every layout and
what plays in it, and waits for your go** — then builds the screen shares,
renders, and opens `out/final.mp4` for you to review. It never posts or
uploads anything.

## What is NOT included (bring your own)

- **Music.** None ships. If you turn music on, drop a track you have the rights
  to into the video's `assets/music/` folder.
- **Sound-effect packs.** The kit makes its own quiet transition sounds in code
  (royalty-free). Want different ones? Drop your files into the skill's `sfx/`.
- **Footage and screenshots of other people's work.** Claude captures real
  sites for your edit when you ask; you are responsible for having the rights
  to any third-party clip you put in a video.

See `LICENSE-NOTES.md` for what is inside and under which licence.
