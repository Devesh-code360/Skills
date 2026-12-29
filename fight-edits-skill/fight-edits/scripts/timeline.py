"""Reads plan.json into frame-exact shots, devices and words. Shared by prep, render, mix, frames and check."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
BG = ('vertical', 'diagonal', 'pivot', 'panels', 'flicker', 'rise')
GRADE = {'open': 'bw', 'jolt': 'bwfight', 'title': 'hard', 'train': 'gym'}


class Timeline:
    def __init__(s, P, side=1080):
        s.P = P; p = s.plan = rj(os.path.join(P, 'plan.json')) if os.path.exists(os.path.join(P, 'plan.json')) else sys.exit('no plan.json: run  plan  first')
        s.song = rj(os.path.join(P, 'work', 'song.json')); F = s.F = p['fps']; s.side = side; s.beat = s.song['beat'] * F; s.DROP = int(round(p['drop_at'] * F))
        s.W, s.H = (side, side * 16 // 9) if p.get('size') == '9:16' else (side * 16 // 9, side); s.U = side / 1080
        s.src = {}; s.shots = []; s.END = s.at(p['end'])
        for i, d in enumerate(p['shots']):
            r = {'z': [1.04, 1.1], 'c': [.5, .5], 'flash': 0, 'kind': 'train', 'label': '', **d}
            r.update(i=i, a=s.at(r['at']), grade=r.get('grade') or GRADE.get(r['kind'], 'fight')); s.shots.append(r)
            if 'src' in r:
                r['n0'] = int(round(r['in'] * F)); s.use(r['src'])
            if 'still' in r:
                r['s0'] = int(round(r['still']['in'] * F)); s.use(r['still']['src'])
        for i, r in enumerate(s.shots):
            r['end'] = s.shots[i + 1]['a'] if i + 1 < len(s.shots) else s.END; r['n'] = r['end'] - r['a']
            if r['n'] < 2:
                sys.exit(f'plan: shot {i + 1} ({r["label"]}) is {r["n"]} frames long. "at" times must go up.')
            if r['kind'] == 'replay':      # real speed, half speed on the wind-up, real speed again on the strike: never slower than 50 %
                n = r['n']; imp = int(round(r['impact'] * F)); slow = 2 * max(0, min(5, (n - 6) // 2)); rest = n - 4 - slow; a0 = imp - 4 - slow // 2 - rest
                r['pos'] = [a0 + k for k in range(rest)] + [a0 + rest + k / 2 for k in range(slow)] + [imp - 4 + k for k in range(4)]
        s.dev = []
        for d in p.get('devices', []):
            a = s.at(d['at']); n = int(d['frames'])
            if d['type'] == 'steps':
                a -= n
            q = next((r for r in s.shots if r['a'] <= a < r['end']), None)
            if q:
                n = min(n, q['end'] - a); s.dev.append({**d, 'a': a, 'n': n, 'i': q['i']}) if n > 1 else None
        s.words = [{**w, 'a': int(round(w['on'] * F)), 'b': int(round(w['off'] * F))} for w in p.get('words', [])]

    def use(s, n):
        if n not in s.src:
            q = source(s.P, n); q['size'] = fit(q, s.side); q['nf'] = max(1, int(q['duration'] * s.F) - 1); s.src[n] = q

    def at(s, v):
        """seconds of the edit, "b4" = beat 4 after the drop, "b38-12f" = 12 frames before it, "f90" = frame 90"""
        if isinstance(v, (int, float)):
            return int(round(v * s.F))
        m = re.match(r'^([bf]?)(-?[\d.]+)([+-]\d+)?f?$', str(v).replace(' ', ''))
        if not m:
            sys.exit(f'plan: "{v}" is not a time (use 3.2, "b12", "b12.5", "b38-12f" or "f90")')
        x = float(m[2]); k = m[1]
        return int(round(s.DROP + x * s.beat if k == 'b' else x if k == 'f' else x * s.F)) + int(m[3] or 0)

    def B(s, b):
        return int(round(s.DROP + b * s.beat))

    def pos(s, r, j):
        """source frame (may be a half) of a shot at its own frame j"""
        if r['kind'] == 'replay':
            x = r['pos'][max(0, min(j, r['n'] - 1))]
        elif r['kind'] == 'cinema':
            x = r['s0']
        else:
            x = r['n0'] + j * r.get('speed', 1)
            x = x if r.get('speed', 1) != 1 else int(x)
        return max(0, min(x, s.src[r['src'] if 'src' in r else r['still']['src']]['nf']))

    def clip(s, r):
        f = r.get('clip') and os.path.join(s.P, r['clip'])
        return f if f and os.path.exists(f) else None

    def cache(s, *k):
        return os.path.join(s.P, 'work', f'c{s.side}', *map(str, k))


@lru_cache(None)
def glyph(txt, script, size, ang=0.):
    size = max(8, int(size)); f = ImageFont.truetype(SCRIPT if script else ANTON, size)
    im = Image.new('L', (int(f.getlength(txt)) + 2 * size, int(size * 2.4))); ImageDraw.Draw(im).text((size, size * .4), txt, font=f, fill=255, stroke_width=max(1, size // 60) if script else 0)
    if ang:
        im = im.rotate(ang, Image.BICUBIC, expand=True)
    return np.array(im.crop(im.getbbox()))


def rect(size, W, H, z, c):
    """the crop (x, y, w, h) of a source frame that fills the edit at zoom z, centred on c"""
    sw, sh = size; k = min(sw / W, sh / H) / max(z, .3); w, h = W * k, H * k      # z under 1 (9:16 only): the whole width of a punch, a blurred copy fills the rest
    p = lambda q, s, v: float(np.clip(q * s - v / 2, 0, s - v)) if v <= s else (s - v) / 2
    return p(c[0], sw, w), p(c[1], sh, h), w, h


def warp(im, r, W, H, sc=1., interp=cv2.INTER_CUBIC):
    x, y, w, h = [v * sc for v in r]
    if w > W * 1.6:
        interp = cv2.INTER_AREA
    o = cv2.warpAffine(im, np.float32([[W / w, 0, -x * W / w], [0, H / h, -y * H / h]]), (W, H), flags=interp, borderMode=cv2.BORDER_REPLICATE); ih, iw = im.shape[:2]
    if w > iw * 1.002 or h > ih * 1.002:
        x0, x1, y0, y1 = [int(round(v)) for v in (max(0, -x * W / w), min(W, (iw - x) * W / w), max(0, -y * H / h), min(H, (ih - y) * H / h))]
        b = np.zeros_like(o) if im.ndim == 2 else cv2.convertScaleAbs(cv2.resize(cv2.GaussianBlur(warp(im, rect((iw, ih), W // 8, H // 8, 1.1, (.5, .5)), W // 8, H // 8), (0, 0), 4), (W, H)), alpha=.45)
        b[y0:y1, x0:x1] = o[y0:y1, x0:x1]; o = b
    return o


def ease(u):
    u = min(1., max(0., u)); return u * u * (3 - 2 * u)


def sim(a, b):
    """similarity transform a -> b from matching details, and how many details agree"""
    ga, gb = [cv2.createCLAHE(2.5, (8, 8)).apply(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)) for x in (a, b)]
    o = cv2.SIFT_create(3000, contrastThreshold=.02); ka, da = o.detectAndCompute(ga, None); kb, d2 = o.detectAndCompute(gb, None)
    if da is None or d2 is None or len(kb) < 8:
        return None, 0
    m = [x[0] for x in cv2.BFMatcher().knnMatch(da, d2, k=2) if len(x) == 2 and x[0].distance < .75 * x[1].distance]
    if len(m) < 8:
        return None, len(m)
    M, i = cv2.estimateAffinePartial2D(np.float32([ka[x.queryIdx].pt for x in m]), np.float32([kb[x.trainIdx].pt for x in m]), ransacReprojThreshold=4)
    return M, int(i.sum()) if i is not None else 0
