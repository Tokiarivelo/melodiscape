---
id: gen13-vavahady
name: Vavahady, the teleporter with ten rings
date: 2026-12-25
kind: original
input: free photographs of objects, then a sketch by script
module: cast/gen13.py
moves: 12
outline: 0.920
triposr: 0.841/17.9
colour: 19.8
start_from_it_when: a long open coat, swept hair, a beard, rings or things that leave the body, doors in the air
---

## Asked
"A teleporter, a combination of" three film heroes "and the ten rings, download pictures". Made as an original from the archetypes.

## Do it again
`$PY` is `~/.venvs/bpy/bin/python`, from `ai/`. `references/gen13-vavahady/src/sketch.py`, `ai/refine.py` at 0.42 and 0.50, `assemble.py`, refine at 0.24, `-m morpho.cast.gen13 OUT.blend`, `morpho.export`; then `motion.lighten full.glb light.glb --ratio 0.04`, `motion.build vavahady`, `motion.wear vavahady`. Moves: `cast/vavahady.py`, doors: `motion/doors.py`.

Place (`chibi-decor/sets.py`): vavahady: a dial of stone and doors between two places.

## What worked
- Drawing on the scouts' body: their joints, hands, trousers and boots served again.
- Pictures with author and licence from Open Images, when other picture sites are closed.
- One joint a ring; a door is a rim, a night and an edge of sparks.

## What failed, and what fixed it
- Arc on the cheek: the eyeball's bulge ended at once on a narrow jaw: `fade` in the face file.
- Bare skull between the locks: three locks a side from the temples; roots 15 under the hair.
- Saw teeth on a painted border: a ribbon, its own part.
- A tall door that rolls leans: no roll.
- A worn ring has no place in the air: `settle` gives it one, or it goes through the floor.
- 460 000 points of effects: fewer seeds, 74 000.
- The coat rose with the arms: `SEW`. A boot drawn up behind came through its back: a long hem follows the shins (chibi-animate § 5k).

## Numbers to reuse
- Light file ratio 0.04; a clip higher than 1.4 needs its own `view`.
- Fight version (`chibi-animate` § 5m, 2027-01-01): `--picture 1536 --normals 768 --store 112000`, 3.94 MB, 33,347 triangles at the worst moment, outlines the same at 99.2 / 98.5 / 97.5 %. 357 effects: the heaviest of the cast, doors and shock rings repeated 31 and 42 times; the doors were octagons until a glow was measured as a line. Short moves: 71 clips, no work of its own. Set 1.88 to 1.25 MB.

## Left
- Profile and back are guesses; no print file.
- The long coat was rolled up between the legs in the somersaults, and the new side of 2.116 had a hole over the shirt: cloth joints and a seam that passes between shirt and belt (chibi-animate § 5k, 5l).
