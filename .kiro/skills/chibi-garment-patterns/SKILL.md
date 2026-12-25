---
name: chibi-garment-patterns
description: Cut chibi garments from flat sewing patterns and fold them on the body — the shirt collar (stand and fall, open at the top button), the shirt's front (opening, placket, buttons) and the knitted pullover or vest (V neck, ribbed edges). Use whenever a collar looks like a ring, a turtleneck, a shelf, a cape or crumpled; when a shirt or pullover detail does not match the reference; before changing garment.py or the vest. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi garments from sewing patterns

> Order of work and the default code: `chibi-figure` § 2. There this part lives in `ai/morpho/cloth.py` and the cast module; the code named below is the
> older `ai/parts/`. The measures and checks hold for both.

Code: `ai/parts/garment.py` (collar, shirt: body opening, plackets, buttons), the pullover in `ai/parts/clothes.py` (`vest`); wired in
`ai/build_body.py`. Tests: `tests/test_garment.py`. Load `chibi-figure` first (rights), then `chibi-clothes` for
the other garments (sleeves, trousers).

## Why patterns

A collar is cloth: two flat pieces sewn together, then folded round the neck. Sculpting it as a volume failed every
time (see "What failed"): a ring, a turtleneck, a shelf, a cape, a solid wedge, holes on the grid. Drafting the flat
piece and folding it keeps its cut shape (curved edge, points) and its thickness constant, and the mesh is a closed
sheet: crisp at any resolution and printable.

## Before modelling: look at real garments

1. Crop the reference at the garment, front, profile, back and three-quarter, side by side with the model's render.
2. When the reference is unclear, download free photos and pattern diagrams (Wikimedia Commons:
   `Special:FilePath/<file>?width=1400`) into the job's temp folder, never into the repository; note the licence.
   Used for gen 8: "Argyle pattern sweater vest.jpg" (shirt collar under a vest), "Collars.svg" (collar styles, CC
   BY 3.0), "The Shirt System sewing pattern.svg" (1898 shirt pieces, CC BY-SA 3.0), a spread-collar product
   photo. Keep only the numbers in the code.
3. Write what the photos show in words before coding (for gen 8: the collar is open at the top button, a V of skin
   to the first button; broad falls lie on the shoulders, the points at their outer-front corners; the stand shows
   above the fall at the back).

## The collar (`garment.collar`)

Pattern (fractions of the neck's girth C, `neck_girth`: the neck ellipse from head.json `collar_neck` plus 0.006):

| piece | number | gen 8 |
|---|---|---|
| stand height | `STAND_H` 0.085 C | 0.060 head |
| stand's front end | `STAND_END` 0.30 x the neck's half-width (the stands nearly meet, top button open); 0.012 head short of the fall | |
| stand at the front | `STAND_FRONT` 0.70 of its back height (the pattern narrows to its ends) | |
| front neck drop | `FRONT_DROP` 0.06 head x cos^2 of the azimuth | |
| fall at the centre back | `FALL_BACK` 0.19 C | 0.135 |
| fall at the point | `FALL_POINT` 0.38 C, outer edge `back + (point-back) t^2.2` | 0.27 |
| point past the stand's end | `POINT_EXT` 0 (straight front edge) | |
| cloth, slit, gap | 0.014, 0.004, 0.006 head | |

Fold, per pattern column u (arc length from the centre back; `theta_of_u`, u = 0 is the back, never the front):

1. The stand's seam sits where the neck meets the shoulders: the trunk's top just outside the stand, scanned round
   the neck and smoothed (13 of 145 samples). Not the head's collar row: the chin hides the neck in front. In front
   it drops (`FRONT_DROP`) and comes straight forward (+X, never sideways) onto the chest, by what it takes for each
   stand's end to sit on the top of its front's placket: **the collar is part of the shirt, sewn on the opening**.
   The roll line therefore runs down from the back to the front (a level roll made two upright blocks beside the
   neck).
2. The stand rises upright from the seam, its foot flat on the seam to its ends (sewn on the plackets), its top
   rounded at the ends (drops 30 %, t^6).
3. The fall (`fall_profile`): a half-circle roll over the stand's top (one cloth plus the slit), a drop down over
   the stand to the body or to the stand's foot at most, then the lay on the body (`surface_table`, smoothed:
   cloth bridges the knit), or a stiff bridge no steeper than `FLARE` 1.1 where the body drops away (the chest in
   front). The pattern's v is the arc length along this curve, so every point keeps its place on the cut piece.
4. The fronts open: the lay direction turns outward at the front (`SPREAD` 0.95 rad x w^3), gradually over the first
   0.06 head of the lay, and the turns are made monotonic from the front to the back so columns never cross.
5. Button-down points: a small dome (radius 0.0055) on the fall's top face near each point (reference).
6. `solidify`: the sheet offset by half the cloth both ways, its border closed; outward winding. One cloth colour
   (the median of the panel's cloth on it).

## The shirt: one garment, assembled (`garment.shirt_front`, `shirt_pieces`, `shirt_colours`)

The shirt is cut and sewn like a real one, never a collar alone on a painted trunk (the owner: "only a collar, not a
whole shirt"). Pieces, all in the shirt's cloth colour:

| piece | code | assembled on |
|---|---|---|
| body (back, fronts) | the trunk part inset 0.015 head under the vest (`SHIRT_IN`), `shirt_front` | its neckline is the stand's seam |
| sleeves | `clothes.sleeves` (chibi-clothes) | the armholes, under the vest's |
| collar stand + fall | `collar` | the body's neckline |
| two plackets (button stands) | `shirt_pieces`: bands `PLACKET_W` 0.018 x `PLACKET_T` 0.008 on the body's front surface (`front_surface`), their tops 0.014 up into the stand's ends | the stand's ends (sewn), down under the vest's V |
| buttons | `_dome`: closed flattened spheres, radius `BUTTON_R` 0.0095, 0.006 thick, 22 % darker | the seam between the plackets |

The opening (`open_half`) runs from the stand's ends straight down to the first button 0.05 head under them: the plackets' inner edges follow it (apart above, side by side below, the figure's left 0.0015 over the
right); the body is recessed 0.006 there and painted skin. Buttons at 0.012 and 0.075 under the opening's tip (two
show above the vest's V, as on the reference). Reliefs painted or under ~0.008 head vanish: give each detail its own
piece.

## The pullover / knitted vest (`clothes.vest`)

V neck 0.19 head each side at the top, 0.24 deep, its edge a ribbed band 0.024 wide and 0.011 proud; armholes an egg
from the shoulder point to 0.05 under the armpit, the upper rim ribbed (chibi-clothes). Knit on the back from the
front's plain knit (`build_body.knit_back`). The colours are the photo's, delit; no painted shadows (the renderer
lights the figure).

## Checks

- **The X/Y/Z grid, every iteration (owner: "compare always on meshes with the X, Y and Z axes; the collar is far too
  big compared with the image")**: `ai/axis_grid.py BODY HEAD OUT --face FACE --profile PROFILE [--figure FIGURE]
  --parts collar --zmin -0.2 --zmax 0.1`. Each photo is registered on the figure's frame (head units: chin z = 0,
  hair top z = 1, Y from the face centre, X from the ear column), the model rendered orthographically with the
  photo's exact framing, one grid on both, and the photo's shirt cloth (yellow) outlined against the model (magenta)
  and the chosen parts (cyan). It prints per row the cloth span along Y (front) or X (profile) and per column the
  cloth's top Z, photo vs model, in head units. A garment is right when those tables agree within 0.02 head, not
  when it looks right. Gen 8 numbers (photo): collar top +0.04 at the back, +0.01 at the neck's side, front reach
  X +0.27, the points' bottom z -0.12 to -0.14 at Y ±0.2.
- Dev loop (about 90 s): fold the collar on the built body, render neck (colour, clay) and `--zoom --clay` (the front
  from 0, 30, 60 and -30 degrees, close); compare with the reference crop side by side.
- Look for: crossed columns (crumpled strips at the stand's ends), an L-shaped front edge (a drop straight to the
  chest), a ragged outer edge (unsmoothed surface table), the stand's end showing as a tab.
- `tests/test_garment.py`; `stl_check.py`: 0 non-manifold, 0 boundary.

## What failed (do not repeat)

- v27/v28: the points are wider with the fall at 0.25 C at the point (v26 0.21: Y ±0.14, photo spread wider).
  CHEST_ANGLE 1.40 with it brought back the horizontal crease across the fall under the button holes (as 1.3+ did in
  v24): keep 1.25 (v28: no crease, largest kink 0.010). STAND_FRONT 0.50 only lifted the front stand into a wall.

- v26: the pinches over the buttons were the chest lay starting at `searchsorted(pr, r_drop)`: with any cone the
  drop is already past r_drop, so the lay started at the drop's top and jumped 0.04 head between columns (largest
  kink along u 0.08; now 0.008 from the drop's foot, `r_lay`, which the wrap's pull also starts from). Find such
  defects by the largest second difference of the sheet along u, not by eye. The full cone (sin^2 th) showed the
  vest under the collar in profile: now only on the front sides (|th| 0.6 to 1.0 in, full to 1.3, out by 2.0;
  out by 1.7 dropped the wings 0.04). Bringing a cone's edge down onto the vest changed nothing (removed).

- v25: dropped straight down the stand, the fall hugged the neck at the sides (its top 0.04-0.06 head under the
  photo's at |Y| 0.15-0.2). Now the drop moves out as it falls (DROP_OUT 1.5, dr/dz) by sin^2(th), ramped in past
  the fronts (|th| 0.6 to 1.4, smoothstep) and gone by 3 pi / 4 (a cone at the back stood off the shoulders as a
  cape); the fall is then smoothed along u (SEAM_SMOOTH 6, |th| 0.4 to 1.6, past the roll only). Mixed with the
  chest lay at once, the fronts pleated; smoothed with the roll, the roll grooved. Left: small pinches at the
  roll over the buttons, the fall a little off the vest at 60 degrees.

- v24: the stand stood straight up from its ends on the plackets, so the collar's front was 0.04-0.06 head before
  the photo in profile above z -0.075; now it leans back toward the neck as it rises (STAND_LEAN 0.7 of its forward
  reach taken back at its top, on the stand and the fall's roll): within 0.018 head at every row. The points read
  as square tabs while the columns beside them were as long: FALL_TIP 0.05 C of FALL_POINT is carried by the point
  alone over the last 15 % of the edge (the outer edge then rises from the point).

- v23: a height field seen from above cannot drape a front down a near-vertical chest (a point goes lower only by
  going forward): the fronts stood forward near the centre (Y ±0.10, z -0.18). Now `ChestTable` (the body's front
  surface, X over a (Y, z) grid) and the front columns (|th| < 0.8, smoothstep) laid in the (Y, z) plane at
  CHEST_ANGLE 1.25 from straight down, X on the chest: points at Y ±0.14, z -0.136 (photo ±0.15, -0.13).
  FALL_POINT 0.21, FRONT_DROP 0.04, FLARE_FRONT 0.75. Do not ramp the angle toward level for the side columns
  (flat shelves over the shoulders and a crack where the lays met); CHEST_ANGLE >= 1.3 frills the outer edge
  (columns compressed); FRONT_DROP 0.08 fits the profile's top rows but drops the points to -0.16. Left: in profile
  the collar's front is 0.04 head over the photo from z -0.025 to -0.075.

- v22: the spread ramp w^3 over a quarter turn changed fast at the front and crossed columns past SPREAD 1.1; now
  ((0.6 pi - |th|) / 0.6 pi)^1.5, SPREAD 1.4. The wrap's pull is eroded (local minimum over 2 samples), then
  smoothed: smoothed alone it sank into the vest's bulges (red specks); capped point by point it crumpled; eroded
  over 4 it left the points standing off the chest. STAND_FRONT 0.30 (a real stand tapers to its ends),
  FLARE_FRONT 0.5, FALL_POINT 0.20. POINT_EXT 0.05 crossed the two points at the centre: keep 0.

- v20 → v21 (owner: "fix the collar's front, the red patches; the vest and the collar are two separate pieces").
  The red patches were the vest's strap and ribbed V coming up through a fall laid on the bare trunk: now
  `body_margin` (trunk and vest) is what the fall lies on, VEST_CLEAR 0.004, the surface table dilated before it
  is smoothed (cloth bridges the step from the V to the rib; smoothing alone sank the fall under it: jagged notches).
  The fronts hung as a curtain 0.06 head in front of the chest: past the chest's footprint the scan finds nothing,
  so the fall dropped vertically; now `wrap_on_body` pulls the lay back onto the body (straight back, -X, in front;
  toward the axis it also dragged the points to the centre), ramped in past the roll and smoothed (a hard start
  creased the sheet). The outer edge drapes onto the vest over EDGE_REST 0.035 (stiff, it stood off the vest and
  the two read as separate pieces). SPREAD 1.1, FLARE_FRONT 0.8, FALL_POINT 0.24. A quick turn (0.025) or SPREAD
  ≥ 1.3 crossed the columns: crumpled ridges.

- Judging the collar by eye: v19 looked plausible and was 0.06–0.1 head too far forward and its fronts stood 0.1
  head off the chest (shown only by the X grid). Causes: the body sampled along straight rays at the full spread
  while the fall turned along a curved path (the fronts measured the shoulder, not the chest; now `lay_paths`
  samples the very path the fall takes), a stiff bridge (FLARE 1.1) holding the fronts in the air (now FLARE 0.3 at
  the back, FLARE_FRONT 3.0 in front, lying on the chest), a level roll line at the back (the roll now falls from
  the centre back, `down(th)`), points too long (FALL_POINT 0.38 → 0.27) and the vest's ribbed V coming through a
  fall laid on the bare trunk (VEST_CLEAR 0.022).

Voxel collars (`clothes.collar`, removed): a ring at the neck; a shell on the vest (a flat patch); a straight plate
(a shelf, a cape); a solid wedge (fingers); a height profile (holed); a stand closed in front (a turtleneck). Pattern
collar: the seam at the head's collar row (the stand floated above the vest); a level roll line (upright blocks
beside the neck); the stand's ends apart from the plackets (a band of skin between collar and shirt: the collar read
as a separate piece); the neckline moved forward along the neck's normal (the ends spread sideways, a wide Y); the point extended forward past the
stand's end (its columns crossed the others: crumples, even at 0.015 C); a sharp turn of the lay direction (a crease).
