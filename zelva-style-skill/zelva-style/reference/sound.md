# Voice, words, music and captions (all made on this computer, $0)

## script.json: the narration
```json
{"narrator": {"voice": "bm_george", "speed": 1.06},
 "phone":    {"voice": "af_nicole", "speed": 0.95, "gain": 0.8},
 "lines": [
   {"text": "A bunker outside Moscow. Nineteen eighty-three.", "gap": 0.3},
   {"v": "p", "text": "Let me in! I'm scared!", "gap": 0.3}
 ]}
```
- **One line = one sentence = one beat of the film.** Cuts happen on line starts, so short lines give fast cutting.
- `gap` is the silence after the line, in seconds. 0.15–0.35 keeps it moving, 0.6–0.9 lands a punch ("And waits.").
- `phone` is optional: a second voice for lines marked `"v": "p"` (a voice through a door, a phone, a radio). It is
  filtered to sound muffled.
- Write numbers and dates the way they are **said** ("nineteen eighty-three", "forty-five feet").
- Aim for 25–40 seconds: 9–14 lines. Show the script to the user and get a yes **before** making any asset.

Voices (Kokoro, local; `node scripts/run.mjs voice --list`): `bm_george` UK documentary, `bm_fable` UK storyteller,
`am_michael` US steady narrator, `am_puck` US lively (young narrator), `am_onyx` US low, `am_fenrir` US deeper,
`af_heart` US warm female, `af_bella` US bright, `af_nicole` US soft/close, `bf_emma` UK calm female.
Speed 0.95–1.08. Listen to `data/narration.wav` before going on.

`voice <dir>` writes `data/narration.wav` and `data/narration.sentences.json` (every line's exact start and end).
`words <dir>` writes `data/words.json` (every word's start and end, from Whisper, kept inside its sentence).
**Everything in the film is timed from these two files.** Re-run both whenever a line changes.

## shots.json "sound": the score, made in code
```json
{"sound": {"key": "D",
           "chords": [[0, "i"], ["four", "VI"], ["ground", "iv"], ["calls", "V"], ["nothing@11", "I"]],
           "alarm": ["off", "more"], "heart": ["officer", "nothing@11"],
           "hits": ["off", "four"], "boom": ["fire"],
           "silence": ["waits", "nothing@11"], "release": "nothing@11", "shimmer": "sunlight",
           "whoosh_cuts": false},
 "shots": [], "tail": 0.9}
```
Every time is either seconds or a **word of the narration**: `"four"` = the first time "four" is said,
`"nothing@11"` = the "nothing" in line 11.
- `key` + `chords`: a dark synth pad; each chord starts on its word. Minor numerals (i, iv) are tense, `VI` lifts,
  `V` is the moment before the answer, `I` (major) is the release at the end.
- `alarm` [from, to]: a two-tone klaxon behind the voice. `heart` [from, to]: a heartbeat that speeds up.
- `hits`: a low hit on each word. `boom`: a big impact. `silence` [from, to]: the music drops out (the scariest moment).
- `release`: the pad opens up (relief). `shimmer`: a bright sparkle on the last image. `whoosh_cuts`: a whoosh on every cut.
- `tail`: seconds of music after the last word.

`music <dir>` writes `build/music.wav` and `build/mix.wav` (voice on top, loudness-normalised). `final` uses the mix.

## Captions
`final` burns the captions in. Their look is the skill's `scripts/caption_style.json`; a project can change any
key with its own `caption_style.json` (font, size, color, outline, outline_color, shadow, shadow_dy, shadow_alpha,
y = the vertical centre in pixels of the 1080x1920 frame, words = how many words at a time, upper, grain).
By default the phrases are made from `data/words.json` (never across a sentence or a comma). To choose the phrases
yourself, write `data/captions.json`: `[{"text": "45 feet down", "start": 3.10, "end": 3.95}, ...]`.
