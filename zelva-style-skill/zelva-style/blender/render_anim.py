"""Render the film from scene.blend, resume-safe. Run by `run.mjs render`.

  blender -b scene.blend --python render_anim.py -- [--out renders/frames] [--pct 100] [--samples N]
          [--start F] [--end F] [--png]

Frames land as <out>/0001.jpg ... in film frame numbers. Frames already on disk are kept (use_overwrite off,
placeholders on), so a stopped render continues where it stopped. Prints "frame N done in X s" for `run.mjs progress`.
"""
import bpy, os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d=None, c=str: c(argv[argv.index(n) + 1]) if n in argv else d
proj = os.path.dirname(bpy.data.filepath)
out = os.path.join(proj, opt("--out", os.path.join("renders", "frames")))
os.makedirs(out, exist_ok=True)
a, b = shots.film_range()
start, end = opt("--start", a, int), opt("--end", b, int)
if "--out" not in argv:
    os.makedirs(os.path.join(proj, "data"), exist_ok=True)
    json.dump({"start": start, "end": end, "count": end - start + 1}, open(os.path.join(proj, "data", "frames.json"), "w"))

T = {"t0": time.time(), "n": 0, "last": time.time()}


def post(scene, *_):
    T["n"] += 1
    now = time.time()
    print(f"[render] frame {scene.frame_current} done in {now - T['last']:.1f} s "
          f"(avg {(now - T['t0']) / T['n']:.1f} s/frame)", flush=True)
    T["last"] = now


bpy.app.handlers.render_post.append(post)
for sc in shots.shot_scenes():
    f0, f1 = max(start, sc.frame_start), min(end, sc.frame_end)
    if f0 > f1:
        continue
    shots.prepare(sc, opt("--pct", 100, int), opt("--samples", None, int), jpeg="--png" not in argv)
    keep = sc.frame_start, sc.frame_end
    sc.frame_start, sc.frame_end = f0, f1
    sc.render.filepath = os.path.join(out, "")
    sc.render.use_overwrite = "--force" in argv
    sc.render.use_placeholder = True
    T["last"] = time.time()
    print(f"[render] {sc.name}: frames {f0}-{f1}", flush=True)
    bpy.ops.render.render(animation=True, scene=sc.name)
    sc.frame_start, sc.frame_end = keep
print(f"[render] done: {T['n']} frames in {time.time() - T['t0']:.0f} s -> {out}", flush=True)
