---
name: chibi-hairline
description: Measure and model where a chibi's hair ends all around the head (forehead, temples, sideburns, around the ears, nape) from both panels, narrow the temples in front of the side hair, colour each part with its own class, and check for bare scalp in the hair. Use when skin shows inside the hair, the temples carry skin wedges or flaps, the hairline is a straight cut or a V, or hair colour lands on the face (or skin on the hair). Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi hairline modeller

> Order of work and the default code: `chibi-figure` § 2. There this part lives in `ai/morpho/head.py` (`HAIRLINE`), `ai/morpho/hair.py`; the code named below is the
> older `ai/parts/`. The measures and checks hold for both.

Code: `ai/parts/hairline.py` (`measure`, `side_margin`, `temples`, `exposed`), used by `hair.line` / `hair.split`,
`skull.outer` and `build_head.py`; class-filtered colour in `ai/parts/volume.py` (`project(want=…)`).
Owner's report that started it (gen 8): "skin in the hair, the ears are not right".

## Method
1. **Front hairline, column by column** (`measure`): on the face panel, for each column within 0.36 head of the
   centre, the first row where three skin rows follow hair; folded on |y|, as profile shares, smoothed. It carries the
   forehead's arc, the temple recession and the sideburns.
2. **Side hairline = the profile's hair mask**: hair = what is not skin, lips or cloth inside the head outline, in
   the component holding the head's top (the curls' light highlights are not dark enough for the HAIR class: the
   class alone left holes and a bald window at the temple), holes filled, ear removed, the background within 0.08
   head of the hair counted as hair (the head's outline is not a hairline), as a signed distance smoothed over
   0.006 head, sampled bilinearly (`side_margin`).
3. **Blend by azimuth** (`hair.line(..., s=s)`): front panel up to ~55°, profile 55-125°, nape line behind. The skin
   line (where the skull is trusted) is the face panel's hairline in front; under the fringe the skull's forehead is
   the profile's forehead skin (`g.plane_skin`, chibi-skull), not the fringe's front.
4. **Temples** (`temples`): per row, the profile's side-hair front (from the ear forward, the last hair column before
   the temple skin, a fringe hanging further forward does not count) and the face panel's skin half-width from the
   outside in. In rows where the profile shows bare temple in front of the side hair, the skin head's slice is
   narrowed to the skin's width in front of that column (`skull.outer(skin=True)`), over 0.2 head in depth and
   0.03 head in height, faded out over 0.10 head toward the ear top; the hair keeps the full width on top of it.
   Without it the temple skin was as wide as the side hair and the profile painted it: **skin wedges in the hair**.
   Per-row values without smoothing stepped the head into terraces.
5. **Colour by class** (`build_head.py`): hair takes only the panels' hair pixels (else the hair's median colour);
   ears only skin; the skull never takes a side or back panel's hair outside the hairline, while inside it (the thin
   edge where the scalp shows through) every panel's colour is right; the face panel stays free on the face (eyes and
   brows are dark like hair).

## Checks
- `head.json` → `checks.bare_scalp_share`: skull vertices meant to be under hair (cover > 0.9, 0.03 inside the
  hairline) with no hair within 0.03 head. **Target 0** (gen 8: 0.001; before: wedges at the temples).
- Colour renders front, side, 3/4: no skin inside the hair, the hair wraps the temples down to the sideburns, the side
  hairline follows the panel's (around the ear, diagonal sideburn). Clay: no shelf, terrace or window at the temples.
- Slice debug when in doubt: outer / skull / hair margins per slice with the line `hair.line - s = 0` drawn.

## Pitfalls seen (gen 8)
- An azimuth-knot hairline (front, ear top, nape) is a cap: skin flaps above the ears, a straight cut at the temple.
- The HAIR class (dark, low chroma) misses curl highlights: a profile hair mask from it had holes → bald windows.
- The frontmost hair of a profile row is the fringe in the forehead rows: use the side hair's edge from the ear forward.
- Narrowing the temples from the first bare row at full depth made a ledge: fade it in over 0.06 head and smooth it.
- The hair shell's edge at full skull depth was a 0.02 cliff round the face; fade the skull's dip in above the line.
- The profile's hair mask as is: its outline against the background counts as a hairline, so the hair thinned toward
  the crown and the back (the skull came through on top). Count the background next to the hair as hair.
- A cut of the outer head in front of the side hair (instead of a narrower skin head under the hair) left vertical
  flaps beside the eyes and dark holes at the fringe's corners (gen 8 p20).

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
