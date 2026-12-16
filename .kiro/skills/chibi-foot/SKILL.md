---
name: chibi-foot
description: Model chibi feet as shoes standing on the plinth: upper as a rounded box under the trouser hem, a separate sole rim, toe forward, sizes from the shoe rows of the front panel. Use when shoes are flat slabs, float over the base, or are missing. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi foot modeller

Code: `ai/parts/foot.py` (`measure`, `margin`).

## Method
Shoe rows: ankle to soles (the plinth's top: a third of the way down its visible top ellipse). Width = the widest leg
run there; length = 1.45 x width (1.9 made flat slabs); toe forward by 0.2 of the length; the upper goes 0.05 head up
under the trouser hem. Upper: rounded box (radius 0.4 x height) cut by a plane rising from the toe (0.7 of the
height) to the ankle; sole: a slab 0.18 of the height, 4-6 % wider (a rim). The plinth top is 0.008 above the soles:
nothing floats.
Colour: the front panel (dark upper, white stripes) where it faces it; the base colour is the part's first class (a
mix of dark and white gave grey shoes from behind).

## Checks
Side view: shoe profile like a sneaker (higher at the ankle), soles sunk into the plinth; `stl_check.py` clean.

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
Load `chibi-figure` first (rights: a real person's likeness is never committed nor published).
