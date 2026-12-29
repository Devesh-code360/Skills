# SensBlox Style cast and props: Higgsfield picture -> rigged 3D -> Blender

The example's hero, sister and lantern were made this way (their pictures are in `template/assets/refs/`). Pictures
and 3D models cost Higgsfield credits: first tell the user what you will make and the price, and wait for a yes.
Reuse the example's cast whenever the story allows. The faces are free (drawn in code).

**How to reach Higgsfield.** If the Higgsfield tools are connected in Claude (`generate_image`, `generate_3d`,
`media_upload`, `jobs_wait`…), use them. Otherwise give the user each prompt to run on higgsfield.ai and ask them to
put the downloads into the project (`assets/refs/`, `assets/<name>.glb`).

## 1. The avatar picture (Nano Banana 2.1, 1:1, about 2 credits)
```
A classic blocky R6-style Roblox avatar of <who>, made to be converted into a 3D model. <head: plain white cube
head with no hair / light skin-tone cube head with light-brown blocky hair with two short pigtails> and a simple
drawn face: two black oval eyes with a tiny white highlight, short black eyebrows, a small neutral mouth.
<clothes painted on the blocks: e.g. bright royal-blue puffer jacket with horizontal quilted bands, a dark-navy hood
folded down, a white zipper line>. Block arms in <sleeves> with <white / skin-coloured> block hands. Block legs in
<trousers> with <shoes>. Full body, standing straight in an A-pose with both arms angled down about 45 degrees away
from the body, legs slightly apart, front view, centred, the whole figure in frame. Plain light-grey background,
soft even studio light, no cast shadow, smooth plastic toy look, clean 3D render.
```
Check it: the whole avatar in frame, arms clear of the body, nothing in the hands, the face drawn simply.
Save it as `assets/refs/<name>.jpg`.

## 2. The rigged 3D avatar (Meshy 7 image-to-3D: 44 credits)
```json
{"model": "meshy_v7_image_to_3d", "medias": [{"value": "<the picture's job or media id>", "role": "image_references"}],
 "should_texture": true, "enable_pbr": true, "target_polycount": 20000, "pose_mode": "a-pose", "enable_rigging": true}
```
Send it once with `"get_cost": true` to see the price, then for real (a few minutes). Download the job's
`result_url` (a .glb) to `assets/<name>.glb` (the example's `Character` class loads `assets/<name>.glb`).
- `enable_pbr: true` gives the smooth plastic look (and a normal map, which `Character` switches off on the face).
- What comes back: a mesh + an armature with Mixamo-like bone names (Hips, Spine, Spine01, Spine02, neck, Head,
  LeftShoulder / LeftArm / LeftForeArm / LeftHand, the same for Right, LeftUpLeg / LeftLeg / LeftFoot /
  LeftToeBase…), A-pose **facing −Y**, feet at z = 0, about 1.70 m tall, in centimetres under the armature.
  A stray object named `Icosphere` comes with it; `Character` deletes it.
- A child: make them the same way and scale them to about 0.75 in `Character(..., scale=0.75)`.

## 3. Props (Nano Banana 2.1 picture, then Meshy 7 without a rig)
```
3D game asset: <the object, its materials, its details>. Chunky simplified Roblox-game style prop with realistic
materials. Three-quarter front view, the whole object in frame, centred, plain white background, soft even studio
light, no cast shadow.
```
Then `{"model": "meshy_v7_image_to_3d", "should_texture": true, "enable_pbr": true, "target_polycount": 20000}`
(price with `get_cost` first). A prop comes centred at the origin, about 1.9 m along its longest side: scale it
(the example scales the lantern to about 0.35 m and gives its candle a flame and a light in code).
Only make props that are hard to model: buildings, streets, rooms, doors, furniture, fences, boats, rocks and lamps
are built in code in the example (`town.py`, `interior.py`).

## 4. Faces (free)
1. `node <skill>/scripts/run.mjs face-canvas <project> <project>/assets/<name>.glb --name <name>`
   renders the front of the head flat into `assets/faces/<name>/neutral.png` (the avatar's own drawn face) and
   writes the box it used (x0 x1 z0 z1, metres) to `box.txt`.
2. `node <skill>/scripts/run.mjs face-draw <project>/assets/faces/<name> shock fear doubt determined relief blink`
   draws each expression in code on the plain face. Available: shock, fear, doubt, determined, angry, relief,
   happy, sad, talk, blink, asleep. Look at them next to `neutral.png`; if the features sit too high or low, move
   them (`--eyes 0.5 --mouth 0.84 --brows 0.35 --spread 0.2`, fractions of the picture) and draw again.
3. In `build.py`: `Character('<name>', ['neutral', 'shock', ...], face_rect=<box.txt>, mask_rect=(x0+0.015, x1-0.015,
   z0+0.03, z1-0.02, ymax), ...)`. `face_rect` is the box the pictures cover; `mask_rect` is the part of the head
   whose polygons show the swapped face (a little inside the box, `ymax` = only the front, e.g. −0.11 for the hero).
   The example's own faces were made with a slightly larger hand-picked box: hero (−0.2, 0.2, 1.3, 1.7).

## A typical budget
One new avatar is about 46 credits (picture 2 + rigged model 44). Each prop is a 2-credit picture plus its Meshy
price (`get_cost` shows it). Faces, sets and everything else are free. Add it up and tell the user before generating.
