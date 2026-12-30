# Generation 11: Feo, headphones and a music player

An **original character** (spec 19, task 2.56): two puffs, coral headphones, a teal hoodie with a note, a music player in her right hand, a record under her feet. Her powers are music.

| Folder | What |
|---|---|
| `src/` | `first_sketch.jpg` (hand-placed shapes, `ai/sketch.py`), `drawing.jpg` (the same refined by the local open-source image generator, `ai/refine.py`), the head enlarged, the cut, the imagined views and what they were painted from |
| `triposr/` | TripoSR's meshes, whole figure and head alone |
| `morpho/` | `comparison.jpg` (drawing, model, TripoSR, `morpho.deliver`), `model/feo.glb` (web), `model/feo_120mm.stl.zip` (print, one closed piece, 68 × 56 × 120 mm) |
| `animated/` | `feo.glb` (skeleton, fingers, brows, twelve moves), `fight.glb` the same for a duel (4 MB, `chibi-animate` § 5m), `moves.jpg` |
| `brief.json` | angle, pose and gaze read before modelling |

Rebuild, from `ai/`: `$PY -m morpho.cast.gen11 - OUT.blend`, then `morpho.export`; animation, from `chibi-animate/`: `$PY -m motion.lighten`, `$PY -m motion.build feo`.
Outline on the drawing 0.890 (TripoSR 0.862), colour distance 13.8 (TripoSR 20.6): the drawing is in perspective, seen from above; the comparison is not. Profile and back are guesses.
