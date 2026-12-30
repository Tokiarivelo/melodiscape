---
id: gen18-nofy
name: Nofy, the other world
date: 2026-12-30
kind: third-party look (an advertisement's model); body, clothes, powers, moves and place original; not MIT
input: one advertisement picture, a head in profile, not kept
module: cast/gen18.py
moves: 12
outline: 0.895
triposr: 0.871 / 19.9
colour: 20.7
start_from_it_when: a photograph of a face, a profile only, a striking likeness, a straight bob, a headset or band with edges of light, eye make-up, pearl cloth, or powers of illusion
---

## Asked
"Make me a chibi with this person, her power will be like illusions, as if one entered a VR; make her as beautiful as the person, the likeness must strike as the original. Update the skills and rules to have this likeness."

## Do it again
How a likeness is made: `RESEMBLANCE.md`. The whole way: `RECIPE.md`. Drawing: `references/gen18-nofy/src/sketch.py`, `ai/refine.py` with `jobs.json`, `face.py` (measures on the profile), `repaint.py` (puts them on the drawing).
Model, from `ai/` (4 minutes): `$PY -m morpho.parallel gen18 OUT.blend --at_once 4 --split "head,eye,lash,crease,brow,mouth|hat|hair!hair_r,hair_l,hair_in|hair_r|hair_l|hair_in|top|bottom,shoes,hand,plinth"`, then `--again 2,3,4` for the hair alone.
Beside the photograph: `$PY -m morpho.photoangle OUT.blend likeness.png --photo CROP.png --az -72 --el 2 --roll -13 --more=-38,4,0/0,4,0`.
From `chibi-animate/`: `motion.lighten full.glb light.glb --ratio 0.04 --least 3600 --keep head=0.12,eye_l=0.3,eye_r=0.3`, `dream.freeze` for her two copies, `motion.build nofy`. Illusions: `motion/dream.py` (skill `chibi-animate` § 5h3).

Place (`chibi-decor/sets.py`): nofy: a pale plain of salt, a mountain that touches the one it dreams of, doors that stand alone and open on another hour.

## What worked
- **The profile measured, turned back by the head's lean, its shares kept as they are**, only the eyes enlarged (2.1 times): class `Profiled`.
- **The photograph's own camera as ruler**, from the first round: it found the bands too thin, the crown too flat, and last of all the hair that hid the cheek.
- Eight small lists instead of two: a lock corrected in ten to twenty seconds.
- One pose of the figure kept as 2 700 points: ghosts, copies and a hologram for 47 KB each.
- Her own colours on a warm set of orange, red and petrol: she stands out without any lamp.

## What failed, and what fixed it
- The image model gave her the face of nobody, a second band and white gloves: repainted by script.
- **Everything passed and she was still not her**: the side hair started 55 degrees from the front and hid half of the profile. From 64 degrees, 34 units closer to the cheek, aslant to the jaw, as on the photograph.
- Fringe that stopped at 46 degrees: a dark gap above the band once the sides moved. Locks at 54, 62 and 70 degrees that end under the band.
- A thorn of skin under the jaw: `smooth_skin` returned early for a block of the mesh without a face, so the cut under the jaw was missing there. One function for all blocks (`jaw`).
- A nose a little short, a long upper lip: eyes and lips are laid along the drawing's sight (9 degrees from above) and land 6 units lower at that depth, the sculpted profile did not. `LOWER`; found by a test that compares the skin with the shares.
- A dark slit down the back of the hair: a wider step between locks dropped the last one (`arange` ends before its limit). A test asks for a lock past 174 degrees on each side.
- Hair noise read in space: a leopard. Along the hair: strands.
- A shut eye of bare skin on made-up eyes: `FACE["lids"]`.
- Ghosts and blows burnt white: weaker layers, no inner hair, impacts under 0.5.
- The sleeves rose with the arms (`web` 0.09): `SEW = dict(top_cloth={})`, 0.000 after.
- The plain of salt looked like mud under a low sun: pale cold salt.

## Numbers to reuse
- Shares of her profile (down from the eye's line to under the chin; out from the root of the upper lip): in `cast/gen18-face.json`, `shares`.
- Lip and brow lines 0.6 of a unit; almond eye 125 by 60 in the head's picture; iris 37 by 38 with a crescent of light.
- The light headset on somebody's eyes: 0.87 high, half width 0.225.

## Left
- Guessed: the front view, the other side, the back, the body, the clothes. One profile cannot say more; a second photograph from the front would.
- Not in the arena page nor in the song cast: a real person's look, and the page is full. No print file. Never judged on a real phone.
