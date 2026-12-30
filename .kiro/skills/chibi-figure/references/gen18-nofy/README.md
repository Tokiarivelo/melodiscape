# Generation 18: Nofy, the other world

**Not MIT for her look.** The owner sent an advertisement that shows a woman's head in profile with a headset. The picture, its crops and every picture that shows it beside the model stay out of this repository.
She is kept in the moderators' gallery: not in the public song cast, not in the shared arena page.
The chibi's drawing, the body, the clothes, the name (*nofy*: dream, in Malagasy), the powers, the moves and the place were made here. The grammar of illusions in films and games was used (believe first, doubt after; copies; a room
that turns; glass that breaks when it is over): no technique, sign, eye, name or pose was copied.

| Path | What |
|---|---|
| `src/sketch.py`, `jobs.json` | first drawing on the scouts' body, what `ai/refine.py` was asked |
| `src/face.py`, `repaint.py` | the profile measured on the photograph and carried to a chibi's face, then laid back on the drawing |
| `src/drawing.jpg`, `cut.png` | the drawing the model is measured on, made here |
| `src/imagined/` | the model from every side |
| `triposr/full.glb` | TripoSR's mesh, made before the final modelling |
| `morpho/` | `comparison.jpg`, `front.jpg`, `model/nofy.glb` |
| `animated/` | `nofy.glb` (twelve moves), `moves.jpg`, `detail.glb`, `set.glb`, `wear.glb` |
| `brief.json` | angle, pose, gaze, the signs that make her |

| | Outline | Colour distance |
|---|---|---|
| Model | 0.895 | 20.7 |
| TripoSR | 0.871 | 19.9 |

These numbers are taken against the drawing, which is a chibi. The likeness was judged by eye beside the photograph, at its own camera (`morpho.photoangle`, azimuth -72, height 2, lean -13).

Guessed: the front view, the other side of the head, the back, the body and the clothes (they go on from the silver cloth seen at her neck).

Rebuild: the commands are in `../../memory/gen18-nofy.md`. Place, from `chibi-decor/`: `bake.py OUT nofy`.
Moves: she loads; three of her; a thousand wings; the corridor; swipe, elsewhere, shut; try it on; the room that isn't there; you never took it off; was it real?
