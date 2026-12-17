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
- Vest strap over the shoulder: above the armpit (0.08 under the arm's first point) the vest wraps the inner half
  of the arm's top (inset -0.006), smooth union 0.03 with the trunk: the sleeve's round top against the vest read as
  a cut between the arm and the shoulder.
- Vest back (no panel shows it): the front's red knit at the same row and column where the front is plain red there,
  else a tile of plain knit cut from the front as grain on the red's median (`build_body.knit_back`); flat red read
  as plastic.
- Collar colour: the shirt's cloth only (`want=FA.CLOTH`, its median elsewhere); unfiltered, the back panel's vest
  knit painted a red band inside it and its shadows dark streaks at the nape.
- Trousers hang straight: radius from the thigh's (median of the upper half) tapering 8 % to the hem, both legs
  alike; row by row the panel's folds made a dip and a bump, and the round cones swelled into a balloon.
- **Shirt collar, open** (`clothes.collar`, built with the body on its own 3x grid like the hands; the head build
  leaves its own out by default and writes `collar_neck` in head.json; `collar_prepare` scans the vest's height under
  each wing's edge and sets `f.collar_open`). Reference and photos of shirt collars under a vest: the collar is
  **open**, a V of skin down to the first button, its wings broad flaps lying on the shoulders, their front edges
  running down toward the opening, the points at their outer-front corners, the shirt's front (placket, buttons)
  between their inner corners. Section: a centre line swept round the neck with a constant cloth thickness (0.016
  head): stand, fold (half circle, 0.003 slit), wing down against the stand then out to its edge on the vest.
  Reach 0.055 head at the back, 0.10 at the sides, 0.13 over the front, the point 0.03 longer at +-60 degrees.
  One opening line (`clothes.open_half`: 1.3 x the neck's half-width at the collar's top, 0 at the first button
  0.09 under the trunk's top) cuts the collar and the shirt's fronts alike, so the collar runs into the shirt;
  below its tip the wings stay 0.045 head apart. One cloth colour.
  What failed: a ring at the neck; a shell on the vest (flat patch); a straight plate (shelf); a solid wedge
  (fingers); a height profile (holed); a stand closed in front (a turtleneck: the owner saw no fold, no buttons,
  no join with the shirt).
- Shirt front (`build_body.shirt_front`, `shirt_colours`): the opening recessed 0.008 head and painted skin, the
  placket under it (0.022 head each side, 0.009 proud), two buttons (0.011, 0.016 proud, painted 35 % darker).
  Vest V 0.19 head each side at the top, 0.24 deep, its edge a ribbed band 0.024 wide, 0.011 proud. Reliefs under
  ~0.008 head vanish on the figure's grid.
- Armhole: seen from the side, an egg from the shoulder point (0.6 of the arm's radius over its top) to 0.05
  under the armpit's cut, 0.8 of the arm's radius wide at the top, 1.25 at the bottom; the vest covers the arm
  outside it and the inner half from the armpit up; the upper half of its rim ribbed (0.005 proud). A horizontal
  cut read as a lid; an oval as wide everywhere made a keyhole; ending on the armpit's cut left red spikes.
- (Superseded, head build) Shirt collar (`collar.py`) as a garment round one neck ellipse (the collar row's): a stand 0.018 head thick,
  0.006 off the neck, down into the vest's neckline; a fall folded down from its top and out at 56° (slope 1.5; at
  42° it floated as a disc over a bare ring of neck), 0.018 thick, reaching 0.05 head at the back and 0.09 at the
  front (the points); a V in front. Painted with the shirt's cloth
  only. Earlier it was the cloth's width and the profile's depth cut round the neck: a box with a flat top and
  straight sides round the neck and the nape. Before that, no further than 0.06 head round the neck (0.12 stood as a
  block) and 0.08 under the collar's front row: at the face panel's cloth width (shoulders with the arms) and cut flat at the head grid's bottom it was a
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
