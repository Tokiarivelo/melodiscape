---
name: chibi-hair
description: Model chibi hair as its own part laid on the bald skull: hairline all around, thickness by azimuth, thinning edge, colour from the panels. Use for any chibi or figurine hair (curls, fringe, short or long), a hair shelf on the forehead, bald patches at the back, a hair cap that reads as a helmet. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi hair modeller

> Order of work and the default code: `chibi-figure` § 2. There this part lives in `ai/morpho/hair.py`; the code named below is the
> older `ai/parts/`. The measures and checks hold for both.

Code: `ai/parts/hair.py` (`measure`, `line`, `cover`, `thickness`, `split`). Built after `chibi-skull`.

## Measures (`hair.measure(g)`)
- Hairline share by azimuth: front = the face panel's hairline (mapped to profile rows), sides = ear top - 0.01,
  back = the profile's nape row. Temple recession: halfway between front and side at 30°.
- Thickness: sides = temple hair half-width minus the cheek line (face panel), front = fringe front minus the
  forehead 0.08 lower (profile), each clipped to 0.03-0.10 head; back = sides.

## Method
1. Hair = what the outer head surface holds beyond the skull, above the hair's edge (front: the hairline, not the
   brow; the fringe overhang below it is dropped), only where it is thicker than 0.012 (a thinner shell meshes as a
   ragged fringe; the photo paints the skull there).
2. The hair thins to 0.012 at its edge and reaches its full thickness 0.08 head above it: no shelf.
3. Colour: the panels projected on the hair mesh (front x2, sides, back).
4. Curls are sculpted (`hair.curls`): one curl per cell of a jittered lattice (`CURL_CELL` 0.078 head, fixed seed),
   each a **round dome of 0.6 cell radius** over its seed with a ring groove wound round its centre (a ring curl seen
   end on), height `CURL_AMP` 0.026 (the reference's curls stand 0.02-0.03 proud), mean about 0, added to the outer
   surface of the **hair itself** (|hair margin| < 0.045, scaled by the local thickness / 0.05, at least 0.3: on the
   outer head only, the thin side hair in front of the ear stayed smooth and met the curls at a step), faded out over
   0.025 head above the hairline in front (over 0.06 the fringe's edge was a smooth headband), 0.015 on the sides.
   Where the hair is thin (< 0.045) only the curls' domes are kept, not their dips (they punched holes to the skull).
   The side hair starts 0.018 thick at its edge (0.008 is thinner than a voxel: not meshed, the skull painted dark
   stood smooth in front of the ear under a ledge) and ramps over 0.11 head (0.08 in front and behind). Gen 8 tries: 0.014 with a
   Worley crease = a smooth helmet whose outline never broke; domes falling to the Voronoi edge = cobblestones. The
   grooves and creases are darkened (x0.62) in the colour: the photo's curls do not line up with the sculpted ones.

## Checks
Clay front: no horizontal step at the forehead; back: hair down to the nape, no bald band; side: the hair's edge
follows over the ear and down behind it.

## Hairline all around (`ai/parts/hairline.py`, skill `chibi-hairline`)
The hairline is measured, not drawn by azimuth knots: in front the face panel's hairline column by column, on the
sides the profile panel's own hair mask (signed distance), behind the nape; `hair.line(..., s=s)` blends them by
azimuth. The head's temples are narrowed in front of the side hair (`hairline.temples`). Load `chibi-hairline`.
The hair's edge thins to nothing: the skull dips under the hair (t_min 0.022) only 0.06 above the hairline, and a
hair shell thinner than 0.008 is dropped (0.012 left a cliff round the face).

## Pitfalls seen (gen 8)
- A hair cut at a flat skin line made a cap brim; a V at the centre came from interpolating the front line to 30°.
- The skull clipped to the outer surface behind the ear left a 0.004 shell: bald back. Keep the hair's thickness.
- The edge-thinning cap (hair <= skull + T) must stop binding away from the edge (T grows 0.5 per head beyond 0.08):
  where the cranium sits deep, the hair's surface switched between the outer head and skull + T, two almost
  parallel surfaces, and drew rings above the ear and a ledge on the crown.

- Painted curls on a smooth cap read as a helmet with a print in clay. Sculpt them; keep them out of the hairline
  band or the fringe's edge turns ragged.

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
A person must be recognised? `chibi-figure/RESEMBLANCE.md` first (owner, 2026-12-30): colour and outline of the hair come before any eye; many thin locks, noise drawn along the hair, a broad ring of light, a darker inner row by the cheek.
