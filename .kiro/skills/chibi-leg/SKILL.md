---
name: chibi-leg
description: Model chibi legs (and the trousers' shape) as round-cone chains along each leg's centre line on the front panel, hip inside the trunk to the ankle above the shoe. Use when legs are sticks, merge into one block, or stop above the shoes. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi leg modeller

> Order of work and the default code: `chibi-figure` § 2. There this part lives in `ai/morpho/cloth.py` and the cast module; the code named below is the
> older `ai/parts/`. The measures and checks hold for both.

Code: `ai/parts/leg.py` (`measure`, `margin`); rows `ai/parts/figure.py`.

## Method
1. Rows: the crotch (the first row, held 4 rows, where 3+ background pixels with cloth on both sides open within
   ±3 % of the figure's height of the centre line, on the background class: the cut fills holes, so the raw mask never
   opens; near, not on the centre column: a weight shift puts the gap off the head's centre, gen 8 by 12 px, and the
   centre column alone opened 0.14 head too low; the hem's shadow line is one row, hence the 4) to the ankle (the narrowest smoothed leg row in the lowest 30 % above the plinth; the trouser hem).
2. Arms are still read on the full mask down to where the centre column opens (the hands hang beside the thighs
   there); between the crotch and that row the legs are the two runs on each side of the gap (gaps of 2 px), never the
   hands beyond them. Below, leg runs with gaps up to 8 px (shoe stripes split runs otherwise); centre and half-width smoothed; every 0.06 head.
3. Hip joint 0.1 head above the crotch inside the trunk; round section (front width), depth centre = the trunk's.
4. Radius = the trousers' (measured); the leg itself inset 0.015.

Trousers hang straight: the radius is the thigh's (median of the upper half of the rows) tapering 8 % to the hem,
both legs alike (row by row the panel's folds swelled into a balloon above the shoe).

## Checks
front_check.png: the gap between the legs open (blue between them = merged), hems at the ankle row.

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
