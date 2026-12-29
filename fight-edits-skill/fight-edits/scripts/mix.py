"""mix.py <project>: song sections + the voice line + sound effects, -14 LUFS, muxed into out/final.mp4 and out/final_720p.mp4.
Effects: the skill's own recorded shutters / flash / static / tick, plus impacts, whooshes and risers made here from shaped noise."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *
import soundfile as sf
from scipy import signal as sg
from scipy.ndimage import minimum_filter1d, uniform_filter1d
P = sys.argv[1]; T = Timeline(P); pic = os.path.join(P, 'work', 'picture.mp4'); need(pic, 'run  render  first'); r = SR; F = T.F; N = int(T.END / F * r); tt = np.arange(N) / r; B = T.B; b = T.song['beat']; pt = T.plan['parts']; FZ, WN, LAST = pt['freeze'], pt['win'], pt['last_hit']
db = lambda v: 10 ** (v / 20); sec = lambda k: T.DROP / F + k * b; T0 = sec(0); tf, tw, te, tl = sec(FZ), sec(WN), T.END / F, sec(LAST); S = sf.read(os.path.join(P, 'work', 'song.wav'), dtype='float32', always_2d=True)[0]; rng = np.random.default_rng(3)
filt = lambda x, k, f, o=4: sg.sosfilt(sg.butter(o, f, k, fs=r, output='sos'), x, axis=0); auto = lambda *p: np.interp(tt, *zip(*p))[:, None]; pole = lambda x, s: sg.lfilter([1 - np.exp(-1 / (s * r))], [1, -np.exp(-1 / (s * r))], x)
def lufs(x):
    f = os.path.join(P, 'work', 'tmp.wav'); sf.write(f, x, r, subtype='FLOAT'); v = loudness(f); os.remove(f); return v
def cut(src, t0, t1, fi=.012, fo=.012):
    """song seconds src.. laid on edit seconds t0..t1; silence where the song has nothing"""
    o = np.zeros((N, 2)); i0 = int(t0 * r); n = min(int((t1 - t0) * r), N - i0); s0 = int(round(src * r)); y = np.zeros((n, 2)); a = max(0, -s0); z = min(n, len(S) - s0)
    if z > a: y[a:z] = S[s0 + a:s0 + z]
    k = int(fi * r); y[:k] *= np.linspace(0, 1, k)[:, None]; k = int(fo * r); y[-k:] *= np.linspace(1, 0, k)[:, None]; o[i0:i0 + n] = y; return o
D = T.song['drop']; hasv = T.plan.get('voice_at') is not None
# ---------------------------------------------------------------- the song: quiet build, the drop, a filtered bed under the freeze, the second drop
intro = filt(filt(cut(D - T0, 0, T0 - .02, .4, .03), 'lowpass', 1500 if hasv else 5000), 'highpass', 45) * auto((0, 1), (T0 - .75, 1), (T0 - .3, .22), (T0 - .09, 0), (99, 0))
main = cut(D - .04, T0 - .04, tf, .002, .03) * auto((0, 0), (T0 - .01, 0), (T0 - .004, 1), (tf - .02, 1), (tf, 0), (99, 0))
bed = filt(filt(cut(T.song['bed'], tf, tw, .05, .02), 'lowpass', 420), 'highpass', 35) * auto((0, 0), (tf, 1), (tw - 1, 1.15), (tw - .12, .7), (tw - .05, 0), (99, 0))
sh = next((s for s in T.shots if s.get('id') == 'shout'), None); tm = sh['a'] / F; ten = sec(LAST - 4)
win = cut(T.song['win'], tw, te, .002, .05) * auto((0, 1), (tm, 1), (tm + .35, .72), (ten - .9, .72), (ten - .03, .84), (ten, 1), (tl, 1), (tl + .12, .55), (te - .01, 0), (99, 0))
# ---------------------------------------------------------------- the voice: loud, clean, on top
voice = np.zeros((N, 2))
if hasv:
    v = sf.read(os.path.join(P, 'work', 'voice.wav'), dtype='float32')[0].astype(np.float64); v = filt(v, 'highpass', 90); v /= np.percentile(np.abs(v), 99.7) + 1e-9; e = np.sqrt(pole(v ** 2, .004)); e = np.maximum(e, np.roll(e, -int(.006 * r)))
    g = sg.filtfilt([1 - np.exp(-1 / (.012 * r))], [1, -np.exp(-1 / (.012 * r))], np.clip((20 * np.log10(e + 1e-9) + 41) / 6, 0, 1)); v *= g * .95 + .05      # room noise between words
    s_ = filt(v, 'bandpass', [5200, 10500]); q = np.sqrt(pole(s_ ** 2, .005)); v -= s_ * np.clip((q - (np.percentile(q[q > 1e-4], 80) if (q > 1e-4).any() else 1)) / (q + 1e-9), 0, .6); v += filt(v, 'bandpass', [2000, 4200], 2) * .42      # de-ess, presence
    e = 20 * np.log10(np.sqrt(pole(v ** 2, .012)) + 1e-6); v *= db(pole(np.where(e > -17, (e + 17) * (1 / 3 - 1), 0), .05)); k = int(.02 * r); v[:k] *= np.linspace(0, 1, k); v[-k:] *= np.linspace(1, 0, k)
    i = int(T.plan['voice_at'] * r); n = min(len(v), int((T0 - .03) * r) - i); voice[i:i + n] = (np.tanh(v[:n] * .9) / .9)[:, None]; vz = slice(i, i + n); voice *= db(-15.9 - lufs(voice[vz])[0])
# ---------------------------------------------------------------- effects
fx = np.zeros((N, 2)); EV = []; K = {}
def place(y, f, d, why, at=None, pan=0):
    y = y / (np.abs(y).max() + 1e-9) * db(d); p = int(round(f / F * r)) - (int(np.abs(y).max(1).argmax()) if at is None else at); a = max(0, p); z = min(N, p + len(y))
    if z > a: fx[a:z] += y[a - p:z - p] * np.array([np.sqrt(1 - pan), np.sqrt(1 + pan)]); EV.append([round(f / F, 2), why, d])
def kit(n, f, d, pan=0):
    if n not in K: y = sf.read(os.path.join(SKILL, 'assets', 'sfx', n + '.wav'), always_2d=True)[0]; K[n] = y * np.ones(2)
    place(K[n], f, d, n, None, pan)
shut = lambda f, d, pan=0: kit(f'shutter_{f % 4 + 1}', f, d, pan)
nz = lambda d: rng.normal(0, 1, (int(d * r), 2)); dec = lambda n, t: np.exp(-np.arange(n) / r / t)[:, None]
def whoosh(d, peak, f0=250, f1=2600):
    n = int(d * r); x = nz(d); u = np.arange(n) / n; o = np.zeros((n, 2)); L = min(2048, n // 4); fr = np.fft.rfftfreq(L, 1 / r)
    for i in range(0, n - L, L // 2):
        c = f0 * (f1 / f0) ** np.interp(u[i], [0, peak, 1], [0, 1, .35]); o[i:i + L] += np.fft.irfft(np.fft.rfft(x[i:i + L] * np.hanning(L)[:, None], axis=0) * np.exp(-(np.log2((fr + 1) / c)) ** 2 / 1.1)[:, None], L, axis=0)
    return o * np.interp(u, [0, peak * .5, peak, min(.98, peak + .25), 1], [0, .18, 1, .25, 0])[:, None]
def boom(d=1.1, f0=95, f1=38, click=.5):
    n = int(d * r); t = np.arange(n) / r; ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / .045)) / r; return np.tanh(1.7 * np.sin(ph) * np.exp(-t / (d * .3)))[:, None] * np.ones(2) + filt(nz(d), 'lowpass', 900) * dec(n, .05) * click
def punch():
    n = int(.4 * r); return np.tanh((boom(.4, 150, 55, .2) * .9 + filt(nz(.4), 'bandpass', [900, 5200]) * dec(n, .018) * .75 + filt(nz(.4), 'bandpass', [180, 800]) * dec(n, .05) * .6) * 1.3)
def riser(d, hi=5000): n = int(d * r); return filt(nz(d), 'bandpass', [300, hi]) * (np.linspace(0, 1, n) ** 3.2)[:, None]
def flick(f, d, pan=0): kit(('static', 'glitch')[f % 2], f, d, pan)
place(riser(1.05), T.DROP, -17, 'riser into the drop', int(1.05 * r))
for k in range(5): kit('tick', T.DROP - int((.95 - .19 * k) * F), -27 + 2 * k)
place(boom(1.5, 110, 36, .6), T.DROP, -5, 'boom', 0); shut(T.DROP, -9)
for s in T.shots:
    a, k = s['a'], s['kind']; hit = a + int(round((s['hit'] - s['in']) * F)) if 'hit' in s and k in ('train', 'fight') else None
    if k == 'jolt': shut(a, -30)
    if k == 'title':
        for q in range(1, 9):
            if B(q) < s['end']: shut(B(q), -13)
            if B(q - .5) < s['end']: flick(B(q - .5), -14, (-.2, .2)[q % 2])
        place(punch(), B(1), -13, 'punch', 0)
    if k == 'train':
        if s['flash']: kit('flash', a, -10.5, (-.15, .15)[s['i'] % 2]); shut(a, -13)
        else: shut(a, -14)
        if hit: place(punch(), hit, -15, 'punch on the bag', 0)
        elif s['n'] > 1.2 * T.beat and s['i'] % 2: place(punch(), B(round((a - T.DROP) / T.beat) + 1), -18, 'low hit', 0)
    if k == 'fight':
        shut(a, -12)
        if hit: place(punch(), hit, -9, 'punch', 0)
    if k == 'punch': place(punch(), a + 12, -3.5, 'THE punch', 0); place(boom(.9, 120, 42, .4), a + 12, -7, 'boom', 0)
    if k == 'replay': kit('flash', a, -12); place(whoosh(.5, .7, 300, 3200), s['end'] - 3, -19, 'swoosh')
    if k == 'turn': place(riser(1.5), a, -15, 'reverse riser', int(1.5 * r)); place(boom(1.4, 110, 36, .7), a, -5, 'boom', 0); kit('flash', a, -9); shut(a, -11)
    if k == 'cinema':
        L = s['n'] / F
        if s['id'] == 'freeze': place(punch(), a, -3, 'THE punch (freeze)', 0); place(boom(2.2, 100, 30, .4), a, -4, 'boom, long tail', 0); place(whoosh(max(1.2, L * .97), .42, 120, 1500), a + 3, -15, 'orbit whoosh', 0)
        if s['id'] == 'reaction': shut(a, -17); kit('tick', a + 1, -18); place(whoosh(min(2., L * .8), .62, 160, 1900), a + 3, -19, 'drone whoosh', 0)
        if s['id'] == 'shout': place(whoosh(max(1., L * .75), .3, 150, 2200), a, -14, 'orbit whoosh', 0)
        if s['id'] == 'ending': place(riser(min(1.9, 4 * b), 6500), a, -14, 'reverse riser', int(min(1.9, 4 * b) * r)); place(boom(1.6, 110, 34, .7), a, -4, 'boom', 0); shut(a, -10)
for d in T.dev:
    a, k, n = d['a'], d['type'], d['n']; pan = .2 if a % 2 else -.2
    if k in ('vertical', 'diagonal', 'pivot'): flick(a + 3, -14, pan); kit('tick', a, -16)
    if k == 'panels': [kit('tick', a + round(q * n / 5.4), -14) for q in range(4)]; flick(a + n * 2 // 3, -14)
    if k == 'rise': kit('tick', a, -14); kit('tick', a + 3, -15); flick(a + 7, -18)
    if k == 'steps': [shut(a + round(q * n / 4), -15) for q in range(4)]
    if k == 'whip': place(whoosh(.42, .5, 350, 3600), a + 1, -19, 'swoosh', None, pan)
    if k == 'flicker': [flick(a + 3 + q * 8, -13.5, pan) for q in range(max(1, n // 8))]
place(boom(.34, 120, 34, .8), B(LAST), -3, 'final hit', 0); shut(B(LAST), -11); fx *= auto((0, 1), (T0 - .04, 1), (T0 + .26, db(4)), (sec(FZ - 6), db(4)), (sec(FZ - 6) + .3, db(1.5)), (99, db(1.5)))
# ---------------------------------------------------------------- balance
part = lambda x, a, z: lufs(x[int(a * r):int(z * r)])[0]; G = db(-15.8 - part(main, T0, tf)); wl = part(win, tw, te); music = main * G + win * min(G * 1.3, db(-15.4 - wl)); il = part(intro, .3, T0 - .5); intro *= db(min(30, (-29.5 if hasv else -24) - il)); music += intro; music += bed * db(min(30, -22.5 - part(bed, tf, tw)))
duck = 1 - np.clip(pole(np.abs(fx).max(1), .03) * 1.6, 0, .34); duck[:int((T0 - .04) * r)] = 1; music *= duck[:, None]
if hasv:
    gap = -15.9 - lufs((music + fx)[vz])[0]
    if gap < 13: music[:int((T0 - .02) * r)] *= db(gap - 13)      # the voice stays 12-14 dB above everything under it
mix = (music + voice + fx) * auto((0, 1), (te - .16, 1), (te - .004, 0), (99, 0))
def limit(x, c):
    k = len(x); u = np.abs(sg.resample_poly(x, 4, 1, axis=0)).max(1)[:k * 4].reshape(-1, 4).max(1); g = np.minimum(1, c / np.maximum(u, 1e-9)); return x * uniform_filter1d(minimum_filter1d(g, int(.006 * r)), int(.005 * r))[:, None]
wav = os.path.join(P, 'work', 'mix.wav'); m4a = os.path.join(P, 'work', 'mix.m4a'); g = 1.; ceil = -2.1
for turn in range(4):      # AAC adds peaks of its own: measure the encoded sound and lower the ceiling until it stays under -1 dB
    for _ in range(4 if turn == 0 else 2): o = limit(np.tanh(mix * g * .8) / .8, db(ceil)); l, p = lufs(o); g *= db(-14 - l)
    o = limit(np.tanh(mix * g * .8) / .8, db(ceil)); sf.write(wav, o, r, subtype='PCM_24'); ffmpeg(['-i', wav, '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', m4a]); l, p = loudness(m4a)
    if p <= -1: break
    ceil -= p + 1.2
rep = {'lufs': l, 'peak': p, 'events': sorted(EV)}
if hasv: rep['voice'] = round(lufs(voice[vz] * g)[0], 1); rep['under_voice'] = round(lufs((music + fx)[vz] * g)[0], 1); print(f'voice {rep["voice"]} LUFS, everything under it {rep["under_voice"]} ({rep["voice"] - rep["under_voice"]:.1f} dB apart)')
wj(os.path.join(P, 'work', 'mix.json'), rep); os.makedirs(os.path.join(P, 'out'), exist_ok=True)
aud = ['-c:a', 'copy', '-movflags', '+faststart']; col = ['-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']; big = probe(pic); fin = os.path.join(P, 'out', 'final.mp4')
ffmpeg(['-i', pic, '-i', m4a, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-maxrate', '22M', '-bufsize', '36M', '-g', '50', *col, *aud, fin])
if min(big['w'], big['h']) > 720: ffmpeg(['-i', fin, '-vf', 'scale=720:-2' if big['h'] > big['w'] else 'scale=-2:720', '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-maxrate', '7M', '-bufsize', '10M', *col, '-c:a', 'copy', '-movflags', '+faststart', os.path.join(P, 'out', 'final_720p.mp4')])
print(f'{fin}  {l:.1f} LUFS, peak {p:.1f} dB, {len(EV)} sound effects')
