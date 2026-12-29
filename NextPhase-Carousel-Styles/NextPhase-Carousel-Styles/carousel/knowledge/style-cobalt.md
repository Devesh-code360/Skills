# Cobalt Groove Collage

Sheet: `assets/styles/cobalt.png` · template: `scripts/template-cobalt.html` · plate prep: `scripts/cobalt_prep.py`
First build: `runs/20261023-cobalt-not-by-me` (5 slides, paid, Higgsfield GPT Image 2.5).

## Palette (from the sheet, exact)
| swatch | hex | job |
|---|---|---|
| Cobalt Haze | `#1E5CA6` | the ONLY background, never type |
| Midnight Denim | `#13396E` | sheet chrome only (unused on slides) |
| Marigold Pop | `#EBA21E` | letters and stars only; never touches the subject |
| Rust Velvet | `#CF5E1C` | lives only in the photograph (the hat) |
| Callout Crimson | `#B5161C` | a line, never a fill: callout frames, tag box, scribble |
| Peach Flash | `#F3C7A4` | lives only in the photograph (skin) |

Marigold on cobalt is 3.1:1, so every line of type is "large" (≥30px condensed or ≥22px bold).

## System notes → what the template does
- **Eyes always hidden under the hat; they exist only inside a callout.** Generate the slide with the
  brim over the eyes, then make a second edit of the same photo with the hat tipped up (`alt_file`).
  The eye callout crops `alt_file` and sits over the brim like an x-ray window.
- **Max three callouts per slide, each a magnified crop of the same photo.** `callouts[]` = source rect
  in 1080-wide photo coords (`sx, sy, sw, sh`, before `dy`) + target (`x, y, w`). The template only ever
  crops `bg_file` or `alt_file`; it slices to three.
- **Callout frames: crimson hairline rectangles, never rounded, never filled** (+ one offset echo frame,
  as in the component zoo).
- **Type never crosses the face; words orbit the subject and never sit together on one line.**
  `words[]` are placed by hand around the head; `mode:"cascade"` steps the letters diagonally (B·A·B·Y).
- **One typeface for all headline words**: Caprasimo (closest free Cooper-style groovy face). Captions,
  tag and header use Barlow Condensed caps — the sheet's own UI face.
- **Grain covers everything equally**: one seeded noise canvas, overlay blend, on top of all layers.
- **Background is always flat cobalt**: `cobalt_prep.py` keys the model's blue to exactly `#1E5CA6`
  (soft key × inverse Vision cutout, so curls keep their detail and no hard edge is drawn).
  `dy` slides the plate down to open a cobalt band for the caption; the seam is invisible.

## Slide JSON
`bg_file` (the `.plate.png`), `alt_file` (hat-up plate), `dy`, `words[] {t, x, y, size, rot, mode, step, behind}`,
`cap {x, y, w, size, text}` (`\n` breaks, `**bold**`), `tag {x, y, text}`, `trio {x, y, text}`,
`stars[] {kind: burst|star, x, y, s, rot}`, `callouts[]`, `scribble {x, y, w, rot}`, `grain` (default 70).
`subject_file` (a cutout of the plate) is only needed if a word is `behind: true`.

## Paid generation recipe (what worked first time)
GPT Image 2.5 · 4:5 · quality high · 2k · 2.75 credits/image. References: (1) the style sheet,
(2) the person. The prompt names them: "REFERENCE 1 = my style sheet … copy ONLY its photo look … do NOT
copy the woman, do NOT draw any of its graphics" / "REFERENCE 2 = the PERSON, keep his exact face".
Ask for the hat brim over the eyes, the pose, and where to leave empty cobalt. Then one edit per eye
callout: references = the generated job + the person, "change ONLY the hat: tipped up, eyes visible".

## Layout lessons
- The subject fills the lower 65%; captions go in the top band (`dy` 110–230), words in the side columns.
- Over the grey hoodie marigold disappears — keep type on cobalt; callouts and the scribble may sit on the body.
- Preview every callout crop before rendering (half the first guesses showed backdrop or half a nose).

## Motion (the details move, the photo never does) — $0
`python3 scripts/cobalt_motion.py <run> [--only 1,3]` → `<run>/motion/slideNN.mp4` (1080×1350, 30 fps,
H.264 CRF 20, +faststart, ~31–37 MB because moving grain is expensive) and `motion/seams/slideNN.jpg`.
The template's `window.__setT(t)` poses everything as a pure function of `t`, periodic in `loop`
(plan or slide, default 8 s); every term is 0 at t = 0, so frame 0 = the static still = the IG cover.
- cascade letters ripple as a wave (2 s); single words float (4 s) and boil ±1 px / ±0.5° at 6 fps
- burst star rocks ±7° and breathes; 5-point star turns 144° per loop (= seamless) and twinkles
- callouts breathe like a loupe (+4.5% zoom, 4 s) and the echo frame jitters at 6 fps
- the scribble wipes off (0.8–1.25 s) and signs itself again (1.25–2.65 s)
- "→" in a tag nudges once a second; grain cycles 8 seeded fields at 12 fps
Never calling `__setT` leaves the static render exactly as before.

## Without the user's face (second build: `runs/20261023-cobalt-five-rules`)
Design a new model in the slide 1 prompt (sheet as the only reference), then pass slide 1's job id as the
person reference on every other slide — 7/7 on-identity, no rerolls. Measure the AI's backdrop before
flattening if a slide makes a claim about it (it drifted to #01438F–#0A4C99 vs the sheet's #1E5CA6).
Read callout coordinates off the grid **labels**, not display pixels, and preview crops before rendering.
