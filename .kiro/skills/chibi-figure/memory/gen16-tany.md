---
id: gen16-tany
name: Tany, the listener
date: 2026-12-30
kind: third-party look (a character sheet, author not known); powers, moves and place original; not MIT
input: one sheet, four views of the figure and six heads, not kept
module: cast/gen16.py
moves: 12
outline: 0.925
triposr: 0.905/16.1
colour: 15.6
start_from_it_when: long straight hair with a swept fringe, earmuffs, a scarf, a pea coat, a pleated skirt, a realistic face to carry to a chibi, or powers of stone and crystal
---

## Asked
"Add a chibi of this person, and as a power the element of earth; download and look for earth powers in anime and films", then: "improve the face a little, I want a very close resemblance with the original".

## Do it again
The whole way is in `RECIPE.md`. Sheet to chibi: `references/gen16-tany/src/sketch.py`, `ai/refine.py` with `jobs.json`, `assemble.py`, `jobs2.json`, then `face.py` (measures) and `repaint.py` (puts the measures on the drawing). Model, from `ai/`: `$PY -m morpho.parallel gen16 OUT.blend --shots face,front`.
From `chibi-animate/`: `motion.lighten full.glb light.glb --ratio 0.04 --least 3600 --keep head=0.12,eye_l=0.3,eye_r=0.3`, `motion.build tany`. Stones: `motion/earth.py` and `xr/chibi-stone.ts` (skill `chibi-animate` § 5h2): first drawn flat with an ink line, refused by the owner as a cartoon, remade in lit matter.

Place (`chibi-decor/sets.py`): tany: a pavement of basalt among red needles, a mountain that sleeps with muffs on its ears.

## What worked
- **A realistic face carried to a chibi by one table**: each line read on the enlarged sheet, then one factor for width and one for height (eyes 1.14 and 1.50, mouth 0.58 and 0.51 of the sheet's pixels). The resemblance is in the shape of the lids, how much of the iris they cover, the straight brows, the way the fringe is swept.
- The drawing repainted from the same table, so drawing and model cannot disagree.
- Sheet and render side by side at one size: five faults seen in a minute that each picture alone had hidden.
- Clothes and head built apart: a new face costs four minutes, not eight.

## What failed, and what fixed it
- The generator's face was pretty and nobody: replaced by the measured one.
- Full red lips, round eyes, black brows, no pink: "a doll". Mouth 15 % lower in height and paler, eyes 1.66 to 1.50 times the sheet, brows brown and matt, blush twice as strong.
- Earmuffs drowned in the hair: hair pressed in under them, the cups taken out of the hair's volume.
- Fur as crumbs in the air: noise along the hair, from the ring outwards.
- The giant, the geode and the crystals all black: a soft glow in the same mesh. A glow is an effect of its own.
- Columns seen through the floor before they came up: stone is now "rooted" in the viewer.
- The giant stood where she stands: 1.1 behind.

- An ultimate that waited 4.5 s for its giant: the rival must feel something before 2 s (a test says so). The third knock now holds them in a ring of columns while it gets up.
- `set.glb` 4.4 MB: 750 paving stones of five rings each. Three rings and no underside.

## Numbers to reuse
- Head 4 minutes at full fineness, body 80 s; full model 2.7 million points at `--fine 0.65`.
- A blow of stone: 0.1 s up, 5 % too high, 0.1 s back.

## Left
- Palms, soles and the top of the head are guesses. The faint freckles of the sheet are not there: the skin's mesh is too coarse for them. No print file. Never judged on a real phone.
- Shown on the owner's page "L'atelier" (list `owner` of `making-stage/atelier/catalogue.json`): private only. Coat measured with `motion.cloth`: `web` 0.024, no seam to unpick.
- Mended for the cloth joints (chibi-animate § 5l): the pleated skirt covers a raised thigh.
- Fight version (`chibi-animate` § 5m, 2027-01-02): `--picture 1472 --normals 704 --triangles 23000 --store 82000 --face 2.4`, 3.89 MB, 37,065 triangles at the worst moment, outlines the same at 98.5 / 97.8 / 95.7 %. Stone keeps its picture and its shadow. Open to the duel alone by the owner's word (spec 20, rule 4.1).
