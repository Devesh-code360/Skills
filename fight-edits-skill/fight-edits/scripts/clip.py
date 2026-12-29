"""clip.py <project> <freeze|reaction|shout|ending> <video file | link>: puts a finished AI clip into the project (ai/<id>.mp4), draws
12-column sheets of it with the second on every frame, and checks that it starts on the real frame."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *
P, i, f = sys.argv[1:4]
if i not in ('freeze', 'reaction', 'shout', 'ending'): sys.exit('the shot is freeze, reaction, shout or ending')
if re.match('https?://', f, re.I):
    from fetch import fetch
    f, _ = fetch(f, os.path.join(P, 'source'), 'ai_' + i, 'video')
need(f, 'check the path'); o = os.path.join(P, 'ai', i + '.mp4'); os.makedirs(os.path.dirname(o), exist_ok=True)
if os.path.abspath(f) != os.path.abspath(o): shutil.copyfile(f, o)
I = probe(o); s = dict(path=o, w=I['w'], h=I['h'], duration=I['duration']); n = int(I['duration'] * 24); cells = []; st = max(1, n // 48); first = None
for k, im in enumerate(read(s, 0, n, 24, (480, 270 if I['w'] > I['h'] else 854), False)):
    if first is None: first = im.copy()
    if k % st == 0: cells.append(label(im.copy(), f'{k / 24:.2f}s', .7))
sh = os.path.join(P, 'work', 'sheets', f'ai_{i}.jpg'); imwrite(sh, grid(cells, 8), 86); print(f'{o}: {I["w"]}x{I["h"]}, {I["fps"]:.0f} fps, {I["duration"]:.2f} s\nLook at {sh}: melting faces or gloves, extra fingers, warped ropes, text, a grimace. Set "from" / "to" / "slow_at" (seconds of the clip) in picks.json -> cinema.{i}')
b = imread(os.path.join(P, 'ai', f'start_{i}.png'))
if b is not None and first is not None and (b.shape[1] > b.shape[0]) == (first.shape[1] > first.shape[0]):
    b = cv2.resize(b, (480, 270), interpolation=cv2.INTER_AREA); d = np.abs(b.astype(np.float32) - cv2.resize(first, (480, 270))).mean(); print(f'first frame against the exported one: difference {d:.1f}/255 ' + ('(good)' if d < 22 else '(large: is this the right clip for this shot?)'))
