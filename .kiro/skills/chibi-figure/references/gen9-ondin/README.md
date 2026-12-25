# Generation 9: Ondin, the lighthouse keeper

An **original character** (rain hat, yellow coat, green eyes, brass lantern), made to improve heads and faces (spec 19, task 2.50). The reference drawing was made
locally with an open-source image generator (`ai/gen_figurine.py`'s set-up, `LEGACY.md` § 2b); no existing character or person was given to it.

| Folder | What |
|---|---|
| `src/` | the drawing, its head enlarged (every line of the face was read there), the cut, four imagined views (TripoSR's mesh, turned) |
| `triposr/` | TripoSR's mesh of the cut, reduced |
| `morpho/` | the model: turn, close-ups, drawing / model / TripoSR at the same angles |
| `brief.json` | angle, pose and gaze read before modelling (`morpho.brief`) |

Rebuild, from `ai/`: `$PY -m morpho.cast.gen9 - OUT.blend`, then `$PY -m morpho.facescore OUT.blend ../references/gen9-ondin/src/ondin_cut.png SCORE.png --who gen9`
and `morpho.export` (GLB, STL 120 mm: one closed piece). The models are not kept here (23 MB and 148 MB).
