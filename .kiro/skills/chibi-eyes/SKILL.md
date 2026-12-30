---
name: chibi-eyes
description: Model chibi eyes: measure both eyes on the face panel and give them a socket and an eyeball dome as relief on the skull, under the projected photo. Use when eyes look painted on a flat face, are misplaced, or the brow has no depth. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi eye modeller

> Order of work and the default code: `chibi-figure` § 2. There this part lives in `ai/morpho/head.py` (`EYE`, `LID`), `ai/morpho/paint.py`; the code named below is the
> older `ai/parts/`. The measures and checks hold for both.

Code: `ai/parts/eyes.py` (`measure`, `relief`).

## Method
1. Measure: per side, the largest dark blob (L < 30) beside the centre line within ±0.06 head of the face panel's
   eye row: centre (y, share mapped to profile rows) and half sizes.
2. Relief on the outer head before the hair split: socket = -0.010 x gaussian at 1.6 x the eye, eyeball mound =
   +0.008 x (1 - r²)^1.5 over the eye's ellipse (a sqrt dome's vertical edge read as a raised disc in clay); front
   half only (X ahead of the slice centre).
3. Iris, lids, highlights: the projected face panel (`volume.project`). The profile panel's own eye is erased first
   (`volume.erase_profile_eye`: white and iris near the face front at the eye row, dilated 7 px, Laplace-filled from
   its border, coarse to fine, background excluded, plus the grain of the skin below it, edge feathered; a Gaussian
   fill showed as a light band across the cheek in profile): drawn further back than the face panel's, it landed beside the real eye as a pale wedge
   toward the ear (owner: "a diagonal line from the eye corner to the ear"). Weight tricks around the eye ellipse
   failed: they drew the zone's outline on the temple or let the face panel's temple hair in.

## Checks
Close-up clay (`render_head.py --face --clay`): two shallow domes under a brow, no holes; colour close-up: the painted
eyes on the domes (a 0.01 offset reads as a lazy eye).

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
A person must be recognised? `chibi-figure/RESEMBLANCE.md` first (owner, 2026-12-30): almond lids, the part of the iris they cover, one lash line with a wing, the photograph's own light in the iris, make-up in two tones, also on the closed lid.
