"""check.py <project> [--no-ocr]: measures out/final.mp4 and plan.json, reads every bit of text left in the picture (OCR, on this
computer), and draws out/sheet.jpg (every 10th frame) and out/moments.jpg (the drop, the punch, the match cuts). Report: out/CHECK.md"""
import difflib
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *
P = sys.argv[1]; T = Timeline(P); F = T.F; f = os.path.join(P, 'out', 'final.mp4'); need(f, 'run  render  and  mix  first'); I = probe(f); R = []; test = lambda n, ok, v, soft=False: R.append((n, 'PASS' if ok else 'LOOK' if soft else 'FAIL', v))
test('picture', (I['w'] > I['h']) == (T.W > T.H) and min(I['w'], I['h']) >= 720 and abs(I['fps'] - F) < .1, f'{I["w"]}x{I["h"]} {I["fps"]:.0f} fps'); test('length', abs(I['duration'] - T.END / F) < .15 and 28 <= I['duration'] <= 55, f'{I["duration"]:.2f} s (35-45 is the aim)')
l, p = loudness(f); test('loudness', -15.2 < l < -12.8, f'{l:.1f} LUFS'); test('true peak', p <= -.8, f'{p:.1f} dBTP'); mx = rj(os.path.join(P, 'work', 'mix.json'))
if 'voice' in mx: d = mx['voice'] - mx['under_voice']; test('voice over the bed', d >= 11.5, f'{d:.1f} dB (aim 12-14), voice at {mx["voice"]} LUFS')
g = [s['a'] for s in T.shots if s['kind'] in ('title', 'train', 'fight')]; off = max(abs(((a - T.DROP) / T.beat * 2) - round((a - T.DROP) / T.beat * 2)) * T.beat / 2 for a in g); test('cuts on the beat', off <= 1, f'worst {off:.2f} frames off a half beat')
for s in T.shots:
    if s['kind'] == 'replay': test('slow motion on real footage', min(np.diff(s['pos'])) >= .5, f'slowest {min(np.diff(s["pos"])) * 100:.0f} %')
    if s['kind'] == 'cinema':
        c = T.clip(s); m = (rj(T.cache('ai_' + s['id'], 'info.json'), {}) or rj(os.path.join(P, 'work', 'c720', 'ai_' + s['id'], 'info.json'), {})).get('match') if c else None
        test(f'{s["id"]} shot', True, 'AI clip' if c else 'frozen real frame (no AI clip)')
        if m: test(f'{s["id"]} match cut', m['ok'] and m['diff'] < 22, f'{m["points"]} matching points, scale {m["scale"]}, difference {m["diff"]}/255')
if T.words: test('lettering ends before the drop', max(w['b'] for w in T.words) <= T.DROP, ' '.join(w['text'] for w in T.words))
ocr = None
if '--no-ocr' not in sys.argv:
    try:
        from rapidocr_onnxruntime import RapidOCR
        ocr = RapidOCR()
    except Exception as e: print(f'no OCR here ({type(e).__name__}): look for text on the sheet yourself')
S = dict(path=f, w=I['w'], h=I['h'], duration=I['duration']); th = []; found = {}; mom = {}; black = 0; own = [re.sub(r'[^A-Z]', '', w['text'].upper()) for w in T.words] + [re.sub(r'[^A-Z]', '', T.plan['word'])]; line = ''.join(own); like = lambda a, b: difflib.SequenceMatcher(None, a, b).ratio(); mine = lambda t: t in line or max(like(t, w) for w in own) > .55 or sum(m.size for m in difflib.SequenceMatcher(None, t, line).get_matching_blocks()) >= .8 * len(t); want = {}
for n, fr in ((T.DROP - 1, 'before drop'), (T.DROP, 'drop'), (T.DROP + 4, 'title')): want[n] = fr
for s in T.shots:
    if s['kind'] == 'punch': want[s['a'] + 12] = 'the punch'
    if s['kind'] in ('cinema', 'turn'): want[s['a'] - 1] = 'last frame before'; want[s['a']] = s.get('id', 'turn'); want[s['a'] + 9] = s.get('id', 'turn') + ' +9'
step = 10
for n, fr in enumerate(read(S, 0, T.END, F, fit(S, 720), False)):
    if n % step == 0 or n in want:
        t = cv2.resize(fr, (240, 240 * fr.shape[0] // fr.shape[1]), interpolation=cv2.INTER_AREA)
        if n % step == 0: th.append(label(t, f'{n / F:.1f}', .4))
        if n in want: mom[n] = label(cv2.resize(fr, (480, 480 * fr.shape[0] // fr.shape[1]), interpolation=cv2.INTER_AREA), f'{want[n]} {n / F:.2f}s', .55)
    if fr.max() < 12 and 20 < n < T.END - 3 and abs(n - T.DROP) > 8: black += 1
    if ocr and n % step == 5:
        for q in ocr(fr)[0] or []:
            t = re.sub(r'[^A-Z0-9]', '', q[1].upper()); al = re.sub(r'[0-9]', '', t); x, y = np.mean(q[0], 0) / [fr.shape[1], fr.shape[0]]
            if len(t) > 2 and float(q[2]) > .6 and not (al and n < T.B(6) and mine(al)): found.setdefault(next((k for k in found if like(k, t) > .7), t), []).append((n / F, x, y))
test('no black holes', black == 0, f'{black} black frames in the edit'); imwrite(os.path.join(P, 'out', 'sheet.jpg'), grid(th, 12, 4), 84); imwrite(os.path.join(P, 'out', 'moments.jpg'), grid([mom[k] for k in sorted(mom)], 6), 88)
def place(x, y): return ('top' if y < .33 else 'bottom' if y > .67 else 'middle') + ' ' + ('left' if x < .33 else 'right' if x > .67 else 'centre')
M = [f'- **{k}** {len(v)}x, first at {v[0][0]:.1f} s, {place(*v[0][1:])}' for k, v in sorted(found.items(), key=lambda q: -len(q[1]))]
if ocr: test('text in the picture', not found, 'none' if not found else f'{len(found)} words, see the list', True)
wt(os.path.join(P, 'out', 'CHECK.md'), '\n'.join(['# Check', '', '|Test|Result|Value|', '|---|---|---|', *[f'|{a}|{b}|{c}|' for a, b, c in R], '', '## Text found in the picture (every 10th frame)', '', *(M or ['none' if ocr else 'OCR did not run: look at the sheet']), '',
    'Real things in the footage (gym walls, bag brands, sponsor names on ropes and shorts) are fine. TV logos, scorebugs, lower thirds, subtitles and watermarks are not: crop with z / c, or use  logos.']) + '\n')
wj(os.path.join(P, 'out', 'check.json'), {'tests': R, 'text': {k: len(v) for k, v in found.items()}, 'duration': I['duration']})
for a, b, c in R: print(f'  {b}  {a}: {c}')
for m in M[:14]: print('   ' + m)
print(f'{os.path.join(P, "out", "CHECK.md")}\nLook at {os.path.join(P, "out", "sheet.jpg")} and {os.path.join(P, "out", "moments.jpg")}')
