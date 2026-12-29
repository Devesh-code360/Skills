# NextPhase Skill Pack

Six video-editing skills for Claude Code. You drop a recording, Claude asks you
two questions, and it builds the edit — graphics, captions, sourced media, sound
design and the final render.

These are the exact skills used to make the NextPhase videos. Nothing is stripped
out.

---

## What's inside

**Short format — 9:16 (TikTok / Reels / Shorts)**

| skill | what it does |
|---|---|
| `nextphase-short-editing` | The full shorts pipeline, with **three looks built in**: **house** (camera as a matted pop-out on a cream plate, the frame changes every beat), **persa** (full bleed — the camera *is* the frame), and **tierlist** (a tier board owns the top half, cards land on the beat). Ships the SFX palette, the music bed, block library, brand marks and the mascot set. |

**Long format — 16:9 (YouTube)**

| skill | the look |
|---|---|
| `nextphase-long-editing` | Coral on a dark dotted grid. Cards, chapter wipes, article highlighters. The house long-form style. |
| `motiongraphics` | Violet/magenta glow. Lit glass tiles, self-building node diagrams, slam headlines on wiping bars, light-leak transitions. |
| `persa` | A warm, desaturated film grade over your raw footage. Hard-cut one-word captions with the subject matted back on top, so your head occludes the big words. |
| `vibecode` | Saturated cobalt under cut-paper collage. A fake editing timeline drawn on ruled paper that builds clip by clip, scissored screenshots, hand-drawn red X marks, stop-motion churn. |
| `zak` | A rounded window floating on pure black. One serif line in the air above, tight white 2–4 word captions hard-cutting inside the window. Nothing moves at all. |

Plus `nextphase-studio` — the router. It's the one that asks you the questions.

Each style is a **measured** design system, not a mood board: the colours,
type sizes, timings and easing were pulled frame-by-frame off real reference
edits and written down as numbers.

---

## Install (2 minutes)

You need **[Claude Code](https://claude.com/claude-code)** installed.

### Option A — just use it here (easiest)

1. Unzip this folder anywhere you like.
2. Open a terminal in it and run `claude`.
3. Say: **"edit this video"** and drag your recording in.

The skills are already wired up in this folder — Claude will find them.

### Option B — make them available in every project

Double-click **`install.command`** (macOS), or run:

```bash
mkdir -p ~/.claude/skills
cp -R .claude/skills/* ~/.claude/skills/
```

Then restart Claude Code. The skills now work from any folder.

### Before your first edit

Run through **`SETUP.md`** — it installs the render toolchain (ffmpeg, yt-dlp,
HyperFrames). It's a one-time thing, and Claude can do it for you: open
Claude Code here and say *"read SETUP.md and set me up"*.

---

## How to use it

Open Claude Code in a folder and say:

> **"edit this video"** — and drop in your recording.

Claude will ask you:

1. **Short format or long format?**
2. **Which style?**

Answer, and it takes it from there — transcribe, tighten the cuts, plan the
structure, source real screenshots and clips, build the graphics, score it, and
render out an MP4.

You approve the plan before it builds, and you approve the final cut. **It will
never post or upload anything.** That's on purpose.

Tips:
- If you already know the look, just say it: *"edit this as a short, tierlist style."*
- Say *"show me"* at any point and it renders what it has so far.
- The plan step is where to give notes. It's much cheaper to fix a plan than a render.

---

## A note on what's in here

The skill folders include reference stills, brand marks and demo screenshots that
were used to build and calibrate the styles. They're there so the measurements
stay checkable. They're reference material — don't ship third-party logos, frames
or footage in a video you publish without checking the rights yourself.

The original source reels and videos the styles were measured off are **not**
included, for the same reason. You don't need them: every number that matters
was written down in the `reference/` docs.

---

Made by Jad · NextPhase
