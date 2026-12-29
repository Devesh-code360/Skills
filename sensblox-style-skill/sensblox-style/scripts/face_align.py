"""Line each Higgsfield expression edit up with the neutral canvas, then keep only the eyes / brows / nose / mouth
area of the edit (a soft oval), so the edges match the model's own texture exactly.

  node scripts/run.mjs face-align <project>/assets/faces/hero shock fear doubt blink
      reads neutral.png and <name>_raw.png (the downloaded edits), writes <name>.png
  --oval cx cy rx ry   the kept area as fractions of the picture (default 0.5 0.53 0.33 0.38)
Image models move and re-tint a picture a little when they edit it; this undoes both (shift by phase correlation,
skin colour matched on the forehead and cheeks)."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

D = Path(sys.argv[1]); names = [a for a in sys.argv[2:] if not a.startswith("--")]
oval = (0.5, 0.53, 0.33, 0.38)
if "--oval" in sys.argv:
    i = sys.argv.index("--oval"); oval = tuple(float(v) for v in sys.argv[i + 1:i + 5]); names = [n for n in names if n not in sys.argv[i + 1:i + 5]]
ref_im = Image.open(D / "neutral.png").convert("RGB"); w, h = ref_im.size
ref = np.asarray(ref_im, np.float32)

def gray_blur(a):
    return np.asarray(Image.fromarray(a.astype(np.uint8)).convert("L").filter(ImageFilter.GaussianBlur(3)), np.float32)

def shift_of(a, b):
    """(dy, dx) that moves b onto a: phase correlation, with a Hann window."""
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    A = np.fft.fft2((a - a.mean()) * win); B = np.fft.fft2((b - b.mean()) * win)
    R = A * np.conj(B); R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real; y, x = np.unravel_index(np.argmax(r), r.shape)
    if y > a.shape[0] // 2: y -= a.shape[0]
    if x > a.shape[1] // 2: x -= a.shape[1]
    return int(y), int(x)

yy, xx = np.mgrid[0:h, 0:w]
cx, cy, rx, ry = oval[0] * w, oval[1] * h, oval[2] * w, oval[3] * h
mask = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1).astype(np.uint8) * 255
mask = np.asarray(Image.fromarray(mask).filter(ImageFilter.GaussianBlur(w * 0.022)), np.float32)[..., None] / 255
g0 = gray_blur(ref)
for name in names:
    ed = np.asarray(Image.open(D / f"{name}_raw.png").convert("RGB").resize((w, h), Image.LANCZOS), np.float32)
    dy, dx = shift_of(g0, gray_blur(ed))
    al = np.roll(ed, (dy, dx), axis=(0, 1))
    sk = (slice(int(0.17 * h), int(0.25 * h)), slice(int(0.37 * w), int(0.63 * w)))   # forehead: skin in both
    off = np.median(ref[sk].reshape(-1, 3), 0) - np.median(al[sk].reshape(-1, 3), 0)
    al = np.clip(al + off * 0.9, 0, 255)
    out = al * mask + ref * (1 - mask)
    Image.fromarray(out.astype(np.uint8)).save(D / f"{name}.png")
    print(f"{name}: shift {dx:+d},{dy:+d} px, skin offset {np.round(off, 1).tolist()}  -> {D / (name + '.png')}")
