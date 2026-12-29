"""Render chosen film frames as test stills (framing checks). Run by `run.mjs stills`.
  blender -b scene.blend --python stills.py -- --frames 60,200,... [--out review/stills] [--pct 30] [--samples 8]"""
import bpy, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d=None, c=str: c(argv[argv.index(n) + 1]) if n in argv else d
proj = os.path.dirname(bpy.data.filepath)
out = os.path.join(proj, opt("--out", os.path.join("review", "stills")))
os.makedirs(out, exist_ok=True)
for f in [int(x) for x in opt("--frames").split(",")]:
    sc = shots.scene_for(f)
    if sc is None:
        print(f"[still] {f}: outside the film ({shots.film_range()})", flush=True)
        continue
    t = time.time()
    shots.prepare(sc, opt("--pct", 30, int), opt("--samples", 8, int))
    keep = sc.frame_start, sc.frame_end
    sc.frame_start = sc.frame_end = f
    sc.render.filepath = os.path.join(out, "")
    sc.render.use_overwrite = True
    bpy.ops.render.render(animation=True, scene=sc.name)
    sc.frame_start, sc.frame_end = keep
    print(f"[still] {f} ({sc.name}) {time.time() - t:.1f}s", flush=True)
