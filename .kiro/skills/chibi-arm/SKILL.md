---
name: chibi-arm
description: Model chibi arms as round-cone chains along each arm's centre line on the front panel: shoulder inside the trunk, elbow, wrist under the cuff. Use when arms float beside the body, are too thin or too thick, or do not grow out of the shoulder. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi arm modeller

> Order of work and the default code: `chibi-figure` § 2. There this part lives in `ai/morpho/cloth.py` and the cast module; the code named below is the
> older `ai/parts/`. The measures and checks hold for both.

Code: `ai/parts/arm.py` (`measure`, `margin`); round cones `ai/parts/sdf.py`.

## Method
Per side: rows where the arm leaves the trunk (a run beyond the trunk's width, or a separate run beside it) down to
the sleeve's cuff + 0.03 head (the wrist); centre and half-width smoothed, sampled every 0.06 head; depth centre = the
trunk's. The shoulder joint starts inside the trunk (y pulled in by 0.6 x the radius, z half the shoulder slope down)
so the arm grows out of it. Radius = the sleeve's (measured); the arm itself is inset 0.015 (`build_body.py`).
Upper arm under the vest's strap: the panel shows only the strip outside the strap (0.01-0.03 head), so above the
elbow the radius is at least the upper arm's (`arm.upper_radius`: 75th percentile of the upper half, both arms
averaged), its outer edge kept where the panel has it; the shoulder ball sits 0.25 x radius above the first
point, 0.4 x radius toward the neck, its top meeting the trunk's sloping shoulder (higher, it stood above the
shoulders as two knobs). Both arms' radii are averaged row by row (one sleeve read wider on the panel). A
thin stalk under the shoulder read as a separation between the arm and the body.
Chibi rule: chunky, short; no visible elbow unless the panel shows a bend.

## Checks
front_check.png arm columns grey (red = too wide, blue = missing); 3/4 view: the shoulder is one volume with the trunk.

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
