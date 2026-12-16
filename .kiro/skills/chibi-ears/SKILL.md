---
name: chibi-ears
description: Model chibi ears from the profile panel's ear outline, standing off the head to the face panel's ear width, with a concha hollow. Use when ears are buried, flat plates, too high, or missing from the front view. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi ear modeller

Code: `ai/parts/ears.py` (`margin`); measures in `ai/parts/sheet.py` (profile ear blob `g.ear_m`, signed distance
`g.ear_sd`, front/back columns, face-panel ear width `g.ear_out`).

## Method
Outline = the ear's skin blob on the profile (skin behind the cheek, in the ear rows). Root on the head's side (the
bridged width - 0.03), back edge standing out to `flare` x the face panel's ear width, outer face hollowed (concha,
0.022) away from the rim, the front third filled to the head (tragus, root). Mirrored on both sides.
Options: `build_head.py --ear-flare` (1.0 = the face panel's width; 0.65 when they stand out too far from the back).

## Checks
Front view: both ears visible at the panel's rows (ear top / bottom); back view: ears not plates; side: the outline
over the panel's.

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
