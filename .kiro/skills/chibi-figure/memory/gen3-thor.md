---
id: gen3-thor
name: Hammer hero with a winged helmet
date: 2026-12-25
kind: licensed, fan art
input: one 3/4 drawing, 400 x 500
module: cast/gen3.py
moves: 12
outline: 0.957
triposr: 0.948/22.1
colour: 16.2
start_from_it_when: one picture only, with steel, a cape, wings or hair in big locks
---

## Asked
Four times: TripoSR alone, then the modeller, then "the head is not even the same", then lock, wings, boots and back.

## Do it again
`$PY` is `~/.venvs/bpy/bin/python`, from `ai/`. `-m morpho.cast.gen3 - OUT.blend` (parts apart with `--parts head`, `helmet`, `body`, `cape,hammer`, then `morpho.join`); paint: `-m morpho.drawnpaint OUT.blend ../references/gen3-thor/src/thor_ref_cut.png morpho/cast/gen3-pins.json PAINTED.blend`. Moves: `cast/hammer.py`.

Place (`chibi-decor/sets.py`): marteau: a ring of standing stones under a storm.

## What worked
- Edges of each lock, wing and boot read under a grid and sent back through `drawnpaint.camera` at their depth.
- The hammer's pose fitted on its drawn silhouette (0.84 to 0.94).
- Coarse whole build in one minute with a red and blue overlay; the full build only when it is clean.
- The drawing's own light divided out of the steel and written as a room it mirrors.

## What failed, and what fixed it
- Face judged at the drawing's size: too round and 18 pixels too long. Read it eight times larger.
- Grey steel in a studio never looks painted: `morpho.drawnpaint`.
- Meshes wound inside out painted nothing: orient them first.
- Red hair at the back from the one orange lock: `borrow` the front tone.
- Squared dome swallowed the brow bosses; wings were spikes from the side: check the profile against TripoSR's.

## Numbers to reuse
- Drawing seen from 21 degrees. Eye ball radius 125 for a half opening of 70, turned 19 degrees outwards, one iris offset for each eye.
- Quantised GLB: a third smaller.

## Left
- The red hollow of the drawn left hand; straps and skirt; profile and back are guesses.
- Fight version (`chibi-animate` § 5m, 2027-01-02): `--picture 1344 --normals 672 --store 150000 --face 1.6`, 3.83 MB, 39,872 triangles at the worst moment. Open to the duel alone by the owner's word (spec 20, rule 4.1); the full model stays private. His whirl has corners from very near.
