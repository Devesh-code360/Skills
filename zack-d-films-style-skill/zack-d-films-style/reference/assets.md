# Zack D. Films Style cast and props: Higgsfield picture -> 3D -> Blender

The example's diver, deckhand, whale and boat were made this way (their pictures are in `template/assets/refs/`).
Pictures and 3D models cost Higgsfield credits: first tell the user what you will make and the price, and wait for
a yes. Reuse the example's cast whenever the story allows.

**How to reach Higgsfield.** If the Higgsfield tools are connected in Claude (`generate_image`, `generate_3d`,
`media_upload`, `jobs_wait`…), use them. Otherwise give the user each prompt to run on higgsfield.ai and ask them to
put the downloads into the project (`assets/refs/`, `assets/<name>.glb`).

## 1. A person (Nano Banana 2.1 picture 1:1, about 2 credits)
```
A stylized-realistic 3D game character of <who: job, age, build>, made to be converted into a 3D model. Modern
cinematic game-engine look (like an Unreal Engine 5 cutscene character): realistic skin and materials with
slightly stylized proportions, not a photo, not a cartoon. <hair, face, expression>. <clothes and gear, top to
bottom; anything on the face pushed up so the face is visible>. Full body, standing straight in an A-pose with
both arms angled down about 45 degrees away from the body, empty open hands, legs slightly apart, front view,
centred, the whole figure in frame. Plain light-grey background, soft even studio light, no cast shadow, clean 3D render.
```
Leave out what must come off or move (fins, a mask over the eyes, a regulator): build those in code and parent them
to bones, so they can be put on and taken off. Save the picture as `assets/refs/<name>.jpg`.

## 2. The rigged person (Meshy 7 image-to-3D: 44 credits)
```json
{"model": "meshy_v7_image_to_3d", "medias": [{"value": "<the picture's job or media id>", "role": "image_references"}],
 "should_texture": true, "enable_pbr": true, "target_polycount": 20000, "pose_mode": "a-pose", "enable_rigging": true}
```
Send it once with `"get_cost": true` to see the price, then for real (a few minutes). Download the job's
`result_url` (a .glb) to `assets/<name>.glb`.
- What comes back: a mesh + an armature with Mixamo-like bone names (Hips, Spine, Spine01, Spine02, neck, Head,
  LeftShoulder / LeftArm / LeftForeArm / LeftHand, the same for Right, LeftUpLeg / LeftLeg / LeftFoot /
  LeftToeBase…), A-pose **facing −Y**, feet at z = 0, about 1.70 m tall. Delete the stray `Icosphere`.
- **The face is part of the texture and realistic: don't paint over it.** Show emotion with the body, the camera
  and the light. Close-ups go to eyes behind a mask, hands, breath and bubbles.

## 3. Animals, vehicles, big objects (Nano Banana 2.1 picture, then Meshy 7 without a rig)
```
A stylized-realistic 3D game asset of <the thing, in the pose / state the story needs most>, made to be converted
into a 3D model. <shape, colours, markings, details>. <view: side at a three-quarter front angle / three-quarter
side view from slightly above>, the whole <thing> in frame. Modern cinematic game-engine look, realistic materials,
not a photo, not a cartoon. Plain light-grey background, soft even studio light, no <water / ground>, no cast
shadow, clean 3D render.
```
Then `{"model": "meshy_v7_image_to_3d", "should_texture": true, "enable_pbr": true, "target_polycount": 25000}` for a
big creature (20000 for a vehicle); price with `get_cost` first. It comes centred at the origin, about 1.9 m along
its longest side: scale it to the real size (the example: the whale to 14 m, the boat to 10 m, floated at its
painted waterline). It is not rigged: move parts by separating them in code (the example opens and closes the
whale's lower jaw), or cut to close-ups and the inside.

## 4. Built in code, not generated
Environments (sea floor, sand, rocks, kelp, the surface and spray, sky), light shafts, fish schools, bubbles, snow
(Geometry Nodes in `sets.py`), the inside of a mouth, cross-sections, the x-ray material, the ruler and its label
(`lib.text_obj` with the Montserrat font in `assets/fonts/`), small props (a dive light, a mask, fins). This keeps
the credits for the 2–4 things that must look real.

## A typical budget
A new person is about 46 credits (picture 2 + rigged model 44); a creature or vehicle is a 2-credit picture plus its
Meshy price (`get_cost` shows it). Add it up and tell the user before generating.
