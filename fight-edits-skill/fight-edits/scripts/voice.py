"""voice.py <voice or video file> <project> [--from s] [--to s] [--text "the exact line"] [--model base|small] [--even]
Cuts the spoken line out of the file, finds when every word starts (faster-whisper, on this computer) and writes work/voice.wav and
work/voice.json. --text fixes the spelling. --even skips whisper and spreads the words over the sound."""
import argparse, difflib
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import soundfile as sf
a = argparse.ArgumentParser(); a.add_argument('src'); a.add_argument('project'); a.add_argument('--from', dest='t0', type=float); a.add_argument('--to', dest='t1', type=float)
a.add_argument('--text'); a.add_argument('--model', default='base'); a.add_argument('--even', action='store_true'); A = a.parse_args(); P = A.project; os.makedirs(os.path.join(P, 'work'), exist_ok=True)
src = A.src
if re.match('https?://', src, re.I):
    from fetch import fetch
    src, _ = fetch(src, os.path.join(P, 'source'), 'voice', 'audio')
x = load_audio(src, 1, A.t0, A.t1)[:, 0].copy(); dur = len(x) / SR
if dur > 40:
    sys.exit(f'that is {dur:.0f} s of sound: pass --from and --to around the line (about 3 to 8 s works best)')
e = np.sqrt(np.convolve(x ** 2, np.ones(960) / 960, 'same'))[::480]; v = np.where(e > .08 * e.max())[0] / 100; v = v[v >= np.where(e > .16 * e.max())[0][0] / 100 - .03]
x = x[int(max(0, v[0] - .06) * SR):int(min(dur, v[-1] + .15) * SR)]; dur = len(x) / SR      # whisper times the words best without silence around them
words = []
if not A.even:
    try:
        n = int(len(x) / 3); y = os.path.join(P, 'work', 'voice16.wav'); sf.write(y, x[:n * 3].reshape(-1, 3).mean(1), 16000); print('listening (the first time downloads the speech model, 145 MB for base)', flush=True)
        r = subprocess.run([sys.executable, '-X', 'utf8', '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hear.py'), y, A.model, os.path.join(HOME, 'models', 'whisper'), A.text or ''], capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode: raise RuntimeError((r.stderr.strip().splitlines() or ['?'])[-1])
        words = json.loads(r.stdout.strip().splitlines()[-1]); os.remove(y)
    except Exception as e:
        print(f'whisper did not run ({e}); spreading the words evenly instead', flush=True)
nz = lambda w: re.sub(r"[^\w]", '', w.lower())
e = np.sqrt(np.convolve(x ** 2, np.ones(960) / 960, 'same'))[::480]; v = np.where(e > .08 * e.max())[0] / 100
if A.text:
    T = A.text.split()
    if words:
        W = [None] * len(T)
        for op, i0, i1, j0, j1 in difflib.SequenceMatcher(None, [nz(w) for w in T], [nz(w[0]) for w in words], autojunk=False).get_opcodes():
            for k in range(i1 - i0):
                if op == 'equal' or (op == 'replace' and i1 - i0 == j1 - j0):
                    W[i0 + k] = words[j0 + k][1:]
        for k in range(len(T)):      # words whisper missed: share the gap between their neighbours
            if W[k] is None:
                r = next((q for q in range(k, len(T)) if W[q]), None); s0 = W[k - 1][1] if k else max(0, v[0]); s1 = W[r][0] if r is not None else words[-1][2]
                q = (r if r is not None else len(T)) - k; W[k] = [s0, s0 + max(.08, (s1 - s0) / q)]
        words = [[t, *w] for t, w in zip(T, W)]
    else:
        c = np.array([len(nz(t)) + 1.5 for t in T]); b = np.concatenate([[0], np.cumsum(c)]) / c.sum() * (v[-1] - v[0]) + v[0]; words = [[t, b[i], b[i + 1]] for i, t in enumerate(T)]
if not words:
    sys.exit('no words heard. Pass the line yourself:  --text "..."')
for k in range(1, len(words)):
    words[k][1] = max(words[k][1], words[k - 1][1] + .04)
s0 = max(0, words[0][1] - .06); s1 = min(dur, max(words[-1][2], v[v <= words[-1][2] + .5].max() if (v <= words[-1][2] + .5).any() else 0) + .08)
sf.write(os.path.join(P, 'work', 'voice.wav'), x[int(s0 * SR):int(s1 * SR)], SR, subtype='PCM_16')
W = [{'w': t.strip('.,?!;:"“”'), 'on': round(p - s0, 3), 'off': round(q - s0, 3), 'end': t[-1:] in '.,?!;:'} for t, p, q in words]
wj(os.path.join(P, 'work', 'voice.json'), {'duration': round(s1 - s0, 3), 'words': W})
print(f'{s1 - s0:.2f} s: ' + ' '.join(f'{w["w"]}@{w["on"]:.2f}' for w in W))
print('Check every word and its spelling. Wrong? Run again with  --text "the exact line"  or edit work/voice.json.')
