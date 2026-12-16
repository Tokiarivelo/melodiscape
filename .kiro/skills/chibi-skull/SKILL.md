---
name: chibi-skull
description: Model the bare skull of a chibi head (cranium, face, jaw, neck) on the grid sheet, imagined under the hair, before any hair is laid on it. Use when a chibi head looks like a helmet, has a ledge at the hairline or brow, a pointed or egg-shaped crown, a jowl box or chin flange, or when hair must become a separate part. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi skull modeller

Code: `ai/parts/skull.py` (outer head surface, neck), `ai/parts/hair.py` (`cranium`, `split`: the skull under the hair).

## Method
1. **Outer head** (`skull.outer`): per profile row a superellipse (n 2.4) of half-width `g.W` (face panel, ears
   bridged by the cheek line, jaw from the face skin below the ear) and depth from the profile (back `g.fb`, smooth
   front `g.plane`); the centre moves from the ear (cranium) forward over the lower face; the nose, lips and chin
   come back as a ridge on the centre line (`g.ridge`, width `g.ridge_sig`, narrowed to the lips by `chibi-mouth`);
   the jaw's underside cuts from the jaw angle to the throat; the back of the head is kept down to the nape.
2. **Neck** (`skull.neck`): an elliptic cylinder from the throat to the nape skin, half-width `g.neck_w`; it ends
   0.02 head above the collar's bottom (two caps on one plane weld into non-manifold edges).
3. **Cranium imagined under the hair** (`hair.cranium`): a superellipsoid (n 2.3): front = the face's front at the
   brow, back = the hair's back minus its thickness, half-width = the widest head row above the brow minus the side
   hair thickness, top = hair top minus the front thickness, centre height = the brow.
4. **Skull** = smooth max (k 0.06) of the cranium and the outer surface below the **skin line** (brow in front, ear
   top on the sides, nape behind; slope 0.25), clipped 0.004 inside the outer surface and the hair thickness inside
   where hair covers it.
5. Colour: the panels projected (front x2 weight, sides, back, facing^6); the scalp deep under the hair (0.05 above
   the hair's edge) takes the skin's median tone.

## Checks
Render the skull alone (`OUT/parts/skull.ply`), clay and colour, front / side / 3-4 / back: a smooth dome, no step at
the brow or the temples, no flaps beside the ears, the face unchanged from the outer head.

## Pitfalls seen (gen 8)
- Skull = outer minus a thickness keeps the fringe's ledge and the curls' bumps: the cranium must be its own shape.
- Cranium as wide as the cheek: egg-shaped, narrower than the face. Use the widest head row minus the hair.
- Trusting the outer surface down to the face panel's hairline: the profile's fringe overhangs the forehead the face
  panel shows bare, so a ledge at the brow. Trust it only below the brow in front.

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
