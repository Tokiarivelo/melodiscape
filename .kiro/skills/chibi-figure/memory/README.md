# Memory of the generations: read this before the first drawing, write in it after the last check

An agent starts with no memory. This folder is it. **`RECIPE.md` is the whole way, command by command, from the picture to the arena: follow it.** **Before**: read `INDEX.md`, open the one or two cards that look like what is asked, and
search a symptom with `python3 ai/memory.py find WORD` (it also searches `LOG.md`). **After**: `python3 ai/memory.py new GEN`, fill the card, `python3 ai/memory.py index`,
`python3 ai/memory.py check` (a test fails when a generation has no card).

A card holds what to reuse: the commands, the numbers, what failed and what fixed it. The story goes to `LOG.md`. A correction asked later by the owner changes the card, it does not add a second one.
Write a number only when it was measured, and say with which ruler.

## Which way for which request

| Asked | Way | Card |
|---|---|---|
| A full sheet (face, profile, back, figure) | reconcile the drawings, true angles, then model | gen5, gen8 |
| One picture only | TripoSR first, imagined views, trace the face on the enlarged drawing | gen9, gen3, gen14 |
| A bust, or a hidden part | draw the whole figure first, then as one picture | gen15 |
| No picture, a new character | sketch by script, refine with the local generator, then as one picture | gen10, gen11, gen13 |
| Variants or outfits | one body once, clothes as loose pieces | gen12 |
| A character like a protected one | an original one from the archetypes; say so; none of their names, costumes, moves or pictures | gen10, gen13 |
| A real person | their own wish only, nothing in git before they ask; a child: no fight, no powers, no wardrobe | gen5, gen8 |
| A body of true proportions, not a chibi | the same gates at 7.4 heads; eyes, iris and brows measured first: the outline does not see them | gen17 |
| It must move, or have powers | skill `chibi-animate`; one idea first, all moves from it | gen10, gen13, gen14 |
| A sheet with a realistic face, to be a chibi that resembles | measure every line on the sheet, one table, one factor a direction; compare side by side | gen16 |
| A photograph of a face, a striking likeness, a profile only | `RESEMBLANCE.md`: signs first, shares of the profile kept, judged at the photograph's own camera | gen18 |
| Illusions, copies of the figure, neon frames, glass that breaks, butterflies | `chibi-animate` § 5h3 | gen18 |
| Stone, crystals, a giant | `chibi-animate` § 5h2 | gen16 |
| A dragon, a brush stroke, a look of Japanese animation | `chibi-animate` § 5h | gen15 |
| A picture that belongs to somebody else (advertisement) | make it, "not MIT", the picture never in git | gen14, gen15, gen18 |

## What came back in almost every generation

1. **Colour hides shape.** Look at grey clay from every angle before any paint (gen5: a bump; gen8: no nose at all).
2. **A panel is rarely drawn at the angle it claims**: "profiles" were at 61 and 66 degrees. Measure (`morpho.tilt`), redraw straight, then model (gen5, gen8).
3. **Read the drawing enlarged eight times under a grid.** At its own size the face is judged, not measured (gen3, gen9).
4. **Send lines through the drawing's camera** to the depth of the part, never type them by eye (gen3, gen9, gen10).
5. **Face lines are thin parts of their own**, not colour on a coarse skin: saw teeth otherwise (gen9). Same for a border on cloth (gen13).
6. **The eye is flush with the lids**, and its bulge dies out before the jaw (gen9, gen13).
7. **Hair grows from the skull**: roots sunk under the surface, a dark cap below, no bare gap at the temples (gen8, gen13).
8. **TripoSR gives depth and the unseen, never the face.** Its outline is beaten when thin things are not held out (gen9 to gen13); with a staff or wings it wins (gen3, gen12).
9. **The mean score does not see a face.** Use `morpho.closeface` or `morpho.facescore`, then your eyes (gen8).
10. **One heavy program at a time**: two TripoSR, two Cycles or two image generators run out of memory (gen8, gen10).
11. **An imagined side or back view invents props**: use it for hair and thickness only (gen11).
12. **An old bundle hides a mistake**: after a change of the viewer, bundle again and see that it did not stop (gen15).
13. **What the drawing lacks must be held out of the score** (a base cost 0.07, gen14).
14. **The checks pass and it is still wrong**: open the picture of every angle and every move before saying done (gen12).
15. **A likeness is judged at the photograph's own camera**, not from the front: `morpho.photoangle`, from the first round (gen18).
16. **The image model's face is nobody's**: the measured face is laid back over its drawing by script (gen16, gen18).
