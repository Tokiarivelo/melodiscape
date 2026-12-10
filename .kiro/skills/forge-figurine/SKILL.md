---
name: forge-figurine
description: Build, fix and judge the collectible figurines of the Melodiscape music forge (spec 18) — original characters with believable anatomy, faces, hair, clothes and capes, built from primitives in headless Blender, checked for detached parts, swaying cloth and hair, paint by spray can, and an encore (dance and powers) while the music goes on. Use for any change in scripts/blender/build_forge_figurines.py, forge_face.py, forge_anatomy.py, apps/web/src/xr/forge/{paint-material,spray-can,powers}.ts or engine/forge/performance.ts, and whenever a figurine looks crude, has a floating hand or lock of hair, or needs a new character. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Forge figurines

Rules: `product.md` (forge objects are original: no third-party character, name, logo or emblem; reference images are a
style reference only), `tech.md` (no GPL, MIT repo), `blender-3d-models` skill (same philosophy: real references,
silhouette → detail → surface, judge in the app). Spec: `.kiro/specs/18-music-forge/` (design phases 2, 7, 13, 14).

## 0. Pipeline in one screen

| Step | Command / file |
|---|---|
| Build the five GLBs | `~/.venvs/bpy/bin/python scripts/blender/build_forge_figurines.py --out /tmp/fg/out [--only lyra_strand]` |
| Head close-up (front + 3/4) | `~/.venvs/bpy/bin/python scripts/blender/head_shot.py /tmp/fg/out/<id>/model.glb /tmp/fg/h --z 0.78 --span 0.34` |
| Whole figure, any view | `scripts/blender/preview_models.py <dir with *.glb> <out> --views front,3q,rear3q,side` |
| **Detachment check (must say OK)** | `~/.venvs/bpy/bin/python scripts/blender/check_figurine.py <model.glb>` · `make forge-check` |
| Ship: GLB + carved field | `PYTHON=~/.venvs/bpy/bin/python make forge-figurines` |
| See it in the app (paint, encore) | `node /tmp/fg/play.mjs` pattern: `apps/web/scripts/forge-shot.mjs`, click play, shoot at the stage times |

Files: `forge_anatomy.py` (vloft, limb, hand, pleats, `swaying`/`apply_sway`, `collectible` warp), `forge_face.py`
(`FaceStyle`, `toy_face`, `front_at`), `build_forge_figurines.py` (the characters), web: `xr/forge/paint-material.ts`
(paint sweep + sway), `spray-can.ts`, `powers.ts`, `engine/forge/performance.ts` (encore), `forge-stage.ts`.

## 1. Brief before modelling (write it as the docstring)

Name, role, nature and **power** (what it does when the song goes on), silhouette in one sentence, palette (≤ 6 colours
with hex), props, proportions class (§ 2), face style numbers (§ 4), what sways (§ 6), what the encore does (§ 7).
Original only. A reference image gives the level of finish (clean head, big readable eyes, expression), never a face,
costume or emblem to copy.

## 2. Proportion data (heads = head height; all figures are modelled "statue" then warped by `collectible`)

| Class | Total height | Head | Shoulder width | Use |
|---|---|---|---|---|
| Realistic canon | 7.5 – 8 heads | 12.5 – 13 % | 2.0 – 2.3 heads (3 head widths) | statue stage before the warp |
| Hero collectible | 5.5 – 6.5 heads | 16 – 18 % | 1.6 – 1.9 heads | Warden, Regent |
| Chibi collectible | 3.5 – 4.5 heads | 22 – 28 % | 1.3 – 1.6 heads | Lyra after `collectible(head_scale=2.2)` |

Landmarks of a realistic figure (fraction of total height, from the soles): crotch 0.50, knee 0.28, hip joint 0.52,
waist 0.62, nipple line 0.72, shoulder line 0.82, chin 0.87, eyes 0.935, top 1.0. Limbs in heads: upper arm 1.5, forearm
1.25, hand 0.75 (a hand is as long as the face from chin to hairline), thigh 2.0, shin 2.0, foot 1.0 long. Neck width
0.6 of the head width, neck length 0.4 head. Waist width 0.8 of the shoulder width; hip width ≈ shoulder width (woman) or
0.85 (man). Elbow at the waist line, wrist at the crotch line (arms hanging), fingertips at mid-thigh.

Face (head half width `w`): eyes at the middle of the head height, one eye width apart; nose base halfway between eyes
and chin; mouth one third from nose to chin; ears from brow to nose base; head depth ≈ head height × 0.9. `front_at(z)`
in `forge_face.py` returns the skin surface: **place every face feature from it** (lips, chin, nose are on the surface
or sink 0.02 w into it; floating lips were the commonest defect).

## 3. Attachment rules (the rule behind "nothing floats")

1. **Overlap, never touch.** A child part starts at least 20 % of its own thickness *inside* its parent: shoulder
   sphere inside the torso edge, wrist inside the forearm end, grip cylinder through the hands, hair strand root inside
   the skull, nose tip overlapping the muzzle cap.
2. Tolerance of the check is 0.002 model units; a gap of 0.003 already fails after decimation.
3. Hands: `hand(b, wrist, forward, up, side, …)` wrist sits on the forearm end; fingers curl onto the held object, which
   must be thicker than the finger gap (grip radius ≥ 0.016).
4. Hair is **rooted on the skull**: a cap (skull top, bottom at the brow line, shifted back 0.01 to leave the face),
   a nape piece, then strands from roots on the skull surface (`chain`, radius 0.0125 → 0.007) flowing outward 5–10 %
   then down; neighbouring strands overlap (spacing ≤ 1.3 × radius). Never a slab behind the head.
5. `make forge-check` must print `OK: every part touches the figure` for every figurine before commit. Parts buried
   inside a solid (rings inside a speaker dome) can be reported by mistake: say so in the commit, do not hide real ones.

## 4. Faces (`FaceStyle`)

One style per character; numbers only. `smile` −1 frown … 1 grin, `brow_tilt` −1 stern … +1 hopeful (inner ends down
or up), `lid` 0 wide … 0.6 sleepy, `eye_size` 0.9 – 1.15, `jaw` 1 soft … 1.3 square, `brow_ridge` 0 – 1, `nose` 0.8 –
1.3. Stern veteran: `brow_tilt −0.7, lid 0.5, jaw 1.3, brow_ridge 0.8`. Cheerful bard: `smile 0.6, brow_tilt 0.25,
eye_size 1.1, lid 0.25`. Judge with `head_shot.py` at front and 3/4: eyes read at 60 px, brows not hidden by hair, no
dark blob where nostrils or lip lines overlap.

## 5. Clothes, armour, props (data)

- Layer order outside in: skin → under-layer → body armour / tunic → belt → outer garment (tabard, cape) → straps →
  props. Each layer 1.1 – 1.4 × thicker than the one below (visible steps, no z-fighting).
- Tunic hem: mid-thigh (0.40 of height from the soles) for a short tunic, calf for a robe; sleeve ends at the elbow or
  the wrist; belt at the waist line (0.62), bronze buckle 0.04 wide.
- Plate armour: pauldron = 3 overlapping lames, each 0.8 of the one above; breastplate flutes 3 – 5; greaves from the
  knee cop to the ankle ring; sabatons 3 lames. Gauntlet fingers are chained cylinders, knuckles 1.2 × the finger radius.
- Cape: yoke on the shoulders (a short loft), folds from the yoke arc to the hem as `pleats` (7 – 11 folds, radii 0.016
  → 0.034), width 1.2 × shoulder width, hem at the calf or heel. Hair, cape, scarf tails, robe hem and tails are the
  swaying parts (§ 6).
- Colour contract with the paint shader: light unsaturated greys are metal, bright saturated amber or cyan glow, the
  rest is cloth or leather. No pure black (0.04 – 0.08), no flat single colour on a large part (`tint`/`shade`).
- Budget 18 000 triangles per figurine (decimation after that: check thin parts survive).

## 6. Sway (capes, hair, tails)

In the build script wrap every loose part in `with swaying(b, ref_z, span, power=…):` (hanging parts: weight 0 at
`ref_z`, 1 at `ref_z − span`; tails: `origin=<root point>` and `span` = length to the free end) and call
`apply_sway(b)` **just before `collectible(...)`** (the layer must exist before the first vertex is recorded; adding a
layer later invalidates the held vertices). The GLB carries a `_SWAY` float attribute (`export_attributes=True`); the
paint material displaces `transformed` by a gust × `_sway²` × `uSwayAmp` (0.004 at rest, 0.03 during the encore).
Pin points must weigh 0: a cape that moves at the shoulders tears away from the yoke.

## 7. Encore: dance and powers (pure functions, `engine/forge/performance.ts`, `xr/forge/powers.ts`)

After the Reveal turntable (`TURN_SEC` 6 s, or half of a short stage) and for as long as the music plays, including
past the analysed part of a long song, `performanceAt(id, timeline, t)` returns a pose (lift, squash, yaw, pitch, roll),
a beat pulse from the timeline onsets (grid of 0.5 s when there are none) and an envelope. Nothing keeps state: seek is
exact. One signature per character, kept in the tables:

| Figure | Dance | Power (`POWERS`) |
|---|---|---|
| Lyra Strand (bard) | sways, light hops, full twirl every 12 s | three cyan sound rings rising from the lyre past her head every 4 s |
| Iron Warden | heavy stomp on the beat, plants his sword every 8 s | golden shockwave on the ground at the strike |
| Bassbreaker | bounces and head-bangs on every beat | orange pressure ring on every beat |
| Echo | quick hops, tail swish, spin every 10 s | three green sonar rings at head height |
| Hollow Regent | levitates, turns slowly | five green fire orbs circling him and a ring of fire |

New character: add it to `PERFORMERS`, `poseOf`, `POWERS`, the model catalog and the tests (bounded pose, pure, finite).
Amplitudes stay small (lift < 0.15, tilt < 0.3 rad): the figure must never leave the pedestal.

## 8. Paint stage

The figure does not colour itself: a spray can circles it (`SPRAY_TURNS`) and the shader paints a point once the can
has passed in front of it; the can, label and mist take the colour of the part in front of the nozzle (`buildColorMap`).
Keep the paint a pure function of the stage progress (monotonic) and the vertex colours the only paint data.

## 9. Judge (never ship on "the tests pass")

1. `head_shot.py` front and 3/4 for every face you touched; `preview_models.py` front, 3q, rear3q, side for the body.
2. `make forge-check` green. 3. `pnpm vitest run src/xr/forge src/engine/forge`, `npx tsc --noEmit`, eslint.
4. In the app: the block, a paint shot (about 60 % of the song), an encore shot (last 4 s) for each touched figure.
5. Say what was not seen (Quest, low tier, other figures). Docs: spec 18 `design.md` + `tasks.md`, handoff.

## 10. Reference data and downloaded models

Numbers above are textbook canon (Loomis, Vilppu eight-head figure, collectible-figure ratios), not copied from any
asset. Downloaded human meshes (CC0 only, e.g. a base mesh) may be used **as measurement references outside the
repository** (`docs/reference/figurines/`, git-ignored, with the source URL and licence in a text note); they are never
imported into a build, never shipped, never traced (`blender-3d-models` § 0). Anything with a character's likeness,
costume or emblem is out.
