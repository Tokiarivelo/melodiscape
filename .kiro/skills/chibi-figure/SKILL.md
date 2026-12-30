---
name: chibi-figure
description: Generate a chibi 3D figure (big head, small chunky body, base) from reference images, as faithful to a character sheet as the sheet allows, on every angle. Default path - reconcile the sheet's drawings before any 3D (morpho.panels), find the angle each is really drawn at and redraw the tilted ones (morpho.angles, morpho.rectify), model by anatomy (ai/morpho, headless Blender), fit the head's pose (morpho.posefit), measure every view on one board (morpho.boards), feed the gaps back (morpho.calibrate), then close-ups, GLB and STL. TripoSR on the head alone lends the relief no outline shows (morpho.prior). A striking likeness of a person from a photograph: RESEMBLANCE.md. Older paths are in LEGACY.md, prompts for a usable sheet in PROMPTS.md, what keeps a generation from being perfect in DIAGNOSIS.md, the log in LOG.md. Use whenever the user asks for a chibi, a figurine, a 3D printable mini or a stylised character model from photos. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi figures from reference images

| File | Read it |
|---|---|
| this file | always: the one default path |
| `memory/` | **always, before the first drawing**: `README.md`, `RECIPE.md` (the whole way, every command, times), `INDEX.md`, then the one or two cards closest to what is asked |
| `PROMPTS.md` | when a sheet must be asked for, or corrected |
| `RESEMBLANCE.md` | **whenever a face is shown** (photograph, advertisement, realistic sheet): what makes a likeness, the photograph's own camera as ruler, beauty |
| `DIAGNOSIS.md` | when a result plateaus |
| `LEGACY.md` | no view sheet, a figure from primitives, or an older generation to repair |
| `LOG.md` | the story: `python3 ai/memory.py find WORD` searches it with the cards; append at the end |
| `METHOD.md` | the image-to-3D engine path (`pipeline/`), only when the owner asks for it |

**Memory rule (owner): read the memory first, write in it last.** A generation, or a correction of one, ends with its card (`ai/memory.py new GEN`, `index`, `check`; a test
fails without it), a `LOG.md` entry, and a lesson folded in here by replacing a sentence: this file stays under 20 KB.

## 0. Rights and where files go

- A licensed character or a copy of a commercial sculpt is for the user's personal use: say so and build it in the scratchpad.
  Commit it only when the user asks to keep it, in `references/gen<N>-<name>/` with a README saying it is not MIT.
- A real private person (the owner included): no photo, generated image or model in git unless the owner asks. Their own artifacts
  and gallery may show them (owner, 2026-12-23).
- A cloud engine sends the images to a third party: ask for each character first.
- Deliverables: comparison sheet, renders, GLB, STL, `.blend`. Send them; the scratchpad does not last.

## 1. Setup

`uv venv -p 3.13 ~/.venvs/bpy && uv pip install -p ~/.venvs/bpy/bin/python bpy pillow numpy scipy scikit-image trimesh jsonschema`
(add `"rembg[cpu]"` for photos). `PY=~/.venvs/bpy/bin/python`, every command below from `ai/`. If `import bpy` hangs on a laptop, a
network mount is dead: `XDG_RUNTIME_DIR=<an empty 700 folder>`. No GPU is needed: Cycles on the CPU.

## 2. The path (TripoSR first, then six gates, in order; a gate that fails sends you back, never forward)

**Gate 0 - TripoSR, for every generation, no exception (owner's rule).** Before any modelling: `~/.venvs/tsr/bin/python run_tripo.py CUT.png OUT --res 320`
on the whole figure and on each head (1 to 4 minutes on a CPU, setup in `LEGACY.md` § 2b). Then:
1. One drawing only: lay it on that mesh and turn it to 0, 45, 90 and 180 degrees; these are the sheet you lack. Several drawings: gate 2.
2. The mesh guides what no drawing shows (depth, profile, back). What a drawing does show is measured on the drawing, enlarged eight times under a grid, and
   carried back through its angle: eyes, pupils, jaw, locks. Never keep a number because it looked right.
3. Before delivery: drawing, model and TripoSR side by side at every angle, outline scored the same way for both. Where TripoSR is closer to the drawing, the model is not finished.
4. **The brief, before any modelling (owner's rule)**: `references/<gen>/brief.json`, checked by `$PY -m morpho.brief BRIEF.json` (it lists what is missing and fails). It holds:
   - `views`: every drawing with the angle it is really drawn at (`morpho.angles`, `morpho.tilt`; one drawing: TripoSR's mesh turned until it covers it);
   - `imagined`: an image for each of front, three-quarter, profile and back that no drawing shows straight, and for any part hidden everywhere (a hand, the soles). Look at them
     beside the drawing: an imagined view that contradicts it is drawn again, not modelled;
   - `pose`: head turn, tilt and lean; **the gaze**: how far each iris sits from the middle of its opening, measured for each eye on its own (they differ in a turned drawing); body turn,
     shoulders, hips, weight, each arm and hand, each foot. The model takes that pose; the camera of every comparison is the drawing's.
   A pose that cannot be modelled as drawn (crossed limbs hidden, a cut-off body): draw the whole image again straight first and say so.
TripoSR cannot run (network, disk): say so and stop there; do not deliver a figure without it.

**Gate 1 - the sheet is worth modelling.** Look at every panel at full size. Four views of the head and the whole figure, no label on
the head, heads at least 500 px high. If not, ask for another sheet (`PROMPTS.md` § 1) or say which angles will be guessed.

**Gate 2 - the drawings agree, before any 3D.** An image generator draws each view on its own; a model fitted to one is wrong on the
others.
1. Write `references/<gen>/src/views.json` (boxes, kinds, weights; the big figure weighs 3). Example: `gen5-jack-chibi`.
2. `$PY -m morpho.panels VIEWS.json PANELS_DIR` prints every `CONTRADICTION` (over 2 % of the head), takes one weighted middle and
   redraws each panel on it. Open `aligned.png`: raw above, reconciled below, one set of rulers.
3. Imagine the character once more from the reconciled row: which panel is the outlier, what does no panel show (body depth, palms,
   the back below the shoulders)? Write it down, it goes in the final answer. Over 8 %: ask for a corrected panel (`PROMPTS.md` § 2).
4. From here on, only the redrawn panels are references. Never mix a row of the raw figure with a row of a raw panel.
5. **The true angle of every drawing (owner's rule).** Write 8 to 12 landmarks a head in `src/marks.json`, then `$PY -m morpho.angles MARKS.json`: one symmetric
   head explains them all and gives each angle. A "profile" that shows the far brow or lashes is not at 90 degrees (gen 5: 66; its quarter: -27, not -45). Read as a
   true profile it flattens the nose and pushes the far cheek out as a bump.
   **Then `$PY -m morpho.tilt PANELS_DIR --marks MARKS.json [--heads DIR] [--who <gen>]`, always, for every face of the sheet**: it says which drawings are TILTED ("the other side of
   the face shows") and writes `PANELS_DIR/angles.json`. `boards` and `lineup` refuse to run without it. `--heads DIR` (one TripoSR head a drawing: `DIR/face|quarter|side/raw.obj`)
   measures the angle a second time without any landmark; when the two differ by more than 15 degrees, look at the marks again.
6. **A drawing over 5 degrees off is redrawn at the right angle before any modelling; a straight one is kept as it is.** Cut the heads out (`$PY -m morpho.prior --cut PANELS_DIR CUTS`), TripoSR on each
   (`ai/run_tripo.py CUTS/face.png OUT --res 320`, 1 to 4 minutes on a CPU, setup in `LEGACY.md` § 2b),
   `$PY -m morpho.prior RAW.obj PANELS_DIR PRIOR_DIR --who <gen> --marks MARKS.json --az ANGLE`, once a head, then
   `$PY -m morpho.rectify face=DIR,quarter=DIR,side=DIR PANELS_DIR STRAIGHT_DIR --marks MARKS.json --who <gen> --az=0,45,90,180` (1 minute; `-45` when the sheet looks the other way).
   `STRAIGHT_DIR/sheet.png`: the drawings as given above, the same views at exactly 0, 45, 90 and 180 degrees below. Show it to the owner. STRAIGHT_DIR is a panels folder: `closeface` and
   `lineup` read it without `--marks`. It is a guide for depth (bridge, tip, lips, ear, hairline on a true profile), not a texture; its chin is too short, its far eye soft.

**Gate 3 - the shape, in clay.** One module per character, `ai/morpho/cast/<gen>.py`, in the sheet's own pixels:
- **Camera first.** A sheet looks down a few degrees: sin(EL) = height / width of the plinth's top ellipse (gen 5: 6.5 degrees). Tables read on the
  picture go through `lift()`, prints are read through `seen()`. Ignored, everything in front of the body sits 10 to 15 px too low.
- Tables to read on the panels, never to inherit from another character: `head.LINE`, `WIDTH`, `LID`, `EYE`, `HAIRLINE`, `NOSE`, `EAR_*`,
  `hair.STYLE` / `RING` / `MORE`, body rows, arms, legs, shoes.
- **One drawing, a clear toy face: trace it** (`cast/traced.py`, example `gen9`). Enlarge the head, read each lid, lash, crease, brow, iris, light and the mouth under a grid into `cast/<gen>-face.json`,
  each eye on its own, then `Traced` lays them on the head along the drawing's sight lines. The bare head is a table of measured rows, not a sum of balls. Lines are thin parts with their
  own fine mesh: painted on the skin they get saw teeth. The eyeball follows the lids' own surface, 2.4 units under it: a ball leaves pits at the corners.
  Then `$PY -m morpho.facescore FIG.blend CUT.png OUT.png --who <gen>`: the gap of the lines, for each eye, the brows, the mouth and the jaw. The outline score sees none of them.
- **The rest of a one-drawing figure is traced too** (`gen9`): ear rim and folds, hood flaps, hands are the drawing's points sent through its camera, not generic parts. Light the render from the drawing's side
  (`scene["rig"] = "right"`) before judging colours. `--only NAME` rebuilds one piece; several processes with `--only` / `--skip` share a build.
- `hair.STYLE`: `"clumps"` for a child's soft locks, `"ringlets"` for tight curls. Hair that is another kind needs another style, not
  another number.
- **The head is drawn from its own outlines** (`oval.py`): a row table (width, front, back, squareness), the middle line set back to the true angle, nose, lips, neck. Never
  start from another character's head and push it with corrections: that is where gen 5's cheek bump came from.
- **A drawing with painted light** (steel, leather, glow): once the shapes fit, `$PY -m morpho.drawnpaint FIG.blend CUT.png PINS.json OUT.blend` lays its colours on each part, bent onto the
  model by about 80 pins (`cast/gen3-pins.json`); eyes are kept, skin takes the broad tone only, unseen sides take the drawing's colour for the same direction. Not for a photo of a person: there colour is de-lit.
  Shapes first: read each edge on the drawing under a grid and send it back through the drawing's own camera (`drawnpaint.camera`) into the module's tables; then a coarse whole build
  (steps x 1.9, a minute) and its overlay after every change. `metal` in the pins file: that steel mirrors a room made of the drawing's light, so the reflections slide when the figure turns.
  Lay a pattern along the surface, never as seen from the front: it tears on the sides (`gen3.along`, `gen3.rim`). Unseen depth (back of the head) follows TripoSR's profile.
- **What lies between the outlines is borrowed**: `$PY -m morpho.prior --teach morpho/cast/<gen>.json DIR DIR` keeps the brow, sockets and upper cheeks that several TripoSR heads
  agree on. Nose, lips, lids, chin, ears and every outline stay measured.
- **The clay from every angle, 15 seconds a round**: `$PY -m morpho.turn <gen> OUT.png --panels PANELS_DIR --marks MARKS.json --az=-90,-66,-27,0,27,50,90`. `OUT_over.png` lays the model's
  outline on each drawing at its true angle. No colour before this is clean: a photo on the cheek hides a bump.
- **Cheeks have no outline on any sheet**: a head that fits every line can still be a flat plate in front. Look at the clay at 29 and 61 degrees, then give them volume (`oval.CHEEK`), and melt the
  nose into them (`NOSE["soft"]`). Volumes summed round forward eyes leave grooves: one skin (`oval.shape`) for a child as for an adult.
- **The face alone, before any hair**: `$PY -m morpho.closeface OUT.blend PANELS_DIR OUT.png --who <gen> --marks MARKS.json`: each drawing at its own angle, the model, the drawing's lines on the model, gaps per
  row on a 20-unit grid. The five-view score did not see eyes 22 units too deep; this does. The same gap on every row is a shift, a gap that changes sign is a shape.
- `$PY -m morpho.cast.<gen> SHEET OUT.blend --panels PANELS_DIR [--parts head,hair]`, then
  `$PY -m morpho.render OUT.blend PNG --shots head,head_side,ear --clay`. A crease, a wedge nose or a dent hides under colour and
  shows at once in clay.

**Gate 4 - the head's place, fitted.** `$PY -m morpho.posefit OUT.blend FIGURE.png --who <gen> --panels PANELS_DIR`: turn, nod, lean, place.
Copy the values into the module. Do it before touching any width: a turn that is wrong looks like a missing cheek. `FIGURE.png` is the
sheet cropped from its own corner (0, 0) down to the plinth, same pixels.

**Gate 5 - every angle on one board.** `$PY -m morpho.boards OUT.blend PANELS_DIR BOARD.png --who <gen> --hero FIGURE.png --marks MARKS.json` (20 s):
drawing | its classes | the model's | difference (red missing, blue sticking out, yellow another material), for the figure, face, profile,
back and three-quarter. Loop:
1. fix by hand what has a cause (a bone, a sleeve, a hairline) - the largest patch first, the same patch on two views before one on one;
2. `$PY -m morpho.calibrate BOARD.json morpho/cast/<gen>.json --only hair --gain 0.6` for what is only a surface to push (hair; then
   `line`, `width`), two or three rounds, never more: a correction over 8 units means a volume is wrong;
3. rebuild, then **look**: `$PY -m morpho.lineup OUT.blend PANELS_DIR DIR --who <gen> --marks MARKS.json [--prior PRIOR_DIR]` puts every drawing over the model at its true angle; then the numbers. Stop when a round moves the mean by less than 0.005.
Expected on a good sheet: outline 0.95, skin 0.76 over five views. The skin score counts lids and beard pixels; compare rounds, not characters.

**Gate 6 - close-ups, then files.** `--shots face,ear,arms,legs,shoes` next to a crop of the sheet; fix the 3 to 5 visible differences.
Then: `cast.<gen> ... --curls 0.17 --fine 0.75` and `morpho.export WEB.blend X.glb --decimate 0.13` for the web, `morpho.export OUT.blend X.stl
--height-mm 120` for a printer. The STL must say `0 edges not shared` and no `WARNING`. A finished `.glb` with thin plates and open ribbons is printed with `$PY print_solid.py X.glb X.stl --height 180` (parts united as grids; what to do with each: `print_parts/`). **Render both files themselves** and look.

Speed: build `head,hair` and `shirt,arms,legs` as two processes, `$PY -m morpho.join HEAD.blend BODY.blend OUT.blend`; 12 to 16 samples while iterating; one Cycles render at a
time on 16 GB (two renders and the boards together were killed). A whole example: `references/gen5-jack-chibi/run-morpho.sh`.

## 2e. The modeller (`ai/morpho/`)

- `oval.py` the default way to a human head; `head.py`'s volumes stay for lids, ears and older characters.
- `kit.py` signed distance volumes with smooth unions, `mesh`, `sheet`, `tubes`, `curve`. `head.py` skull, fat, orbits, eyeballs under real lids,
  nose, lips, ears; `residue()` moves the skin the last units onto `LINE` and `WIDTH`. `paint.py` the face photo de-lit, for pigment only.
  `hair.py`, `cloth.py`, `hand.py`. `cast/stage.py` shared solids and scene; `cast/toy.py` round toy heads (`line`, `soft`, `flat`, `gaze` for a drawn face). `figure.py` is generation 8.
- Each cast module gives its head height `H` (eyes to the hair's top); tools read it through `boards.use(who)`. Generation 8 is `cast/gen8.py`, built through `figure.py`.
- `deliver.py`: the comparison sheet of a finished generation (`--az`, `--el`: the drawing's own angle; the outlines are laid by best overlap). `ai/sketch.py` and `ai/refine.py`: a first drawing of an original character when nobody drew it.
- One body, several outfits: `cast/gen12.py` (the boy) and `cast/gen12_wear.py` (`ITEMS`, one function a piece). `--only NAME` builds parts whose name starts so.
- `closeface.py`: the face at every drawing's true angle. `faceboard.py`: a finer ruler for the face alone (jaw, ear rims, eye whites, iris), front and profile.
- A human head reuses `head.py` through `grow` (wider nose, jaw, chin) and `pose`. The same warp goes to the photo and the hair.

Pitfalls, each seen at least once:
- **The turn fades down the neck, not the chin.** It started above the chin: the jaw stayed behind and one cheek was missing (gen 5).
- **A correction table must return to zero at both ends**, else it is a crease across the cheek; and width rows must not include the lobes.
- `under_collar` presses the bust inside the neckline: gate it by height in the head's frame, or a leaning head gets its jaw pressed.
- Black holes in an eye or on the nose tip: the part's meshing box is too short, not a colour. Bare dark patches in the hair: the scalp's distances are too short there (`oval.FLAT`).
- **The photo must have the head's own scale**: a leftover factor of 1.079 painted the lips 7 units under the sculpted ones (orange rim, crooked smile). Look at mouth and nostrils straight on after any change of units.
- Silhouette IoU with a fitted camera hides errors: a head too small behind a plinth too tall scored 0.92. The figure's camera is computed.
- A quarter view's angle comes from the pupils' distance (`acos(quarter / face)`); a fit runs away to 63 degrees.
- Text on cloth is its own thin film cut along the letters (`decal`), not a colour on a coarse mesh. A plinth's wall needs 0.7 unit rows.
- A photo of a turned face shows an ear beside the far cheek: leave it out (`FacePhoto(drop=)`), else it is a scar in three-quarter from the other side.
- Render the three-quarter from **both** sides; the sheet shows one, the model has two.
- Eyes: check pupil size (`EYE["pupil"]`) and the catch lights; a small pupil reads as a stare.
- A smooth union inflates; chains of capsules show beads (use `curve`); a hard clamp leaves a ledge (use a soft minimum).
- A white studio reflects a dark room: metal at 0.55 metallic, roughness 0.40, light grey; brown irises need `render.py`'s glossy rays.
- An opening drawn as a polygon stays one: `spline` first.
- An ear needs a root in the skull, or it is missing from the print file. "0 open edges" was also true of a file without legs.
- Lips are two rolls ahead of the skin with a groove under each; the outer eye corner lies further back than the inner one (`recess`).
- A beard is a density that grows downwards, not a region: a limit makes a hedge.
- What no panel shows is guessed: say so (body depth below the chest, palms, back of the trousers).

The part skills (`chibi-hair`, `chibi-ears`, ...) describe **what** a good part is; their code pointers are the older `ai/parts/`. With this
path, apply their checks to the matching `ai/morpho/` module.

## 6. Checklist before saying done

- [ ] `aligned.png` looked at; contradictions listed; the redrawn panels used everywhere.
- [ ] `morpho.tilt` run on every drawing; each tilted one redrawn (`rectify`) and shown; the model compared with the straight views too (`closeface`, `lineup` on STRAIGHT_DIR).
- [ ] Clay looked at from the front, side, back and three-quarter; no crease, dent, ledge or floating part.
- [ ] Pose from `posefit`, not by eye. Board on all views; last round moved the mean by less than 0.005.
- [ ] Side by side at the same size on every angle, and close-ups of face, ear, hands, shoes. A person: beside the photograph at its own camera (`morpho.photoangle`), at every round.
- [ ] GLB and STL rendered from the files; STL closed, no `WARNING`.
- [ ] Tests: from this folder, `$PY -m unittest discover tests`.
- [ ] `LOG.md` entry with numbers; remaining differences listed honestly to the user.
- [ ] Gallery when the owner wants it on `/chibi`: skill `chibi-gallery` (rights, cast key, source vs served folders, verify), built with `scripts/chibi/gallery_version.py` (`LEGACY.md` § 2c step 8).
- [ ] It must move, fight or have powers? Skill `chibi-animate`, after the figure is accepted.
