# What keeps a generation from being perfect (owner's question, 2026-12-24)

Found by comparing generation 5 with its sheet on five views instead of two. Fixed = in the code or the skill since task 2.44.

## The code

| Was wrong | Effect on the figure | Now |
|---|---|---|
| No step compared the sheet's drawings with each other; tables mixed rows of the posed figure and of the panels | chin, mouth and ears could never fit all views | fixed: `morpho/panels.py` |
| Control on the front and the profile only, on skin only | hair 40 to 80 units too big from the back and in three-quarter, unnoticed | fixed: `morpho/boards.py`, five views, three materials |
| The score fitted its own scale and camera | 0.922 with a head too small and a plinth 86 high instead of 65 | fixed: the camera is computed |
| The sheet's camera looks down 6.5 degrees; tables ignored it | arms, hand, shoes and prints 10 to 15 px off | fixed: `lift()`, `seen()` |
| The head's turn faded out above the chin | jaw left behind, one cheek missing | fixed, with a test |
| Head pose typed by eye | eyes 14 px off | fixed: `morpho/posefit.py`, 0.5 px |
| One hair recipe for everybody (flat coils) | "wire roses" instead of curls | fixed: `hair.STYLE = "ringlets"` |
| Gaps were read by a person and typed back | slow, and never on hair | fixed: `morpho/calibrate.py` |
| Prints were vertex colours on a coarse mesh | ragged letters | fixed: `decal`, finer plinth wall |
| Character modules overwrite the tables of `head.py` and `hair.py` | two characters cannot be built in one process; a table that is forgotten is the child's | **open**: pass a character object |
| One person's numbers stay in code (`gen5.py`) | a new character is still hours of reading tables | **open**: tables measured by `panels.py` |
| The face photo is one front projection | cheeks and temples in one tone; pores only in front | **open**: project the profile too |

| The profile was taken for 90 degrees, the three-quarter for 45 or for the pupils' ratio | nose flattened, far cheek pushed out, ears and hairline 40 units too far back | fixed: `morpho/angles.py` (66 and -27), `rectify.py` redraws them |
| Nothing forced the angles to be checked | a drawing that shows the other side of the face still went in as a profile | fixed: `morpho/tilt.py`, two independent measures; `boards` and `lineup` refuse to run without its `angles.json` |
| Two drawings mixed on a redrawn view | double nostrils, ghost eyes at 45 degrees | fixed: one drawing rules each view (`rectify.distance`), the others only fill |
| Generation 5 wore a child's head, pushed row by row onto its outlines | a bump on the cheek, boxes at the temples, hidden by the photo | fixed: `morpho/oval.py`, a head from its own outlines, tested at six angles |
| The clay was looked at in Cycles, minutes a view, so rarely | the bump was delivered | fixed: `morpho/turn.py`, every angle in 15 s |
| The photo kept the old head's scale | lips and nostrils painted 7 units under the sculpted ones | fixed, with a test |
| The five-view score weighs whole heads | generation 8's face was wrong (eyes, cheeks) with a fair score | fixed: `morpho/closeface.py`, the face alone at each true angle |
| No outline draws a cheek | a flat front plate that fits every line | fixed: `oval.CHEEK`, judged in clay at 29 and 61 degrees |
| Every tool held generation 5's head height | generation 8 measured at the wrong scale | fixed: `boards.use(who)` |
| Between two outlines the surface was a guess | flat brow, no eye sockets | fixed: `morpho/prior.py`, relief borrowed from TripoSR |

| A person was judged from the front, on a drawing made here | the figure fitted the drawing and was nobody (gen16's first face, gen18's refined drawing) | fixed: `morpho/photoangle.py`, `RESEMBLANCE.md` |

## TripoSR against the modeller (owner's question, same boards, same angles)

| | outline, 4 head views | skin | better at |
|---|---|---|---|
| TripoSR from the face drawing (head alone) | 0.941 | 0.741 | brow, sockets, temple to cheek, lumps of the hair; two minutes, no table |
| TripoSR from the three-quarter | 0.913 | 0.680 | - |
| TripoSR from the profile | 0.889 | 0.662 | the profile's own line |
| the modeller, with TripoSR's relief | 0.958 | 0.736 | chin, nose, lips, lids, ears, every outline, separate parts, print file |

- The old TripoSR runs used the **whole figure**: the head had a quarter of its grid. Given the head alone it is another tool. Always cut the head.
- It sees one drawing: the drawing's own outline is right, the rest is a guess. Its chin ends 25 units too high (the goatee becomes neck), its nose is a
  point, eyes have no white, the lips are paint.
- Relief agreement with the measured head: eyes r = 0.79, forehead 0.71, jaw 0.91, brow 0.28, mouth and chin none. So: borrow the first, never the last.
- Two heads must agree before anything is borrowed; the profile's head disagrees with the others on the face and is left out.

## The skills

| Was wrong | Now |
|---|---|
| `SKILL.md` was 125 KB, loaded at each start; the useful part was 7 KB in the middle | one path, under 20 KB; `LEGACY.md`, `LOG.md` |
| Three sections each said they were the default (2b, 2c, 2e), `rules.md` a fourth thing | one default; the others say they are not |
| "Grid sheet first" drew lines but never asked whether the drawings agree | gate 2, before any 3D |
| "Compare on every angle" without a tool for the back and three-quarter | gate 5 |
| Nothing asked whether a "profile" is a profile | gate 2, steps 5 and 6 |
| Stop rule IoU >= 0.90, already reached by a figure the owner refused | stop when a round no longer moves the mean, and after looking side by side |
| Lids and mouth painted on a coarse skin: saw teeth; no brows at all | lines are thin parts with a fine mesh (`cast/traced.py`) |
| Eyes were balls: pits at the corners in profile | the eye follows the lids' surface |
| Both eyes mirrored, one generic iris | each eye read on its own on the enlarged head |
| A character with one drawing was scored on its outline only | `morpho.facescore`: eyes, brows, mouth, jaw, colour of the face alone |
| Part skills point at `ai/parts/` | said in each entry point; checks stay valid |

## The prompts

See `PROMPTS.md`: our sheets are posters, not model sheets. **This is now the largest limit**: with the drawings up to 13 % of a head
apart, no model can lie on all of them. The best next step for a closer likeness is a new sheet, not more rounds.
