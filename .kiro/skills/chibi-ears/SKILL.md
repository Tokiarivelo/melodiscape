---
name: chibi-ears
description: Model chibi ears from the profile panel's ear outline, standing off the head to the face panel's ear width, with a concha hollow. Use when ears are buried, flat plates, too high, or missing from the front view. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi ear modeller

> Order of work and the default code: `chibi-figure` § 2. There this part lives in `ai/morpho/head.py` (`ear`, `EAR_*`); the code named below is the
> older `ai/parts/`. The measures and checks hold for both.

Code: `ai/parts/ears.py` (`margin`); measures in `ai/parts/sheet.py` (profile ear blob `g.ear_m`, signed distance
`g.ear_sd`, front/back columns, face-panel ear width `g.ear_out`).

## Colour

- The panels' class maps are sampled soft (`volume._wanted_at`, blurred 1.5 px): a binary pixel test drew jagged dark
  outlines along the ear's folds.
- The ear's back (facing the head or behind) takes the ear's own plain skin (`volume.ear_backs`): the profile paints
  through the ear and put the front's folds on its back.
- Neck and nape (skull, `build_head.py`): one skin all round, the throat's own colour (face panel, de-lit), faded in
  over 0.05 head under the jaw line and from the hair's back edge; the back and profile panels painted the nape
  greyer than the throat, a band like cement from the hair down the neck.

## Method
1. Outline = the ear's skin blob on the profile (skin behind the cheek, in the ear rows), **rounded by its moment
   ellipse x 1.08**: the blob's front edge is the straight line where the detection stopped on the cheek, and kept as
   it is it stood as a vertical wall in front of the ear (gen 8: "the ears are not right").
2. Root: the front 30-40 % joined to the head (inner face 0.03 inside the head's side); the front quarter thins to a
   quarter of the thickness so the tragus side blends into the cheek.
3. Back edge standing out to `flare` x the face panel's ear width (lift ∝ u^1.3); the lobe's lift fades over the
   ear's lowest quarter (a lobe standing off reads as a fin from the front).
3b. The back of the ear (the side facing the head) is a convex cup (+0.012 at its middle) bridged to the head over
   its middle (lift x smoothstep((u - 0.45) / 0.5)^1.5), free only near the back rim; the root sits on the head's own
   width (`g.Wsk` under the side hair's edge). A flat inner face at the full lift read as a plate on edge from behind.
4. Relief on the outer face: helix rim +0.016 along the outline, antihelix ridge +0.007 inside it, concha bowl -0.024
   in the middle; never thinner than 0.01. Mirrored on both sides.
5. Colour: the panels' **skin only** (`volume.project(want=FA.SKIN)`), the skin tone where no panel shows skin there:
   the hair at the ear's edge painted dark specks on it.
Options: `build_head.py --ear-flare` (1.0 = the face panel's width; 0.65 when they stand out too far from the back).

## Checks
- `head.json` → `checks`: `ear_profile_iou` (model ear seen from the side vs the profile blob, ≥ 0.95),
  `ear_front_half_width` vs `panel_ear_half_width` (± 0.02), `ear_top_z` / `ear_bottom_z` vs the face panel's rows.
  Gen 8: IoU 0.997, width 0.395 / 0.384, top 0.375 / 0.396, bottom 0.170 / 0.209: the two panels disagree by 0.02-0.04
  on the ear's height; the profile wins (it draws the ear's shape and paints it).
- Clay renders of the ears alone (front, side, 3/4) and on the head: an ear shape (rim, bowl), no wall in front, no
  fin at the lobe; front view: both ears visible.

## Frame and contract (every part skill)

Head units: hair top to chin = 1; chin at z = 0, z up (the body is negative), face along +X, the figure's left +Y.
Every part is a **margin field** on horizontal slices (> 0 inside, in head units): parts combine by max (union),
`sdf.smooth_union` (a fillet), min (intersection) and offsets (inset, relief), and each part is meshed and coloured on
its own (`ai/parts/volume.py`: anti-aliased occupancy, marching cubes, outward winding, Taubin). One part = one closed
mesh = one PLY in `OUT/parts/`. Measures come from the grid sheet (`ai/parts/sheet.py`, head panels) and the full
figure front panel (`ai/parts/figure.py`); nothing is guessed when a panel shows it, and a guessed value (a depth with
no profile) is named as such in the delivery.
Orchestrators: `ai/build_head.py` (skull, hair, ears, eyes, mouth, collar) and `ai/build_body.py` (torso, arms,
hands, fingers, legs, feet, clothes, plinth; `--head` merges the head). Export: `ai/export_parts.py` (GLB, STL mm,
blend); printable check: `ai/stl_check.py` (0 non-manifold, 0 boundary). Tests: `tests/test_parts.py`.
Load `chibi-figure` first (rights: a real person's likeness is not committed to git).
