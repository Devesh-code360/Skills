# build.withJad — landing page

## What to send people
`build-withjad-landing.html` — one self-contained file. Double-click it; everything
(images, fonts, the popsicle frame sequence, all the scroll animation code) is inlined,
no internet or server needed.

## What's inside `source/`
The editable version, if a developer needs it:

- `Watermelon Landing.dc.html` — the page itself (hero + craft sections, nav, cards,
  letter-by-letter headline exit, video crossfade logic).
- `popsicle-spin.js` — `<popsicle-spin>` element. Pins the ice cream in the viewport and
  steps through its frames as you scroll; `stop-before="#craft-cards"` is what makes it
  park above the cards after exactly one full 360°.
- `popsicle-frames.js` — the 52 popsicle frames (base64 webp).
- `support.js` — runtime for the page format.
- `assets/hero-sky.png` — hero background.
- `assets/craft-meadow.png` — bottom section background.
- `assets/cloud-seam.png` — the cloud that hides the seam between the two photos.

Open `source/Watermelon Landing.dc.html` in a browser with all these files kept in the
same folder structure.

## Notes
- Background videos are optional: paste MP4 URLs into the page's hero/craft video fields
  and the videos take over from the photos, with a JS crossfade and manual loop.
- Fonts load from Google Fonts (Baloo 2, Barlow, Instrument Serif) in the source version;
  the standalone file has them embedded.
