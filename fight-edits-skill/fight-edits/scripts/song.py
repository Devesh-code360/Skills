"""song.py <audio file | ncs.io page | link> <project> [--drop s] [--bpm n] [--win s] [--bed s]
Finds the tempo, a steady beat grid, THE drop (first downbeat after the build), a quiet section for the frozen part and the second
drop for the win. Writes work/song.wav, work/song.json, work/sheets/song.png and MUSIC_CREDIT.txt for NCS songs."""
import argparse
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import soundfile as sf
a = argparse.ArgumentParser(); a.add_argument('src'); a.add_argument('project')
for n in ('drop', 'bpm', 'win', 'bed'):
    a.add_argument('--' + n, type=float)
A = a.parse_args(); P = A.project; src = A.src; os.makedirs(os.path.join(P, 'work'), exist_ok=True)
if re.match('https?://', src, re.I):
    from fetch import fetch
    src, credit = fetch(src, os.path.join(P, 'source'), 'song', 'audio'); print('saved', src)
    if credit:
        wt(os.path.join(P, 'MUSIC_CREDIT.txt'), credit + '\n'); print('Credit for the description (MUSIC_CREDIT.txt):\n' + credit)
x = load_audio(src); sf.write(os.path.join(P, 'work', 'song.wav'), x, SR, subtype='PCM_16'); dur = len(x) / SR
if dur < 45:
    sys.exit(f'the song is only {dur:.0f} s long; use the full track')
m = x.mean(1); F = np.fft.rfft(m); fq = np.fft.rfftfreq(len(m), 1 / SR)
lo = np.fft.irfft(F * (fq < 150), len(m)); hi = np.fft.irfft(F * (fq > 3000), len(m)); del F
hop = 480; env = lambda y: np.sqrt(np.add.reduceat(y[:len(y) // hop * hop] ** 2, np.arange(0, len(y) // hop * hop, hop)) / hop)
el, eh, ea = env(lo), env(hi), env(m)
rise = lambda e, k: np.maximum(0, np.diff(np.log(e + k), prepend=np.log(e[0] + k)))
on = rise(el, 1e-3) + rise(ea, 1e-3) + rise(eh, 1e-4)
# tempo: the steady grid that sits on the most attack energy, measured over the loudest 60 s
L = min(len(on) - 500, 6000); c = np.convolve(ea, np.ones(L), 'valid'); s0 = int(np.argmax(c[::50]) * 50); w = np.convolve(on, [.5, 1, .5], 'same')[s0:s0 + L]
def score(b):
    p = 6000 / b; ph = np.arange(0, p, 1.); ix = (ph[:, None] + np.arange(0, (L - p) / p)[None] * p).round().astype(int); v = w[np.minimum(ix, L - 1)].mean(1); k = int(v.argmax()); return v[k], ph[k]
if A.bpm:
    cand = [(1, A.bpm)]
else:
    cand = [(score(b)[0] * np.exp(-.5 * (np.log2(b / 125) / .5) ** 2), b) for b in np.arange(84, 176, .1)]
bpm = max(cand)[1]; bpm = max((score(b)[0], b) for b in np.arange(bpm - .3, bpm + .3, .01))[1]
bpm = round(bpm) if abs(bpm - round(bpm)) < .06 else round(bpm * 2) / 2 if abs(bpm * 2 - round(bpm * 2)) < .06 else bpm      # songs are made at round tempos
beat = 60 / bpm; ph = score(bpm)[1]
# on the kick, not between two kicks: compare the two possible half-beat grids on the attacks of the low end alone
kl = rise(np.maximum(el, .15 * np.percentile(el, 95)), 1e-3)[s0:s0 + L]; kk = lambda p: np.mean([kl[max(0, int(q) - 2):int(q) + 4].max() for q in np.arange(p, L - 10, beat * 100)])
ph = ph if kk(ph) >= kk((ph + beat * 50) % (beat * 100)) else (ph + beat * 50) % (beat * 100); ph = (s0 + ph) / 100 % beat
g = np.arange(ph, dur - 4 * beat, beat); lv = lambda e, t, n: float(np.sqrt((e[max(0, int(t * 100)):max(1, int((t + n * beat) * 100))] ** 2).mean() + 1e-12))
db = lambda v: 20 * np.log10(v + 1e-6)
# the drop: the beat where the low end and the level jump most against the bar before it, and stay up for four bars
fl, fa = db(np.percentile(el, 80)) - 16, db(np.percentile(ea, 80)) - 20
def jump(t):
    a4, b4 = lv(ea, t, 16), lv(ea, t - 4 * beat, 4); l4, m4 = lv(el, t, 16), lv(el, t - 4 * beat, 4)
    return (max(fa, db(a4)) - max(fa, db(b4))) + .7 * (max(fl, db(l4)) - max(fl, db(m4))) + .5 * (db(l4) - db(np.percentile(el, 80))) + 1.5 * (max(fl, db(el[int(t * 100):int(t * 100) + 8].max())) - max(fl, db(np.median(el[max(0, int(t * 100) - 40):max(1, int(t * 100) - 3)]))))
J = {float(t): jump(t) for t in g if t > 5 and t + 40 * beat < dur}
if not J:
    sys.exit('the song has no room for a drop and 40 beats after it')
drop = A.drop if A.drop else max(((v - .035 * t), t) for t, v in J.items())[1]
if not A.drop:      # the exact attack: the steepest rise within 80 ms of the grid
    i = max(0, int((drop - .11) * SR)); q = np.sqrt(np.convolve(m[i:i + int(.24 * SR)] ** 2, np.ones(96) / 96, 'same'))[::48]; w = 20; d = [q[k:k + w].mean() - q[k - w:k].mean() for k in range(30, len(q) - 50)]
    drop = i / SR + (30 + int(np.argmax(d))) / 1000
bars = [(drop + k * 4 * beat, lv(ea, drop + k * 4 * beat, 4), lv(el, drop + k * 4 * beat, 4)) for k in range(int((dur - drop) / beat / 4))]
e = np.array([db(b[1]) + .6 * db(b[2]) for b in bars])
opt = [(np.mean(e[k:k + 4]) - np.mean(e[max(0, k - 4):k]) + .3 * np.mean(e[k:k + 4]) - (.6 if k % 4 else 0), k) for k in range(10, len(bars) - 5)]
win = A.win if A.win else bars[max(opt)[1]][0] if opt else drop
bed = A.bed if A.bed else win - 16 * beat if win > drop + 30 * beat else drop
out = {'song': os.path.abspath(src), 'duration': round(dur, 2), 'bpm': round(bpm, 3), 'beat': beat, 'drop': round(drop, 4), 'win': round(win, 4), 'bed': round(bed, 4)}
wj(os.path.join(P, 'work', 'song.json'), out)
W, H = 1600, 340; im = np.full((H, W, 3), 24, np.uint8); X = lambda t: int(t / dur * (W - 20)) + 10
cv = np.convolve(ea, np.ones(50) / 50, 'same')[::10]; cv /= cv.max()
for t, n, col, nm in ((drop, 40, (40, 40, 160), 'DROP'), (bed, 16, (110, 80, 40), 'freeze bed'), (win, 17, (40, 110, 40), 'win')):
    cv2.rectangle(im, (X(t), 30), (X(t + n * beat), H - 40), col, -1); label(im, f'{nm} {t:.1f}', .45, (X(t) + 3, 24))
cv2.polylines(im, [np.array([[X(i / 10), int(H - 40 - v * (H - 80))] for i, v in enumerate(cv)], np.int32)], False, (90, 230, 200), 2, cv2.LINE_AA)
for t in range(0, int(dur), 10):
    label(im, f'{t}', .4, (X(t), H - 14))
imwrite(os.path.join(P, 'work', 'sheets', 'song.png'), im)
print(f'{bpm:.2f} BPM, drop {drop:.2f} s, quiet bed {bed:.2f} s, second drop {win:.2f} s')
print('next best drops: ' + ', '.join(f'{t:.1f}' for _, t in sorted(((v - .035 * t, t) for t, v in J.items()), reverse=True)[1:6]) + '   (--drop <s> to force one)')
print('Look at work/sheets/song.png: the red block must start where the song hits, the blue one should be quieter, the green one loud again.')
