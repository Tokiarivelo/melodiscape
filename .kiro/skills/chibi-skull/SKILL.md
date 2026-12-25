---
name: chibi-skull
description: Model the bare skull of a chibi head (cranium, face, jaw, neck) on the grid sheet, imagined under the hair, before any hair is laid on it; the lower face's front outline (cheek to a round chin) measured on the face panel. Use when a chibi head looks like a helmet, the cheek-to-chin line is straight or has a jowl corner under the ear, a V chin, has a ledge at the hairline or brow, a pointed or egg-shaped crown, a jowl box or chin flange, horizontal bosses between the cheek and the face, or when hair must become a separate part. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi skull modeller

> Order of work and the default code: `chibi-figure` § 2. There this part lives in `ai/morpho/head.py` (`volumes`, `LINE`, `WIDTH`); the code named below is the
> older `ai/parts/`. The measures and checks hold for both.

Code: `ai/parts/skull.py` (outer head surface, neck), `ai/parts/hair.py` (`cranium`, `split`: the skull under the hair).

## Method
1. **Outer head** (`skull.outer`): per profile row a superellipse (n 2.4) of half-width `g.W` (face panel, ears
   bridged by the cheek line, the lower face from `sheet.lower_face`, step 1b) and depth from the profile (back
   `g.fb`, smooth front `g.plane`); the centre moves from the ear (cranium) forward over the lower face; the nose and
   chin come back as a ridge on the centre line (`g.ridge`, width `g.ridge_sig`; over the lips the ridge is the skin
   chord and the lips are their own volume, `chibi-mouth`);
   the jaw's underside cuts from the jaw angle to the throat; the back of the head is kept down to the nape, its
   underside sloping back into the neck over 0.12 head, joined to the jaw by a smooth max (k 0.04).
   - The margin is the superellipse radius, `(1 - r) x min(half-width, depth)` with `r = (|y/w|^n + |dx/d|^n)^(1/n)`:
     the same surface as `c + (front - c) x prof(|y| / w)`, but with a slope near 1 everywhere, so the mesher does not
     cut the side of the head into terraces.
   - `g.plane` = the profile's front with every bump narrower than 0.24 head opened away (nose, lips and chin
     together), smoothed; the bumps come back only on the centre line. At 0.16 the nose and lips stayed in the base
     and stood across the whole face as a band from ear to ear.
   - Crown rows (s < 0.32): width, back and front smoothed as squares (sigma 12 rows, point-reflected above the top),
     so the curls' notches do not stripe the crown and the dome stays a dome (plain smoothing made a knob or a cone).
   - `skin=True` (the skull's own surface under the side hair): narrowed by `g.temple_d` in front of the side hair's
     edge only, widening to full width from 0.15 in front of it to 0.05 behind it, and with the forehead's skin under
     the fringe (`g.plane_skin`, `hair.measure`) instead of the fringe's front.
1b. **Lower face, front view** (`sheet.lower_face`, gen 8 rebuild 2026-12-16): the face region (skin and lips,
   closed, holes filled) on the face panel; per row from 0.02 head under the ear's bottom (the lobe's tip joins the
   cheek above) to s 0.93, the half-length of the run through the centre column (symmetric: an ear lobe joining one
   cheek widened the max). Under 0.93 the neck's skin joins the chin's: the chin closes as a superellipse quadrant
   (exponent 3) through the last measured row with its slope, 0 at the chin: a broad round U. Behind the ear the
   cheek band sits at the lower face's widest row + 0.01 (capped by the measured outline carried up as a quadratic),
   then smoothed over 0.012 head around the ear's bottom: one convex curve from behind the ear past the lobe into
   the chin.
1c. **Face panel's rows** (`volume.front_warp`, `build_head.py`): every part is built on the profile's rows, then its
   vertices move to the face panel's rows (PCHIP through hair top, eye, mouth, chin): the two panels disagree (gen 8:
   mouth 0.870 on the profile, 0.892 on the face), and unwarped the lower face was 0.02 too long and too narrow at
   each height in front view. `--profile-rows` keeps the profile's heights.
1d. **Face width** (`skull.face_width`, `--face-sig`): W is the head's width with the hair and the ears bridged; the
   skin in front of the side hair is W - temple_d. Their sum is not a face: gen 8 went 0.25 (brow) -> 0.35 (eyes) ->
   0.29 (cheeks), a horizontal boss across the face. Each slice's front half (from 0.6 of the way to the front) takes
   g.Wf = W - temple_d smoothed over 0.05 head (never more than 0.015 inside it), from 0.02 under the side hair's edge
   to the chin; the widest point keeps W, so the front outline does not move. Applied to the outer head too, or the
   hair fills the gap as a slab over a hollow at the temples.
1e. **Skin under the side hair's edge** (`skull.skin_width`, g.Wsk, g.Tskin): the face panel's outline at the eye
   rows is the side hair over the ear's top (gen 8: 0.38), but the hair ends above (hairline side 0.594), so that
   width came out as skin: a shelf from the eyes to the ears in front view. Measure the photo's skin run through the
   centre (hair excluded, eyes filled; 0.285 at the eyes) from s 0.45 to the ear's top, then a line to the cheek band;
   in front of the ear's front (blended over 0.12 head) the slice takes that width, behind it keeps W (the ear's top
   stays tucked under the hair, no white notch); the face's front half is capped at the same run. The ears' root sits
   on g.Wsk.
2. **Neck** (`skull.neck`): an elliptic cylinder from the throat to the nape skin, half-width `g.neck_w`; it ends
   0.02 head above the collar's bottom (two caps on one plane weld into non-manifold edges).
3. **Cranium imagined under the hair** (`hair.cranium`): a superellipsoid (n 2.3): front = the face's front at the
   brow, back = the hair's back minus its thickness, half-width = the widest head row above the brow minus the side
   hair thickness, top = hair top minus the front thickness, centre height = the brow.
4. **Skull** = smooth max (k 0.06) of the cranium and the skin surface (`outer(skin=True)`) below the **skin line**
   (the face panel's hairline in front, the profile's hair mask on the sides, nape behind; slope 0.25), clipped
   inside the outer surface by the hair's thickness where the hair covers it (`cover(hair_line=True)`).
5. Colour: the panels projected (front, sides, back at one weight, facing^6; front x2 smeared the cheek seen from the side); the scalp deep under the hair (0.05 above
   the hair's edge) takes the skin's median tone.

## Checks
`build_head.py` runs `skull.check_rows` before meshing (printed as WARNING, saved in `head.json` checks.rows): per row
from 0.45 to the chin, the visible skin's half-width (skin slice not under the hair; behind the ear's front hidden in
the ear's rows) against the photo's skin run (tol 0.015), and the skin's front depth on three fixed columns against a
local quadratic over 0.08 head (tol 0.004: a horizontal band). Gen 8 before 2.18-2.20: 22 rows too wide (0.105),
after: 0. Fix what it flags before rendering. The neck joins the skull by a smooth union (0.07 head) and its top is a
dome: a plain max left a box behind the nape. Under the side hair's edge the skin narrows 0.05 head higher than the
outer head (`g.Wsk_skin`): the hair keeps the outline, the temple skin does not stand out in front of the ear.
Behind the ear's front only the outer head (the hair) keeps the outline's width; the skin stays narrow there (at the
outline's width it stood as fins above the ears in front view). The nape's underside cut is curved across (- 2.5 Y²):
a plane left a flat rectangular tab between the jaw's sides. The nape's colours (behind the jaw, under the hair's back
edge) are blended over the mesh (`volume.smooth_colours`): the back panel paints the neck, the profile the jaw beside
it, and the switch drew a light column.
Above the profile's bare forehead (`hair.skin_top`) the skin's centre front does not take the ridge (profile front
- plane): there it is the fringe, and the forehead leaned forward into the hair. It continues the bare forehead's
slope at its top and curves back (radius 0.3 head). The neck's top flares across to 0.18 head over the 0.09 head
from 0.11 under the jaw's top: at the throat's width it left a deep pocket behind the jaw, under the ear.
The lower face's widths are smoothed over 0.02 head from 0.70 to 0.93 (`skull.round_jaw`): the face panel's outline
stays straight under the cheekbone to the earlobe's row and turns there at a corner, which the model copied between
the cheek and the chin. The band check skips columns at the outline (beyond 0.9 of the row's width): there it
measures the silhouette turning away. The neck's sides and back under the jaw take skin only (the back panel's
collar sat higher than the model's and painted the neck beige-green).
Render the skull alone (`OUT/parts/skull.ply`), clay and colour, front / side / 3-4 / back: a smooth dome, no step at
the brow or the temples, no flaps beside the ears, the face unchanged from the outer head.

## Pitfalls seen (gen 8)
- Skull = outer minus a thickness keeps the fringe's ledge and the curls' bumps: the cranium must be its own shape.
- Cranium as wide as the cheek: egg-shaped, narrower than the face. Use the widest head row minus the hair.
- Trusting the outer surface down to the face panel's hairline: the profile's fringe overhangs the forehead the face
  panel shows bare, so a ledge at the brow. Use the forehead's skin instead (`g.plane_skin`): the profile's front
  where it is skin (gen 8: from 0.46 head down), above it the cranium's front, met without a step.
- Trusting the skin only from the brow (with the cranium above it) and cutting the hair's thickness from the bare
  forehead: a hollow between the temples, its lower edge a crease above the eyebrows.
- Cutting the head in front of the side hair (a min with a narrower width) stood as vertical flaps beside the eyes;
  narrowing the whole slice opened bare windows in the side hair. Narrow the skin head's slice in front of the side
  hair only, with a 0.2 head ramp.
- Lower face as the min of the outline and the face-axes jaw contour: a straight line from the ear lobe to a pointed
  chin, inside the full cheeks, and a jowl corner under each ear where the full-width ear band met it. Measure the
  face region's outline, close the chin round, keep the band at the cheek's width under the lobe.
- Comparing a front render with the face panel: frame both identically (same head width, same centre row) and read
  the silhouette per row before judging a shape; the "kink" was the band above the lobe, not the outline below it.
- A hard switch in a per-row smoothing (ridge sigma at s 0.6, the lips' sigma band) draws a line across the face:
  blend every per-row change over 0.03-0.14 head.
- Horizontal bands on the face: read a shaded depth map of the skin field (front, per row and column) before the
  mesh; plot W, W - temple_d and the nose's sigma per row. Gen 8: the temple narrowing faded out while W was still
  the width with hair (a band at the eyes), and the nose's gaussian at sigma 0.075 pushed the cheeks 0.007 forward at
  0.1 from the centre line (a band at the nose's rows): nose sigma 0.045 over its rows.
- A shelf from the eyes to the ears in front view: compare the model's slice width per row with the photo's skin run
  (not the outline, which holds the hair). Narrowed behind the ear too, the ear's top stood free (a white notch).
- A face width capped at the cheek's width up to the side hair opened a gap under the hair's edge; a smoothed width
  right up to it broke the side hair into flaps and left the painted temple hair off the skin. Start it 0.02 lower.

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
