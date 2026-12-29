# Zelva Style cast and props: Higgsfield picture -> rigged 3D -> Blender

The example's cast was made this way (its pictures are in `template/assets/refs/`). Every step costs Higgsfield
credits, so first tell the user the list of things to make and the price, and wait for a yes. Reuse the example's
desk, console and officer whenever the story allows.

**How to reach Higgsfield.** If the Higgsfield tools are connected in Claude (`generate_image`, `generate_3d`,
`media_upload`, `jobs_wait`…), use them. Otherwise give the user each prompt below to run on higgsfield.ai, and ask
them to put the downloads into the project (`assets/refs/`, `assets/glb/`, `assets/faces/<name>/`).
A local picture goes in with `media_upload` -> PUT the file to the upload URL -> `media_confirm`; a finished job's
id can be passed straight in as a reference.

## 1. The character picture (Nano Banana 2.1, 2:3, about 2 credits)
One full-body front view in an A-pose on a plain background: image-to-3D needs exactly this.
```
Full-body character model sheet, FRONT VIEW, of one <who: age, job, era> standing straight in a relaxed A-pose
(arms held a little away from the body, palms facing the thighs, feet shoulder-width apart), facing the camera
straight on, the whole body from the top of the head to the shoes visible with a margin, centered, on a plain
flat light grey background. <face: hair, face shape, eyes, brows, nose, mouth, flushed pink-red cheeks, nose tip
and ears>. Wearing <clothes, top to bottom>. STYLE: clean modern 2D TV-animation look like a prestige animated
short, simplified bold shapes, thick uniform dark outlines, large flat colour fills, pink-red skin, realistic adult
proportions with an exaggerated expressive face, NO cross-hatching, NO fine texture lines. Flat even lighting,
no cast shadows, no dramatic light, no props, no text, no logo.
```
Check it before going on: the whole body in frame, arms clear of the body, nothing in the hands, flat light.
Save it as `assets/refs/<name>.jpg`.

## 2. The rigged 3D character (Meshy 7 image-to-3D: 44 credits)
```json
{"model": "meshy_v7_image_to_3d", "medias": [{"value": "<the picture's job or media id>", "role": "image_references"}],
 "should_texture": true, "enable_pbr": false, "target_polycount": 30000, "topology": "triangle",
 "pose_mode": "a-pose", "enable_rigging": true, "rigging_height_meters": 1.76, "symmetry_mode": "auto"}
```
Send it once with `"get_cost": true` to see the price, then for real. It takes a few minutes. Download the job's
`result_url` (a .glb) to `assets/glb/<name>.glb`.
- `enable_pbr: false` keeps the flat painted colours (the toon shader wants a plain colour texture).
- What comes back: one mesh + an armature with Mixamo-like bone names (Hips, Spine, Spine01, Spine02, neck, Head,
  LeftShoulder / LeftArm / LeftForeArm / LeftHand, the same for Right, LeftUpLeg / LeftLeg / LeftFoot…), standing in
  an A-pose **facing −Y**, feet at z = 0, as tall as `rigging_height_meters`. The face is painted in the texture.
- Delete the stray object named `Icosphere` that comes with it (the example does).
- The example straightens each limb bone to point at its child (better rotations) and sets rotation mode XYZ.

## 3. Props (Nano Banana 2.1 picture, then Meshy 7 without a rig)
```
A single isolated object on a plain flat light grey background: <the object, materials, what is on it>,
three-quarter view from the front left, the whole object visible with margin. STYLE: clean modern 2D TV-animation
look, simplified bold shapes, thick uniform dark outlines, large flat colour fills, NO hatching, NO texture lines.
Flat even lighting, no cast shadows, no people, no text.
```
Then `{"model": "meshy_v7_image_to_3d", "should_texture": true, "enable_pbr": false, "target_polycount": 20000,
"topology": "triangle"}` (price with `get_cost` first). Props come centred at the origin, about 1.9 m along their
longest side: scale them to their real size.

## 4. Flat pictures used as textures (Nano Banana 2.1, about 2 credits)
Screens, maps, posters, a view through a window. Same STYLE line, "filling the whole frame straight on", and
"no readable text, no letters, no numbers" (the model's lettering is rarely right; add text in code if needed).
The example's war-room map: `template/assets/img/map.png`; the missile arcs are drawn on it in code.

## 5. Drawn expressions (Seedream 5.5 edits, 1:1)
1. `node <skill>/scripts/run.mjs face-canvas <project> assets/glb/<name>.glb --name <name>`
   renders the front of the head flat into `assets/faces/<name>/neutral.png` and writes the box it used
   (x0 x1 z0 z1 in metres) to `box.txt`. Give `--box` to choose the box yourself.
2. Upload `neutral.png` and edit it once per expression with `seedream_5_5` (1:1). The prompt always ends with
   the same "keep" sentence so the edit lines up:
   - **shock:** `Edit only his facial expression to sudden SHOCK: eyes opened very wide and round with white showing all around small pupils, upper eyelids lifted, eyebrows raised high and arched, a few forehead lines, mouth dropped open in a dark oval with the top teeth showing.`
   - **fear:** `Edit only his facial expression to tense FEAR and urgency: eyebrows pulled together and tilted up in the middle with deep worry lines between them, eyes wide and alert, lower lids tense, mouth tight and slightly open showing clenched teeth, one small drop of sweat on the temple.`
   - **doubt:** `Edit only his facial expression to quiet SUSPICION and doubt, a man thinking hard: eyes narrowed and looking slightly to the side, one eyebrow lowered and the other a little raised, a small vertical crease between the brows, lips pressed together in a firm flat line.`
   - **talk:** `Edit only his facial expression to calm determined SPEAKING: eyes narrowed and serious, eyebrows lowered and firm, mouth half open in the middle of saying a word, a dark open mouth shape showing the top teeth.`
   - **relief:** `Edit only his facial expression to deep RELIEF: both eyes gently closed drawn as soft curved lines, eyebrows relaxed and lifted in the middle, a tired small smile, lips slightly parted as he breathes out.`
   - **blink:** `Edit only his eyes: both eyes fully CLOSED in a blink, eyelids down, each closed eye drawn as a single curved dark line with short lashes, no eyeball visible.`
   - then always: `Keep EVERYTHING else exactly identical: the same flat 2D cartoon drawing style, same thick dark outlines, same flat pink skin colour and red blush on cheeks and nose, same hair, ears, head shape, nose, collar and grey background, same position, size and framing of the head. Do not move, rotate, zoom or resize anything.`
3. Save each download as `assets/faces/<name>/<expression>_raw.png`, then
   `node <skill>/scripts/run.mjs face-align <project>/assets/faces/<name> shock fear doubt talk relief blink`.
   It shifts each edit back onto the canvas, matches the skin colour and keeps only the eyes-to-mouth oval, so the
   edges match the model's own texture. Look at the results side by side before using them.
4. In `build.py` set `BOX` to the numbers in `box.txt` and load the faces from `assets/faces/<name>/`.
   (The example's own faces sit directly in `assets/faces/` with `BOX = (-0.16, 0.16, 1.40, 1.72)`.)

## A typical budget
One new character is about 46 credits (picture 2 + rigged model 44). Each prop is a 2-credit picture plus its
Meshy price, and each expression is one Seedream edit: Higgsfield shows every price before it runs (`get_cost`),
so add them up and tell the user the total first. Reusing the example's cast costs nothing.
