# Generation 8: the toddler view sheet, and what two box-modelling tutorials teach the pipeline

**Rights: private likeness of a real child. Not MIT, not shipped with the product.** Showing it in the owner's
artifacts and gallery needs no request (owner, 2026-12-23).
The sheet, the raw mesh and the gallery files are committed at the owner's request (2026-12-15) so the figurine can be
regenerated. The tutorial videos stay on the owner's machine (third-party, not committed); this file describes them.

Everything needed to regenerate the figurine is in this folder:

| File | What it is |
|---|---|
| `src/sheet.png` | the reference sheet, 1312 × 1199: full-body figurine on the left, face, profile, back and 3/4 head panels on the right |
| `raw/oriented.ply`, `raw/report.json` | TripoSR's raw mesh (CPU, 256³, vertices welded), upright, and the fitted reference camera (azimuth 90°, IoU 0.903) |
| `src/views.json`, `src/marks.json` | the head drawings' boxes and landmarks: true angles 0, 29 and 61 degrees (`morpho.panels`, `morpho.angles`) |
| `run.sh` | cut-outs, correction (v4 options), STL check, sheet comparison, every-angle QA |

```bash
cd .kiro/skills/chibi-figure
bash references/gen8-sheet/run.sh /tmp/gen8            # ~1 min of correction + ~5 min of renders
FRESH=1 bash references/gen8-sheet/run.sh /tmp/gen8    # regenerate the raw mesh with TripoSR first
```

Outputs: `v4/boy.glb` (textured), `v4/boy_120mm.stl` (printable), `v4/boy.blend`, `v4/cmp/compare.png` (panels next to
the model at the same framing), `v4/qa/sheet.png` (every angle). Gallery: `/chibi?gen=gen8-sheet&version=v4&view=front`.

**Current model** (task 2.46): `ai/morpho/cast/gen8.py`, from `ai/`:

```bash
PY="$HOME/.venvs/bpy/bin/python -W ignore"; R=../references/gen8-sheet/src
$PY -m morpho.panels $R/views.json /tmp/g8/panels
$PY -m morpho.tilt /tmp/g8/panels --marks $R/marks.json --who gen8          # says which drawings are tilted; to redraw them: SKILL.md gate 2, step 6
$PY -m morpho.cast.gen8 $R/sheet.png /tmp/g8/figure.blend
$PY -m morpho.closeface /tmp/g8/figure.blend /tmp/g8/panels /tmp/g8/face.png --who gen8 --marks $R/marks.json
```

The versions below are the older TripoSR path.

## 1. Versions

| Version | What changed | Result |
|---|---|---|
| raw | TripoSR on the figurine cut-out | IoU 0.903, ΔE 27.7, flat face, no back |
| v1 | generation 7's recipe | red patches on the temples (skin inside the vest's colour window) |
| v2 | `--cloth-tol 6 --cloth-chroma 60` | delivered; owner: "a hollow in the face", then "a hollow between the cheek and the chin" |
| v3 | pipeline v2 colouring test (`paint_views.py` on the raw shape) | colours right on every side, face blurred |
| v4 | the face fixes below | round full cheeks down to the chin, no stripes, nose and lips kept; IoU 0.894, ΔE 22.8 (v2: 0.891, 22.7), STL closed, 0 non-manifold, 59 × 55 × 121 mm |

## 2. The v4 face fixes (diagnosis first)

The face was judged with the texture off: the mesh is ray-cast from the front and shaded by a front light and a
raking light. The defects were in the shape, and the photo projected onto it only made them visible.

1. **Horizontal stripes across the eyes, nose and cheeks.** Leaving one option out at a time (10 runs) showed that
   `--profile-final` made most of them. It fits the face's centre line to the profile panel every 0.004 head
   heights. Each slice holds only 2–3 vertices of the coarse mesh, so the furthest vertex jumps from row to row. The
   move was smoothed over one row only and applied 4 times, to whole height bands.
   Fix: `--pf-sigma 4` (smoothing over 4 rows) and `--pf-band 1.5` (the front line is the mean of the 3 furthest
   vertices of a 1.5-row band, `face_shape.robust_front`).
2. **A hollow between the cheek and the chin.** `--taper-front` scaled each lower-face row in to the front cut-out's
   width. That cut-out is the full-body figurine, whose small face is drawn with a jaw **15–28 % narrower** than the
   face panel's (measured in head heights at 82–94 % of the head height). Fix: `--taper-panel face.png@TOP,CHIN` takes
   the widths from the head-only face panel. `--taper-max 1.2` lets the rows below the ears widen to it as well as
   shrink. Rows the ears cross never widen.
3. **Faint bands left by the other row-by-row fits** (profile fit, fills, taper). Fix: `--part-smooth`, a Taubin
   low-pass that does not shrink the volume, with one strength per body part (§ 4).

Ruled out on the way:
- A voxel cage with Catmull-Clark subdivision, after the tutorials, removes the stripes too. It resamples the mesh,
  though, and the per-vertex labels (added parts, colours, pending curls) would have to be transferred. The Taubin
  pass gives the same low-pass result on the mesh as it is.
- Dropping `--profile-final` removes the stripes but brings back the filled dip under the nose (generation 7).

## 3. The two reference videos

Both build a chibi by **box modelling** in Blender, from reference views set up in orthographic views:

- "Sitting Chibi Modeling Tutorial [Blender]" (33 min, Korean captions, music only): a sitting chibi from 4 views
  (front, 3/4, side, back).
- a Silverwilliam_3D tutorial on an anime chibi base mesh from scratch (33 min, English voice): a standing chibi in T-pose, all quads,
  6 784 faces, ending in an animation test.

Frames were read every 15 s; the English voice was transcribed with faster-whisper. The method, part by part:

| Part | What the tutorials do | Why it matters |
|---|---|---|
| Head | a **cube** with a Subdivision Surface modifier, not a UV sphere; vertices moved in front and side views to the reference outline; the chin and jaw shaped by moving the cube's lower ring | a coarse cage subdivided last cannot have creases finer than its cells: the head is smooth by construction |
| Face | cheeks and jaw from the same cage; extra edge loops only where the shape needs them; no sculpted eyes | the face's volume comes from a few control points, never from rows of vertices |
| Eyes, brows, mouth | a transparent PNG painted in 2D, mapped onto the head with "Project from View (Bounds)" and the image's extension set to Clip | features are texture; the relief stays smooth |
| Ears | a small cube extruded out of the head, then Inset and extruded inward for the hollow; a Mirror modifier does the other side | the ear is a separate, simple shape joined to the head |
| Neck | the topology is planned from the neck: **16 faces around it**, never changed afterwards | the neck sets how many loops the body and arms can have |
| Torso | a box extruded down from the neck, shaped in front and side views, then mirrored | |
| Arms | round from the shoulder to the elbow, then oval toward the wrist | a real forearm is flatter than a tube |
| Hands, fingers | fingers from cylinders whose origin is at their base, joined to a palm box | a hand reads by its fingers' spacing, not by detail |
| Legs | **10 faces around each leg** | as for the neck: planned once |
| Clothes (sitting chibi) | knees, shins and feet as boxes moved around the 3D cursor; the clothes are the body itself | |
| Last step | marks cleared, then Subdivision Surface, which adds the detail and the smoothness | detail comes last, after the shape and the topology are right |

### The animation

The English video opens and ends with the finished base mesh **auto-rigged and dancing in Mixamo** (Adobe's free
web service: upload an FBX/OBJ in T-pose, place markers on chin, wrists, elbows, knees and groin, pick an animation).
That works because the base mesh is an all-quad body in **T-pose, without a base, about 6.8 k faces, one object**.

Our figurines are not ready for it yet:
- they stand in a rest pose with the arms down and are fused to their plinth;
- they are ~280 k triangles of generator mesh, with their colours in a baked texture.

To animate one, three steps would be needed:
1. Separate the plinth.
2. Repose the arms to an A-pose, or ask the image generator for an A-pose sheet: the reference sheet already asks for
   the arms a little away from the body.
3. Decimate to ~20 k faces and export FBX.

Mixamo is a cloud service. Sending a private likeness to it needs the owner's approval, as for any cloud engine. The
local route is Blender's own rigging (an Armature with automatic weights, or Rigify) and its NLA editor. In the
product, the forge's encore dances (`forge-figurine` skill) already animate the original cast this way. Not done for
this figurine.

## 4. Per-part optimisation (applied in v4)

What the tutorials do part by part, translated to the generator path. A generator mesh has no cage to subdivide.
Each part gets the steps that make its shape right, then a smoothing strength of its own (`--part-smooth`):

| Part | Shape steps | `--part-smooth` | Why this strength |
|---|---|---|---|
| Face (brow to chin, in front of the ears) | profile fit, `--profile-final --pf-sigma 4 --pf-band 1.5`, `--nose`, `--mouth`, `--symmetrize` | `face=16` | removes the row stripes, keeps the nose and lips (they are many edges wide) |
| Jaw (sides and underside of the lower face) | `--fill-face`, `--taper-front --taper-panel --taper-max 1.2` | `jaw=24` | the fills and the taper move whole rows here: it carried the deepest creases |
| Ears | `--ear-move --ear-build --ear-flare`, `--proj-ears` | never | modelled parts, crisp rims wanted |
| Hair | `--front-fit`, `--curls` | never | the curls are the detail |
| Neck | `--fit-neck --neck-skin --fit-torso` | `neck=10` | smooths the jaw-to-collar band without moving the collar |
| Body (clothes below the collar) | `--cloth-hue` window, `--proj-back` | `body=4` | the generator's marching-cubes dimples only |
| Plinth | `--plinth` | never | a modelled disc |

Strengths were chosen by eye on the shaded face (8/12/6/3 and 16/24/10/4 tried). The second set is cleaner and
moves no vertex more than 0.023 head heights.

## 5. Left after v4

- A beige and khaki smear under the chin: the front photo's collar is projected onto the jaw's underside
  (generations 7 and 8, see `LEGACY.md` § 5). Next try: paint the jaw underside with skin before the projections.
- In profile, the neck is the generator's guess, smeared below the chin.
- The ears are paler than the panel; the curls are bumps rather than the drawn spirals.
- The real fix for all of these is a multi-view shape (pipeline v2, Hunyuan3D-2mv) from a sheet with a profile.
  Sending this child's sheet to a cloud engine needs the owner's approval.

## 6. After v4: both axes, the grid sheet (2026-12-15)

Owner, on v4: the chin is wrong, the cheek and the collar are fused, the ears differ; "you compared along X, never
along Y". Then, from the side, the lips, the chin (a sawtooth under it) and the eye.

- **Panel rows were wrong.** The face panel's chin is at row 356 (hair top 2); v1–v4 used 340, so `--taper-panel` gave
  the jaw the cheeks' width and every front comparison read the face "0.06 head heights too high". The profile's rows
  (8, 340) were right. Measured now by `ai/grid_sheet.py` and `ai/axis_board.py`.
- **The panels disagree.** Eye at 0.662 of the head (face panel), 0.643 (profile), 0.655 (full-body figurine); mouth
  0.900 / 0.890 / 0.901; ears 0.624–0.808 (face) vs 0.610–0.795 (figurine). `grid_sheet.png` shows each.
- **Where the defects come from** (grey clay renders at the panels' framing): the raw TripoSR mesh has a round chin
  and no neck, the chin sitting on the collar; the sawtooth under the chin is made by `--profile-final`, which pulls
  the chin's underside forward to the profile's front line.
- Tried and not kept: `--carve-lower` (neck from the front, but a hollow under the ears), a Y fit of the chin's
  underside (a hanging tongue), a forward-facing-normal weight in `--profile-final` (smaller fin, still there).
- **Next**: the head box-modelled on a cage fitted to the grid sheet on both axes, as in the tutorials (§ 3), with the
  eyes and mouth as projected texture and the subdivision last; the body stays the generator's.

Grid sheet of this generation (private likeness, not committed): `~/chibi-private/gen8-sheet/grille/`.

## `morpho/`: the current figure, modelled part by part

Committed at the owner's request (2026-12-25). Same rights as the rest of this folder: **not MIT**, not for redistribution.
`model/gen8.glb` (web), `model/gen8_120mm.stl.zip` (print, 120 mm, closed), `triposr/gen8.glb` (TripoSR's mesh, reduced, to compare), `renders/` (`drawing_*`, `model_*`, `prior_*` =
TripoSR, at the same angles; `turn.jpg`, `close.jpg`). `before_*` and `after_*`: the two tilted drawings and the same redrawn straight. Numbers and what is left: `../../LOG.md`.
