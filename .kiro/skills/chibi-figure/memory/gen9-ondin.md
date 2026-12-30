---
id: gen9-ondin
name: Ondin, lighthouse keeper
date: 2026-12-25
kind: original
input: one generated drawing, 1024 x 1280
module: cast/gen9.py
moves: 12
outline: 0.956
triposr: 0.881/15.6
colour: 13.2
start_from_it_when: one drawing of an original character, a turned head, a hat, a big coat or a lantern on a chain
---

## Asked
Better heads and faces, shown on an original character; then cheek, ear, hood and hand.

## Do it again
`$PY` is `~/.venvs/bpy/bin/python`, from `ai/`. `-m morpho.cast.gen9 - OUT.blend`; `-m morpho.facescore OUT.blend ../references/gen9-ondin/src/ondin_cut.png SCORE.png --who gen9`; `--only coat,cuff` for one piece. Moves: `cast/ondin.py`.

Place (`chibi-decor/sets.py`): ondin: a lighthouse on a rock in the sea.

## What worked
- Face lines traced on the enlarged head and laid on it along the sight lines, each a thin part (`cast/traced.py`).
- The head's pose solved from landmarks before modelling.
- A third of the colour distance was the light: `scene["rig"] = "right"`.

## What failed, and what fixed it
- An ellipse cannot hold a toy's cheek: `Rows` takes a fullness and a shift.
- A generic ear was never this one: its rim is points of the drawing.
- Hair through the hat: limit it in depth, under the hat's own form.
- Mouth line sunk in the skin: a broken line.
- The background remover ate the brim on the enlarged head: mask from the whole figure.
- The coat's side rose with the hand (a flying squirrel): sleeve and side were one surface. `SEW` unpicks it, a pocket stays on the coat (chibi-animate § 5k).

## Numbers to reuse
- Fight version (`chibi-animate` § 5m, 2026-12-30): 3.59 MB (16.3), 8 primitives, 39,824 triangles at the worst moment (486,040): body 21,808 / 10,467 / 4,327 by level, face 624, effects 17,392 at most (ultimate, 1.9 s). Outlines the same at 99.6 / 99.1 / 97.8 %. Seen only from near: the crease over the eye is broken, the mouth has steps.
- Short moves of the duel (`motion.fight.moves`): 0.27 MB, 27 clips, no work of its own for the figure; the lantern stays in the right hand; blows end beside the brim of the hat, which hides a fist at the face.
- Head turned -13, tilted -2.6, camera 5 above. Line gaps in pixels: eyes 1.7 and 0.7, brows 2.0, mouth 0.5, jaw 3.3.

## Left
- Thinner hood fold, no painted grain; profile and back follow TripoSR.
