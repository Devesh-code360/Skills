"""prep.py <project> [--preview]: caches every source frame the plan needs (logos removed), the person cut-outs, and the frames of
the AI clips along their speed ramp. render runs it first; only missing frames are made."""
import argparse, time
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *
dis = None


def flow(a, b):
    global dis
    if dis is None:
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(1)
    ga, gb = [cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (a, b)]
    return dis.calc(ga, gb, None), dis.calc(gb, ga, None)


def between(a, b, t, fl):
    """the picture at time t between a and b, by optical flow; where the two sides disagree it takes the nearer frame (no ghosts)"""
    t = float(t)
    if t < .03: return a.copy()
    if t > .97: return b.copy()
    f, g = fl; h, w = a.shape[:2]; gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    f0 = -(1 - t) * t * f + t * t * g; f1 = (1 - t) ** 2 * f - t * (1 - t) * g
    wa = cv2.remap(a, gx + f0[..., 0], gy + f0[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); wb = cv2.remap(b, gx + f1[..., 0], gy + f1[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    d = cv2.GaussianBlur(np.abs(wa.astype(np.float32) - wb).max(2), (0, 0), 3); k = np.clip((d - 14) / 30, 0, 1)[..., None]; m = (1 - t) * (1 - k) + (1. if t < .5 else 0.) * k
    return np.clip(wa * m + wb * (1 - m), 0, 255).astype(np.uint8)


def torn(a, b, f):
    """share of the picture where b, moved back along the flow, does not look like a: something passed in front, in-betweens would tear"""
    h, w = a.shape[:2]; q = 640 / w; s = (640, int(h * q)); f = cv2.resize(f, s) * q; a, b = [cv2.resize(x, s, interpolation=cv2.INTER_AREA) for x in (a, b)]
    gx, gy = np.meshgrid(np.arange(s[0], dtype=np.float32), np.arange(s[1], dtype=np.float32)); d = np.abs(cv2.remap(b, gx + f[..., 0], gy + f[..., 1], cv2.INTER_LINEAR).astype(np.float32) - a).max(2)
    return float((cv2.GaussianBlur(d, (0, 0), 1.6) > 24).mean())


def ramp(r, I):
    """which clip frame is on screen at every frame of the shot"""
    F = I['fps']; a = r.get('from', 0) * F; b = min((r['to'] * F if r.get('to') else 1e9), I['duration'] * F - 2)
    s = np.linspace(a, b, 4000); u = (s - a) / (b - a)
    if r.get('speed'):
        v = np.interp(s / F, *zip(*r['speed']))
    elif r['id'] == 'ending':
        v = np.interp(u, [0, .4, .8, 1], [2.4, 1.9, 1.2, .7])
    else:
        p = {'freeze': ([0, .08, .3, .5, .75, 1], [.75, 1.15, 2.1, 1.7, 1.0, .85]), 'reaction': ([0, .2, .4, .6, .8, 1], [.8, 1.3, 1.9, 1.3, .65, .4])}.get(r['id'], ([0, .12, .35, .6, .8, 1], [1.5, 2.1, 2.1, 1.1, .85, .85]))
        v = np.interp(u, *p)
    for t in ([r['slow_at']] if isinstance(r.get('slow_at'), (int, float)) else r.get('slow_at') or []):      # slowest where the camera passes the glove / the face
        v = v * (1 - .55 * np.exp(-((s / F - t) / .45) ** 2))
    t = np.concatenate([[0], np.cumsum((s[1] - s[0]) / ((v[1:] + v[:-1]) / 2))])
    return np.interp(np.arange(r['n']) / (r['n'] - 1) * t[-1], t, s)


def ai(T, r):
    f = T.clip(r); I = probe(f); W, H = T.W, T.H; pos = ramp(r, I); d = T.cache('ai_' + r['id'])
    sig = [os.path.getsize(f), W, [round(float(p), 2) for p in pos], r.get('match'), r['still'], r.get('c')]
    if rj(os.path.join(d, 'info.json'), {}).get('sig') == json.loads(json.dumps(sig)):
        return
    lo, hi = int(pos[0]), int(np.ceil(pos[-1])); cs = min(I['w'] / W, I['h'] / H); cw, ch = int(W * cs) // 2 * 2, int(H * cs) // 2 * 2; cx = r.get('c', [.5, .5])[0]
    p = subprocess.Popen([FF, '-v', 'error', '-i', f, '-an', '-vf', f"select='between(n,{lo},{hi})',crop={cw}:{ch}:(iw-{cw})*{cx}:(ih-{ch})/2,scale={W}:{H}:flags=lanczos,format=bgr24", '-fps_mode', 'passthrough',
                          '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    fr = {}; nx = lo; fc = {}
    def get(i):
        nonlocal nx, hi
        while nx <= min(i, hi):
            b = p.stdout.read(W * H * 3)
            if len(b) < W * H * 3:
                hi = nx - 1; break
            fr[nx] = np.frombuffer(b, np.uint8).reshape(H, W, 3); nx += 1
            for k in [k for k in fr if k < nx - 5]: del fr[k]
        return fr[max(min(i, hi), min(fr))]
    info = {'sig': sig}
    if r.get('match'):      # AI clips start a touch wider or shifted: measure it, so the cut from the real frame does not jump
        st = r['still']; s = T.src[st['src']]; real = warp(grab(s, st['in'], T.F, s['size']), rect(s['size'], W, H, st.get('z', 1), st.get('c', [.5, .5])), W, H); first = get(lo); M, n = sim(real, first)
        z = float(np.hypot(M[0, 0], M[0, 1])) if M is not None else 0; ok = n >= 12 and .85 < z < 1.18; M = M if ok else np.float32([[1, 0, 0], [0, 1, 0]])
        df = float(np.abs(cv2.warpAffine(first, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE).astype(np.float32) - real).mean())
        info.update(T=np.asarray(M, float).tolist(), match=dict(ok=ok, points=n, scale=round(z, 4), diff=round(df, 1)))
        print(f'  {r["id"]}: match cut {"OK" if ok and df < 22 else "CHECK IT: the clip does not start on the exported frame"} ({n} points, scale {z:.3f}, difference {df:.1f}/255)', flush=True)
    own = 0
    for k, x in enumerate(pos):
        v = (pos[min(k + 1, len(pos) - 1)] - pos[max(0, k - 1)]) / (2 if 0 < k < len(pos) - 1 else 1); i = int(x); A = get(i); B = get(i + 1)
        if i not in fc: fl = flow(A, B); fc = {i: (fl, torn(A, B, fl[0]))}
        if fc[i][1] > (.02 if v >= .7 else .05):      # the flow cannot be trusted here: the clip's own nearest frame, never a torn one
            im = A if x - i < .5 else B; own += 1
        elif v > 1.25:      # the fast part gets a short shutter = real motion blur
            q = [between(A, B, min(1., max(0., x - i + o)), fc[i][0]).astype(np.float32) for o in np.linspace(-.25, .25, 4) * v]; im = (sum(q) / 4).astype(np.uint8)
        else:
            im = between(A, B, x - i, fc[i][0])
        imwrite(os.path.join(d, f'{k:04d}.jpg'), im, 95)
    p.stdout.close(); p.kill(); p.wait(); wj(os.path.join(d, 'info.json'), info); sp = np.diff(pos)
    print(f'  {r["id"]}: {len(pos)} frames from {pos[0] / I["fps"]:.2f}-{pos[-1] / I["fps"]:.2f} s of the clip, speed {sp.min():.2f}-{sp.max():.2f}, {own} straight from the clip, the rest in-betweens', flush=True)


def main(T):
    t0 = time.time(); import onnxruntime as ort
    so = ort.SessionOptions(); so.log_severity_level = 3; so.intra_op_num_threads = max(1, min(4, (os.cpu_count() or 4) - 1))
    m = os.path.join(HOME, 'models', 'rvm_mobilenetv3_fp32.onnx'); need(m, 'run  setup'); net = ort.InferenceSession(m, so, providers=['CPUExecutionProvider']); low = []; made = 0
    if shutil.disk_usage(T.P).free < 1.2e9:
        print(f'  only {shutil.disk_usage(T.P).free / 1e9:.1f} GB free on this disk: use --preview or free some space', flush=True)
    for r in T.shots:
        if r['kind'] == 'cinema' and T.clip(r):
            ai(T, r); continue
        name = r['src'] if 'src' in r else r['still']['src']; s = T.src[name]; ps = [T.pos(r, j) for j in (range(-5, r['n'] + 10) if r['kind'] in ('open', 'jolt', 'title', 'train') else range(r['n']))]
        n0, n1 = int(min(ps)), int(np.ceil(max(ps))); cut = r['kind'] in ('title', 'train'); nm = lambda k, e: T.cache(f'{name}_{k}.{e}'); todo = [k for k in range(n0, n1 + 1) if not os.path.exists(nm(k, 'jpg')) or (cut and not os.path.exists(nm(k, 'png')))]
        if not todo:
            continue
        w, h = s['size']; mw, mh = (960, int(960 * h / w)) if w >= h else (int(960 * w / h), 960); rec = [np.zeros((1, 1, 1, 1), np.float32)] * 4; cov = []; last = None
        for k, f in enumerate(read(s, n0, n1 - n0 + 1, T.F, s['size'])):
            imwrite(nm(n0 + k, 'jpg'), f, 95); last = f; made += 1
            if cut:
                x = cv2.cvtColor(cv2.resize(f, (mw, mh), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype(np.float32).transpose(2, 0, 1)[None] / 255
                for _ in range(4 if k == 0 else 1):
                    _, al, *rec = net.run(None, {'src': x, 'r1i': rec[0], 'r2i': rec[1], 'r3i': rec[2], 'r4i': rec[3], 'downsample_ratio': np.array([.4], np.float32)})
                imwrite(nm(n0 + k, 'png'), (al[0, 0] * 255).astype(np.uint8)); cov.append(float((al > .5).mean()))
        if last is None:
            sys.exit(f'nothing could be read from {name} at {n0 / T.F:.2f} s')
        for q in range(n0 + k + 1, n1 + 1):      # the clip ended early: hold its last frame
            imwrite(nm(q, 'jpg'), last, 95)
            if cut: imwrite(nm(q, 'png'), (al[0, 0] * 255).astype(np.uint8))
        if cut and np.mean(cov) < .03:
            low.append(r['i'] + 1)
    print(f'frames ready ({made} new, {time.time() - t0:.0f} s)', flush=True)
    if low:
        print(f'  almost no person in shots {low}: a flash, a device or the title needs a clearly visible person. Move the effect or the pick.', flush=True)


if __name__ == '__main__':
    main(Timeline(sys.argv[1], 720 if '--preview' in sys.argv else 1080))
