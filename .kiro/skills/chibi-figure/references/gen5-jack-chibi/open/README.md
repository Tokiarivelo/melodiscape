# Jack, open arms (spec 19, task 2.55)

Personal likeness of the repository owner, committed at their request, **not MIT** (see `../README.md`). Same head as v4; new arms, two real hands, shirt opened, so that he can move.

| File | What |
|---|---|
| `src/` | the sketch over the sheet's figure, the refined drawing, the cut |
| `triposr/full.glb` | TripoSR's mesh of the drawing |
| `comparison.jpg` | drawing, model, TripoSR (`morpho.deliver`): outline 0.932 (TripoSR 0.899), colour 14.1 (16.9) |
| `model/` | `jack_open.glb` (web), `jack_open_120mm.stl.zip` (print) |
| `animated/` | `jack.glb` (skeleton, fingers, brows, twelve moves), `moves.jpg` |

Rebuild, from `ai/`: `$PY -m morpho.cast.gen5 ../references/gen5-jack-chibi/src/sheet.png OUT.blend --pose open`; `--pose crossed` (default) is the figure of the sheet.
