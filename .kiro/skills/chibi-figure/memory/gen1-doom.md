---
id: gen1-doom
name: Hooded armoured villain
date: 2026-12-10
kind: licensed, fan art
input: 4 product renders and a photo of the mask
module: cast/gen1.py
moves: none
outline: 0.883
triposr: -/-
colour: -
start_from_it_when: a hood, a mask of steel plates, or a stepped plinth is asked
---

## Asked
A sculpted resin figure from product renders, then a more angular mask, deeper folds and a faithful machine block.

## Do it again
`$PY` is `~/.venvs/bpy/bin/python`, from `ai/`. `-m morpho.cast.gen1 - OUT.blend`. The first figure, from primitives: `references/gen1-doom/` and `LEGACY.md` § 4.

## What worked
- Plates raised from the head's own surface; flat facets cut by planes (`facet_hull`).
- The light rig turns with the camera: folds stay readable from behind.
- The body fused into one volume, thin coloured bands kept apart.

## What failed, and what fixed it
- Hood was a tunnel (ellipsoid cutter): an elliptic prism along the view.
- Mask built from loose boxes: plates from the surface.
- Cloth simulation collapsed the cape: keep 55 % of a smoothed drape over sculpted folds.
- Head 54 % of the height was too big, 35 % too small: 45 %.
- Black steel and a polygon hood in the modeller: metal 0.55, roughness 0.40, light grey; opening through a spline.

## Numbers to reuse
- Head with hood 45 % of the height; upper arm radius 0.15, fist 0.16, boot 0.32 x 0.46 for a figure of 3.4.
- Fusion voxel 0.009; 0.012 smears small rings.

## Left
- Small nicks at the top of the hood; the photo cuts off the fist and the base.
