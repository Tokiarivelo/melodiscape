---
name: chibi-torso
description: Model a chibi torso (trunk) from the full-figure front panel: width per row, depth from the profile's chest or a chibi ratio, sloped shoulders, hips from the legs. Use when a chibi body is a box, has a flat shoulder shelf, sits behind or in front of the head, or is too thin from the side. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi torso modeller

> Order of work and the default code: `chibi-figure` § 2. There this part lives in `ai/morpho/cloth.py` and the cast module; the code named below is the
> older `ai/parts/`. The measures and checks hold for both.

Code: `ai/parts/torso.py` (`prepare`, `margin`); measures `ai/parts/figure.py`.

## Method
1. Width per row: the run holding the centre line (vest/shirt, sleeves excluded) from the collar to the hem; under
   the hem, the outer edges of the legs (hips); smoothed (σ 0.04 head).
2. Depth per row from the profile panel where it shows the chest under the collar (`build_body --face --profile`:
   `f.trunk["profile"]`, front and back apart, an asymmetric section, blended into the ratio over 0.05 head; gen 8,
   z -0.14 to -0.30). Above the collar's points the photo's front is the collar: pulling the chest back to it opened
   a wide V of neck. One ratio put the upper chest 0.05 head in front of the photo and the belly behind it.
   Elsewhere, depth = `depth` x width (0.72 default; `build_body.py --face --profile` measures the chest on the head sheet's
   profile panel: centre and depth/width, gen 8: centre 0.059, 0.75) and centre `xc`.
3. Slices: superellipse n 2.4 (a soft box). Top 0.03 above the collar row, shoulders a quarter circle over 0.13 head
   down from the neck's half-width 0.13; bottom closed under the crotch over 0.08.
4. Above the armpit (0.34 head under the collar) the width is capped by the chest's (median 0.34-0.46 under the
   collar): there the run is the vest's straps over the tops of the arms, and taken as the trunk it stood as a flat
   slab over the shoulders, the arms hanging under it. The arm makes the shoulder's outer round (`chibi-arm`).
5. The measured width is the garment's outer surface: the trunk (skin) is inset 0.015 and the vest/shirt is the
   clothes part (`chibi-clothes`).

## Checks
`OUT/front_check.png` (model vs panel silhouette, grey/red/blue, landmark rows in green); side render: chest under the
chin like the profile panel.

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
