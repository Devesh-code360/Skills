"""look.py <project> <source@t,t,...> | <source> --shots 4,9 | <source> --step t0,t1[,every] | --edit t,t,...  [--raw]
Big frames on one sheet (work/sheets/look.jpg). --step shows every frame between two times: use it to find THE frame a punch lands on.
Logos set with  logos  are already removed (--raw shows the footage as it came). --edit looks at the finished render."""
import argparse
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
a = argparse.ArgumentParser(); a.add_argument('project'); a.add_argument('what', nargs='?'); a.add_argument('--shots'); a.add_argument('--step'); a.add_argument('--edit')
a.add_argument('--raw', action='store_true'); A = a.parse_args(); P = A.project; F = project(P).get('fps', 25); cells = []; cols = 3
if A.edit:
    fn = os.path.join(P, 'out', 'final.mp4'); fn = fn if os.path.exists(fn) else os.path.join(P, 'work', 'picture.mp4'); need(fn, 'render first')
    I = probe(fn); s = dict(path=fn, w=I['w'], h=I['h'])
    for t in A.edit.split(','):
        cells.append(label(grab(s, float(t), F, fit(s, 360)), f'{float(t):.2f}s', .55))
else:
    name, _, ts = (A.what or 'fight').partition('@'); s = source(P, name); z = fit(s, 360)
    if A.step:
        v = [float(x) for x in A.step.split(',')]; n0, n1 = round(v[0] * F), round(v[1] * F); e = int(v[2]) if len(v) > 2 else max(1, (n1 - n0) // 40 + 1)
        for k, f in enumerate(read(s, n0, n1 - n0 + 1, F, z, not A.raw)):
            if k % e == 0:
                cells.append(label(f.copy(), f'{name}@{(n0 + k) / F:.2f}', .6))
        cols = 4
    elif A.shots:
        L = {x['id']: x for x in rj(os.path.join(P, 'work', f'shots_{name}.json'))}
        for i in A.shots.split(','):
            for t in np.linspace(L[int(i)]['start'] + .1, L[int(i)]['end'] - .15, 6):
                cells.append(label(grab(s, t, F, fit(s, 240), not A.raw), f'#{i} @{t:.2f}', .5))
        cols = 6
    else:
        for t in ts.split(','):
            cells.append(label(grab(s, float(t), F, z, not A.raw), f'{name}@{float(t):.2f}', .55))
o = os.path.join(P, 'work', 'sheets', 'look.jpg'); imwrite(o, grid(cells, cols), 88); print(o)
