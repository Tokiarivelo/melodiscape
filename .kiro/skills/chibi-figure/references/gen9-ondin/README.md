# Generation 9: Ondin, the lighthouse keeper

An **original character** (rain hat, yellow coat, green eyes, brass lantern), made to improve heads and faces (spec 19, tasks 2.50 and 2.51). The reference drawing was made
locally with an open-source image generator (`ai/gen_figurine.py`'s set-up, `LEGACY.md` § 2b); no existing character or person was given to it.

| Folder | What |
|---|---|
| `src/` | the drawing, its head enlarged (every line of the face was read there), the cut, four imagined views (TripoSR's mesh, turned) |
| `triposr/` | TripoSR's mesh of the cut, reduced |
| `morpho/` | the model as it is now: turn, close-ups, drawing / model / TripoSR at the same angles |
| `morpho/model/` | `ondin.glb` (23 MB, colours) and `ondin_120mm.stl.zip` (one closed piece, 88 × 60 × 120 mm) |
| `morpho/v1/` | the first delivery (task 2.50), kept to compare |
| `animated/` | `ondin.glb` (16 MB, skeleton, moving face and twelve moves with their powers, skill `chibi-animate`), `fight.glb` the same for a duel (4 MB, `chibi-animate` § 5m), `moves.jpg` every move |
| `brief.json` | angle, pose and gaze read before modelling (`morpho.brief`) |

Rebuild, from `ai/`: `$PY -m morpho.cast.gen9 - OUT.blend`, then `$PY -m morpho.facescore OUT.blend ../references/gen9-ondin/src/ondin_cut.png SCORE.png --who gen9`
and `morpho.export` (GLB, STL 120 mm). `--only coat,cuff` rebuilds one piece, `--skip` leaves some out (four processes share a build).

Outline on the drawing 0.956 (TripoSR 0.881), colour distance 13.2 (TripoSR 15.6). Profile and back are guesses: one drawing exists. On `/chibi`: `?gen=gen9-ondin&version=v2`.
