---
id: gen8-sheet
name: The boy in the red vest
date: 2026-12-25
kind: a real child's likeness, committed at the owner's request
input: a sheet: figure, face, profile, back, 3/4
module: cast/gen8.py
moves: none, on purpose
outline: 0.926
triposr: -/-
colour: -
start_from_it_when: loose curls, a knitted vest and shirt collar, a child's face, or cheeks that look flat
---

## Asked
The same work as gen5 with TripoSR; then "the cheeks, the eyes, the whole face are not identical yet".

## Do it again
`$PY` is `~/.venvs/bpy/bin/python`, from `ai/`. `-m morpho.panels`, `-m morpho.tilt`, `-m morpho.cast.gen8 SHEET OUT.blend`, `-m morpho.closeface`: the four lines are in `references/gen8-sheet/README.md`.

## What worked
- `morpho.closeface`: the face alone at the angle of each drawing found what the boards hid.
- Cheeks as a soft volume of their own (`oval.CHEEK`): no outline draws them.
- Turning the "profile" straight moved the ear 14 units.
- Collar cut from a flat pattern and folded (skill `chibi-garment-patterns`).

## What failed, and what fixed it
- 28 versions fitted row by row on photos: stripes, hollows, no nose under the paint. Rebuilt from anatomy.
- Face panel's chin given at row 340, it was 356: measure it.
- Two drawings blended into a double nostril: the one that shows more of the face rules.
- Two builds at once: out of memory.

## Numbers to reuse
- "Profile" at 61 degrees, 3/4 at 29. Eyes 22 units further forward than first modelled, ears 45.

## Left
- Curls tighter than drawn; body depth guessed. **He stays still**: a real child, no fight, no powers, no wardrobe, unless the owner asks for more in so many words.
