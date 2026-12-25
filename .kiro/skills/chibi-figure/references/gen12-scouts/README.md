# Generation 12: five scouts, one boy

**Original characters** (spec 19, task 2.58) drawn as five variants in one picture given by the owner: `voninafo` (flower of fire), `fanilo` (lantern), `lokanga` (harp of mist), `jiro` (lamp), `rivotra` (wind).
One boy modelled once; each outfit is loose pieces, so anybody can wear them.

| In each folder | What |
|---|---|
| `src/` | the drawing, its cut, the head enlarged, `imagined/` (TripoSR's mesh turned straight: face, quarter, side, back) |
| `triposr/full.glb` | TripoSR's mesh, made before the modelling |
| `morpho/` | `comparison.jpg` (drawing, model, TripoSR at the same angle), `model/WHO.glb` |
| `animated/` | `WHO.glb` (twelve moves), `moves.jpg`, `wear.glb` (the pieces for the wardrobe) |
| `brief.json` | angle, pose and gaze, read on the drawing |

| | Drawn at | Outline | TripoSR | Colour | TripoSR |
|---|---|---|---|---|---|
| Voninafo | 24 | 0.834 | 0.905 | 23.9 | 20.1 |
| Fanilo | 24 | 0.839 | 0.837 | 24.8 | 19.8 |
| Lokanga | -12 | 0.835 | 0.862 | 24.0 | 21.3 |
| Jiro | 12 | 0.891 | 0.876 | 25.6 | 18.0 |
| Rivotra | 12 | 0.808 | 0.849 | 23.4 | 19.4 |

Rebuild, from `ai/`: `$PY -m morpho.cast.gen12 N OUT.blend --fine 1.0` (N 1 to 5; 0 is the boy alone), `morpho.export`; then from `chibi-animate/`: `$PY -m motion.lighten OUT.glb light.glb --ratio 0.055 --keep prop_wheel=0.6,top_emblem=1,prop_leaves=0.3`,
`motion.build WHO`, `motion.wear WHO`, `motion.still WHO`. A print file: `morpho.export OUT.blend FILE.stl` (not stored, 35 MB each).
Guessed: profiles, backs, the strings of the harp.
