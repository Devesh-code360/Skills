"""Shared helpers for the Fight Edits tools: files, ffmpeg, project sources (exact frame reading, logo removal), sheets.
Text is UTF-8 everywhere; pictures go through numpy so any path works on Windows too. Python 3.9+."""
import json, os, re, shutil, subprocess, sys
import numpy as np
import cv2

FF = os.environ.get('FIGHT_FFMPEG') or 'ffmpeg'
SKILL = os.environ.get('FIGHT_SKILL') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.environ.get('FIGHT_HOME') or os.path.join(os.path.expanduser('~'), '.fight-edits')
ANTON = os.path.join(SKILL, 'assets', 'fonts', 'Anton-Regular.ttf')
SCRIPT = os.path.join(SKILL, 'assets', 'fonts', 'Allura-Regular.ttf')
SR = 48000
cv2.setNumThreads(3)


def rj(p, default=None):
    if default is not None and not os.path.exists(p):
        return default
    with open(p, encoding='utf-8-sig') as f:
        return json.load(f)


def wt(p, s):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(s)


def wj(p, o):
    wt(p, json.dumps(o, indent=1, ensure_ascii=False))


def imread(p, flags=cv2.IMREAD_COLOR):
    if not os.path.exists(p):
        return None
    a = np.fromfile(p, np.uint8)
    return cv2.imdecode(a, flags) if a.size else None


def imwrite(p, im, q=92):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    ext = os.path.splitext(p)[1].lower()
    _, buf = cv2.imencode(ext, im, [cv2.IMWRITE_JPEG_QUALITY, q] if ext in ('.jpg', '.jpeg') else [])
    buf.tofile(p)


def need(path, hint):
    if not os.path.exists(path):
        sys.exit(f'{path} is missing: {hint}')


def ffmpeg(args):
    r = subprocess.run([FF, '-v', 'error', '-y', *args])
    if r.returncode:
        sys.exit('ffmpeg failed: ' + ' '.join(map(str, args[:14])) + ' ...')


def probe(path):
    """size (as displayed, phone rotation applied), fps, duration, audio. ffmpeg only, no ffprobe needed."""
    t = subprocess.run([FF, '-hide_banner', '-i', path], capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
    out = {'duration': 0.0, 'audio': bool(re.search(r'Stream #\S+.*Audio:', t))}
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', t)
    if m:
        out['duration'] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    v = re.search(r'Stream #\S+.*Video:.*', t)
    if v and 'attached pic' not in v.group(0):
        f = re.search(r'([\d.]+) fps', v.group(0)) or re.search(r'([\d.]+) tbr', v.group(0))
        r = subprocess.run([FF, '-v', 'error', '-i', path, '-frames:v', '1', '-an', '-f', 'image2pipe', '-c:v', 'png', '-'], capture_output=True)
        im = cv2.imdecode(np.frombuffer(r.stdout, np.uint8), 1) if r.stdout else None
        if im is not None:
            out.update(w=im.shape[1], h=im.shape[0], fps=float(f.group(1)) if f else 30.0)
    return out


# ---------------------------------------------------------------- the project and its sources
def project(P):
    return rj(os.path.join(P, 'project.json'), {'sources': {}})


def source(P, name):
    s = project(P)['sources'].get(name)
    if not s:
        sys.exit(f'no source called "{name}" in {P}. Known: {", ".join(project(P)["sources"]) or "none, run  get  first"}')
    s = dict(s)
    s['path'] = s['file'] if os.path.isabs(s['file']) else os.path.join(P, s['file'])
    need(s['path'], 'the source file moved: run  get  again')
    return s


def fit(s, side):
    """the frame size a source is read at: its short side becomes `side`, the shape stays"""
    k = side / min(s['w'], s['h'])
    return int(round(s['w'] * k / 2)) * 2, int(round(s['h'] * k / 2)) * 2


def delogo(s, t0, t1):
    out = []
    for b in s.get('logos', []):
        if b.get('to') is not None and t0 > b['to'] or b.get('from') is not None and t1 < b['from']:
            continue
        W, H = s['w'], s['h']
        x = min(max(1, int(b['box'][0] * W)), W - 12); y = min(max(1, int(b['box'][1] * H)), H - 12)
        w = max(8, min(int(b['box'][2] * W), W - x - 2)); h = max(8, min(int(b['box'][3] * H), H - y - 2))
        out.append(f'delogo=x={x}:y={y}:w={w}:h={h}')
    return out


def read(s, n0, count, fps, size, clean=True):
    """yields `count` frames of a source on the edit's own frame grid, starting at frame n0 (= n0 / fps seconds)"""
    w, h = size
    n0 = max(0, int(n0)); t0 = max(0.0, (n0 - .25) / fps)
    vf = (delogo(s, t0, t0 + count / fps) if clean else []) + [f'fps={fps}', f'scale={w}:{h}:flags=lanczos', 'format=bgr24']
    p = subprocess.Popen([FF, '-v', 'error', '-ss', f'{t0:.4f}', '-i', s['path'], '-map', '0:v:0', '-an', '-frames:v', str(count), '-vf', ','.join(vf),
                          '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    k = w * h * 3
    try:
        for _ in range(count):
            b = p.stdout.read(k)
            if len(b) < k:
                break
            yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    finally:
        p.stdout.close(); p.kill(); p.wait()


def grab(s, t, fps, size, clean=True):
    for f in read(s, int(round(t * fps)), 1, fps, size, clean):
        return f.copy()
    return np.zeros((size[1], size[0], 3), np.uint8)


def load_audio(p, ch=2, t0=None, t1=None):
    a = (['-ss', f'{t0}'] if t0 else []) + (['-to', f'{t1}'] if t1 else [])
    r = subprocess.run([FF, '-v', 'error', *a, '-i', p, '-vn', '-f', 'f32le', '-ac', str(ch), '-ar', str(SR), '-'], capture_output=True)
    x = np.frombuffer(r.stdout, np.float32).reshape(-1, ch)
    if not len(x):
        sys.exit(f'no sound could be read from {p}')
    return x


# ---------------------------------------------------------------- sheets
def tc(t):
    m, s = divmod(max(0.0, t), 60)
    return f'{int(m)}:{s:04.1f}'


def label(im, text, scale=.5, org=None):
    org = org or (6, im.shape[0] - 8)
    for col, th in (((0, 0, 0), 3), ((60, 255, 255), 1)):
        cv2.putText(im, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, col, th, cv2.LINE_AA)
    return im


def grid(cells, cols, pad=6):
    if not cells:
        return np.zeros((10, 10, 3), np.uint8)
    h, w = cells[0].shape[:2]; rows = (len(cells) + cols - 1) // cols
    out = np.full((rows * (h + pad) + pad, cols * (w + pad) + pad, 3), 30, np.uint8)
    for k, c in enumerate(cells):
        y, x = pad + (k // cols) * (h + pad), pad + (k % cols) * (w + pad); out[y:y + h, x:x + w] = c
    return out


def loudness(path):
    t = subprocess.run([FF, '-hide_banner', '-nostats', '-i', path, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True,
                       encoding='utf-8', errors='replace').stderr.split('Summary')[-1]
    i = re.findall(r'I:\s+(-?[\d.]+) LUFS', t); p = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', t)
    return (float(i[-1]) if i else -70.0), (float(p[-1]) if p else -70.0)
