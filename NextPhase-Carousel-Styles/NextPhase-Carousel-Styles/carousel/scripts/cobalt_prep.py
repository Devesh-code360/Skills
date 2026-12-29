"""Cobalt Groove: turn a generated studio photo into a flat-cobalt plate.

The sheet says "the background is always flat cobalt" (#1E5CA6). Image models paint a
slightly different, noisy blue, so this pulls every backdrop pixel to the exact swatch:

    w   = how close the pixel is to the measured backdrop colour (soft key)
          x (1 - subject alpha from cutout.py), so the subject itself is never touched
    out = pixel + w * (cobalt - pixel)

Pure backdrop becomes exactly #1E5CA6, curls and fringe pixels keep their detail (they
sit far from the backdrop colour), and no hard cut-out edge is ever drawn. The template
adds grain over everything afterwards, so the plate is deliberately clean.

Usage:
    python3 cobalt_prep.py <photo.png> [<out.png>]     # cutout is <photo>.cutout.png (made if missing)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

COBALT = np.array([0x1E, 0x5C, 0xA6], dtype=np.float32)
NEAR, FAR = 22.0, 75.0   # RGB distance: <= NEAR is backdrop, >= FAR is subject


def prep(photo: str | Path, out: str | Path | None = None) -> Path:
    photo = Path(photo)
    out = Path(out) if out else photo.with_name(photo.stem + ".plate.png")
    cut = photo.with_name(photo.stem + ".cutout.png")
    if not cut.exists():
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import cutout
        cutout.cutout(photo, cut)

    rgb = np.asarray(Image.open(photo).convert("RGB")).astype(np.float32)
    alpha = np.asarray(Image.open(cut).convert("RGBA"))[..., 3].astype(np.float32) / 255.0
    if alpha.shape != rgb.shape[:2]:
        alpha = np.asarray(Image.open(cut).convert("RGBA").resize(
            (rgb.shape[1], rgb.shape[0]), Image.LANCZOS))[..., 3].astype(np.float32) / 255.0

    bg = rgb[alpha < 0.02]
    backdrop = np.median(bg, axis=0) if len(bg) else COBALT
    dist = np.linalg.norm(rgb - backdrop, axis=2)
    key = np.clip((FAR - dist) / (FAR - NEAR), 0.0, 1.0)
    w = (key * (1.0 - alpha))[..., None]
    plate = rgb + w * (COBALT - rgb)
    Image.fromarray(np.clip(plate + 0.5, 0, 255).astype(np.uint8)).save(out)
    print(f"{out}  backdrop #{int(backdrop[0]):02X}{int(backdrop[1]):02X}{int(backdrop[2]):02X} -> #1E5CA6")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        raise SystemExit(1)
    prep(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
