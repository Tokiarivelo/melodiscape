# Prompts for a chibi that can be modelled

Replace `<...>`. Prompts are for the image generator the owner uses; the last one is for the coding agent.

## 1. The sheet to ask for

> Character model sheet for 3D modelling, one character: `<who, age, build, skin, hair, face, clothes, shoes, accessories>`, chibi
> proportions, head `<45>` % of the total height. **Eight drawings of the same sculpture**, not eight drawings of a similar character.
> Row 1, full body: front, left profile (exactly 90 degrees), back, front three-quarter (exactly 35 degrees). Row 2, head only, twice as large:
> the same four angles; in the profile only one eye, one brow and one nostril are visible, the nose stands clear of the cheek. Orthographic camera at eye level, no perspective, no tilt. In each row the top of the hair, the pupils, the
> mouth, the chin, the shoulders, the belt and the soles are on the same horizontal lines in every drawing. Head upright, looking straight
> ahead, mouth closed, neutral. Arms 30 degrees away from the body, palms towards the thighs, legs apart. Even flat light, no cast shadow, no
> rim light, no reflection. Plain light grey background (`#D0D0D0`). No text, no labels, no frames, no construction steps, no plinth.
> At least 4096 px wide, each head at least 1024 px high.

Then, in a second image, **the pose picture**: the same character with the pose wanted (arms crossed, plinth, name). The first gives the shape, the second only
the pose.

| What our sheets had | What it cost |
|---|---|
| A poster: one big posed figure, small heads around it, "creation steps" | heads of 280 px: an eyelid is 3 px, an ear rim 4 px |
| The big figure leans 9 degrees, turns 7 to 15, arms crossed | its measures need a pose fit; the chest and one hand are never seen |
| Each view drawn on its own | chin at 0.68, 0.72, 0.75 and 0.82 of the head height on four views of one face |
| Labels over the shoulders | the collar and the nape are hidden exactly where neck and shirt meet |
| No body in profile or from behind | depth of the body, back of the shirt, seat of the trousers: guessed |
| White background | white shoes, eye whites and the space between the legs look alike |
| Studio light and rim light | shadows and highlights enter the skin's colour |

## 2. Correcting a panel (after `morpho.panels` prints contradictions)

> Keep this character exactly. Redraw only the `<left profile>` head so that it is the same sculpture as the front view: top of the hair at row
> `<y0>`, pupil at `<y1>`, base of the nose at `<y2>`, mouth line at `<y3>`, chin at `<y4>`. Head upright, exactly 90 degrees, only one eye
> visible. Same light, same background, same size. Change nothing else.

Rows come from `panels.json` (`consensus` x head height). Attach `aligned.png` with its rulers. A drawn profile that shows the far eye or both
brows is not a profile: no 3D model can match it.

## 3. What to tell the agent

> Make this chibi from `<sheet.png>`. Follow the `chibi-figure` skill, all six gates.
> The view that counts most: `<the big figure / the face panel>`. If two panels contradict each other, `<trust that one / take the middle>`.
> Must be right: `<hair in tight curls, goatee, DREAM BIG print, watch>`. May be simplified: `<laces, seams>`.
> Delivery: `<GLB for the web, STL 120 mm>`. Rights: `<my own likeness, may / may not be committed>`.
> Show me the reconciled sheet, then the comparison on every angle, and list what still differs.

"Perfect, exactly like the image" gives no order of priority when the panels disagree, and they always do: the line "the view that counts
most" is the one that changes the result.
