"""get.py <file | YouTube / Google Drive link> <project> --as training|fight|<any name> [--from s] [--to s]
Registers a clip in project.json (nothing is re-encoded: frames are read from the file itself), finds its shots, draws numbered
contact sheets (work/sheets/<name>_01.jpg ...) and, for fight footage, points at corner logos and scorebugs that never move."""
import argparse, glob
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

a = argparse.ArgumentParser(); a.add_argument('src'); a.add_argument('project'); a.add_argument('--as', dest='name', default='training')
a.add_argument('--from', dest='t0', type=float); a.add_argument('--to', dest='t1', type=float)
A = a.parse_args(); P = A.project; N = re.sub(r'[^a-z0-9_-]+', '-', A.name.lower())
os.makedirs(os.path.join(P, 'work', 'sheets'), exist_ok=True)
src = A.src
if re.match('https?://', src, re.I):
    from fetch import fetch
    src, _ = fetch(src, os.path.join(P, 'source'), N, 'video'); print('saved', src, flush=True)
I = probe(src)
if not I.get('w'):
    sys.exit(f'no picture in {src}')
f = I['fps']; fps = 25 if abs(f - 25) < .3 or abs(f - 50) < .6 else 24 if abs(f - 24) < .3 else 30
pj = project(P); old = pj['sources'].get(N, {})
ab = os.path.abspath(src); rel = os.path.relpath(ab, P) if ab.startswith(os.path.abspath(P) + os.sep) else ab
pj['sources'][N] = {'file': rel, 'w': I['w'], 'h': I['h'], 'fps': f, 'duration': I['duration'], 'logos': old.get('logos', []) if old.get('file') == rel else []}
if N == 'fight' or 'fps' not in pj:      # the edit runs at the fight's own frame rate, so the punch is never re-timed
    pj['fps'] = fps
wj(os.path.join(P, 'project.json'), pj)
s = source(P, N); t0 = A.t0 or 0.0; t1 = min(A.t1 or I['duration'], I['duration'])
print(f'{N}: {I["w"]}x{I["h"]} {f:.2f} fps {I["duration"]:.1f} s; looking for shots', flush=True)
tw, th = fit(s, 180); AF = 12.5 if I['duration'] < 1500 else 6.0
shots = []; cur = []; prev = None; start = 0; last = 0; diffs = []; samp = []
def close(e):
    if e > start and cur:
        shots.append({'id': len(shots) + 1, 'start': round(t0 + start / AF, 2), 'end': round(t0 + e / AF, 2), '_t': [cur[int(len(cur) * q)] for q in (.15, .5, .85)]})
k = 0
for fr in read(s, t0 * AF, int((t1 - t0) * AF), AF, (tw, th), clean=False):
    g = cv2.resize(cv2.cvtColor(fr, cv2.COLOR_BGR2HSV), (64, 36), interpolation=cv2.INTER_AREA)
    h = cv2.calcHist([g], [0, 1, 2], None, [12, 6, 6], [0, 180, 0, 256, 0, 256]); cv2.normalize(h, h); v = g[..., 2].astype(np.int16)
    if prev is not None:
        hd = cv2.compareHist(prev[0], h, cv2.HISTCMP_BHATTACHARYYA); pd = np.abs(v - prev[1]).mean(); diffs.append(hd)
        if (hd > max(.34, 2.6 * np.median(diffs[-15:])) or (hd > .24 and pd > 38)) and k - last >= 4:
            close(k); cur = []; start = last = k
    cur.append(fr.copy()); cur = cur[::2] if len(cur) > 120 else cur
    if k % max(1, int((t1 - t0) * AF / 90)) == 0:
        samp.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32))
    prev = (h, v); k += 1
close(k)
if not shots:
    sys.exit('no frames could be read')
for x in glob.glob(os.path.join(P, 'work', 'sheets', f'{N}_*.jpg')):
    os.remove(x)
cells = []; cw, ch = (213, 120) if tw >= th else (96, 170)
for x in shots:
    c = np.hstack([cv2.resize(q, (cw, ch), interpolation=cv2.INTER_AREA) for q in x.pop('_t')]); cells.append(label(c, f'#{x["id"]} {x["start"]:.1f}-{x["end"]:.1f}s', .45))
print(f'{len(shots)} shots. Open EVERY sheet (cell = one shot, its number, its seconds):')
for i in range(0, len(cells), 24):
    fn = os.path.join(P, 'work', 'sheets', f'{N}_{i // 24 + 1:02d}.jpg'); imwrite(fn, grid(cells[i:i + 24], 3), 86); print('  ' + fn)
wj(os.path.join(P, 'work', f'shots_{N}.json'), shots)

# marks that never move: the same edge in the same place through most of the sampled frames
if N == 'fight' and len(samp) > 12:
    G = [np.stack([cv2.Sobel(x, cv2.CV_32F, 1, 0), cv2.Sobel(x, cv2.CV_32F, 0, 1)]) for x in samp]; M = np.abs(np.mean(G, 0)).sum(0); A_ = np.mean(np.abs(G), 0).sum(0) + 6
    m = ((M / A_ > .62) & (M > 14)).astype(np.uint8); H, W = m.shape
    m[int(H * .24):int(H * .76), int(W * .2):int(W * .8)] = 0
    m = cv2.dilate(m, np.ones((5, 13), np.uint8)); n, _, st, _ = cv2.connectedComponentsWithStats(m, 8)
    bx = [(x / W, y / H, w / W, h / H) for x, y, w, h, ar in st[1:] if ar > 60 and w > 6]
    if bx:
        print('\nMarks that stay in one place (logos, scorebug). Look, then remove small ones with  logos  and crop big ones with "z"/"c":')
        print('  --boxes "' + ';'.join(','.join(f'{v:.3f}' for v in b) for b in bx[:8]) + '"')
