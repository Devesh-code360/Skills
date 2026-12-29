"""frames.py <project>: exports the clean real frames the AI shots start from (ai/start_<id>.png, 1920x1080 or 1080x1920, logos removed, not graded)
and a sheet with the frames around each one, so you can check it is the right instant (work/sheets/start_frames.jpg)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *
T = Timeline(sys.argv[1]); W, H = T.W, T.H; cells = []
for s in T.shots:
    if s['kind'] != 'cinema': continue
    q = s['still']; src = T.src[q['src']]; o = os.path.join(T.P, 'ai', f'start_{s["id"]}.png'); R = rect(src['size'], W, H, q.get('z', 1), q.get('c', [.5, .5]))
    for d in (-3, 0, 3):
        im = warp(grab(src, q['in'] + d / T.F, T.F, src['size']), R, W, H)
        if d == 0: imwrite(o, im)
        cells.append(label(cv2.resize(im, (640, 360) if W > H else (270, 480), interpolation=cv2.INTER_AREA), f'{s["id"]} {q["src"]}@{q["in"] + d / T.F:.2f}' + ('  <- exported' if d == 0 else ''), .6))
    print(o)
o = os.path.join(T.P, 'work', 'sheets', 'start_frames.jpg'); imwrite(o, grid(cells, 3)); print(f'Look at {o}: sharp, right instant, no logo or scorebug left. Then run  prompts')
