# Generation 15: Landy, the painter of dragons

**Not MIT for her look.** The bust she starts from (long dark bob, magenta under it, black silk with a white collar) is an advertisement picture the owner sent (spec 19, task 2.64). The picture belongs to its maker and is not here.
The whole figure, the skirt, the sword, the dragons and the moves were drawn and made here. "Breaths" of water, ember and ink are our own forms: no technique, name, costume or dragon of an existing series was copied.

| Path | What |
|---|---|
| `src/sketch.py`, `sketch.jpg` | first drawing on the scouts' body (`ai/sketch.py`) |
| `src/jobs.json`, `jobs2.json`, `assemble.py` | what `ai/refine.py` was asked, and how the best parts were joined |
| `src/drawing.jpg`, `cut.png`, `head_enlarged.jpg`, `face.py` | the drawing the model is measured on, and the face read on it |
| `src/photos/`, `CREDITS.md` | dragons of temples and fountains, looked at before the dragon (CC BY 2.0) |
| `src/imagined/`, `morpho/front.jpg` | the model from every side |
| `triposr/full.glb` | TripoSR's mesh, made before the modelling |
| `morpho/` | `comparison.jpg`, `model/landy.glb` |
| `animated/` | `landy.glb` (twelve moves), `moves.jpg`, `wear.glb` |
| `brief.json` | angle, pose, gaze |

| | Outline | Colour distance |
|---|---|---|
| Model | 0.867 | **18.7** |
| TripoSR | **0.903** | 19.4 |

TripoSR's outline is better: the sword hangs straighter here than drawn, and the base is seen lower.

Rebuild, from `ai/`: `$PY -m morpho.parallel gen15 OUT.blend --split "head,eye,lash,crease,brow,mouth,hair,hat|top,bottom,shoes,hand_,prop,plinth" --shots front,quarter,side,back`, `morpho.export`.
From `chibi-animate/`: `motion.lighten full.glb light.glb --ratio 0.04 --least 3600 --keep head=0.12,eye_l=0.3,eye_r=0.3`, `motion.check landy`, `motion.build landy`, `motion.wear landy --ratio 0.3 --least 700`.
The dragon is `motion/dragon.py`, its two tones and scales are the `cel` branch of `apps/web/src/xr/chibi-effects.ts`.
Moves: painted by an ink dragon, down from the river dragon, the ink circle, petals; three breaths; the breath of the river; the breath of the ember; the living painting (three dragons); a small dragon that sneezes.
