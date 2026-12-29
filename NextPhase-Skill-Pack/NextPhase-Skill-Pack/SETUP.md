# Setup — one time, ~10 minutes

You can hand this whole file to Claude: open Claude Code in this folder and say
*"read SETUP.md and set me up"*. Or do it yourself below.

---

## 1. Claude Code

<https://claude.com/claude-code> — install it and sign in.

## 2. Node 20+

The renderer (HyperFrames) runs on Node.

```bash
node -v        # want v20 or newer
```

Don't have it? Easiest on macOS/Linux:

```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.1/install.sh | bash
nvm install 22
```

No install step is needed for HyperFrames itself — the skills call it with
`npx --yes hyperframes ...`, which fetches it on first use.

## 3. ffmpeg + ffprobe

Every cut, concat, mix and encode goes through ffmpeg.

```bash
# macOS
brew install ffmpeg

# Debian / Ubuntu
sudo apt install ffmpeg

# Windows
winget install Gyan.FFmpeg
```

Check: `ffmpeg -version` and `ffprobe -version` both print something.

## 4. yt-dlp — for sourcing real clips

```bash
brew install yt-dlp          # macOS
pip install -U yt-dlp        # anywhere
```

## 5. Python 3.10+ and a few packages

The cut-tightening, caption-building, grading and matte scripts are Python.

```bash
python3 -m pip install --upgrade pillow numpy opencv-python
```

## 6. Optional — background removal (the "pop-out" head cut-out)

Only needed for layouts that matte you out of your background: the nextphase
pop-out, the persa head card, the vibecode agent beat. If you record on a green
screen or don't want the effect, skip it.

It uses [Robust Video Matting](https://github.com/PeterL1n/RobustVideoMatting).
Put it in a **persistent** virtualenv — not in `/tmp`, which macOS wipes:

```bash
mkdir -p ~/.cache/nextphase
python3 -m venv ~/.cache/nextphase/rvm_env
source ~/.cache/nextphase/rvm_env/bin/activate
pip install torch torchvision av pims tqdm
```

The skills activate it with:
`source ~/.cache/nextphase/rvm_env/bin/activate`

---

## PATH — read this if you hit "command not found"

Claude runs bash steps non-interactively, which does **not** load your normal
shell profile. If `ffmpeg` or `node` works in your terminal but fails when Claude
runs it, that's why. Tell Claude your paths, or export them at the top of each
step, e.g.:

```bash
export PATH="$HOME/.nvm/versions/node/v22.11.0/bin:/opt/homebrew/bin:$PATH"
```

(Substitute your own node version and, on Intel Macs, `/usr/local/bin`.)

Find yours with `which node ffmpeg yt-dlp`.

---

## Check it works

```bash
node -v && ffmpeg -version | head -1 && yt-dlp --version && python3 -c "import PIL, numpy; print('py ok')"
```

All four print → you're ready. Open Claude Code and say **"edit this video."**
