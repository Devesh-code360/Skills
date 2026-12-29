# Handoff: Renovia Homes — Contractor Network Landing Page

## Overview
A single-page marketing site for a home-improvement contractor network serving California's Central
Valley (Kings County and surrounding). The page sells one idea: **one point of contact for six trades**.
Its job is lead capture — every section funnels to a free-estimate form.

Six trades covered: Roofing, Air Conditioning, Landscaping, Concrete, Windows, Covered Patios.

Section order (also the anchor IDs used by nav and the scroll rail):
`top` (hero) → trust bar → `services` → `timeline` → `how` → `why` → `team` → `areas` → `faq` →
`estimate` → footer. Plus three overlays: scroll-position rail, cookie bar, lead-capture modal.

## About the Design Files
The files in `design/` are **design references authored in HTML** — a prototype demonstrating the
intended look, copy, and behavior. They are **not production code to copy directly**. The prototype is
written for a bespoke component runtime (`support.js`, `<x-dc>`, `{{ }}` template holes,
`<sc-if>` / `<sc-for>`), which exists only to preview the design. Do not port that runtime.

**The task is to recreate this design in the target codebase's own environment** — React/Next, Vue,
Astro, SwiftUI, whatever is already established — using its existing patterns, router, form handling,
and component library. If no codebase exists yet, pick an appropriate framework (a static-first
framework like Next.js or Astro suits this page: it is one marketing route with a form POST) and
implement there.

What *is* directly reusable: the exact copy, the color/type/spacing values in **Design Tokens**, the
CSS for the glass and liquid-button effects, and the media assets in `design/uploads/`.

## Fidelity
**High-fidelity.** Colors, type, spacing, radii, animation timings, and all copy are final-intent and
should be reproduced faithfully. Values below are authoritative; where this README and the HTML
disagree, the HTML is the source of truth.

Two known non-final items, flagged for the developer:
1. **Branding is currently blank.** The logo mark and wordmark were deliberately removed from the nav
   and footer lockups; both lockups are empty flex containers awaiting a final mark. `renovia-mark-volt-1024.png`
   (volt-green mark) is included in `uploads/` but not referenced by the page.
2. **The hero photo has the old brand name "BUILD" baked into the image** (`uploads/BUILD-09039620.png`).
   It needs a replacement asset before launch.

## Global Layout & Shell

- Page max content width: **80rem (1280px)**, centered, with horizontal padding `1.5rem`
  (nav uses `2rem`).
- Dark sections: vertical padding `7rem 1.5rem`. Light sections: `4.5rem 1.5rem`
  (estimate `6rem`, footer `3.5rem`).
- Section dividers: dark `1px solid rgba(255,255,255,0.08)`; light `1px solid rgba(0,0,0,0.10)`.
- **Two-tone page.** Everything from the hero through the "how" section is on black (`#000`); from the
  "why" section down the page is white (`#ffffff`) with dark ink (`#0f1110`). The switch point is a
  wrapper element carrying `data-light="1"`; the nav reads that element's position to recolor itself
  (see Interactions).
- Root wrapper has a subtle top gradient: `linear-gradient(180deg,#04141f 0,#04141f 100px,#000 100px)`
  — a 100px deep-navy band behind the sticky header, then pure black.
- Grid pattern used throughout for card/step rows:
  `grid-template-columns: repeat(auto-fit, minmax(<260|300|240>px, 1fr))`.

### Header / Nav
- `position: sticky; top: 0; z-index: 50`. Bottom border `1px solid rgba(255,255,255,0.06)`.
- **Transparent by default over the hero**; on hover it frosts into a glass panel:
  `background rgba(255,255,255,0.07)`, `backdrop-filter: blur(22px) saturate(180%)`,
  `box-shadow: inset 0 1px 1px rgba(255,255,255,0.18)`. Transition `.35s ease` on background,
  backdrop-filter, box-shadow.
- Nav row: flex, space-between, padding `1.5rem 2rem`.
- Logo slot: flex, `gap .7rem`, `white-space: nowrap`, `flex-shrink: 0`, Instrument Serif `1.875rem`,
  `letter-spacing -0.02em`. **Currently empty.**
- Links: `.875rem / weight 700`, `gap 2.25rem`, hover `opacity .62`, transition `.25s`.
  Labels: Services, How It Works, Our Team, Service Areas, FAQ.
  Over the dark hero they get `text-shadow: 0 1px 8px rgba(0,0,0,0.55)`; over white, none.
- Nav CTA: pill (`border-radius 9999px`), padding `.625rem 1.5rem`, `.875rem / 500`,
  label **"Get My Free Estimate"**. Transparent with the liquid-button treatment on dark;
  solid `#0f1110` with white text on light.
- **Breakpoint 1060px.** Above: desktop nav row visible, hamburger hidden. Below: hamburger only.
  Between 1060–1160px the link gap tightens to `1.5rem`. Links are `white-space: nowrap`.
- Hamburger: 44×44 circle, glass panel, 3-line icon (20×20, stroke-width 2, round caps).
- Mobile menu: glass panel, `margin 0 1.5rem 1rem`, `radius 1.25rem`, `padding 1.25rem`, column of
  links at `.95rem` in muted gray with `.6rem .25rem` padding, then a full-width pill CTA.
  Opens/closes on toggle; each link closes it.

### Sticky scroll-position rail (right edge)
- `position: fixed; right 1.25rem; top 50%; translateY(-50%); z-index 55`. Column, right-aligned,
  `gap .85rem`. One dot per section (9 total; labels: Top, Services, Timeline, Process, Why Us, Team,
  Areas, FAQ, Estimate).
- Dot: circle, inactive `6px`, active `10px`. Inactive fill `rgba(255,255,255,0.35)` on dark /
  `rgba(0,0,0,0.22)` on light; **active fill `#F2643F`**. Transitions `.3s` size/background,
  `.2s` transform. Hover scales the dot `1.55`.
- Label appears on hover only: `opacity 0 → 1`, `translateX(6px → 0)`, `.22s ease`.
  `.5625rem / 700`, uppercase, `letter-spacing .16em`, padding `.2rem .45rem`, radius `.3rem`;
  pill is `rgba(255,255,255,0.9)` with dark ink on dark bg, inverted on light.
- **Auto-hide:** the whole rail is `opacity 0 / pointer-events none` at rest, fades in on scroll
  (`.35s`) and fades back out **2s** after scrolling stops.
- Hidden entirely below 768px. All transitions disabled under `prefers-reduced-motion`.

## Screens / Sections

### 1. Hero (`#top`)
**Purpose:** establish credibility and push straight to the estimate CTA. No headline — the photo
carries the message and the CTA is the focal point.

- Full-bleed background photo (`uploads/BUILD-09039620.png`), `cover`, `center top`.
  `min-height 100vh`, `padding 14rem 1.5rem 15rem`, content vertically centered, left-aligned.
  `margin-top: -75px` so the photo runs up behind the transparent sticky header.
- Bottom scrim overlay (pointer-events none):
  `linear-gradient(180deg, transparent 0%, transparent 45%, rgba(0,0,0,0.45) 75%, rgba(0,0,0,0.92) 100%)`.
- Content row: flex, wrap, `align-items flex-end`, space-between, `gap 3rem`, max-width 80rem.
- **Left:** primary CTA pill, liquid-button treatment, padding `1.25rem 3.5rem`, `1rem / 500`, white.
  Label "Get My Free Estimate". Beneath it, `.875rem` at `rgba(255,255,255,0.85)`:
  "Or call/text us at (XXX) XXX-XXXX" — the number is a `tel:` link in solid white.
- **Right — bond card** (liquid glass, `radius 1.15rem`, `padding 1.4rem 1.6rem`, `max-width 21rem`),
  offset `translate(0, 206px)` so it hangs below the row baseline:
  - Eyebrow: "Your Protection" — `.625rem`, uppercase, `letter-spacing .18em`, `rgba(255,255,255,0.55)`.
  - Headline: Instrument Serif 400, `1.3125rem`, `line-height 1.2` — "Every crew carries a $25,000 license bond."
  - Body `.8125rem / 1.55` at `rgba(255,255,255,0.72)`: "California law requires it. You can claim
    against it for abandonment, unauthorized changes to plans, substandard work, or financial harm."
  - Footnote `.625rem` at `rgba(255,255,255,0.45)`, above it `1px solid rgba(255,255,255,0.12)` with
    `padding-top .7rem`: "Raised to $25,000 Jan 1, 2023 under SB 607."
  - **Excavator cutout** (`hf_20260812_200745_…-Photoroom.png`) pinned `top -76px; right -16px`,
    `width 190px`, `aspect-ratio 1.78`, `object-fit contain`,
    `drop-shadow(0 12px 24px rgba(0,0,0,0.55))`. On hover of its wrapper:
    `translate(-14px,-16px) rotate(-3deg)`, `.45s cubic-bezier(.22,1,.36,1)`.

### 2. Trust bar
Four inline items, centered, flex-wrap, `gap 2rem`, `padding 3rem 1.5rem`. Each: 18×18 stroked icon
(`rgba(255,255,255,0.7)`, stroke-width 2) + `.875rem` label in `--mf`, `gap .6rem`.
Items (icon / label): shield-check — "Licensed & insured crews"; credit-card — "Financing available";
document — "Free, no-pressure estimates"; map-pin — "Serving the Central Valley".

### 3. Services (`#services`)
- Eyebrow "What We Handle" (`.75rem`, uppercase, `letter-spacing .2em`, `--mf`, `margin-bottom 1.5rem`).
- H2, Instrument Serif 400, `clamp(2.25rem, 5vw, 3.75rem)`, `line-height 1`, `letter-spacing -1.8px`,
  max-width 56rem: "Six services, *one point of contact.*" — the second clause is an `<em>` with
  `font-style: normal` in `--mf` (this "muted second clause" is the recurring H2 pattern on the page).
- Deck: `clamp(1rem,2vw,1.125rem)` in `--mf`, max-width 42rem, `line-height 1.65`, `margin-top 1.5rem`:
  "No chasing down six different contractors, six different schedules, and six different people who
  don't call back."
- Card grid: `auto-fit minmax(260px, 1fr)`, `gap 1.5rem`, `margin-top 4rem`.
- **Card:** liquid glass, `radius 1.5rem`, `padding 2rem`, hover `scale(1.02)` over `.2s`.
  A full-bleed image fills the card behind the content (`position absolute; inset 0; z-index 0`);
  content sits at `z-index 2` with `pointer-events: none`. Content: 22×22 stroked icon
  (`rgba(255,255,255,0.8)`), then H3 Instrument Serif 400 `1.5rem` (`margin-top 1.5rem`,
  `text-shadow 0 2px 14px rgba(0,0,0,0.75)`), then body `.875rem / 1.65` at
  `rgba(255,255,255,0.95)` with `text-shadow 0 1px 10px rgba(0,0,0,0.8)`.
  Text legibility relies on those shadows — there is intentionally **no** dark overlay on the photo.
- **Card content (title / icon / body):**
  | Title | Icon | Body |
  |---|---|---|
  | Roofing | house/roof | Repairs, replacements, and storm damage. Inspected fast, quoted honestly. |
  | Air Conditioning | wind | Valley summers don't wait. Installs, replacements, and system upgrades. |
  | Landscaping | sprout/tree | Front-yard curb appeal to full backyard builds, designed for Valley climate. |
  | Concrete | layers | Driveways, patios, walkways, and slabs poured to last decades. |
  | Windows | window pane | Energy-efficient replacements that cut your cooling bill and quiet the street. |
  | Covered Patios | umbrella | Shade structures and patio covers that make your backyard usable in August. |
- **Image spec (client to supply):** landscape, 2:1 to 3:2 aspect, export **1200 × 800 px**, JPG ~80%.
  In the prototype these are empty drop targets (`<image-slot>`); in production they are plain
  `<img>` / `next/image` with `object-fit: cover`.

### 4. Build timeline (`#timeline`)
**Purpose:** show the arc of a project as one continuous piece of video.

- Eyebrow "Typical Build Timeline"; H2 "From bare ground to *finished build.*" (max-width 52rem).
- **Player:** `aspect-ratio 16/9`, `radius 1rem`, `overflow hidden`, `background #0b0b0b`,
  `margin-top 4rem`. Three stacked `<video>` elements, each `inset 0`, `object-fit cover`,
  `muted`, `playsInline`, **`opacity` transition `.8s ease-in-out`**.
- Three clips (in `uploads/`), with title / caption / playback rate:
  1. `hf_20260812_192624_…mp4` — **Set the Foundation** — "Weeks 1 – 4" — rate `1.4`
  2. `hf_20260812_193439_…mp4` — **Framing** — "Weeks 4 – 8" — rate `1.6`
  3. `hf_20260812_193858_…mp4` — **The Finished Version** — "Weeks 8 – 16" — rate `1.4`
- **Caption overlay** (`z-index 10`, pointer-events none) at `left clamp(1.25rem,4vw,3.5rem)`,
  `top 66%`, `translateY(-50%)`, max-width 80%:
  H3 in **Inter 900, uppercase**, `clamp(1.75rem,5vw,4rem)`, `line-height 1.02`,
  `letter-spacing -0.02em`, white, `text-shadow 0 2px 10px rgba(0,0,0,0.85), 0 6px 40px rgba(0,0,0,0.7)`.
  Below it the week range: `clamp(.6875rem,1.1vw,.8125rem)`, weight 800, uppercase,
  `letter-spacing .09em`, `margin-top 1.25rem`.
- **Progress bars:** three equal-flex segments, `gap 3px`, `margin-top 1rem`, each `height 28px`,
  `radius 2px`, `border 1px solid rgba(255,255,255,0.45)`, `cursor pointer`. Fill grows left→right in
  **`#F05A0F`**. Segment index label ("01", "02", "03") at `left .5rem`, vertically centered,
  `.75rem / 700`, white.
  Fill state: segments before the current stage are 100%, after are 0%, current tracks
  `currentTime / duration` (minimum 2% so it reads as started).
- **Behavior — read this before implementing.** The prototype fights a real browser constraint:
  Chrome suspends decoding for video-only (no audio track) media that is not visible, which stalls
  the sequence. The prototype's mitigations, worth carrying over:
  - The **outgoing** clip stays on top (`z-index 3`) and fades out while the **incoming** clip sits at
    full opacity underneath — a *playing* clip is never `opacity: 0`. Cross-fade window **850ms**.
  - Advance on the real `ended` event, with a poll (every 400ms) that detects a clip reporting
    "playing" while `currentTime` doesn't move: nudge at ~1.8s stuck, force-advance at ~4s;
    if metadata never arrives, re-issue `play()` at 5s and skip the stage at 14s.
  - Advances are rate-limited to one per 500ms (a time guard, not a latch — a latch deadlocks).
  - Progress bars are painted by direct style writes at **8fps**, only when the value changes.
    Do **not** drive them from render state per frame: writing them every frame forces a style recalc
    against the page's `backdrop-filter` glass and wedges the renderer.
  - Clicking a segment jumps to that stage; clicking the *current* segment restarts it from 0.
  - Stages loop `0 → 1 → 2 → 0` indefinitely.

  If the target platform allows it, prefer a simpler implementation: one concatenated video file with
  chapter markers, or three clips preloaded and swapped without opacity tricks. The complexity above
  exists only to work around cross-fading three separate silent clips in a browser.

### 5. How it works (`#how`)
Eyebrow "The Process"; H2 "Three steps. That's it." Grid `auto-fit minmax(240px,1fr)`, `gap 3rem`,
`margin-top 4rem`. Each step: big numeral in **Instrument Serif `3.75rem`, `line-height 1`,
`rgba(153,158,166,0.4)`**; H3 Instrument Serif 400 `1.5rem` (`margin-top 1rem`); body `.875rem / 1.65`.

1. **Tell us what you need** — "Fill out the form or call us. Takes two minutes, no obligation and no sales pressure."
2. **Get matched and quoted** — "We send the right vetted crew for your trade. You get a clear, itemized estimate, free."
3. **Work gets done** — "Your crew handles the build. We stay involved through completion, so you always have someone to call."

Centered CTA below (`margin-top 4rem`): liquid pill, `padding 1rem 2.5rem`, `.875rem / 500` —
"Start With a Free Estimate".

---
Everything below sits inside the **white** wrapper (`data-light="1"`, `background #ffffff`, `color #0f1110`).
Muted text in this half is `#5f6563`; borders `rgba(0,0,0,0.10)`; panel fills `#fafafa` / `#f6f7f7`.
Light-half H2s are smaller: `clamp(1.5rem, 3vw, 2.25rem)`, `line-height 1.05`, `letter-spacing -0.8px`.

### 6. Why us (`#why`)
Two-column grid (`auto-fit minmax(300px,1fr)`, `gap 3rem`, `align-items center`).

- **Left:** eyebrow "Why Us"; H2 "Why homeowners call us first." (`margin-bottom 2.5rem`). Then a list
  inside `border-left: 1px solid rgba(0,0,0,0.14); padding-left 1.5rem`, column `gap 2rem`. Each item:
  title `1.125rem` in `#0f1110`, body `.875rem / 1.65` in `#5f6563` (`margin-top .4rem`).
  1. **Every crew is vetted** — "We check licensing, insurance, and past work before a contractor joins our network. If they don't hold up, they don't work under our name."
  2. **Financing available** — "A new roof or AC system shouldn't have to wait for tax season. Ask about payment options on your estimate call."
  3. **Quality materials, no bait-and-switch** — "We quote real materials and install them. What's on the estimate is what goes on your house."
  4. **One number for six trades** — "Doing the roof and the patio? You're not managing two contractors and two schedules."
  5. **We show up** — "Straight answers, on-time crews, and someone who picks up the phone when you have a question."
- **Right:** image, `aspect-ratio 4/5`, `radius 1.25rem`, `overflow hidden`, `background #f6f7f7`,
  `border 1px solid rgba(0,0,0,0.08)`, `object-fit cover`.
  **Client asset needed:** a finished-renovation photo, portrait 4:5, minimum **1200 × 1500 px**.
  Below it: Instrument Serif `clamp(1.125rem,1.9vw,1.5rem)`, `line-height 1.35` —
  "You call us, not a contractor who's stopped answering."; then eyebrow "How We Work".

### 7. Team / founder quote (`#team`)
Eyebrow "Our Team"; H2 "Built by people who've *been on the jobsite.*" (muted `<em>` uses `#5f6563` here).

Panel: `background #3b4240`, `max-width 62rem`, centered, `margin-top 2rem`, grid
`auto-fit minmax(260px,1fr)`, square corners (no radius).
- **Left cell:** `min-height 17rem`, dotted texture —
  `radial-gradient(rgba(255,255,255,0.16) 1.5px, transparent 1.5px)`, `background-size 14px 14px`,
  `background-position 10px 10px`. A headshot is anchored bottom-left, `width 66%` /
  `max-width 12.5rem`, `aspect-ratio 3/4`, `object-fit cover`, `filter: grayscale(1) contrast(1.05)`.
  In its bottom-right corner: a **`#F2643F`** square, `2.5rem × 2.5rem`, `z-index 3`, containing an
  italic Instrument Serif right-double-quote at `1.5rem` in `#111`, top-aligned with `padding-top .35rem`.
- **Right cell:** `padding clamp(1.25rem,2.4vw,2rem)`, column, space-between, `gap 1.75rem`.
  Quote in Instrument Serif 400, `clamp(1rem,1.7vw,1.3125rem)`, `line-height 1.35`,
  `letter-spacing -0.01em`, `#fff`, `text-wrap: pretty`:
  "We came up in the trades — roofing in July, concrete before sunrise. That's why every crew in this
  network gets checked before they carry our name, and why there's a real person on the other end of
  the phone. You call us, not a contractor who's stopped answering."
  Attribution in **monospace** (`SFMono-Regular, Menlo, Consolas`), `.6875rem`, `letter-spacing .1em`,
  uppercase, `#9ba1a1`, `line-height 1.9`: `[Name]` / `Founder`.
  **`[Name]` is a placeholder — needs the real founder name.**

### 8. Service areas (`#areas`)
Eyebrow "Where We Work"; H2 "Serving homeowners across the Central Valley."; deck `.9375rem` in
`#5f6563`, max-width 42rem: "We work throughout Kings County and the surrounding Valley."

City chips: flex-wrap, `gap .75rem`, `margin-top 2.5rem`. Each: pill, `padding .5rem 1rem`,
`.8125rem`, ink `#0f1110`, `border 1px solid rgba(0,0,0,0.16)`, `background #fafafa`.
**Hanford, Lemoore, Visalia, Tulare, Fresno, Selma, Corcoran, Armona.**
Closing line `.875rem` in `#5f6563`, `margin-top 2rem`: "Don't see your town? Call us anyway. If we
cover it, we'll tell you straight."

### 9. FAQ (`#faq`)
Centered eyebrow "Frequently Asked Questions" and H2 "Straight answers." Accordion list,
`max-width 44rem`, centered, `margin-top 2.5rem`.

Row: `border-bottom 1px solid rgba(0,0,0,0.10)`. Trigger is a full-width borderless button,
flex space-between, `gap 1rem`, `padding 1.5rem 0`, left-aligned, ink `#0f1110`; question in
Instrument Serif `1.125rem`. Chevron 20×20, stroke-width 2, `flex-shrink 0`, rotates
`0deg → 180deg` over `.25s ease` when open. Answer: `.875rem / 1.65` in `#5f6563`,
`padding-bottom 1.5rem`, max-width 42rem.

**Single-open accordion** — opening one closes the others; clicking the open row closes it.
All rows start closed.

1. **How much does an estimate cost?** — "Nothing. Estimates are free and there's no obligation to book."
2. **How fast can someone come out?** — "Most estimates are scheduled within 48 hours. Emergency roof and AC calls get moved to the front of the line."
3. **Are your contractors licensed and insured?** — "Yes. We verify licensing and insurance before any crew joins the network, and we re-check it."
4. **Do you offer financing?** — "Yes, we have payment options for larger projects like roofing, AC replacement, and full patio builds. We'll walk you through it on your estimate."
5. **What if something goes wrong after the job?** — "You call us, not a contractor who's stopped answering. We stay on it until it's resolved."
6. **Do you handle permits?** — "Where a project requires permits, your crew pulls them. You won't be filing paperwork with the county."

### 10. Estimate form (`#estimate`)
Centered, `padding 6rem 1.5rem`. H2 `clamp(1.75rem,4vw,2.75rem)`, `line-height 1`,
`letter-spacing -1.2px`: "Ready for *a real quote?*". Deck `.9375rem` in `#5f6563`, max-width 36rem,
`margin-top 2rem`: "Tell us about your project and we'll get you a free estimate from a vetted Valley
crew, usually within 48 hours."

Form card: `max-width 34rem`, centered, `radius 1.25rem`, `padding 1.75rem`, `background #fafafa`,
`border 1px solid rgba(0,0,0,0.10)`, left-aligned contents.
- Fields grid `auto-fit minmax(200px,1fr)`, `gap 1rem`: **Name** (text), **Phone** (tel),
  **Email** (email), **City** (text).
- Then full-width **Service needed** `<select>` (`appearance: none`) with options: Roofing,
  Air Conditioning, Landscaping, Concrete, Windows, Covered Patios.
- Then full-width `<textarea rows=3>`, placeholder "Tell us about your project (optional)",
  `resize: vertical`.
- Input style: `radius 1rem`, `border 1px solid rgba(0,0,0,0.18)`, `background #ffffff`,
  `padding .875rem 1.25rem`, `.875rem`, ink `#0f1110`, `outline none`, Inter.
  **Focus:** `border-color` transition `.2s`. *Note: the prototype's focus color is a leftover
  light-on-dark value (`rgba(255,255,255,0.55)`) and is invisible on white — use `#0f1110` or the
  accent `#F2643F` instead.*
- Submit: full-width pill, `padding .875rem`, `.8125rem / 500`, white on `#0f1110`,
  hover `opacity .85`, label **"Request My Free Estimate"**.
- Under it `.75rem` in `#5f6563`, centered: "We'll reach out within one business day. No spam, no
  selling your info."
- Below the card `.875rem` in `#5f6563`: "Prefer to talk? Call or text (XXX) XXX-XXXX" (tel link,
  `#0f1110`).

**Validation to implement** (the prototype has none — `onSubmit` is a no-op `preventDefault`):
Name required; at least one of Phone / Email required, both format-validated; City required;
Service optional (defaults to "Service needed" placeholder — treat as unset); message optional.
Needs real submit handling, a success state, an error state, and spam protection.

### 11. Footer
`padding 3.5rem 1.5rem`. Top row: flex space-between, `align-items flex-start`, wrap, `gap 3rem`.
- Left, `max-width 22rem`: empty logo lockup (see Fidelity note), then `.875rem / 1.6` in `#5f6563`:
  "Home improvement, handled. Serving Central Valley homeowners."
- Right: three link columns (`gap 3rem`; each column `gap .75rem`). Column headings are `.75rem`,
  uppercase, `letter-spacing .2em`, `#5f6563`, `margin-bottom .25rem`; links `.875rem` in `#5f6563`.
  - **Services** → all six trades (all anchor to `#services`)
  - **Service Areas** → Hanford, Lemoore, Visalia, Fresno (anchor `#areas`)
  - **Contact** → Phone (`tel:`), Email (`mailto:`), Request an Estimate (`#estimate`)
- Bottom bar: `margin-top 4rem`, `padding-top 2rem`, top border, flex space-between, wrap,
  `.75rem` in `#5f6563`: "© 2026. Licensed & insured crew network. Free estimates. Financing
  available." / "Privacy · Terms".
  **Legal name is intentionally absent** pending final branding; add it and real Privacy/Terms routes.

### Overlay A — Cookie bar
`position fixed; right 1.25rem; bottom 1.25rem; z-index 60`, `width 17rem`, `radius 1rem`,
`padding 1.25rem`, column `gap 1rem`. Fill `rgba(8,10,10,0.7)` with
`backdrop-filter blur(20px) saturate(160%)`,
`box-shadow inset 0 1px 1px rgba(255,255,255,0.18), 0 18px 50px rgba(0,0,0,0.45)`.
Eyebrow "Cookies" (`.6875rem`, uppercase, `letter-spacing .2em`); body `.8125rem / 1.6` at
`rgba(255,255,255,0.82)`: "We use cookies to see which pages homeowners actually read. Nothing sold,
nothing creepy." Two buttons (`gap .5rem`): **Decline** — ghost pill, `1px solid rgba(255,255,255,0.28)`,
hover `opacity .7`; **Accept** — solid white pill, ink `#0f1110`, hover `scale(1.03)`.
Shows only when no choice is stored; either button persists the choice and dismisses.

### Overlay B — Lead-capture modal
Backdrop `rgba(0,0,0,0.6)` + `blur(8px)`, `inset 0`, `z-index 70`, centered, `padding 1.5rem`;
clicking the backdrop closes. Dialog `max-width 26rem`, `radius 1.25rem`, `padding 2rem`,
`background rgba(10,12,12,0.72)`, `backdrop-filter blur(26px) saturate(170%)`,
`box-shadow inset 0 1px 1px rgba(255,255,255,0.2), 0 30px 80px rgba(0,0,0,0.55)`.
Close button: `2rem` circle, top-right `1rem`, `1px solid rgba(255,255,255,0.22)`, `×` glyph.
Eyebrow "Free Estimate"; H3 Instrument Serif `1.625rem`, `line-height 1.15` — "Get a real quote from
a vetted Valley crew."; body `.8125rem / 1.6` at `rgba(255,255,255,0.7)` — "Leave your details and
we'll reach out within one business day. No spam, no selling your info."
Three stacked fields (`gap .6rem`, `radius .85rem`, `1px solid rgba(255,255,255,0.25)`,
`background rgba(255,255,255,0.04)`, `padding .8rem 1rem`, white ink, focus border
`rgba(255,255,255,0.6)`): **Name**, **Email address**, **Phone number**. Submit: white pill,
`padding .9rem`, ink `#0f1110`, hover `scale(1.02)` — "Request My Free Estimate".

**Trigger:** fires once per visitor when the timeline section scrolls to within 200px of the viewport
top. Dismissing or submitting persists a "seen" flag so it never reappears. Submit currently only
closes — needs a real endpoint plus the same validation as the main form. Add focus trapping and
`Esc`-to-close (missing in the prototype).

## Interactions & Behavior

| Behavior | Detail |
|---|---|
| Nav frost | Transparent → glass on header hover, `.35s ease` |
| Nav ink inversion | Polls the `[data-light]` wrapper's `getBoundingClientRect().top` every 250ms; when `≤ 96px`, nav ink flips to `#0f1110`, header bg to `rgba(255,255,255,0.78)`, CTA to solid dark. Reverses on scroll up. **Prefer an IntersectionObserver / sticky sentinel in production.** |
| Mobile menu | Toggle below 1060px; any link closes it |
| Anchor nav | `html { scroll-behavior: smooth }`; disabled under `prefers-reduced-motion` |
| Scroll rail | Active dot from IntersectionObserver (`rootMargin -45% 0 -45%`) with a 250ms rect-based fallback; fades in on scroll, out 2s after it stops |
| Service card hover | `scale(1.02)`, `.2s ease` |
| Excavator hover | `translate(-14px,-16px) rotate(-3deg)`, `.45s cubic-bezier(.22,1,.36,1)` |
| Liquid button hover/active | `scale(1.05)` / `scale(0.97)`, `.2s`; both disabled under `prefers-reduced-motion` |
| Timeline | Auto-plays, cross-fades every clip end, loops; segments are click-to-jump; see §4 |
| FAQ | Single-open accordion, chevron rotates 180° |
| Cookie bar / lead modal | See overlays above; both persist their dismissal |
| Reduced motion | Kills smooth scroll, rail transitions, and liquid-button transforms. **Also stop the timeline autoplay** — the prototype does not, and it should. |

**Responsive:** all grids are `auto-fit minmax()` — they reflow with no explicit media queries.
The only breakpoints are **1060px** (nav) and **768px** (rail hidden). Type scales via `clamp()`.
Test the hero specifically: `min-height 100vh` plus the `206px` card offset and `-75px` top pull is
the fragile spot on short viewports and mobile.

## State Management
Local component state only — no server state, no routing beyond hash anchors.

| State | Type | Purpose / transitions |
|---|---|---|
| `menuOpen` | bool | Mobile nav; toggled by hamburger, cleared by any link |
| `openFaq` | index \| null | Single-open accordion |
| `stage` | 0–2 | Current timeline clip; advances on `ended` / stall timeout / segment click; wraps mod 3 |
| `fading` | index \| null | Outgoing clip during the 850ms cross-fade |
| `onLight` | bool | True once the white wrapper reaches the header; drives nav ink |
| `activeId` | section id | Rail active dot |
| `railOn` | bool | Rail visibility; true on scroll, false 2s after |
| `cookieChoice` | 'accepted' \| 'declined' \| null | Persisted; null shows the bar |
| `leadOpen` / `leadSeen` | bool | Modal open state; `leadSeen` persisted so it fires once |

**Persistence:** `localStorage`, wrapped in try/catch (Safari private mode throws).
Keys: `build.cookies.v1`, `build.lead.v1`. Rename to a `renovia.*` namespace in production, and gate
analytics cookies on the stored consent value — right now the choice is recorded but nothing reads it.

**Data fetching:** none today. Production needs a form endpoint (main form + modal), and the
consent-gated analytics loader.

## Design Tokens

### Color
| Token | Value | Use |
|---|---|---|
| `--bg` | `#000000` | Dark-half page background |
| `--fg` | `#ffffff` | Dark-half text |
| `--mf` | `hsl(240 4% 66%)` ≈ `#a7a7ad` | Dark-half muted text, eyebrows |
| `--bd` | `hsl(0 0% 18%)` ≈ `#2e2e2e` | Declared; borders mostly use alpha values below |
| Deep navy | `#04141f` | 100px band behind the header |
| Light bg | `#ffffff` | Light-half background |
| Light ink | `#0f1110` | Light-half text, dark buttons |
| Light muted | `#5f6563` | Light-half secondary text |
| Panel fill | `#fafafa` | Chips, form card, inputs-on-panel |
| Image well | `#f6f7f7` | Empty image container |
| Team panel | `#3b4240` | Founder-quote panel |
| Team mono ink | `#9ba1a1` | Attribution text |
| **Accent (orange)** | **`#F2643F`** | Active rail dot, quote-mark square |
| Accent (progress) | `#F05A0F` | Timeline progress fill |
| Player bg | `#0b0b0b` | Video container |
| Step numeral | `rgba(153,158,166,0.4)` | Large "01/02/03" |
| Logo volt green | see `uploads/renovia-mark-volt-1024.png` | Logo mark only |

Alpha borders/overlays: `rgba(255,255,255,0.06)` (header), `0.08` (dark dividers), `0.12`,
`0.25`/`0.28`/`0.45` (inputs, segments); `rgba(0,0,0,0.08)`/`0.10`/`0.14`/`0.16`/`0.18` (light).

**Consolidate before shipping:** there are two oranges (`#F2643F`, `#F05A0F`) doing the same job —
pick one. And the logo's volt green currently clashes with the orange accent; the open decision is
whether to switch the accent to volt green or keep orange and let the mark stand alone.

### Typography
- **Display / headings:** Instrument Serif, weight 400 only (italic used for the quote glyph).
- **Body / UI:** Inter — weights 400, 500, 600, 700, 800, 900.
- **Attribution:** system monospace stack (`SFMono-Regular, Menlo, Consolas, monospace`).
- Base `line-height 1.5`; `-webkit-font-smoothing: antialiased`; `text-wrap: pretty` on the quote.

| Role | Font / size | Weight | Tracking |
|---|---|---|---|
| Logo | Instrument Serif `1.875rem` | 400 | `-0.02em` |
| H2 dark | Instrument Serif `clamp(2.25rem,5vw,3.75rem)` / lh 1 | 400 | `-1.8px` |
| H2 light | Instrument Serif `clamp(1.5rem,3vw,2.25rem)` / lh 1.05 | 400 | `-0.8px` |
| H2 estimate | Instrument Serif `clamp(1.75rem,4vw,2.75rem)` / lh 1 | 400 | `-1.2px` |
| Card / step H3 | Instrument Serif `1.5rem` | 400 | — |
| Timeline title | Inter `clamp(1.75rem,5vw,4rem)` / lh 1.02, uppercase | 900 | `-0.02em` |
| Timeline weeks | Inter `clamp(.6875rem,1.1vw,.8125rem)`, uppercase | 800 | `0.09em` |
| Eyebrow | Inter `.75rem`, uppercase | 400 | `0.2em` |
| Small eyebrow | Inter `.625rem`–`.6875rem`, uppercase | 400 | `0.18em`–`0.2em` |
| Nav link | Inter `.875rem` | 700 | — |
| Body | Inter `.875rem` / lh 1.65 | 400 | — |
| Deck | Inter `clamp(1rem,2vw,1.125rem)` / lh 1.65 | 400 | — |
| Fine print | Inter `.75rem` | 400 | — |
| Rail label | Inter `.5625rem`, uppercase | 700 | `0.16em` |
| Attribution | mono `.6875rem`, uppercase | 400 | `0.1em` |

### Spacing
Everything is on a rem scale: `0.25 · 0.4 · 0.5 · 0.6 · 0.75 · 1 · 1.25 · 1.5 · 1.75 · 2 · 2.5 · 3 · 3.5 · 4 · 4.5 · 6 · 7`rem.
Section padding: `7rem` (dark) / `4.5rem` (light) / `6rem` (estimate) / `3.5rem` (footer).
Grid gaps: `0.75rem` (chips) · `1rem` (form) · `1.5rem` (cards) · `2rem` / `3rem` (columns).

### Radii
`2px` (progress segment) · `.3rem` (rail label) · `.85rem` (modal input) · `1rem` (input, player,
cookie card) · `1.15rem` (hero bond card) · `1.25rem` (mobile menu, form card, image, modal) ·
`1.5rem` (service card) · `9999px` (all pills). Team panel is intentionally square.

### Shadows & effects
- **Liquid glass panel:** `background rgba(255,255,255,0.01)`, `background-blend-mode luminosity`,
  `backdrop-filter blur(4px)`, no border, `box-shadow inset 0 1px 1px rgba(255,255,255,0.1)`, plus a
  `::before` masked 1.4px gradient hairline (top/bottom bright, mid transparent) simulating a lit edge.
- **Liquid button:** `::before` carries the blur (with an optional SVG displacement filter),
  `::after` carries a stack of ten inset/outer highlights producing a glass bevel. Copy these two
  rules verbatim from the prototype's `<style>` block — they are tuned and not worth re-deriving.
- **SVG displacement filter** `#liquidGlassFilter`: `feTurbulence` (fractalNoise, baseFrequency
  `0.05 0.05`, 1 octave) → `feGaussianBlur 2` → `feDisplacementMap scale 70` → `feGaussianBlur 4`.
  Progressive enhancement only; falls back to plain blur where `backdrop-filter: url()` is unsupported.
- Text legibility shadows over photos: `0 2px 14px rgba(0,0,0,0.75)` (headings),
  `0 1px 10px rgba(0,0,0,0.8)` (body).
- Overlay drop shadows: cookie `0 18px 50px rgba(0,0,0,0.45)`; modal `0 30px 80px rgba(0,0,0,0.55)`.

**Performance warning:** this page stacks many `backdrop-filter` layers over a playing video. Keep the
count down, and never write inline styles on a per-frame loop (see §4).

## Assets
All in `design/uploads/`.

| File | Use | Status |
|---|---|---|
| `BUILD-09039620.png` | Hero background | ⚠️ **Has the old "BUILD" name baked into the image — must be replaced** |
| `hf_20260812_200745_…-Photoroom.png` | Excavator cutout, hero card (transparent PNG) | OK |
| `hf_20260812_192624_…mp4` | Timeline clip 1, "Set the Foundation" | OK, silent |
| `hf_20260812_193439_…mp4` | Timeline clip 2, "Framing" | OK, silent |
| `hf_20260812_193858_…mp4` | Timeline clip 3, "The Finished Version" | OK, silent |
| `jad profile picture.jpg` | Founder headshot, team panel (grayscaled in CSS) | Placeholder — confirm final |
| `renovia-mark-volt-1024.png` | Logo mark (volt green) | Not currently referenced; see Fidelity |

**Still needed from the client:**
- Six service-card photos — landscape 2:1–3:2, **1200 × 800 px**, JPG ~80%.
- One "Why Us" finished-renovation photo — portrait 4:5, min **1200 × 1500 px**.
- Replacement hero photo without baked-in branding.
- Final logo lockup (mark + wordmark) for nav and footer.
- Real phone number (all `(XXX) XXX-XXXX` / `tel:+10000000000` placeholders), real contact email
  (currently `hello@example.com`), founder name (`[Name]`), and legal entity name for the copyright line.

For production, convert the photos to WebP/AVIF with responsive `srcset`, lazy-load everything below
the fold, and give the videos poster frames. The silent clips need `muted playsinline` to autoplay at all.

## Files
| Path | What it is |
|---|---|
| `design/Contractor Network Landing.dc.html` | **The design.** All markup, styles, copy, and behavior. Source of truth. |
| `design/support.js` | Prototype runtime (template holes, `<sc-if>`, `<sc-for>`). **Do not port.** |
| `design/image-slot.js` | Prototype drag-and-drop image placeholder. **Do not port** — replace every `<image-slot>` with a real image element. |
| `design/uploads/` | Media assets (see Assets). |

Open `design/Contractor Network Landing.dc.html` in a browser from a local static server (not
`file://` — module loading and video need HTTP) to see the design running.

### Reading the prototype
- `<x-dc>…</x-dc>` is the markup; the `<script data-dc-script>` at the bottom is the logic class.
- `{{ name }}` is a value from `renderVals()` — treat as a bound expression.
- `<sc-if value="{{ x }}">` → conditional render. `<sc-for list="{{ xs }}" as="x">` → map.
- `style-hover` / `style-focus` / `style-active` attributes → `:hover` / `:focus` / `:active` rules.
- All styling is inline by design (a constraint of the prototype runtime), **not** a recommendation.
  Move it into whatever the codebase uses — CSS modules, Tailwind, styled-components. The token
  tables above exist so you don't have to reverse-engineer the inline values.

## Suggested build order
1. Shell: tokens, fonts, page wrapper, two-tone background, sticky nav + mobile menu.
2. Static content sections in order: hero, trust bar, services, how, why, team, areas, faq, footer.
3. Estimate form with real validation and submit handling.
4. FAQ accordion, then the scroll rail and nav ink inversion.
5. Timeline player last — it is the highest-risk piece; ship a poster-image fallback first.
6. Overlays (cookie consent, lead modal) with persistence and consent-gated analytics.
7. Accessibility pass: focus trap on the modal, `Esc` to close, `aria-expanded` on accordion and
   hamburger, visible focus rings, alt text, reduced-motion for the video, and a contrast check on
   photo-backed card text.
