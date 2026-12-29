"""logos.py <project> <source> --boxes "x,y,w,h;x,y,w,h" [--from s --to s] [--at t] [--clear]
Marks to paint out of a source (fractions of the frame, 0-1), then a before / after picture (work/sheets/logos.jpg).
Small corner logos paint out well. A big scorebug or a lower third does not: crop it away with "z" and "c" on the shot."""
import argparse
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
a = argparse.ArgumentParser(); a.add_argument('project'); a.add_argument('source'); a.add_argument('--boxes'); a.add_argument('--from', dest='t0', type=float)
a.add_argument('--to', dest='t1', type=float); a.add_argument('--at', type=float); a.add_argument('--clear', action='store_true'); A = a.parse_args(); P = A.project
pj = project(P); source(P, A.source); L = [] if A.clear else pj['sources'][A.source].get('logos', [])
for b in (A.boxes or '').split(';'):
    if b.strip():
        v = [float(x) for x in b.split(',')]
        if len(v) != 4 or max(v) > 1 or min(v) < 0:
            sys.exit('a box is four numbers from 0 to 1: left, top, width, height')
        L.append({'box': v, 'from': A.t0, 'to': A.t1})
pj['sources'][A.source]['logos'] = L; wj(os.path.join(P, 'project.json'), pj); s = source(P, A.source); F = pj['fps']
t = A.at if A.at is not None else (A.t0 or 0) + .5 * ((A.t1 or s['duration']) - (A.t0 or 0)); z = fit(s, 480)
o = os.path.join(P, 'work', 'sheets', 'logos.jpg'); imwrite(o, grid([label(grab(s, t, F, z, c), n, .6) for c, n in ((False, 'before'), (True, 'after'))], 2), 90)
print(f'{len(L)} boxes on {A.source}. Look at {o}')
