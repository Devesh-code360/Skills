"""finish.py: rendered frames + captions + the mix -> the finished MP4. Run by `run.mjs final`.

  python finish.py <project> [--name final] [--frames renders/frames] [--from 0] [--to <end>]

Captions come from <project>/data/captions.json when it exists ([{"text", "start", "end"}, ...] in seconds,
hand-picked phrases), else they are made from data/words.json: a few words at a time, never across a sentence or a
comma. Their look is the skill's scripts/caption_style.json, changed per video by <project>/caption_style.json.
Sound: build/mix.wav (run.mjs music), else data/narration.wav. Writes out/<name>.mp4 (1080x1920) and
out/<name>_share.mp4 (720x1280, small enough to send to a phone).
"""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SKILL = Path(__file__).resolve().parent.parent
args = sys.argv[1:]
P = Path(args[0]).resolve()
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
NAME = opt("--name", "final")
FR = P / opt("--frames", "renders/frames")
FPS = 24
W, H = 1080, 1920

st = json.loads((SKILL / "scripts" / "caption_style.json").read_text())
if (P / "caption_style.json").exists():
    st.update(json.loads((P / "caption_style.json").read_text()))

frames = sorted(f for f in FR.iterdir() if re.fullmatch(r"\d{4}\.(jpg|png)", f.name) and f.stat().st_size > 0)
if not frames:
    sys.exit(f"no frames in {FR}")
ext = frames[0].suffix
nums = [int(f.stem) for f in frames]
T0 = float(opt("--from", (nums[0] - 1) / FPS))
first = int(round(T0 * FPS)) + 1
if first not in nums:
    sys.exit(f"frame {first:04d}{ext} (t = {T0} s) is not rendered yet")
last = first
while last + 1 in nums:
    last += 1                                    # stop at the first missing frame
T1 = min(float(opt("--to", last / FPS)), last / FPS)
DUR = T1 - T0
if last < nums[-1]:
    print(f"note: frame {last + 1:04d} is missing, so the video stops at {T1:.2f} s")

# ---------------------------------------------------------------- caption phrases
def auto_phrases():
    sents = json.loads((P / "data" / "narration.sentences.json").read_text())["sentences"]
    words = json.loads((P / "data" / "words.json").read_text())
    ws, k = [], 0                                # keep each word inside its sentence's exact TTS times
    for li, s in enumerate(sents):
        n = len(s["text"].split())
        for w in words[k:k + n]:
            ws.append({**w, "s": min(max(w["s"], s["start"]), s["end"]), "e": max(min(w["e"], s["end"]), s["start"]), "line": li})
        k += n
    mx = int(st.get("words", 3))

    def sizes(n):
        if n <= mx:
            return [n]
        out = []
        while n > 0:
            if mx > 1 and n == mx + 1:
                out += [(n + 1) // 2, n // 2]; break
            out.append(mx); n -= mx
        return out

    chunks = []
    for li in sorted({w["line"] for w in ws}):
        sw = [w for w in ws if w["line"] == li]
        clause = []
        for i, w in enumerate(sw):
            clause.append(w)
            if i == len(sw) - 1 or re.search(r"[,;:]$", w["w"]):
                j = 0
                for n in sizes(len(clause)):
                    chunks.append(clause[j:j + n]); j += n
                clause = []
    out = []
    for j, c in enumerate(chunks):
        nxt = chunks[j + 1] if j + 1 < len(chunks) else None
        end = nxt[0]["s"] if nxt and nxt[0]["line"] == c[0]["line"] else c[-1]["e"] + 0.25
        out.append({"text": " ".join(x["w"] for x in c), "start": c[0]["s"], "end": end})
    return out


capf = P / "data" / "captions.json"
phrases = json.loads(capf.read_text()) if capf.exists() else auto_phrases()
strip = st.get("strip", ".,!?;:\"")
for p in phrases:
    t = p["text"].strip()
    t = t.strip(strip) if strip else t
    p["text"] = t.upper() if st.get("upper") else t

# ---------------------------------------------------------------- caption cards (PIL, no libass needed)
font = ImageFont.truetype(str(SKILL / "assets" / "fonts" / st.get("font", "Montserrat-ExtraBold.ttf")), int(st["size"]))
hexc = lambda h, a=255: tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def card(text, path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    l, t, r, b = d.textbbox((0, 0), text, font=font, stroke_width=int(st.get("outline", 0)))
    x = (W - (r - l)) / 2 - l
    y = st["y"] - (b - t) / 2 - t
    if st.get("shadow", 0):                      # a soft dark shadow under everything
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((x + st.get("shadow_dx", 0), y + st.get("shadow_dy", 4)), text, font=font,
                                fill=(0, 0, 0, int(255 * st.get("shadow_alpha", 0.6))),
                                stroke_width=int(st.get("outline", 0)) + 2, stroke_fill=(0, 0, 0, int(255 * st.get("shadow_alpha", 0.6))))
        img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(st["shadow"])))
        d = ImageDraw.Draw(img)
    d.text((x, y), text, font=font, fill=hexc(st["color"]),
           stroke_width=int(st.get("outline", 0)), stroke_fill=hexc(st.get("outline_color", "#000000")))
    img.save(path)


tmp = Path(tempfile.mkdtemp(prefix="captions_"))
blank = tmp / "blank.png"
Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(blank)
lst, t, n = [], 0.0, 0
for p in sorted(phrases, key=lambda p: p["start"]):
    a, b = max(p["start"] - T0, 0), min(p["end"] - T0, DUR)
    if b <= 0 or a >= DUR or b - a < 0.04:
        continue
    if a > t + 0.001:
        lst += [f"file '{blank}'", f"duration {a - t:.3f}"]
    n += 1
    cp = tmp / f"cap_{n:03d}.png"
    card(p["text"], cp)
    lst += [f"file '{cp}'", f"duration {b - max(a, t):.3f}"]
    t = b
lst += [f"file '{blank}'", f"duration {max(DUR - t, 0.05):.3f}", f"file '{blank}'"]
(tmp / "list.txt").write_text("\n".join(lst) + "\n")

# ---------------------------------------------------------------- assemble
mix = P / "build" / "mix.wav"
if not mix.exists():
    mix = P / "data" / "narration.wav"
(P / "out").mkdir(exist_ok=True)
out = P / "out" / f"{NAME}.mp4"
grain = int(st.get("grain", 0))
vf = f"[0:v]scale={W}:{H}:flags=lanczos,setsar=1" + (f",noise=alls={grain}:allf=t" if grain else "") + "[b];" \
     f"[1:v]fps={FPS},format=rgba[c];[b][c]overlay=0:0:eof_action=pass,fade=t=in:st=0:d=0.15,format=yuv420p[v]"
fade_out = max(DUR - 0.3, 0)
cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-start_number", str(first), "-i", str(FR / f"%04d{ext}"),
       "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
       "-ss", f"{T0:.3f}", "-t", f"{DUR:.3f}", "-i", str(mix),
       "-filter_complex", vf + f";[2:a]apad,afade=t=in:d=0.05,afade=t=out:st={fade_out:.2f}:d=0.3[a]",
       "-map", "[v]", "-map", "[a]", "-t", f"{DUR:.3f}",
       "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
       "-movflags", "+faststart", str(out)]
subprocess.run(cmd, check=True)
share = P / "out" / f"{NAME}_share.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-vf", "scale=720:1280:flags=lanczos", "-c:v", "libx264",
                "-crf", "23", "-preset", "medium", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(share)], check=True)
shutil.rmtree(tmp, ignore_errors=True)
print(f"{out}  ({DUR:.1f} s, {n} captions)\n{share}")
