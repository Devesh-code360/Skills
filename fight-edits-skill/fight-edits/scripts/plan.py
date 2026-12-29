"""plan.py <project> [--cinema | --no-cinema] [--vertical] [--force]
picks.json (the moments you chose) -> plan.json (every shot, device and word on the beat of the song). picks.json is what you edit
and re-run; plan.json can be fine-tuned by hand afterwards. See SKILL.md for the fields."""
import argparse
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from timeline import glyph
a = argparse.ArgumentParser(); a.add_argument('project')
for n in ('cinema', 'no-cinema', 'vertical', 'force'):
    a.add_argument('--' + n, action='store_true')
A = a.parse_args(); P = A.project; out = os.path.join(P, 'plan.json')
if os.path.exists(out) and not A.force:
    sys.exit('plan.json exists already. --force makes a new one from picks.json (hand edits in plan.json are lost).')
K = rj(os.path.join(P, 'picks.json')) if os.path.exists(os.path.join(P, 'picks.json')) else sys.exit('write picks.json first (SKILL.md, step 4)')
need(os.path.join(P, 'work', 'song.json'), 'run  song  first'); song = rj(os.path.join(P, 'work', 'song.json')); beat = song['beat']; pj = project(P); F = K.get('fps') or pj.get('fps', 25)
def pick(v, **d):
    """"training@84.5" or {"at": "training@84.5", "z": 1.2, "c": [.5, .4], ...}"""
    v = {'at': v} if isinstance(v, str) else dict(v); n, _, t = v.pop('at').partition('@'); s = source(P, n); t = float(t)
    if not 0 <= t < s['duration']:
        sys.exit(f'picks: {n}@{t} is outside the clip (it is {s["duration"]:.1f} s long)')
    v = {**d, **v}; z = v.pop('z', None); q = {**v, 'src': n, 'in': t}
    if z is not None:
        q['z'] = z if isinstance(z, list) else [z, round(z * 1.06, 3)]
    return q
one = lambda q: q['z'][0] if isinstance(q.get('z'), list) else 1.0
V = rj(os.path.join(P, 'work', 'voice.json'), {}) or {}; warn = []
for k in ('title', 'training', 'punch', 'win'):
    if not K.get(k):
        sys.exit(f'picks.json needs "{k}"')
cinema = True if A.cinema else False if A.no_cinema else any(os.path.exists(os.path.join(P, 'ai', f'{x}.mp4')) for x in ('freeze', 'reaction', 'shout', 'ending'))
# ---------------------------------------------------------------- how many beats each part gets (whole bars, 35-45 s in total)
bpm = song['bpm']; T = [(4, 3), (5.5, 3), (7, 3), (8, 0, 'vertical'), (10, 0, 'whip'), (11, 0, 'diagonal'), (13, 0), (14, 3), (15, 0, 'panels'), (16.5, 0, 'rise', 'steps'), (18, 0), (19, 3), (20, 0, 'whip'),
    (21, 0, 'pivot'), (23, 3), (24, 4), (25.5, 3), (26.5, 0, 'whip'), (28, 0, 'vertical', 'steps'), (29.5, 0), (30.5, 4), (32, 4, 'flicker')]
if bpm < 106:
    T = [t for t in T if t[0] < 20] + [(t[0] - 8, *t[1:]) for t in T if t[0] >= 28]; FZ = 32
elif bpm > 150:
    T = [t for t in T if t[0] < 28] + [(t[0] + 21, *t[1:]) for t in T if 7 <= t[0] < 15] + [(t[0] + 8, *t[1:]) for t in T if t[0] >= 28]; FZ = 48
else:
    FZ = 40
WN = FZ + ((24 if bpm > 150 else 16) if cinema else 8); LAST = WN + (16 if cinema else 12)
# ---------------------------------------------------------------- the opening
if V.get('words'):
    lead = 2.4 if V['duration'] < 6.5 else 1.5; T0 = max(5.6, lead + V['duration'] + .10); tv = T0 - .10 - V['duration']
else:
    T0 = 12 * beat if 12 * beat > 5 else 16 * beat; tv = 0
T0 = round(T0 * F) / F; J = .27 * 4 if K.get('jolt') else 0; S = []; O = [pick(q, z=1.06) for q in K.get('opening', [])]
if not O:
    warn.append('no "opening" shots: using the first training shots'); O = [pick(q, z=1.06) for q in K['training'][:4]]
cutp = {4: [0, .28, .64, .88], 3: [0, .30, .70], 2: [0, .30]}.get(len(O), [i / len(O) for i in range(len(O))])
for q, u in zip(O, cutp):
    q.pop('at', None); S.append({'at': round(u * (T0 - J), 3), 'kind': 'open', 'label': 'opening', **q})
if J:
    S.append({'at': round(T0 - J, 3), 'kind': 'jolt', 'label': 'jolt: a glimpse of the fight', **pick(K['jolt'], z=1.12)})
S.append({'at': 'b0', 'kind': 'title', 'label': K.get('word', 'PRECISION'), **pick(K['title'], z=1.12)})
# ---------------------------------------------------------------- the training montage
D = []; tr = [pick(q) for q in K['training']]; nt = len(tr); r = beat * F / 13.04; fr = lambda n: max(4, int(round(n * r)))
if nt < len(T):
    warn.append(f'{nt} training picks for {len(T)} slots: some come back at a later moment. Add picks for a richer montage.')
for k, t in enumerate(T):
    q = dict(tr[k % nt]); b = t[0]; e = T[k + 1][0] if k + 1 < len(T) else FZ - 6; lap = k // nt
    if lap:
        q['in'] = round(min(q['in'] + 1.4 * lap, source(P, q['src'])['duration'] - 1.6), 2); q['z'] = [1.22, 1.3] if lap % 2 else [1.08, 1.16]
    if 'hit' in q:      # a punch or a landing in this shot: start so that it falls on a half beat
        h = q['hit']; m = min((x for x in (.5, 1, 1.5) if x < e - b), key=lambda x: abs(x * beat - (h - q['in'])), default=.5); q['in'] = round(max(0, h - m * beat), 3)
    q.setdefault('z', [[1.04, 1.11], [1.12, 1.05], [1.08, 1.15]][k % 3]); q.setdefault('flash', t[1]); S.append({'at': f'b{b:g}', 'kind': 'train', 'label': 'training', **q}); n = (e - b) * beat * F
    for d in t[2:]:
        if q.get('device') is False:
            continue
        if d == 'vertical': D.append({'type': d, 'at': f'b{b:g}+3f', 'frames': fr(min(26, n - 5)), 'from': 'right' if k % 2 else 'left'})
        if d == 'whip': D.append({'type': d, 'at': f'b{b:g}', 'frames': 4, 'dir': 1 if k % 2 else -1})
        if d == 'diagonal': D += [{'type': d, 'at': f'b{b:g}', 'frames': fr(20), 'dir': 1}, {'type': d, 'at': f'b{b + 1:g}', 'frames': fr(20), 'dir': -1}]
        if d == 'panels': D.append({'type': d, 'at': f'b{b:g}+2f', 'frames': fr(16)})
        if d == 'rise': D.append({'type': d, 'at': f'b{b:g}+2f', 'frames': fr(17)})
        if d == 'pivot': D.append({'type': d, 'at': f'b{b:g}+3f', 'frames': fr(22)})
        if d == 'steps': D.append({'type': d, 'at': f'b{e:g}', 'frames': fr(9)})      # "at" = where it ENDS: the cut
        if d == 'flicker': D.append({'type': d, 'at': f'b{b:g}+5f', 'frames': int(n) - 5}); S[-1]['desat'] = .45
# ---------------------------------------------------------------- the fight, the punch, the frozen part, the win
X = [pick(q) for q in K.get('exchanges', [])][:2]; pu = pick(K['punch']); zp = one(pu); cp = pu.get('c', [.5, .5]); imp = pu['in']
if len(X) < 2:
    warn.append('give two "exchanges" from the fight; the gap is filled from the seconds before the punch')
    X += [{'src': pu['src'], 'in': max(0, imp - 4 + 1.5 * k)} for k in range(2 - len(X))]
for k, q in enumerate(X):
    m = .5 if k else 1
    q.setdefault('z', [1.06, 1.12]); q.update(**({'in': round(max(0, q['hit'] - m * beat), 3)} if 'hit' in q else {'hit': q['in'] + m * beat})); S.append({'at': f'b{FZ - 6 + 2 * k}', 'kind': 'fight', 'label': 'exchange', **q})
S.append({'at': f'b{FZ - 2}-12f', 'kind': 'punch', 'src': pu['src'], 'in': round(imp - 12 / F, 4), 'z': [zp, zp], 'c': cp, 'label': 'THE punch, real speed'})
S.append({'at': f'b{FZ - 2}+5f', 'kind': 'replay', 'src': pu['src'], 'in': imp, 'impact': imp, 'z': [round(zp * 1.015, 4), round(zp * 1.03, 4)], 'c': cp, 'label': 'the punch again, ramp'})
def cin(id, b, q, match, **k):
    c = {'at': b, 'kind': 'cinema', 'id': id, 'still': {'src': q['src'], 'in': q['in'], 'z': one(q), 'c': q.get('c', [.5, .5])}, 'match': match, 'label': id}
    if cinema:
        c.update(clip=f'ai/{id}.mp4', **{'from': 0, 'to': None}); c.update((K.get('cinema') or {}).get(id, {}))
    S.append({**c, **k})
re_ = pick(K['reaction']) if K.get('reaction') else None; wi = pick(K['win']); en = pick(K['ending']) if K.get('ending') else {**wi, 'z': [round(one(wi) * 1.25, 3)] * 2}
cin('freeze', f'b{FZ}', pu, True)
if re_:
    cin('reaction', f'b{FZ + ((13 if bpm > 150 else 9) if cinema else 4)}', re_, False)
turn = pick(K['turn']) if K.get('turn') else {'src': wi['src'], 'in': round(wi['in'] - 12 / F, 4)}
S.append({'at': f'b{WN}', 'kind': 'turn', 'z': [round(one(wi) * 1.03, 4)] * 2, 'c': wi.get('c', [.5, .5]), 'label': 'the real turn into the win', **turn})
cin('shout', f'b{WN}+12f', wi, True)
if not cinema:
    for k, q in enumerate([pick(q, z=1.06) for q in K.get('celebration', [])][:2]):
        S.append({'at': f'b{WN + 4 + 2 * k}', 'kind': 'fight', 'label': 'celebration', **q})
cin('ending', f'b{LAST - 4}', en, False)
# ---------------------------------------------------------------- the lettering
W_, H_ = (1080, 1920) if A.vertical or K.get('size') == '9:16' else (1920, 1080); L = []; words = V.get('words') or []
if not words and K.get('lines'):      # no voice: the words land on the beats of the quiet build
    ws = K['lines'].split() if isinstance(K['lines'], str) else K['lines']; st = 1 if len(ws) <= 9 else .5; first = T0 - (len(ws) * st + .5) * beat
    words = [{'w': w, 'on': first + k * st * beat, 'off': first + (k + 1) * st * beat, 'end': False} for k, w in enumerate(ws)]
SM = set('and to of the my in with or but for at on by from an'.split())
if words:
    w = [dict(q, on=q['on'] + tv, off=q['off'] + tv) for q in words]; n = len(w); stop = next((i + 1 for i in range(n) if w[i]['end'] or (i + 1 < n and w[i + 1]['on'] - w[i]['off'] > .3)), n)
    ns = 0 if n < 5 else min(9, stop - (2 if stop == n or stop > 7 else 0), n - 2); ns = K.get('stack', ns if ns >= 3 else 0); st = w[:ns]; si = w[ns:]
    if st:
        big = max(range(ns), key=lambda i: (len(st[i]['w']) if st[i]['w'].lower() not in SM else 0, i)); side = K.get('side', 'right'); vert = H_ > W_
        mw = W_ * (.8 if vert else .40); rows = []; cur = []; cw = 0
        def style(i):
            t = st[i]['w']; s = t.lower() in SM
            return dict(text=t.capitalize() if s else t.upper(), script=s, size=330 if i == big else 250 if s else 165, color='white' if i == big or len(t) == 1 else 'red', angle=8 if s else 0, on=st[i]['on'])
        for i in range(ns):
            q = style(i); g = glyph(q['text'], q['script'], q['size'], q['angle']); q['g'] = g.shape
            if cur and (i == big or i - 1 == big or cw + g.shape[1] + 34 > mw):
                rows.append(cur); cur = []; cw = 0
            cur.append(q); cw += g.shape[1] + 34
        rows.append(cur); hs = [max(q['g'][0] if not q['script'] else q['g'][0] * .8 for q in R) for R in rows]; k = min(1.25, H_ * (.5 if vert else .84) / (sum(hs) + 24 * (len(rows) - 1)), *[mw / (sum(q['g'][1] for q in R) + 34 * (len(R) - 1)) for R in rows])
        y = H_ * (.62 if vert else .5) - k * (sum(hs) + 24 * (len(rows) - 1)) / 2; cx = W_ * (.5 if vert else .72 if side == 'right' else .28)
        for R, h in zip(rows, hs):
            x = cx - k * (sum(q['g'][1] for q in R) + 34 * (len(R) - 1)) / 2
            for q in R:
                g = q.pop('g'); L.append({**q, 'size': round(q['size'] * k), 'x': round((x + k * g[1] / 2) / W_, 4), 'y': round((y + k * h / 2) / H_, 4), 'off': si[0]['on'] if si else T0 - .04}); x += k * (g[1] + 34)
            y += k * (h + 24)
    # one big word at a time; tiny words ride along as small script; words shorter than 4 frames join the next one
    G = []; i = 0
    while i < len(si):
        q = si[i]; pre = None
        if q['w'].lower() in SM and i + 1 < len(si):
            pre = q; i += 1; q = si[i]
        t = q['w']; on = q['on']
        while i + 1 < len(si) and si[i + 1]['on'] - q['on'] < .17 and len(t) + len(si[i + 1]['w']) < 11:
            i += 1; t += ' ' + si[i]['w']
        G.append((pre, t.upper(), on)); i += 1
    for i, (pre, t, on) in enumerate(G):
        off = (G[i + 1][0]['on'] if G[i + 1][0] else G[i + 1][2]) if i + 1 < len(G) else T0 - .04; g = glyph(t, False, 340); z = min(340, 340 * .9 * W_ / g.shape[1]); z = min(z, 300) if len(t) > 5 else z
        k = z / 340; inv = i == 0 and st
        L.append({'text': t, 'script': False, 'size': round(z), 'color': 'white' if inv else 'red', 'angle': 0, 'on': on, 'off': off, 'x': .5, 'y': .5, **({'invert': True} if inv else {}), **({'last': True} if i == len(G) - 1 else {})})
        if pre:
            L.append({'text': pre['w'].lower(), 'script': True, 'size': 380, 'color': 'red', 'angle': 8, 'on': pre['on'], 'off': off, 'x': round(max(.03 + glyph(pre['w'].lower(), True, 380, 8).shape[1] / 2 / W_, .5 - k * g.shape[1] / 2 / W_ - .01), 4), 'y': round(.5 - k * g.shape[0] / 2 / H_ - .09, 4)})
    L.sort(key=lambda q: q['on'])
    for q in L:
        q['on'] = round(q['on'], 3); q['off'] = round(q['off'], 3)
wj(out, {'fps': F, 'size': '9:16' if H_ > W_ else '16:9', 'word': K.get('word', 'PRECISION').upper(), 'drop_at': T0, 'voice_at': round(tv, 3) if V.get('words') else None, 'cinema': cinema,
         'parts': {'freeze': FZ, 'win': WN, 'last_hit': LAST}, 'end': f'b{LAST}+8f', 'look': K.get('look', {}), 'stack_side': K.get('side', 'right') if words and L else None, 'shots': S, 'devices': D, 'words': L})
print(f'plan.json: {T0 + LAST * beat + 8 / F:.1f} s, {F} fps, {len(S)} shots, {len(D)} devices, {len(L)} words; cinema mode {"ON" if cinema else "off (real freeze frames)"}; drop at {T0:.2f} s, freeze at {T0 + FZ * beat:.2f}, win at {T0 + WN * beat:.2f}')
for w in warn:
    print('NOTE: ' + w)
