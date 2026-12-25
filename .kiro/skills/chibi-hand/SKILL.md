---
name: chibi-hand
description: Model chibi hands from the hand's skin blob on the front panel: palm superellipsoid and five chunky fingers (chibi-fingers), hanging beside the thigh palm inward. Use when hands are claws, mittens, missing, too small or too long. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi hand modeller

> Order of work and the default code: `chibi-figure` § 2. There this part lives in `ai/morpho/hand.py`; the code named below is the
> older `ai/parts/`. The measures and checks hold for both.

Code: `ai/parts/hand.py` (`measure`, `margin`), fingers `ai/parts/fingers.py` (skill `chibi-fingers`).

## Method
1. Measure (per side): rows below the sleeve's cuff to the arm's lowest row: centre y, half-width (80th percentile),
   length (wrist to fingertips).
2. Palm: superellipsoid (n 2.6) over the upper 55 %: 1.25 x half-width front to back, 0.75 across (the hand hangs
   palm toward the body: from the front its width is the hand's side).
3. Four fingers from the palm's lower edge, spread front to back (axes 0.62 x half-width apart), lengths 0.85 / 1 /
   0.95 / 0.8 of 0.85 x the rest of the hand, radius 0.24 x half-width x 1.25, curled `--curl` 35° toward the body;
   thumb from the palm's front edge, lower, 0.55 x finger length, thicker, pointing down and forward. Fingers join
   the palm by a smooth union 0.006 (0.012 filled the gaps).
3b. Wrist: a round cone from 0.045 head inside the cuff into the palm (0.85 x half-width; 0.62 left a step under
   the cuff): the arm under the
   sleeve is inset and thin, and the hand hung from it by a neck, a separation under the cuff.
3c. Meshed on its own grid, 3x finer than the figure's (`hand.box`, `volume.Grid(hi=...)`): on the figure's grid a
   finger is 2 voxels thick and the mesher's blur fused the fingers into a mitten.
4. Colour: skin (the panel where it faces the camera and is skin).

## Checks
Close-up of the hand (front and side): fingers read as fingers on the front side; nothing thinner than ~0.02 head
(0.9 mm at 120 mm) or it will not print.

## Pitfalls seen (gen 8)
Finger radius 0.22 x half-width read as claws; 0.3 reads as a chibi hand, but only with the fingers apart: at
0.375 x half-width (0.3 x 1.25) against 0.5 between axes they overlapped into a mitten. Now 0.3 x half-width
(0.24 x 1.25) against 0.62.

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
