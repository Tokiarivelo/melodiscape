# Generation 13: Vavahady, "the doorway"

**An original character** (spec 19, task 2.60). The owner asked for a teleporter who would combine three film and comic heroes and "the ten rings", with pictures downloaded. Kept: three archetypes (one who opens doors in the air, a
tired exorcist in a long coat, a fighter with ten rings). Not kept: any name, costume, emblem, gesture or picture of those heroes, whose owners keep the rights. The sites that show their pictures are also closed to this session.

| Path | What |
|---|---|
| `src/photos/`, `CREDITS.md` | five free photographs looked at first: two long coats, a bangle, sparklers, a grinder's sparks (CC BY 2.0, no person shown) |
| `src/sketch.py`, `sketch.jpg` | first drawing, on the scouts' proportions (`ai/sketch.py`) |
| `src/refine-1.json`, `assemble.py`, `refine-2.json` | what `ai/refine.py` was asked, and how its best parts were joined |
| `src/drawing.jpg`, `cut.png`, `head_enlarged.jpg` | the drawing the model is measured on |
| `src/imagined/` | TripoSR's mesh turned straight: face, quarter, side, back |
| `triposr/full.glb` | TripoSR's mesh, made before the modelling (32 s) |
| `morpho/` | `comparison.jpg` and `model/vavahady.glb` |
| `animated/` | `vavahady.glb` (twelve moves), `moves.jpg`, `wear.glb` (his clothes and rings for the wardrobe) |
| `brief.json` | angle, pose, gaze |

| | Outline | Colour distance |
|---|---|---|
| Model | **0.920** | 19.8 |
| TripoSR | 0.841 | 17.9 |

Rebuild, from `ai/`: `$PY -m morpho.cast.gen13 OUT.blend`, `morpho.export`; from `chibi-animate/`: `motion.lighten full.glb light.glb --ratio 0.04`, `motion.check vavahady`, `motion.build vavahady`, `motion.wear vavahady`, `motion.still vavahady`.
Faster: two processes, `--only head,eye,lash,crease,brow,mouth,beard,hair,plinth` (200 s) and `--only top,bottom,shoes,gloves,hand` (170 s), then join.
Moves: the door of ten rings, three doors, the door in the ceiling, up through the floor; a combo from three places; the ten rings; everywhere at once; ten rings, no way out; he forgot to bow.
Guessed: profile and back (one drawing). Left out: the dark frog fastening of the drawing, replaced by horn buttons and two pockets.
