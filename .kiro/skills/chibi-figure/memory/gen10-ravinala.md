---
id: gen10-ravinala
name: Kapiteny Ravinala, captain from Madagascar
date: 2026-12-25
kind: original
input: none: a sketch by script
module: cast/gen10.py
moves: 12
outline: 0.960
triposr: 0.933/19.4
colour: 12.4
start_from_it_when: an original hero with a uniform, a shield, dark skin, or drawn lips; the best outline so far
---

## Asked
First a protected captain, then "a Malagasy captain, change the costume, the colour and the shape of the shield".

## Do it again
`$PY` is `~/.venvs/bpy/bin/python`, from `ai/`. `ai/sketch.py`, `ai/refine.py` at 0.45, `-m morpho.cast.gen10 - OUT.blend`, `morpho.facescore ... --who gen10`. Moves: `cast/ravinala.py`.

Place (`chibi-decor/sets.py`): ravinala: the avenue of the baobabs at sunset.

## What worked
- Hand-placed shapes refined at 0.45 with no picture as a prompt.
- Sash, collar, shield and medals drawn on the body's front in the picture's own pixels, laid on by the camera.

## What failed, and what fixed it
- Helmet edge measured without its perspective: forehead bare.
- Tunic closed under the collar: green in the neck.
- Shoulder boards flat and buried: bend and raise them.
- Two TripoSR at once: out of memory.

## Numbers to reuse
- Line gaps in pixels: eyes 0.9, brows 0.7, nose 3.1, mouth 0.9, jaw 3.1.
- Fight version (`chibi-animate` § 5m, 2027-01-01, `--picture 1792 --normals 896`): 3.53 MB, 39,115 triangles at the worst moment, outlines the same at 99.4 / 98.9 / 98.1 %. Its fireflies had vanished and its dome had corners: a distance for each move. Short moves: 71 clips, no work of its own. Set 1.37 to 1.13 MB.

## Left
- Smoother folds than drawn; profile, back and the arm behind the shield are guesses.
