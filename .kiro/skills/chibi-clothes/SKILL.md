---
name: chibi-clothes
description: Model chibi clothes as separate garment shells over the body parts: vest or shirt body with armholes and V neck, sleeves with rolled cuffs, trousers with the seat, shirt collar. Use when clothes are painted on the body, a collar fuses with the neck or cheek, or a garment must be a separate print/animation part. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi clothes modeller

Code: `ai/parts/clothes.py` (`vest`, `sleeves`, `trousers`); the shirt collar is the head build's `collar.py` part
(its own skill section here: width from the face panel's cloth, depth from the profile's, open in a V in front of the
neck above the collar's front row).

## Method
- The front panel shows the garments, so measured widths are their outer surface (t = 0) and the body parts under
  them are inset 0.015 head.
- Vest: the trunk from the shoulders to the hem, armholes = minus the arm chain + 0.01, V neck 0.2 head deep in front.
- Sleeves: the arm chain from the shoulder to the cuff, cuff rolled (+0.008 over 0.04 head).
- Trousers: each leg to the ankle plus the seat (the trunk under the hem, smooth union 0.03).
- Colours by class (vest: red and cream knit pattern from the panel; sleeves: olive; trousers: dark), the part's
  median colour where the panel does not see it (back).

- The trunk shows only in the vest's V neck: it is painted as the shirt (as skin it read as a bare chest).
- Shirt collar around the neck (`collar.py`), no further than 0.12 head round the neck and 0.12 under the collar's
  front row: at the face panel's cloth width (shoulders with the arms) and cut flat at the head grid's bottom it was a
  slab across the shoulders over the body's vest (a line across the chest, an oval on the back).
  It hugs the neck's ellipse 0.006 head away, and opens in front in a V
  that widens over 0.08 head from the collar's front row up. A straight slot as wide as the neck + 0.015 left dark
  vertical gaps beside the neck from the front.

## Checks
Clay views: garments read as separate volumes (hem, cuffs, collar), no garment poking through another; the STL has 0
non-manifold edges (two parts must never share a cap plane: end one 0.02 inside the other).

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
