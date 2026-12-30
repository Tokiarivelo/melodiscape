---
id: gen11-feo
name: Feo, headphones and a music player
date: 2026-12-25
kind: original
input: none: a sketch by script
module: cast/gen11.py
moves: 12
outline: 0.890
triposr: 0.862/20.6
colour: 13.8
start_from_it_when: headphones, buns, a hoodie, a cable, or powers made of notes
---

## Asked
A chibi with headphones and a music player, one power about music with notes.

## Do it again
`$PY` is `~/.venvs/bpy/bin/python`, from `ai/`. `-m morpho.cast.gen11 - OUT.blend`, `morpho.export`; from `chibi-animate/`: `motion.lighten`, `motion.build feo`. Moves: `cast/feo.py`, notes in `motion/shapes.py`.

Place (`chibi-decor/sets.py`): feo: a stage with its loudspeakers and rays.

## What worked
- The same way as gen10, with `cast/traced.py` as it was.
- Camera angle found from the ellipse of the record under the feet.

## What failed, and what fixed it
- Step under the chin, not in the shape: the mesher skipped blocks of a bent field; `kit.mesh` follows the surface now.
- The generator turned the player into a camera, a cup, an ice cream in the imagined views: never take a prop from them.
- Red light on brown skin: lower the lamp's strength before its place.
- The hoodie's side rose with the arm: sleeves unpicked by `SEW` (chibi-animate § 5k).

## Numbers to reuse
- Camera 4 degrees above, not 10.
- Fight version (`chibi-animate` § 5m, 2026-12-30): 4.00 MB (19.1), 8 primitives, 38,138 triangles at the worst moment (809,603): body 21,471 / 10,305 / 4,294 by level, face 619, effects 16,048 at most (ultimate, 2.5 s). Outlines the same at 99.2 / 98.5 / 97.1 %. Seen only from near: heads of notes with facets, blocks with sharp corners, 24 sides on the large record.
- Short moves of the duel (`motion.fight.moves`): 0.30 MB, 27 clips, no work of its own for the figure; the player stays in the right hand.

## Left
- A hand that holds something does not open; profile and back are guesses.
