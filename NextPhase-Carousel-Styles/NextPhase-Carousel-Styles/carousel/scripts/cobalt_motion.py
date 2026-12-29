"""Render Cobalt slides as seamless looping MP4s: the details move, the photograph stays still.

template-cobalt.html exposes window.__setT(t) (stars, letters, callouts, scribble, arrow, grain).
This steps it frame by frame in headless Chromium at 1080x1350, screenshots every frame and pipes
the frames into ffmpeg (H.264, yuv420p, 30 fps, +faststart; what Instagram takes as is).

Usage: python cobalt_motion.py <run_dir> [--fps 30] [--only 1,3]
Writes <run_dir>/motion/slideNN.mp4 and, to check the loop, motion/seams/slideNN.jpg
(last frame | first frame: they must look like two consecutive frames).
"""
import argparse
import io
import json
import subprocess
from pathlib import Path

import carousel_config as cfg
from carousel_render import _slide_html


def _abs(slide):
    """Plan paths may be relative to carousel/; the renderer reads bg_file from the cwd."""
    s = dict(slide)
    for k in ("bg_file", "alt_file", "subject_file"):
        if s.get(k) and not Path(s[k]).is_absolute():
            s[k] = str(cfg.CAROUSEL_ROOT / s[k])
    return s


def render_motion(run_dir, fps=30, only=None):
    from playwright.sync_api import sync_playwright
    from PIL import Image

    run_dir = Path(run_dir)
    plan = json.loads((run_dir / "plan.json").read_text())
    template = (Path(__file__).resolve().parent / plan.get("template", "template-cobalt.html")).read_text()
    out_dir = run_dir / "motion"
    (out_dir / "seams").mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": cfg.CANVAS_W, "height": cfg.CANVAS_H},
                                device_scale_factor=1)
        for slide in plan["slides"]:
            idx = slide["index"]
            if only and idx not in only:
                continue
            page.set_content(_slide_html(template, _abs(slide), plan), wait_until="networkidle")
            page.wait_for_function("() => window.__ready === true && !!window.__setT", timeout=20000)
            loop = page.evaluate("() => window.__loop")
            n = round(loop * fps)
            out = out_dir / f"slide{idx:02d}.mp4"
            ff = subprocess.Popen(
                ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(fps), "-i", "-",
                 "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-profile:v", "high",
                 "-pix_fmt", "yuv420p", "-r", str(fps), "-movflags", "+faststart", str(out)],
                stdin=subprocess.PIPE)
            first = last = None
            for i in range(n):
                page.evaluate("t => window.__setT(t)", i / fps)
                png = page.screenshot(type="png", clip={"x": 0, "y": 0,
                                                        "width": cfg.CANVAS_W, "height": cfg.CANVAS_H})
                ff.stdin.write(png)
                if i == 0:
                    first = png
                last = png
            ff.stdin.close()
            if ff.wait() != 0:
                raise SystemExit(f"[slide {idx}] ffmpeg failed")
            a, b = Image.open(io.BytesIO(last)), Image.open(io.BytesIO(first))
            seam = Image.new("RGB", (a.width * 2, a.height))
            seam.paste(a.convert("RGB"), (0, 0)); seam.paste(b.convert("RGB"), (a.width, 0))
            seam.resize((a.width, a.height // 2)).save(out_dir / "seams" / f"slide{idx:02d}.jpg", quality=85)
            print(f"[slide {idx}] {n} frames, {loop}s loop -> {out}")
        browser.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--only", default="", help="comma-separated slide indexes")
    a = ap.parse_args()
    render_motion(a.run_dir, a.fps, {int(x) for x in a.only.split(",") if x})
