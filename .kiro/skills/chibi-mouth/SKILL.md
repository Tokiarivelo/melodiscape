---
name: chibi-mouth
description: Model a chibi mouth from the grid sheet: lip line found on both panels (warp), the profile's lips as their own volume over the skin chord subnasale -> sulcus, the face's lip outline (redder than the skin, dark corners), and sub-voxel detail (vermilion roll, mouth-line groove, corner pits, philtrum) displaced on a locally refined mesh. Use when lips are a blob, a box or a beak, too narrow or too wide, skin-coloured, sit above or below the painted lips, or the mouth has no line or corners. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi mouth modeller

> Order of work and the default code: `chibi-figure` § 2. There this part lives in `ai/morpho/head.py` (lips in `volumes`); the code named below is the
> older `ai/parts/`. The measures and checks hold for both.

Code: `ai/parts/mouth.py` (`profile_line`, `face_mask`, `face_line`, `measure`, `relief`, `detail`, `detail_mesh`),
`ai/parts/volume.py` (`refine`: conforming mesh refinement), hooked in `ai/parts/sheet.py` (lip lines before the
warp) and `ai/build_head.py` (detail on the skull mesh).

## Steps (in this order)
1. **Lip line on both panels, before the warp** (`profile_line`, `face_line`, called in `sheet.measure`):
   - profile: the dent between the two lips' fronts (front column per row; the most prominent local minimum of the
     forward position with a lip above and below, a flat dent's middle row). The grid's mouth landmark can sit on
     the lower lip: gen 8, 0.02 head too low, so the profile's lips landed above the face's;
   - face: the darkest row inside the lips over their middle half.
   The profile -> face warp (`g.knots_p`, `g.knots_f`) goes through both lines.
2. **Profile measures** (`measure`, on the smoothed front line `g.ffs`): upper lip front (max within 0.06 above the
   line), lower lip front (max within 0.05 below), subnasale (min between the nose and the upper lip), mentolabial
   sulcus (deepest point under the chord lower lip -> chin front at s 0.97). The **skin under the lips** is the chord
   subnasale -> sulcus: it replaces the ridge there (`g.ridge`). The **protrusion** per row (`g.lip_prot`) = the
   front line minus that chord (gen 8: 0.031 head at the upper lip).
3. **Face lip mask** (`face_mask`): Lab a* > the face skin's median + 5.5 (redder than the skin), plus the dark
   corners on the mouth line's rows (L < skin median - 22); closed, holes filled, the component crossing the centre
   column, mirrored and averaged (> 0.5) so it is symmetric. Per column: top, line (darkest row) and bottom; per row:
   half-width; all mapped to profile shares (`g.lips`). The vest's red class missed the lips' ends: half-width 0.055
   instead of 0.072, lips a third too narrow.
4. **Volume** (`relief`, added to the outer head's margin): `protrusion(s) x (1 - (y / 1.5 hw(s))^2)^2`, with
   `hw(s)` the lips' half-width per row (`g.lip_hw`: at least 0.6 x the widest over the lips, 0.9 x the widest above
   and below, smoothed over 0.008 head). No wall at the side; 0.3 of the protrusion left at the corners.
5. **Detail on the mesh** (`detail_mesh`, after marching cubes, before colouring): the skull mesh is refined twice
   around the mouth (`volume.refine`: 1-to-4 splits, red-green closure, closed and same winding), then displaced
   along its normals by `detail`:
   - vermilion roll: +0.0025 just outside the top outline (sigma 0.0035), +0.0015 under the lower lip;
   - mouth-line groove: -0.009 x (0.75-1.0 deeper in the middle) along the face's line per column (sigma 0.0045),
     to 1.06 x the half-width; the line's last quarter moves to the lips' middle row (the corner's shadow is not the
     line);
   - corner pits: -0.006 (radius 0.007) at each corner;
   - philtrum groove: -0.003 (sigma 0.011 across) from the subnasale to the bow.
   Res 200 voxels are 0.005 head and are blurred one voxel before meshing: anything under ~0.01 head (the groove,
   the roll) is lost in the field and must be a displacement.
6. Colour: the panels' projection as for the skull; the face panel paints the lips (the warp puts them on the volume).

## Checks
- `head.json` `lips`: half-width (gen 8: 0.072), line, subnasale, upper and lower lip, sulcus, protrusion.
- Close-up renders (front, 3/4, profile; clay and colour) framed on the mouth: the clay lips under the painted ones,
  a bow, a line, two pits, no box, no crease across the upper lip, no shelf under the lower lip.
- Profile: the mesh's centre line equals the profile panel's front line within 0.005 (`g.ffs`).
- `tests/test_parts.py` (`MouthTest`, `VolumeTest.test_refine_*`).

## Pitfalls seen (gen 8, 2026-12-16)
- Lips as the ridge's gaussian narrowed to the lips: a blob, no outline; the outline needs its own detail.
- Cross-section `(1 - (y/hw)^2)^0.6`: vertical walls, a box standing out of the face.
- The width per row switching at the lips' top row: a horizontal crease across the upper lip; smooth every per-row
  value that crosses the lips' edge.
- Lip lines 0.02 apart on the two panels: the clay lips above the painted ones. Find the line on both panels.

## Frame and contract (every part skill)

Head units: hair top to chin = 1; chin at z = 0, z up (the body is negative), face along +X, the figure's left +Y.
Every part is a **margin field** on horizontal slices (> 0 inside, in head units): parts combine by max (union),
`sdf.smooth_union` (a fillet), min (intersection) and offsets (inset, relief), and each part is meshed and coloured on
its own (`ai/parts/volume.py`: anti-aliased occupancy, marching cubes, outward winding, Taubin). One part = one closed
mesh = one PLY in `OUT/parts/`. Detail finer than a voxel is a displacement of the meshed part on a conformingly
refined region (`volume.refine`), never a field term. Measures come from the grid sheet (`ai/parts/sheet.py`, head
panels) and the full figure front panel (`ai/parts/figure.py`); nothing is guessed when a panel shows it, and a
guessed value (a depth with no profile) is named as such in the delivery. Parts are built on the profile's rows, then
warped onto the face panel's rows (`volume.front_warp`, `build_head.py --profile-rows` to keep the profile's).
Orchestrators: `ai/build_head.py` (skull, hair, ears, eyes, mouth, collar) and `ai/build_body.py` (torso, arms,
hands, fingers, legs, feet, clothes, plinth; `--head` merges the head). Export: `ai/export_parts.py` (GLB, STL mm,
blend); printable check: `ai/stl_check.py` (0 non-manifold, 0 boundary). Tests: `tests/test_parts.py`.
Load `chibi-figure` first (rights: a real person's likeness is not committed to git).
A person must be recognised? `chibi-figure/RESEMBLANCE.md` first (owner, 2026-12-30): the place, height and ratio of the two lips are kept from the photograph's profile; lips are not enlarged with the head.
