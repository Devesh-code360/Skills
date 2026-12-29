"""fakemedia.py <folder>  (selftest only): made-up training clip, fight clip, song and voice, so the test needs no download and the skill
ships no footage. fakemedia.py <folder> --ai <start.png>: a made-up AI clip that starts on that frame."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import soundfile as sf
O = sys.argv[1]; os.makedirs(O, exist_ok=True); W, H = 1280, 720; rng = np.random.default_rng(7)
def writer(n, r): return subprocess.Popen([FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(r), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', os.path.join(O, n)], stdin=subprocess.PIPE)
def man(im, x, y, s, arm, skin=(95, 135, 190), top=(45, 45, 50), glove=(40, 40, 200), d=1):
    p = lambda a, b: (int(x + a * s * d), int(y + b * s))
    for q in (-30, 30): cv2.line(im, p(q, 100), p(q * 1.6, 300), top, int(44 * s))
    cv2.ellipse(im, p(0, 0), (int(66 * s), int(130 * s)), 0, 0, 360, skin, -1); cv2.rectangle(im, p(-60, 70), p(60, 170), top, -1); cv2.circle(im, p(6, -175), int(46 * s), skin, -1); cv2.ellipse(im, p(0, -200), (int(46 * s), int(26 * s)), 0, 0, 360, (20, 20, 25), -1); cv2.circle(im, p(26, -180), int(5 * s), (20, 20, 20), -1)
    for a, b in ((arm, -90), (55, -60)): cv2.line(im, p(30, -80), p(a, b), skin, int(28 * s)); cv2.circle(im, p(a, b), int(30 * s), glove, -1)
if '--ai' in sys.argv:
    st = cv2.resize(imread(sys.argv[3]), (W, H)); p = writer('ai_freeze.mp4', 24)
    for k in range(120):
        u = k / 119; z = 1.01 + .5 * u; p.stdin.write(cv2.warpAffine(st, cv2.getRotationMatrix2D((W * .55, H * .4), 8 * np.sin(u * 3), z), (W, H), borderMode=cv2.BORDER_REFLECT).tobytes())
    p.stdin.close(); sys.exit(p.wait())
bg = [cv2.GaussianBlur(cv2.resize(rng.integers(20, 150, (9, 16, 3), dtype=np.uint8), (W, H), interpolation=cv2.INTER_NEAREST), (0, 0), 3) for _ in range(8)]; nz = [rng.integers(0, 9, (H, W, 3), dtype=np.uint8) for _ in range(4)]
p = writer('training.mp4', 25)
for k in range(44 * 25):
    c = k // 50; im = bg[c % 8].copy(); cv2.rectangle(im, (0, 600), (W, H), (30, 34, 32), -1); cv2.ellipse(im, (960, 330), (70, 200), 5 * np.sin(k / 9), 0, 360, (40, 40, 150), -1); man(im, 520 + 40 * (c % 4), 330, 1 + .22 * (c % 3), 60 + 150 * max(0, np.sin(k / 25 * 2 * np.pi * .9)) ** 3); p.stdin.write(cv2.add(im, nz[k % 4]).tobytes())
p.stdin.close(); p.wait(); p = writer('fight.mp4', 25)
for k in range(24 * 25):
    c = k // 100; im = bg[(c + 3) % 8].copy() // 2; im[:] = im + np.uint8(20)
    for y in (330, 420, 510): cv2.line(im, (0, y), (W, y), (60, 40, 170), 12)
    cv2.rectangle(im, (0, 610), (W, H), (120, 90, 70), -1); q = 60 + 190 * max(0, np.sin(k / 50 * 2 * np.pi)) ** 5; man(im, 470, 340, 1.15, q); man(im, 820 + int(q / 16), 340, 1.15, 60, (80, 110, 160), (180, 180, 190), (200, 60, 40), -1); im = cv2.add(im, nz[k % 4])
    cv2.putText(im, 'TVLOGO', (1090, 60), cv2.FONT_HERSHEY_DUPLEX, 1.1, (255, 255, 255), 3); p.stdin.write(im.tobytes())
p.stdin.close(); p.wait()
b = 60 / 120; n = int(100 * SR); y = np.zeros(n, np.float32); t = np.arange(int(.3 * SR)) / SR; kick = np.sin(2 * np.pi * (48 + 110 * np.exp(-t * 30)) * t) * np.exp(-t * 8); hat = rng.standard_normal(2400) * np.exp(-np.arange(2400) / 500); clap = rng.standard_normal(7000) * np.exp(-np.arange(7000) / 1500); D = 12.0
for k in range(int(98 / b * 2)):
    q = k * b / 2; i = int(q * SR); loud = D <= q < D + 24 or q >= D + 32
    if loud and k % 2 == 0: y[i:i + len(kick)] += .85 * kick
    if loud and k % 4 == 2: y[i:i + 7000] += .3 * clap
    y[i:i + 2400] += (.18 if loud else .05) * hat
tt = np.arange(n) / SR; loud = ((tt >= D) & (tt < D + 24)) | (tt >= D + 32); y += np.sin(2 * np.pi * 55 * tt) * np.where(loud, .22, .02) + np.sin(2 * np.pi * 220 * tt) * .03; sf.write(os.path.join(O, 'song.wav'), np.stack([y, y], 1) / np.abs(y).max() * .8, SR)
v = np.zeros(int(4.2 * SR))      # made-up "speech": eleven syllable-like tones
for k in range(11):
    i = int((.15 + .36 * k) * SR); m = int(.26 * SR); u = np.arange(m) / SR; v[i:i + m] += sum(np.sin(2 * np.pi * 130 * h * u * (1 + .05 * (k % 3))) / h for h in range(1, 14)) * np.hanning(m)
sf.write(os.path.join(O, 'voice.wav'), v / np.abs(v).max() * .5, SR); print('test material made')
