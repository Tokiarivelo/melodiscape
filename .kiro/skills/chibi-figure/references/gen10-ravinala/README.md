# Generation 10: Kapiteny Ravinala, a captain from Madagascar

An **original character** (spec 19, task 2.52): red helmet with zebu horns and the golden fan of the ravinala (the traveller's palm), green tunic, ivory sash after the lamba,
woven belt, a pointed shield in white, red and green. The owner had shown a well-known comic-book captain and asked for a Malagasy one with another costume, other colours and another
shield: no picture of that character was given to any tool, and nothing of its costume (star, stripes, blue, round shield) is used.

| Folder | What |
|---|---|
| `src/` | `first_sketch.png` painted by a script from hand-placed shapes, `drawing.png` the same refined by a local open-source image generator, head and body enlarged, the cut, four imagined views |
| `triposr/` | TripoSR's mesh of the cut, reduced |
| `morpho/` | every angle, close-ups, drawing / model / TripoSR at the same angles |
| `morpho/model/` | `kapiteny_ravinala.glb` (24 MB, colours) and `kapiteny_ravinala_120mm.stl.zip` (one closed piece, 61 × 46 × 120 mm) |
| `animated/` | `kapiteny_ravinala.glb` (17 MB, skeleton, moving face and eight moves with their powers, skill `chibi-animate`), `moves.jpg` every move |
| `brief.json` | angle, pose and gaze read before modelling (`morpho.brief`) |

Rebuild, from `ai/`: `$PY -m morpho.cast.gen10 - OUT.blend`, then `$PY -m morpho.facescore OUT.blend ../references/gen10-ravinala/src/ravinala_cut.png SCORE.png --who gen10`.

Outline on the drawing 0.960 (TripoSR 0.933), colour distance 12.4 (TripoSR 19.4). Profile and back are guesses: one drawing exists. On `/chibi`: `?gen=gen10-ravinala&version=v1`.
