"""Roblox-style expressions drawn in code ($0): black lines and dots on the plain face of the head.

  node scripts/run.mjs face-draw <project>/assets/faces/hero shock fear doubt determined relief blink talk happy sad angry asleep
      reads neutral.png (from face-canvas: the head's own texture, flat, from the front), writes <name>.png
  --feat x0 x1 y0 y1   where the model's own drawn face is, as fractions of the picture (default 0.12 0.88 0.30 0.93);
                       it is painted over with the skin colour first. --ink "#111111"  --scale 2.0 (feature size)
The features sit where a classic Roblox face has them: brows ~0.36, eyes ~0.52, mouth ~0.85 of the height (measured on the example hero).
Look at the result next to neutral.png; move things with --eyes y, --mouth y, --spread x (eye centres, 0..0.5)."""
import sys, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

a = sys.argv[1:]; D = Path(a[0])
def opt(k, d, n=1):
    if k not in a: return d
    i = a.index(k); v = [float(x) if x[0].isdigit() or x[0] == "." else x for x in a[i + 1:i + 1 + n]]
    return v if n > 1 else v[0]
skip = set()
for k, n in (("--feat", 4), ("--ink", 1), ("--scale", 1), ("--eyes", 1), ("--mouth", 1), ("--spread", 1), ("--brows", 1)):
    if k in a: i = a.index(k); skip.update(range(i, i + 1 + n))
names = [x for j, x in enumerate(a[1:], 1) if j not in skip and not x.startswith("--")]
FEAT = opt("--feat", [0.12, 0.88, 0.30, 0.93], 4); INK = opt("--ink", "#111111"); SC = opt("--scale", 2.0)
EY, MY, SP, BY = opt("--eyes", 0.515), opt("--mouth", 0.85), opt("--spread", 0.20), opt("--brows", 0.36)

base = Image.open(D / "neutral.png").convert("RGB"); W, H = base.size
arr = np.asarray(base).reshape(-1, 3)
skin = tuple(int(v) for v in np.median(arr[(arr.sum(1) > np.percentile(arr.sum(1), 40))], 0))   # the plain face colour
lw = max(3, int(W * 0.0075 * SC))

def blank():
    im = base.copy(); d = ImageDraw.Draw(im)
    d.rounded_rectangle([FEAT[0] * W, FEAT[2] * H, FEAT[1] * W, FEAT[3] * H], radius=W * 0.06, fill=skin)
    return im, d

def P(x, y): return (x * W, y * H)
def line(d, x0, y0, x1, y1, w=1.0): d.line([P(x0, y0), P(x1, y1)], fill=INK, width=int(lw * w), joint="curve")
def arc(d, cx, cy, rx, ry, a0, a1, w=1.0):
    d.arc([P(cx - rx, cy - ry), P(cx + rx, cy + ry)], a0, a1, fill=INK, width=int(lw * w))
def ell(d, cx, cy, rx, ry, fill=None, w=1.0):
    d.ellipse([P(cx - rx, cy - ry), P(cx + rx, cy + ry)], fill=fill, outline=INK if fill is None else None, width=int(lw * w))

L, R = 0.5 - SP, 0.5 + SP; s = SC
def brows(d, tilt=0.0, lift=0.0, w=0.075, raise_one=0.0):
    # tilt > 0: inner ends up (worry); tilt < 0: inner ends down (anger)
    for side, cx in ((-1, L), (1, R)):
        y = BY - (lift + (raise_one if side == 1 else 0)) * s
        inner, outer = cx - side * w * s / 2, cx + side * w * s / 2
        line(d, outer, y + tilt * 0.02 * s, inner, y - tilt * 0.02 * s)
def eyes_dot(d, r=0.035):                  # wide round eyes with a dot pupil
    for cx in (L, R):
        ell(d, cx, EY, r * s, r * s); ell(d, cx, EY, 0.009 * s, 0.009 * s, fill=INK)
def eyes_oval(d):                          # the calm filled oval eyes
    for cx in (L, R):
        ell(d, cx, EY, 0.028 * s, 0.040 * s, fill=INK); ell(d, cx - 0.008 * s, EY - 0.014 * s, 0.008 * s, 0.008 * s, fill="white")
def eyes_half(d, look=0.0):                # heavy lids: a line with a half pupil under it
    for cx in (L, R):
        line(d, cx - 0.032 * s, EY - 0.004 * s, cx + 0.032 * s, EY - 0.004 * s)
        d.pieslice([P(cx + look - 0.016 * s, EY - 0.02 * s), P(cx + look + 0.016 * s, EY + 0.02 * s)], 0, 180, fill=INK)
def eyes_closed(d, up=True):               # ^ ^ (happy) or a soft line (sleep / blink)
    for cx in (L, R):
        if up: arc(d, cx, EY + 0.012 * s, 0.03 * s, 0.022 * s, 200, 340)
        else: line(d, cx - 0.032 * s, EY, cx + 0.032 * s, EY)

def draw(name):
    im, d = blank()
    if name == "shock":
        brows(d, lift=0.03); eyes_dot(d); ell(d, 0.5, MY, 0.018 * s, 0.03 * s, fill=INK)
    elif name == "fear":
        brows(d, tilt=1.0, lift=0.02); eyes_dot(d, 0.032)
        x0, x1, y0, y1 = 0.5 - 0.045 * s, 0.5 + 0.045 * s, MY - 0.017 * s, MY + 0.017 * s
        d.rectangle([P(x0, y0), P(x1, y1)], outline=INK, width=int(lw * 0.7)); line(d, x0, MY, x1, MY, 0.6)
        for k in range(1, 4): line(d, x0 + k * (x1 - x0) / 4, y0, x0 + k * (x1 - x0) / 4, y1, 0.6)
    elif name == "doubt":
        brows(d, raise_one=0.025); eyes_half(d, look=0.012); line(d, 0.5 - 0.04 * s, MY + 0.008 * s, 0.5 + 0.055 * s, MY - 0.008 * s)
    elif name in ("determined", "angry"):
        brows(d, tilt=-1.4 if name == "angry" else -0.9); eyes_half(d)
        if name == "angry": arc(d, 0.5, MY + 0.03 * s, 0.05 * s, 0.03 * s, 200, 340)
        else: line(d, 0.5 - 0.035 * s, MY, 0.5 + 0.035 * s, MY)
    elif name == "relief":
        brows(d, tilt=0.5); eyes_closed(d, up=True); arc(d, 0.5, MY - 0.02 * s, 0.04 * s, 0.03 * s, 20, 160)
    elif name == "happy":
        brows(d, lift=0.015); eyes_oval(d); arc(d, 0.5, MY - 0.03 * s, 0.06 * s, 0.045 * s, 15, 165)
    elif name == "sad":
        brows(d, tilt=1.0); eyes_oval(d); arc(d, 0.5, MY + 0.03 * s, 0.04 * s, 0.025 * s, 200, 340)
    elif name == "talk":
        brows(d); eyes_oval(d); d.chord([P(0.5 - 0.035 * s, MY - 0.03 * s), P(0.5 + 0.035 * s, MY + 0.03 * s)], 0, 180, fill=INK)
    elif name in ("blink", "asleep"):
        brows(d, lift=-0.003); eyes_closed(d, up=False); line(d, 0.5 - 0.03 * s, MY, 0.5 + 0.03 * s, MY)
    else:
        raise SystemExit(f"unknown expression '{name}': shock fear doubt determined angry relief happy sad talk blink asleep")
    im.save(D / f"{name}.png"); print(name, "->", D / f"{name}.png")

for n in names: draw(n)
print("skin", skin)
