# Generation 16: Tany, the listener

**Not MIT for her look.** The owner sent a character sheet (four views of the whole figure, six heads); who made it is not known. The sheet and every cut-out of it stay out of this repository.
She is treated as an invented character and kept in the moderators' gallery: not in the public song cast. In the arena page since 2026-12-30, at the owner's request, with a line that says where her look comes from.
The chibi's drawing, the model, the name (*tany*: earth, in Malagasy), the powers, the moves and the place were made here. Earth powers of known animation and films were read about for their grammar only
(a rooted stance, a stamp that wakes a stone and a second blow that sends it, walls, spikes, a giant of rock): no technique, name, costume or pose was copied.

| Path | What |
|---|---|
| `src/sketch.py`, `jobs.json`, `jobs2.json`, `assemble.py` | first drawing on the scouts' body, what `ai/refine.py` was asked, how the best parts were joined |
| `src/face.py`, `repaint.py` | the face measured on the sheet (lids, irises, creases, brows, nose, lips, fringe), then put back on the drawing with the sheet's colours |
| `src/drawing.jpg`, `cut.png`, `head_enlarged.jpg` | the drawing the model is measured on |
| `src/photos/`, `CREDITS.md` | basalt, red needles, amethyst, quartz, cracked earth, looked at before the powers (CC BY 2.0) |
| `src/imagined/` | the model from every side |
| `triposr/full.glb` | TripoSR's mesh, made before the modelling |
| `morpho/` | `comparison.jpg`, `front.jpg`, `model/tany.glb` |
| `animated/` | `tany.glb` (twelve moves), `moves.jpg`, `detail.glb`, `set.glb`, `wear.glb` |
| `brief.json` | angle, pose, gaze |

| | Outline | Colour distance |
|---|---|---|
| Model | 0.925 | 15.6 |
| TripoSR | 0.905 | 16.1 |

Guessed: the top of the head under the braid, the palms, the soles, the coat's lining. The skirt has opaque shorts under it.

Rebuild, from `ai/`: `$PY -m morpho.parallel gen16 OUT.blend --shots front,quarter,side,back` (5 minutes; the head alone takes 4), `$PY -m morpho.export OUT.blend full.glb`.
From `chibi-animate/`: `motion.lighten full.glb light.glb --ratio 0.04 --least 3600 --keep head=0.12,eye_l=0.3,eye_r=0.3`, `motion.check tany`, `motion.build tany`, `motion.detail`, `motion.wear tany --ratio 0.3 --least 700`.
Place, from `chibi-decor/`: `bake.py OUT tany`. The stones are `chibi-animate/motion/earth.py`; "rooted" stone (not drawn under the floor) is `vUnder` in `apps/web/src/xr/chibi-effects.ts`.
Moves: raised by basalt columns; the stone tram; inside the geode; a stair for each step; wake, sweep, rise; the forest of needles; the basalt organ; the mountain gets up; the little one.
