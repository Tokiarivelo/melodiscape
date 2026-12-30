# Design — 20 chibi duel

## Phase A: where the weight is (measured 2026-12-30, `main` 191863bc)

| | Ondin | Feo |
|---|---|---|
| Body: triangles, primitives | 486,040 / 57 | 439,459 / 66 |
| Face that moves (lids, mouth, brows) | 13,891 / 5 | 14,980 / 5 |
| Effects in the file: nodes, triangles counted once for each node | 156 / 270,332 | 197 / 520,428 |
| Effects at the worst moment (ultimate) | 60,420 triangles, 27 draws | 134,364 triangles, 20 draws |
| Text of the file (tables of the animations) | 0.49 MB | 0.57 MB |

The effects weigh as much as the body: a light body alone would not hold requirement 1.2.

## The light file

Made by `motion/fight.py` (skill `chibi-animate` § 5m) from the animated file. Seven primitives:

| Node | What it is |
|---|---|
| `fight_body_0`, `_1`, `_2` | The body at three levels: three index tables over **one** table of points |
| `fight_face` | Lids, mouth, brows in one piece, carried by the head, moved by morph weights |
| `fight_plinth` | The plinth: read for its height, drawn only when a move throws it (Feo's record) |
| `fight_matter`, `fight_light` | Every effect of every move: matter that hides, then light that adds |

1. **What nobody sees goes first.** Each triangle is looked for from all round in poses taken in every clip; what is never in front is left out.
2. **Fewer points**: `meshoptimizer` keeps a share of the points of the full model, never new ones, so weights and lips of the unpicked sleeves stay exact. The face and the
   hands are measured as if they were larger.
3. **One picture for the whole figure**: patches unwrapped by Blender, the face given more room.
4. **What was lost is laid on the picture**: for each texel a ray goes from the light surface to the full one and brings back its colour, its normal and its matter.
   The normal is written in the frame three.js works out by itself (`getTangentFrame`): no tangents in the file.
5. Colours and matters in ETC1S, normals in UASTC (KTX2, the transcoder of the site).
6. **Effects as one skinned mesh**: each effect is one bone. The triangles are sorted by move, so a move draws one range. Fade, head and tail of each effect are read in a small table by its bone.
7. Tables of the animations in small numbers, everything packed by meshopt.

## On the screen

- `xr/fight/fight-figure.ts` reads the file: levels, face, plinth, player. `xr/fight/fight-effects.ts` draws the effects with the interface of `ChibiEffects`, so `/chibi` shows both versions in the same light.
- `xr/fight/fight-stage.ts`: two fighters and one set, the camera from the side.
- `/duel`: the rehearsal of the fight. Phase B gives it its rules and its buttons.
- Contract: `fight_url` beside `detail_url` and `place_url`, in the gallery and in the cast.
