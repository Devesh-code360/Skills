"""score.py: the soundtrack, made 100% in code (numpy), timed to the narration's words. No samples, no downloads.

  node scripts/run.mjs music <project>      -> build/music.wav, build/mix.wav (narration on top, -14 LUFS)

shots.json "sound":
  "key": "D"                 minor key of the drone
  "chords": [[0,"i"],[10.9,"VI"],[18.9,"iv"],[24.6,"V"],[28.5,"I"]]   times in s, or a word: [["four","VI"], ...]
  "alarm": ["just", "more"]  a two-tone klaxon from the first word to the second
  "heart": ["officer", "nothing"]   a heartbeat that speeds up between two words
  "hits": ["four", "fire"]   low impacts on these words;  "boom": ["fire"]
  "silence": ["waits", "nothing"]   everything drops out except the heartbeat
  "release": "nothing@11"    a warm major swell;  "shimmer": "sunlight"   (word@line = that word in that sentence)
  "whoosh_cuts": true        a soft air whoosh into every cut
"""
import json, subprocess, sys, wave
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sfx_lib as L  # noqa: E402

SR = L.SR
P = Path(sys.argv[1]).resolve()
S = json.load(open(P / "shots.json")); SND = S.get("sound", {})
SENT = json.load(open(P / "data/narration.sentences.json")); WORDS = json.load(open(P / "data/words.json"))
def clamp_words(words, sents):
    """Whisper lets a word swallow the pause before it. The TTS sentence times are exact, so every word is kept
    inside its own sentence (words are matched to sentences in order, by count)."""
    out, k = [], 0
    for li, s in enumerate(sents):
        n = len(s["text"].split())
        for w in words[k:k + n]:
            out.append({**w, "s": min(max(w["s"], s["start"]), s["end"]), "e": max(min(w["e"], s["end"]), s["start"]), "line": li + 1})
        k += n
    return out + [dict(w, line=len(sents)) for w in words[k:]]


WORDS = clamp_words(WORDS, SENT["sentences"])
DUR = SENT["duration"] + S.get("tail", 0.9)
N = int(DUR * SR); t = np.arange(N) / SR


def at(x, n=0):
    """a time: seconds, a word ("four"), or a word in one line ("nothing@11" = the 'nothing' of sentence 11)"""
    if isinstance(x, (int, float)):
        return float(x)
    word, _, line = x.partition("@")
    hits = [w for w in WORDS if w["w"].lower().strip(".,!?:;'\"") == word.lower()]
    if line:
        hits = [w for w in hits if w["line"] == int(line)]
    if not hits:
        raise SystemExit(f"score: no word '{x}' in the narration")
    return hits[min(n, len(hits) - 1)]["s"]


def put(buf, t0, clip, gain=1.0):
    i = int(t0 * SR)
    if i >= len(buf):
        return
    clip = clip if clip.ndim == 2 else L.stereo(clip)
    n = min(len(clip), len(buf) - i)
    buf[i:i + n] += clip[:n] * gain


def hz(note, octave):
    semis = dict(C=-9, D=-7, E=-5, F=-4, G=-2, A=0, B=2)[note[0]] + (1 if "#" in note else -1 if note[1:2] == "b" else 0)
    return 440 * 2 ** ((semis + 12 * (octave - 4)) / 12)


def saw(f, dur, detune=(-0.006, 0, 0.0055), harm=12):
    tt = np.arange(int(dur * SR)) / SR; x = np.zeros_like(tt)
    for d in detune:
        for k in range(1, harm + 1):
            x += np.sin(2 * np.pi * f * (1 + d) * k * tt + k * 1.3) / k
    return x / len(detune)


KEY = SND.get("key", "D")
ROOT = hz(KEY, 2)
DEG = {"i": (0, [0, 3, 7]), "I": (0, [0, 4, 7]), "iv": (5, [0, 3, 7]), "VI": (8, [0, 4, 7]), "V": (7, [0, 4, 7]),
       "III": (3, [0, 4, 7]), "VII": (10, [0, 4, 7]), "v": (7, [0, 3, 7])}
mus = np.zeros((N, 2))

# ---- drone pad following the chords, cross-faded
chords = [(at(c[0]), c[1]) for c in SND.get("chords", [[0, "i"]])]
sil = [at(SND["silence"][0]), at(SND["silence"][1])] if SND.get("silence") else None
for j, (c0, deg) in enumerate(chords):
    c1 = chords[j + 1][0] if j + 1 < len(chords) else DUR
    off, iv = DEG[deg]
    seg = c1 - c0 + 1.2
    x = np.zeros(int(seg * SR))
    for k, semi in enumerate([0] + iv + [12]):
        f = ROOT * 2 ** ((off + semi) / 12) * (1 if k else 0.5)
        x += saw(f, seg)[: len(x)] * (0.9 if k == 0 else 0.45)
    x = L.fft_filter(x, hi=900 if deg != "I" else 1600)
    env = np.minimum(1, np.arange(len(x)) / (0.6 * SR)) * np.minimum(1, (len(x) - np.arange(len(x))) / (1.2 * SR))
    put(mus, c0, L.reverb(L.stereo(L.norm(x * env, 0.5)), decay=3, mix=0.35), 0.55)
if sil:                                                    # the drop: the score holds its breath
    a, b = int(sil[0] * SR), int(sil[1] * SR)
    g = np.ones(N); g[a:b] = 0.08
    g = np.convolve(g, np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
    mus *= g[:, None]

# ---- alarm: a two-tone klaxon, filtered so it sits behind the voice
if SND.get("alarm"):
    a0, a1 = at(SND["alarm"][0]) - 0.1, at(SND["alarm"][1]) + 0.6
    tt = np.arange(int((a1 - a0) * SR)) / SR
    f = np.where((tt * 1.6) % 1 < 0.5, 620.0, 470.0)
    sq = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR))
    sq = L.fft_filter(sq, lo=300, hi=2600) * np.minimum(1, tt / 0.05) * np.minimum(1, (tt[-1] - tt) / 0.8)
    put(mus, a0, L.reverb(L.stereo(L.norm(sq, 0.4)), decay=1.2, mix=0.45), 0.5)

# ---- heartbeat, speeding up
if SND.get("heart"):
    h0, h1 = at(SND["heart"][0]), at(SND["heart"][1])
    tb = h0
    while tb < h1:
        p = (tb - h0) / max(h1 - h0, 1)
        for dt, amp in ((0, 1.0), (0.22, 0.6)):
            th = np.arange(int(0.35 * SR)) / SR
            thump = np.sin(2 * np.pi * (48 + 30 * np.exp(-th / 0.03)) * th) * np.exp(-th / 0.09)
            put(mus, tb + dt, L.stereo(thump * amp), 0.55)
        tb += 0.95 - 0.35 * p

# ---- hits, booms, whooshes, release, shimmer
for w in SND.get("hits", []):
    put(mus, at(w) - 0.02, L.impact_low(seed=hash(w) % 97), 0.5)
for w in SND.get("boom", []):
    put(mus, at(w) - 0.05, L.boom(seed=hash(w) % 89), 0.45)
if SND.get("whoosh_cuts"):
    for k, sh in enumerate(S["shots"][1:], 1):
        tc = SENT["sentences"][sh["line"] - 1]["start"]
        put(mus, tc - 0.38, L.whoosh(dur=0.5, seed=k, peak_at=0.75), 0.16)
if SND.get("release"):
    r0 = at(SND["release"]) - 0.3
    x = np.zeros(int(5 * SR))
    for semi in (0, 7, 12, 16, 19, 24):
        x += saw(ROOT * 2 ** (semi / 12) * 2, 5)[: len(x)] * 0.3
    x = L.fft_filter(x, hi=2400)
    env = np.minimum(1, np.arange(len(x)) / (1.5 * SR)) * np.exp(-np.arange(len(x)) / (4 * SR))
    put(mus, r0, L.reverb(L.stereo(L.norm(x * env, 0.5)), decay=4, mix=0.5), 0.7)
if SND.get("shimmer"):
    put(mus, at(SND["shimmer"]) - 0.4, L.shimmer(dur=3.2, base=hz(KEY, 5)), 0.35)
mus += L.room_tone(DUR)[:N] * 0.12

# ---- voice
w = wave.open(str(P / "data/narration.wav")); assert w.getframerate() == SR
v = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
v = v.reshape(-1, w.getnchannels()); v = v if v.shape[1] == 2 else np.repeat(v, 2, 1)
voice = np.zeros((N, 2)); voice[: min(N, len(v))] = v[:N]
env = np.convolve(np.abs(voice[:, 0]), np.ones(int(0.12 * SR)) / int(0.12 * SR), "same")
duck = 1 - 0.55 * np.clip(env / (env.max() * 0.25 + 1e-9), 0, 1)         # music dips under the words
mus = L.norm(mus, 0.6) * duck[:, None]


def write(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(str(path), "w") as o:
        o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((x * 32767).astype(np.int16).tobytes())


B = P / "build"; B.mkdir(exist_ok=True)
write(B / "music.wav", mus)
write(B / "mix_raw.wav", voice * 1.0 + mus * 0.55)
ff = str(Path.home() / ".local/bin/ffmpeg")
subprocess.run([ff, "-v", "error", "-y", "-i", str(B / "mix_raw.wav"), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                "-ar", str(SR), str(B / "mix.wav")], check=True)
print("score ->", B / "music.wav", "| mix ->", B / "mix.wav", f"({DUR:.1f} s)")
