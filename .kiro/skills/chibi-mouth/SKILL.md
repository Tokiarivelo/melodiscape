---
name: chibi-mouth
description: Model a chibi mouth: lips as wide as the face panel draws them, the profile's lips forward only across that width, a mouth-line groove. Use when lips are a beak in profile, too wide or skin-coloured, or the mouth has no line. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi mouth modeller

Code: `ai/parts/mouth.py` (`measure`, `relief`).

## Method
1. Measure: the red pixels around the face panel's mouth row: half-width = their 80th percentile distance to the
   centre line; the lip line = the profile's mouth row.
2. Narrow the skull's centre ridge over the lip rows (±0.04, faded out to ±0.07: a hard band edge drew a line across
   the face) to the lips' width (σ = half-width / 1.3): the profile's lip pout comes forward only across the lips.
3. Groove along the lip line: -0.004 x gaussian (σ 0.006 head) x lip width profile.

## Checks
Profile clay against the profile panel (slices.png green line): the dip under the nose and the groove under the lower
lip present; front colour: pink lips on the relief, not on the chin.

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
