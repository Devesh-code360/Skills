"""render.py <project> [--preview] [--workers 2] [--frames 7.1,12.4 | b4,b38]   -> work/picture.mp4 (or work/frames/*.jpg)
Builds every picture of the edit from plan.json: the black-and-white opening and its lettering, the word slam, the montage devices,
the punch ramp, the frozen part and the win."""
import argparse
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *
import prep
a = argparse.ArgumentParser(); a.add_argument('project'); a.add_argument('--preview', action='store_true'); a.add_argument('--workers', type=int, default=2); a.add_argument('--frames'); a.add_argument('--part')
A = a.parse_args(); T = Timeline(A.project, 720 if A.preview else 1080); W, H, U, F, END, DROP, BEAT, B, SH = T.W, T.H, T.U, T.F, T.END, T.DROP, T.beat, T.B, T.shots; fs = F / 25
LOOK = {'teal': .52, 'exposure': 0, 'grain': 1, **T.plan.get('look', {})}; RED = (11, 0, 224); WHITE = (250, 250, 250)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); nx = xx / W * 2 - 1; ny = yy / H * 2 - 1; VIG = (np.clip(1 - .17 * (nx * nx + ny * ny) ** 1.3, 0, 1) * 255).astype(np.uint8); VIG3 = cv2.merge([VIG] * 3)
RG = np.random.default_rng(7); GRAIN = [cv2.GaussianBlur(RG.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .8 * U) * 1.7 * LOOK['grain'] for _ in range(6)]
px = lambda v: int(round(v * U))

# ---------------------------------------------------------------- grades
X = (0, 8, 16, 24, 32, 48, 64, 96, 128, 168, 205, 235, 255)
lut3 = lambda *v: np.stack([np.interp(np.arange(256), X, q) for q in v], 1).round().clip(0, 255).astype(np.uint8)[None]
TEAL = lut3([1, 5, 13, 25, 37, 62, 86, 121, 152, 183, 213, 235, 246], [1, 5, 14, 27, 42, 72, 99, 137, 169, 203, 231, 246, 252], [0, 3, 8, 16, 26, 47, 69, 99, 122, 155, 183, 217, 237])
WARM = lut3([0, 3, 8, 15, 23, 36, 54, 84, 111, 147, 190, 225, 240], [0, 4, 12, 23, 37, 57, 77, 112, 146, 184, 217, 238, 245], [0, 4, 12, 22, 37, 63, 89, 127, 160, 200, 228, 245, 251])
curve = lambda *p: np.interp(np.arange(256), *zip(*p)).round().clip(0, 255).astype(np.uint8)
GYMC = curve((0, 0), (12, 3), (30, 15), (60, 45), (100, 90), (150, 142), (200, 188), (255, 238)); BWC = curve((0, 3), (15, 8), (40, 34), (90, 96), (150, 168), (210, 218), (255, 240))
BWF = curve((0, 0), (25, 5), (60, 38), (120, 140), (190, 222), (255, 250)); HARD = curve((0, 0), (40, 3), (80, 24), (130, 72), (190, 140), (255, 190))
HERO = curve((0, 6), (15, 16), (35, 70), (65, 140), (100, 196), (150, 232), (200, 248), (255, 255)); FIGHTC = curve((0, 0), (12, 5), (30, 25), (70, 74), (128, 140), (190, 204), (255, 252))
gray = lambda f: cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)


@lru_cache(None)
def gain(i):
    """phone clips and film footage differ a lot in brightness: pull each shot part of the way to one level"""
    s = SH[i]; m = gray(raw(s['src'] if 'src' in s else s['still']['src'], int(T.pos(s, s['n'] // 2))))[::8, ::8].mean(); tgt = {'gym': 64, 'bw': 58, 'hard': 74}.get(s['grade'], 0)
    k = float(np.clip((tgt / max(8, m)) ** .5, .62, 1.22)) if tgt else 1.; return k * 2 ** (LOOK['exposure'] + s.get('exposure', 0))


def grade(f, k, g0=1.):
    if abs(g0 - 1) > .02: f = cv2.convertScaleAbs(f, alpha=g0)
    if k in ('bw', 'bwfight'):
        g = cv2.multiply(cv2.LUT(gray(f), BWC if k == 'bw' else BWF), VIG, scale=(.94 if k == 'bw' else 1) / 255); return cv2.merge([g, g, cv2.convertScaleAbs(g, alpha=.975)])
    if k == 'hard':
        return cv2.merge([cv2.multiply(cv2.LUT(gray(f), HARD), VIG, scale=1 / 255)] * 3)
    if k == 'gym':
        t = LOOK['teal']; a_ = cv2.addWeighted(cv2.LUT(f, TEAL), t, f, 1 - t, 0); b, g, r = cv2.split(cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32))
        key = np.clip((r - b - 6) * .045, 0, 1) * np.clip((r - 35) / 38, 0, 1); key = cv2.resize(cv2.GaussianBlur(key, (9, 9), 2.1), (W, H))
        a_ = cv2.blendLinear(cv2.LUT(f, WARM), a_, key, 1 - key); a_ = cv2.multiply(cv2.LUT(a_, GYMC), VIG3, scale=1 / 255); return cv2.addWeighted(a_, .66, cv2.merge([gray(a_)] * 3), .34, 0)
    a_ = cv2.LUT(f, FIGHTC).astype(np.float32); l = a_.mean(2, keepdims=True); a_ += np.clip(1 - l / 90, 0, 1) * np.array([1.5, 2.5, -3.5], np.float32) * (l / 20).clip(0, 1)
    return cv2.multiply(np.clip(l + (a_ - l) * .92, 0, 255).astype(np.uint8), VIG3, scale=1 / 255)


# ---------------------------------------------------------------- frames
@lru_cache(28)
def raw(src, n):
    im = imread(T.cache(f'{src}_{n}.jpg'))
    return im if im is not None else sys.exit(f'frame {n} of {src} is missing: run render again')


def box(s, j):
    u = float(np.clip(j / max(1, s['n'] - 1), -.1, 1.1)); return rect(T.src[s['src']]['size'], W, H, s['z'][0] + (s['z'][1] - s['z'][0]) * u, s['c'])


@lru_cache(8)
def carried(src, n):
    """the half frame between two real frames: the real frame n moved by half of the camera move (nothing is blended, nothing ghosts)"""
    a_ = raw(src, n); M, k = sim(a_, raw(src, n + 1))
    if k < 12: return a_
    h, w = a_.shape[:2]; return cv2.warpAffine(a_, ((M + np.float32([[1, 0, 0], [0, 1, 0]])) / 2).astype(np.float32), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


INFO = {r['id']: rj(T.cache('ai_' + r['id'], 'info.json'), {}) for r in SH if r['kind'] == 'cinema'}
def cinema(s, q):
    q = int(np.clip(q, 0, s['n'] - 1)); n = s['n']
    if T.clip(s):
        im = imread(T.cache('ai_' + s['id'], f'{q:04d}.jpg'))
        if not s.get('match'): return im
        M = np.float32(INFO[s['id']].get('T', [[1, 0, 0], [0, 1, 0]])); u = ease(q / (20 * fs)); M = M * (1 - u) + np.float32([[1, 0, 0], [0, 1, 0]]) * u; z = 1.03
        Z = np.float32([[1 / z, 0, W / 2 - W / 2 / z], [0, 1 / z, H / 2 - H / 2 / z], [0, 0, 1]])      # same 3 % push as the real shot before it
        return cv2.warpAffine(im, (np.vstack([M, [0, 0, 1]]) @ Z)[:2].astype(np.float32), (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    # no AI clip: the real frame stays frozen under a slow push-in; long holds get a second, closer push half way
    st = s['still']; two = n > 4.6 * BEAT; h = n // 2 if two else n; k = q >= h if two else False; u = (q - h) / max(1, n - h) if k else q / max(1, h); z = st.get('z', 1) * (1.03 if s.get('match') or s['id'] == 'ending' else 1.0) * ((1.24 + .13 * u) if k else 1 + .15 * ease(u * .5 + .12 * u))
    c = st.get('c', [.5, .5]); im = warp(raw(st['src'], s['s0']), rect(T.src[st['src']]['size'], W, H, z, c), W, H); d = (yy - H * .5) ** 2 / (H * .62) ** 2 + (xx - W * .5) ** 2 / (W * .56) ** 2
    m = np.clip(d - .55, 0, 1)[..., None] * min(1., q / (10 * fs)); b = cv2.resize(cv2.GaussianBlur(cv2.resize(im, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 3.2 * U), (W, H)); im = (im * (1 - m) + b * m).astype(np.uint8)
    if two and abs(q - h) < 5: im = pulse(im, [13, 9, 5.5, 3, 1.4][abs(q - h)] * U)
    return im


def srcframe(s, j):
    if s['kind'] == 'cinema': return cinema(s, j)
    p = T.pos(s, j); n = int(p)
    if p != n: return carried(s['src'], n) if s['kind'] == 'replay' else raw(s['src'], int(round(p)))
    return raw(s['src'], n)


@lru_cache(10)
def plate(i, j):
    s = SH[i]; im = srcframe(s, j); im = im if s['kind'] == 'cinema' else warp(im, box(s, j), W, H); im = grade(im, s['grade'], gain(i) if s['grade'] in ('gym', 'bw', 'hard') else 1.)
    return cv2.addWeighted(im, 1 - s['desat'], cv2.merge([gray(im)] * 3), s['desat'], 3) if s.get('desat') else im


@lru_cache(10)
def matte(i, j):
    s = SH[i]; a_ = imread(T.cache(f'{s["src"]}_{int(T.pos(s, j))}.png'), 0)
    if a_ is None: return np.zeros((H, W), np.uint8)
    a_ = warp(a_, box(s, j), W, H, a_.shape[1] / T.src[s['src']]['size'][0], cv2.INTER_LINEAR); return cv2.GaussianBlur(cv2.LUT(a_, np.clip((np.arange(256) - 60) * 1.6, 0, 255).astype(np.uint8)), (5, 5), .9)


def over(bg, fg, m):
    m = m.astype(np.float32) / 255; return cv2.blendLinear(fg, bg, m, 1 - m)


# ---------------------------------------------------------------- the flickering black-and-white plates behind the fighter
TR = [s for s in SH if s['kind'] == 'train']; POOL = [(s['src'], s['n0'] + d) for s in TR for d in (2, max(3, s['n'] - 4))]; ORDER = [(k * 7 + k // max(1, len(POOL))) % len(POOL) for k in range(len(POOL))]
@lru_cache(12)
def mono(k):
    src, n = POOL[ORDER[k % len(POOL)]]; g = gray(raw(src, min(n, T.src[src]['nf']))); g = warp(g, rect(T.src[src]['size'], W, H, [1.35, 1.15, 1.6, 1.22, 1.45][k % 5], ([.5, .8, .2][k % 3], .42)), W, H, 1, cv2.INTER_LINEAR)
    lo, md, hi = np.percentile(g[::9, ::9], [12, 52, 90]); hi = max(hi, 70); lo = min(lo, 38); md = max(lo + 4, md)
    l = np.interp(np.arange(256), [0, lo + 1, md, max(md + 2, hi), 255], [2, 18, 112, 222, 248]) if k % 2 else np.interp(np.arange(256), [0, lo + 1, hi, 255], [1, 6, 112, 240])
    return cv2.merge([cv2.LUT(g, l.astype(np.uint8))] * 3)
def pidx(q, st=(3, 2, 3, 3, 2)):
    k = t = 0; q = int(q / fs)
    while t + st[k % 5] <= q: t += st[k % 5]; k += 1
    return k


# ---------------------------------------------------------------- type
def put(img, m, cx, cy, col, sc=1., al=1.):
    h, w = m.shape; x0, x1 = max(0, int(cx - w / 2 * sc) - 3), min(W, int(cx + w / 2 * sc) + 4); y0, y1 = max(0, int(cy - h / 2 * sc) - 3), min(H, int(cy + h / 2 * sc) + 4)
    if x1 <= x0 or y1 <= y0: return
    M = np.float32([[sc, 0, cx - w / 2 * sc - x0], [0, sc, cy - h / 2 * sc - y0]]); a_ = cv2.warpAffine(m, M, (x1 - x0, y1 - y0), flags=cv2.INTER_AREA if sc < 1 else cv2.INTER_LINEAR).astype(np.float32)[..., None] / 255 * al
    img[y0:y1, x0:x1] = (img[y0:y1, x0:x1] * (1 - a_) + np.array(col, np.float32) * a_).astype(np.uint8)
def lettering(img, t):
    for w in T.words:
        if w['a'] <= t < w['b']:
            q = t - w['a']; sc = [1.16, 1.05, 1.0][q] if q < 3 else 1 + .0016 * (q - 2); m = glyph(w['text'], w['script'], w['size'] * U, w['angle']); cx, cy = w['x'] * W, w['y'] * H; white = w['color'] == 'white'
            if w.get('last') and w['b'] - t <= 5 * fs: white = True
            if w.get('invert') and q < 2: white = False
            if not w['script']:      # a soft dark edge keeps the letters readable on bright parts
                p = px(40); put(img, cv2.GaussianBlur(cv2.copyMakeBorder(m, p, p, p, p, cv2.BORDER_CONSTANT), (0, 0), 14 * U), cx, cy + 6 * U, (0, 0, 0), sc, .5)
            put(img, m, cx, cy, WHITE if white else RED, sc)
    return img


# ---------------------------------------------------------------- devices
def bloom(bg, m):
    a_ = cv2.addWeighted(bg, .92, cv2.merge([cv2.resize(cv2.GaussianBlur(cv2.resize(m, (W // 8, H // 8)), (0, 0), 7 * U), (W, H))] * 3), .42, 4); return over(a_, np.full_like(a_, 253), m)
def shake(im, dx, dy, rot=0, z=1.03):
    M = cv2.getRotationMatrix2D((W / 2, H / 2), rot, z); M[0, 2] += dx * U; M[1, 2] += dy * U; return cv2.warpAffine(im, M, (W, H), borderMode=cv2.BORDER_REFLECT)
def pulse(im, sig, g=1., ca=0):
    if sig > .4:
        k = max(1, int(sig / 3)); im = cv2.resize(cv2.GaussianBlur(cv2.resize(im, (W // k, H // k), interpolation=cv2.INTER_AREA), (0, 0), sig / k), (W, H))
    if ca:
        b, gg, r = cv2.split(im); sh = lambda c, d: cv2.warpAffine(c, np.float32([[1, 0, d * U], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REPLICATE); im = cv2.merge([sh(b, -ca), gg, sh(r, ca)])
    return cv2.convertScaleAbs(im, alpha=g) if g != 1 else im
def white(im, al):
    return cv2.addWeighted(im, 1 - al, np.full_like(im, 251), al, 0) if al > 0 else im
def device(d, q, w, i, j, k0):
    k, n = d['type'], d['n']; u = (q + .5) / n; m = mono(pidx(q) + k0)
    if k == 'vertical':
        c = int(((1.08 - u * 1.16) if d.get('from') == 'right' else (-.08 + u * 1.16)) * W); h = int(max(W, H) * .125); x0, x1 = max(0, c - h), min(W, c + h)
        if x1 > x0: w[:, x0:x1] = m[:, x0:x1]
    elif k in ('diagonal', 'pivot'):
        if k == 'pivot': th = (u - .5) * 2.1; b = np.abs(nx * np.cos(th) + ny * .56 * np.sin(th) - .08) < .31
        else: v = u if d.get('dir', 1) > 0 else 1 - u; b = np.abs(nx * .94 + ny * d.get('dir', 1) - (v * 4.1 - 2.05)) < .33
        w[b] = m[b]
    elif k == 'panels':
        st = min(4, int(u * 5.4)); h = int(W * .5 * [.18, .42, .70, .88, 1][st]); w[:, :h] = m[:, :h]; w[:, W - h:] = m[:, W - h:]
        if st < 4 and (q == 0 or int((q - .5) / n * 5.4) != st): e = px(10); w[:, max(0, h - e):h] = 245; w[:, W - h:W - h + e] = 245
    elif k == 'flicker': w[:] = m
    elif k == 'rise':
        for sd in (-1, 1):
            jj = max(0, j - 4 * sd); r = np.sin(np.clip((q - (0 if sd < 0 else 2)) / max(1, n - 3), 0, 1) * np.pi); pa = plate(i, jj); ma = matte(i, jj).copy(); ma[:int(H * (1 - min(1, r * 1.6)))] = 0
            M = np.float32([[1, 0, int(.27 * W * sd * r ** .7)], [0, 1, 0]]); ma = cv2.warpAffine(ma, M, (W, H)); w[:] = over(w, np.full_like(pa, 250) if q < 3 else cv2.warpAffine(pa, M, (W, H)), ma)
    return w


def title(t, s):
    q = t - s['a']; i = s['i']; im = plate(i, q).copy(); bt = [B(k) - B(0) for k in range(1, 12) if B(k) < s['end']]; flash = q == 0 or q in bt; g = glyph(T.plan['word'], False, 520 * U); fw = min(1760 / 1920 * W / g.shape[1], .5 * H / g.shape[0])
    full = min(.95, max(.24, 1.55 * g.shape[0] * fw / H) + .11 * sum(q >= b for b in bt)); bh = full * ([.45, .94][q] if q < 2 else 1); y0, y1 = int(H * (.5 - bh / 2)), int(H * (.5 + bh / 2))
    im[y0:y1] = 246 if flash else 0 if pidx(q) % 4 == 3 else cv2.convertScaleAbs(mono(pidx(q) + 3), alpha=.62)[y0:y1]
    if q == 0: im[:] = 246
    put(im, g, W / 2, H * .5, RED, fw * ({0: 1.15, 1: 1.09, 2: 1.03}.get(q, 1 + .0011 * q)))
    a_ = cv2.erode(matte(i, q), np.ones((3, 3), np.uint8)); f = gray(warp(srcframe(s, q), box(s, q), W, H)); f = cv2.LUT(cv2.addWeighted(f, 1.6 * gain(i), cv2.GaussianBlur(f, (0, 0), 2.2 * U), -.6, 0), HERO)
    ed = cv2.GaussianBlur(cv2.subtract(a_, cv2.erode(a_, np.ones((7, 7), np.uint8))), (0, 0), 1.3); f = cv2.add(f, cv2.convertScaleAbs(ed, alpha=.4))
    if not flash: im = (im * (1 - cv2.resize(cv2.GaussianBlur(cv2.resize(a_, (W // 8, H // 8)), (0, 0), 4 * U), (W, H)).astype(np.float32)[..., None] / 255 * .55)).astype(np.uint8)
    im = over(im, cv2.merge([f] * 3), a_); return shake(im, *{1: (16, -11, .35), 2: (-13, 9, -.3), 3: (5, -3, .1)}[q], 1.035) if q in (1, 2, 3) else im


HIT = [(15, -7, .35), (-10, 6, -.25), (5, -3, .1), (-2, 1, 0)]
def frame(t):
    s = next(s for s in SH if s['a'] <= t < s['end']); q = t - s['a']; i = s['i']; k = s['kind']; left = s['end'] - t; pv = SH[i - 1] if i else None
    if k in ('open', 'jolt'):
        im = cv2.convertScaleAbs(plate(i, q), alpha=.94); on = [w for w in T.words if w['a'] <= t < w['b']]
        if T.plan.get('stack_side') and W > H:      # darken the side the words stack on
            st = [w for w in T.words if not w.get('invert') and abs(w['x'] - .5) > .08]; lo_ = min([w['a'] for w in st], default=1e9); hi_ = max([w['b'] for w in st], default=0); v = ease((t - lo_ + 14) / 14) if t < hi_ else 0
            if v > 0: im = (im * (1 - .74 * v * np.clip((nx * (1 if T.plan['stack_side'] == 'right' else -1) + .02) * 2.6, 0, 1))[..., None]).astype(np.uint8)
        if t < 14 * fs: im = (im * (t / (14 * fs)) ** 1.3).astype(np.uint8)
        if i == 1 and k == 'open' and q < 9: im = cv2.addWeighted(im, (q + 1) / 10, cv2.convertScaleAbs(plate(0, pv['n'] + q), alpha=.94), 1 - (q + 1) / 10, 0)
        if any(w.get('invert') and t - w['a'] < 2 for w in on): im = cv2.convertScaleAbs(255 - cv2.convertScaleAbs(im, alpha=1.15), alpha=.93)
        if k == 'jolt':
            if q < 2: im = cv2.convertScaleAbs(plate(i, q), alpha=1.7, beta=40)
            h = t - s['a'] - int(8 * fs)
            if 0 <= h < 4: im = shake(im, *HIT[h])
        z = DROP - 1 - t
        if z < 4 * fs: im = (im * max(0, [0, .0, .05, .12][min(3, int(z / fs))])).astype(np.uint8)
        im = lettering(im, t)
        if t == DROP - 1: im[:] = 0
        return im, s
    if k == 'title': return title(t, s), s
    fl = int(round(s['flash'] * fs))
    if fl and q <= fl and k == 'train':      # the white glowing silhouette of the next shot over the last frame of the old one
        old = title(s['a'] - 1, pv) if pv['kind'] == 'title' else plate(pv['i'], pv['n'] - 1); return (bloom(old, matte(i, q)) if q < fl else over(old, plate(i, q), matte(i, q))), s
    im = plate(i, q); act = [(x, d) for x, d in enumerate(T.dev) if d['a'] <= t < d['a'] + d['n']]; bg = [(x, d) for x, d in act if d['type'] in BG]
    if bg:
        w = im.copy()
        for x, d in bg: w = device(d, t - d['a'], w, i, q, x * 3 + 1)
        im = over(w, im, matte(i, q))
    if k == 'train':      # a small push on every beat keeps the clean shots moving
        r = t - B(int((t - DROP) / BEAT + .02))
        if 0 <= r < 4: im = shake(im, 0, 0, 0, 1 + [.022, .014, .007, .002][r])
    for x, d in act:
        c = t - d['a']
        if d['type'] == 'whip' and c < 4:
            im = cv2.warpAffine(im, np.float32([[1, 0, [.10, .05, .018, .005][c] * W * d.get('dir', 1)], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REFLECT); im = cv2.blur(im, (int([.11, .05, .018, .004][c] * W) | 1, 1))
        if d['type'] == 'steps' and i + 1 < len(SH):
            nxt = plate(i + 1, 0); im = im.copy(); tk = [round(v * d['n'] / 4) for v in range(4)]; st = sum(c >= v for v in tk); h = H // 4; im[:st * h] = nxt[:st * h]
            if c in tk: im[(st - 1) * h:(st - 1) * h + int(h * .9)] = 246
    if k == 'fight':
        if q < 2: im = pulse(im, [9, 4][q] * U, [1.5, 1.2][q])
        h = t - s['a'] - int(round((s['hit'] - s['in']) * F)) if 'hit' in s else -1
        if 0 <= h < 4: im = shake(im, *HIT[h])
    if k == 'punch':
        h = q - 12
        if h == 0: im = pulse(shake(im, 14, -7, .3), 0, 1.22)
        elif 0 < h < 4: im = shake(im, *[(-11, 6, 0), (6, -3, 0), (-2, 1, 0)][h - 1], 1.02)
    if k == 'replay':
        if q < 2: im = white(im, [.75, .3][q])
        if left <= 2: im = pulse(im, [9, 4][left - 1] * U, 1.08, [4, 2][left - 1])
    if k == 'turn' and q < 4: im = white(im, [1, .65, .3, .1][q])
    if k == 'cinema':
        if s['id'] == 'ending':
            if q < 2: im = white(im, [.88, .28][q])
            elif q < 6: im = shake(im, *HIT[q - 2])
            h = t - B(T.plan['parts']['last_hit'])
            if h >= 0: im = shake(im, *([(10, -6), (-6, 4), (3, -2), (-1, 0)][h] if h < 4 else (0, 0)), 0, [1.05, 1.035, 1.03, 1.027][min(h, 3)]); im = cv2.convertScaleAbs(im, alpha=1.18) if h == 0 else im
        elif s['id'] != 'shout' or not T.clip(s):      # the defocus pulse that melts real footage into frozen time
            g0 = 1 if s['id'] == 'freeze' else .5
            if q < 8: im = pulse(im, [16, 13, 9.5, 6.5, 4, 2.2, 1, .4][q] * U * (1 if s['id'] != 'shout' else .4), 1 + [.35, .2, .12, .07, .03, 0, 0, 0][q] * g0, [6, 5, 4, 3, 2, 1, 0, 0][q])
        if s['id'] == 'freeze' and left <= 5 and i + 1 < len(SH) and SH[i + 1]['kind'] == 'cinema': im = pulse(im, [17, 12, 7, 3.5, 1.4][left - 1] * U, 1, [5, 4, 2, 1, 0][left - 1])
    return im, s


def final(t):
    im, s = frame(t); im = im.astype(np.float32)
    if im.mean() > 2: im += GRAIN[(t * 5) % 6][..., None] * {'bw': 1.6, 'bwfight': 1.6, 'fight': .8}.get(s['grade'], 1.)
    return np.clip(im, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    PIC = os.path.join(T.P, 'work', 'picture.mp4')
    if A.part:
        k, n = map(int, A.part.split('/'))
        p = subprocess.Popen([FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(F), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'fast', '-crf', '14',
                              '-threads', '4', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', os.path.join(T.P, 'work', f'part_{k}.mp4')], stdin=subprocess.PIPE)
        r0, r1 = END * k // n, END * (k + 1) // n
        for t in range(r0, r1):
            p.stdin.write(final(t).tobytes())
            if k == 0 and (t - r0) % 100 == 99: print(f'  {(t - r0 + 1) * 100 // (r1 - r0)} %', flush=True)
        p.stdin.close(); sys.exit(p.wait())
    prep.main(T); INFO.update({r['id']: rj(T.cache('ai_' + r['id'], 'info.json'), {}) for r in SH if r['kind'] == 'cinema'})
    if A.frames:
        cells = []
        for v in A.frames.split(','):
            t = max(0, min(END - 1, T.at(v if v[:1] in 'bf' else float(v)))); im = final(t); imwrite(os.path.join(T.P, 'work', 'frames', f'{t:04d}.jpg'), im); cells.append(label(cv2.resize(im, (640, 640 * H // W), interpolation=cv2.INTER_AREA), f'f{t} {t / F:.2f}s', .6))
        o = os.path.join(T.P, 'work', 'sheets', 'frames.jpg'); imwrite(o, grid(cells, 4)); print(o); sys.exit()
    n = max(1, min(6, A.workers)); me = [sys.executable, '-X', 'utf8', os.path.abspath(__file__), T.P, *(['--preview'] if A.preview else [])]; ps = [subprocess.Popen([*me, '--part', f'{k}/{n}']) for k in range(n)]
    if any([p.wait() for p in ps]): sys.exit('render failed (see above)')
    parts = [os.path.join(T.P, 'work', f'part_{k}.mp4') for k in range(n)]; lst = os.path.join(T.P, 'work', 'parts.txt'); wt(lst, ''.join(f"file 'part_{k}.mp4'\n" for k in range(n)))
    ffmpeg(['-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', PIC])
    for x in parts + [lst]: os.remove(x)
    print(f'{PIC}  {W}x{H}, {END} frames, {END / F:.2f} s')
