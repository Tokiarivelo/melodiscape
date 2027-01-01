---
id: gen12-scouts
name: Five scouts: Voninafo, Fanilo, Lokanga, Jiro, Rivotra
date: 2026-12-25
kind: original names, the owner's picture
input: one picture with five boys
module: cast/gen12.py
moves: 12 each
outline: 0.808 to 0.891
triposr: 0.837 to 0.905/18 to 21
colour: 24 to 26
start_from_it_when: variants of one character, several outfits, a staff, a hat, or a long side-lit drawing
---

## Asked
"Add these variants, let me choose the clothes and the things of every character"; then their own powers and more entrances.

## Do it again
`$PY` is `~/.venvs/bpy/bin/python`, from `ai/`. `-m morpho.cast.gen12 N OUT.blend --fine 1.0` (N 1 to 5, 0 the boy alone), `morpho.export`; from `chibi-animate/`: `motion.lighten OUT.glb light.glb --ratio 0.055 --keep prop_wheel=0.6,top_emblem=1,prop_leaves=0.3`, `motion.build WHO`, `motion.wear WHO`.

Place (`chibi-decor/sets.py`): voninafo: a volcano; fanilo: a pier with lanterns; lokanga: a forest and its waterfall; jiro: a village at dusk; rivotra: a hill with kites.

## What worked
- One boy modelled once, each outfit as loose pieces (`cast/gen12_wear.py`, `ITEMS`).
- Wardrobe: warp from the wearer's own measures, skull radius in every direction, hair measured with the hat's owner.

## What failed, and what fixed it
- Hats sunk in the hair: measure the crown with the hair worn.
- Skull through borrowed hair: a box is not enough.
- Sleeve crumpled at 104 degrees of elbow: 60.
- The score moved with a held staff: lay the outlines on each other by best overlap (`morpho.deliver`).
- A chosen colour dyed the strap: weigh colours by surface, not by points.
- Tunic and belt rose with the arms, Rivotra's wide sleeves most of all: `scout.SEW` (chibi-animate § 5k).

## Numbers to reuse
- Camera 8 degrees above; bodies turned 24, 24, -12, 12, 12.
- Fight versions (`chibi-animate` § 5m, 2027-01-01, `--picture 1792 --normals 896`): Fanilo 3.88 MB, Jiro 3.81, Lokanga 3.85, Rivotra 3.83, Voninafo 3.81; 38,267 to 39,363 triangles at the worst moment, outlines the same at 99 % on the first level. Short moves: 71 clips, no work of its own. Lokanga's first power has its last blow too late for the two combos that end on it.
- Sets lightened: Fanilo 1.06 MB, Jiro 1.32, Lokanga 1.93, Rivotra 1.59, Voninafo 1.31.

## Left
- Colour worse than TripoSR: the drawing is lit from one side. Harp strings invented; a borrowed cape does not flow; no print files stored.
