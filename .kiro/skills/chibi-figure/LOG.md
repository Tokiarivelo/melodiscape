# Generation log

One entry per generation, roughly oldest first: what was asked, the steps, the numbers, what failed, what fixed it. Search it, never read it whole.

## 7. Generation log (append one entry per generation)

### Generation 1 — hooded armoured villain chibi (licensed character, not MIT), 2026-12-10/11
- Reference files (build, renders, GLB/blend/STL, history, showcase page): `references/gen1-doom/` (see its README).
- Input: 4 product renders (front, 3/4 front, back, 3/4 back) + a photo of the real mask.
- Pass 1 (10 rounds): block-out; head too small, then 54 % too big → 45 % with `scale_group` 1.2; hood was a tunnel
  (ellipsoid cutter) → elliptic prism cutter; mask built from loose boxes looked wrong → raised plates from the head
  surface (`shell_plate`); limbs thickened ×1.3; cape shortened to show the boots; hood tip added; colours toned down.
- Pass 2 (user asked: more angular mask, deeper folds, faithful machine block, less smooth sculpt):
  - Mask: `facet_hull` planes; chin vanished (tilted chin plane cut too high, then no volume) → fixed plane point and
    fused a chin block; dark lower face → front plane tilted up; mouth slot showed lit metal → backing moved forward;
    exact boolean failures on the stepped mouth plate → convex split + flat box; added cheekbone plates and eye frames
    after comparing with a crop of the chibi reference (the mask photo alone gives the wrong proportions for a chibi).
  - Folds: sine folds → `cloth_fold`, denser lathe, swags on the upper back, gathered hood bottom; folds looked flat in
    back views until the light rig turned with the camera.
  - Block: zoomed crops of the references showed a finned cylinder + slotted "E" housing + pipes and framed boxes →
    rebuilt; copper colour → dark bronze.
- Remaining differences reported: hand-sculpted softness of folds, exact boot plates, small base clutter.
- Pass 3 (user asked for the sculpt): cloth drape (collapsed → crumpled → smoothed partial drape), fusion into one
  volume (first try melted rings and plates → limb groups + finer voxels; belt kept separate), rolled hood rim and cape
  hem, blousing at the belt, armour legs and boots rebuilt from a `legs` close-up vs the reference crop; a "beak" on
  the raised knee was the kneecap pushing through the skirt → thigh brought forward, shin vertical.
  Final render: 7 views at 800 px / 96 samples ≈ 15 min on 4 CPU (run in the background).

### Generation 2 — star-spangled shield hero, smooth vinyl chibi (licensed character, not MIT), 2026-12-11
- Input: one 3/4 front product shot on white (no back view: back, side and close-ups are extrapolated). The image came
  inline in the chat and was not saved to disk, so `compare.py` could not be used: compared by eye, view by view.
- Measured on the image: figure 625 px = 3.4 units (184 px/unit); head 51 % of the height and 1.35 × the body width;
  eyes at z 2.13, ±0.36, radius 0.2; mask edge 1.86 under the eyes, 1.97 between them; chin 1.63; belt 0.87;
  shield radius 0.86 centred at z 0.92, seen at ~62° (ellipse ratio 0.47).
- Pass 1: block-out in one script (helmet + face opening + eye windows, A, wings, ears, body, belt, star, stripes,
  straps, fist, boots, shield). Floor horizon showed grey → shadow catcher + transparent film flattened on white;
  figure too small in frame → camera closer.
- Pass 2: eyes enlarged to fill the windows, wings hidden behind the head → splayed outward, fist ×1.15, helmet side
  grooves added (first version crossed the eye windows → started above the brow), puffier A bevel, round glints.
- Final 1: 8 views at 720 px / 48 samples. User feedback: "loose parts, the face is not the same, sculpted or
  assembled?" — it was assembled primitives (no fuse) and a ball face.
- Pass 3: fused into one volume (414 k faces, per-part groups for fillets), A strokes fused, baby face (cheeks, chin,
  brown iris crescent, eyes filling the windows; cheeks first bulged over the mask → smaller and further back), plain
  metal back on the shield.
- Tools built after this generation: `score.py` (+ rembg cut-out), `fit_view`, `studio_white` keeping `_rgba` renders.
  Self-test: a render scored against itself 0.935 (noise floor); `fit_view` found az 16° / el 12° for a true 17° / 11°.
- Pass 4 (user: "check the mask and face, not correct at all"): see § 4c "Face and mask": skin = ball + lower face
  fused, mask = inflated skin (not fused), continuous edge, framed eye windows, black eyes in front of a socket.
- Pass 5 (user: "the ears are not right, nor the fit of the mask with the rest of the face"): radial wedge for the
  face opening (even rim, edge over the ears), real ears, eye windows cut through the skin.
- Files: `references/gen2-captain/` (final, history of each version, scores of the loop when the image is on disk).

### Generation 3 — winged-helmet hammer hero (Thor), AI generator path (licensed character, not MIT), 2026-12-12
- Input: one 3/4 front render, 400 × 500, fake checkerboard in the JPEG; the user's method document (generate with a
  specialised image-to-3D model, inspect and correct in Blender, never fake a generation).
- Environment: personal "melodiscape" environment created with Hugging Face, PyTorch CPU hosts (two hosts found only
  on first refusal: download-r2.pytorch.org, us.aws.cdn.hf.co). Running TripoSR needed the user's approval.
- Generation: TripoSR on CPU, 35 s, 62 k vertices / 125 k faces, 2 parts, 388 open edges, vertex colours.
- Inspection: first sheet upside down (double axis conversion) → automatic upright/flipped choice; reference azimuth
  found by `fit_view` (90°), IoU 0.937, worst band the feet (-12.5 %).
- Correction: 6 stray vertices dropped, 388 open edges filled → STL watertight; photo projected on 30 % of the
  vertices (the reference side) and baked to 2048 px: eyes, highlights, helmet bosses back. Face still soft in geometry.
- Pass 2, finish (user: "like glass, make it soft like rubber, like the original"): 4 Laplacian passes + rubber
  material (roughness 0.6, specular 0.35, no coat) → satin surface, ΔE 20.1 → 16.8, IoU unchanged 0.938, STL still
  closed. A first try with sheen + subsurface came out milky after the GLB round trip (sheen re-imported at 1.0).
- Pass 3, colour and cape (user: "improve the cape and the colour, a bit dull"): photo palette transfer (8 Lab
  clusters), cape detected by hue (35°, ±10°, chroma > 30), given the photo's cloth red, ironed (20 passes) then
  11 folds opening to the hem → deep red, visible folds, IoU 0.940, ΔE 16.8, STL closed. Dead ends on the way: colour
  smoothing, despeckle, gutter fill and more samples did not remove the dark specks; ironing the cloth did.
- Reference: `references/gen3-thor/` (photo, every pass under `gen/`, final `model/`, `run.sh`), committed with the
  photos at the user's request.
- Found on the way: `export()` shipped the studio floor in generation 2's GLB/STL (fixed, models regenerated).

### Generation 4 — hooded armoured villain (Dr. Doom) again, AI generator path (licensed character, not MIT), 2026-12-12
- Input: a 2800 × 3500 product render on a dark navy set, with captions, a logo and two colour dots over the figure.
- Cut-out: rembg alone lost the shaded cape and the left arm → rembg OR navy distance (§ 2b step 1); captions inpainted.
- Generation: TripoSR, 87 s, 64 k vertices / 129 k faces, 378 open edges; raw IoU 0.952 (upright 0.946 vs 0.731).
- Correction: `--cloth-hue 136 --cloth-tol 18 --cloth-chroma 15 --name doom`. First pass found 5 % cloth (window too
  narrow for a dull green) → 36 %, then 40 % with detection on smoothed colours. STL had 3 non-manifold edges after
  the cloth ironing → final cleanup, closed. Corrected IoU 0.944, ΔE 25.8 (dark set vs white renders).
- Result vs generation 1 (hand-built from primitives): the AI path gets the silhouette, pose, pedestal, mask and eyes
  in minutes; generation 1 had crisper armour and rivets. Limits: dents on the hidden cape back, soft rivets.
- Reference: `references/gen4-doom-ai/` (photo, cut-outs, every file under `gen/`, `model/`, `run.sh`).
- Showcase artifact sources (Thor and Doom pages): `references/artifact-chibi-photo/`.

### Generation 5 — the user's own chibi from a selfie, AI generator path (personal likeness, not MIT), 2026-12-12
- First tries straight from the selfie: a primitive-built vinyl 3D chibi and an SVG cartoon traced from the photo
  (hair/skin masks, measured colours). Both looked like a generic chibi, not the user. Lesson in § 2b step 1.
- The user then made a chibi figurine sheet with an image generator (white set, plinth, face / profile / back / 3/4).
  Cut: `--crop 0,0,612,1286` (figurine only); the white gap between the legs was filled as figure → `--holes`.
- Generation: TripoSR 37 s, 41 k vertices / 83 k faces; raw IoU 0.956 (upright vs 0.755 flipped).
- Correction: defaults, no cloth (no cape): IoU 0.923, ΔE 23.7, STL closed, 55.9 × 55.2 × 120 mm. Likeness,
  crossed arms, curls, cargo pockets and sneakers all came through; the back (unseen) is plausible but soft and the
  plinth back is slightly tinted.
- v2, user: "darker like the references; hair and face look like glass, should be soft like real figurines". The
  texture was dark already: the white studio washed renders out (median L 42 vs 26) and satin specular made black
  curls grey glass → `--finish figurine` (roughness 0.8, specular 0.15) + preview `--exposure -0.6`: ΔE 23.8 → 19.4.
  Rule: before touching colours, compare the median L of texture, render and reference to find which one is off.
- Committed at the user's request: `references/gen5-jack-chibi/` (selfie, sheet, both failed tries, every AI
  file, `run.sh`). Code change: `cutout.py --holes`; `inspect_mesh.py --exposure --roughness --specular` (finish preview).

### Generation 6 — the user as a toddler, from an old blurred photo (personal likeness, not MIT), 2026-12-12
- Photo: an old print, blurred and cropped at the waist. Open-source sheet attempt (`ai/gen_figurine.py`, CPU):
  text alone gave a pale generic child; img2img on a chibi collage of the photo (`--strength 0.5 --ip 0.7`) gave a
  real chibi with the right outfit. The user's ChatGPT sheet was better still (consistent 4 views) and was used.
- TripoSR 67 s on the ChatGPT figurine, raw IoU 0.938. Vest back came out pink → `--cloth-hue 40 --cloth-tol 8
  --cloth-chroma 45 --fold-depth 0` (red ironed and recoloured, no folds).
- User feedback, in order: hair "glued, one block" → `--curls`; nose flat from the side → `--nose`, then the whole
  profile → `--profile`; ears → `--ear`; neck fused with the collar → `--seams`; face smeared → sculpt after the
  unwrap; nose a beak, lips and chin flat → `--mouth`, `--chin`, profile measured on the centre line.
  Lesson: judge depth only on a true 90° profile next to the reference profile, never on the 70° "side" view.
- Then: "an Adam's apple, flat chin, neck wrong, collar fused with the nape" → profile carried under the chin on
  skin only, jaw band relaxed, chin pad clipped at the chin line, seams also between nape hair and collar (v17).
- Result v14: STL closed, 58 × 53 × 121 mm, IoU 0.910, ΔE 18.7. Still short of the reference profile: the jaw
  underside and the chubby cheeks of the reference are not reached; ears remain small flaps.
- Then (circled on both profiles): "too much carved away, nose too pointy" → `--fill-face 2.5 --fill-jaw 0.78`, nose
  depth 0.004 (v20): full cheeks and jaw corner under the ear, IoU 0.909, ΔE 18.7. Remaining: stretched dark texels
  on the new jaw side (the front photo projects at a grazing angle there).
- Then "loop until front and side match": `--fill-front 265 --ear-move --skin-even 40 --proj-facing 0.35`, collar
  pushed back (v35, 15 iterations scored with `score_profile.py`): side IoU 0.920 → 0.931, front 0.909 → 0.911,
  ΔE 18.5; ear at the reference height, rounder jaw from the front, no streaks on the cheeks. Plateau: what is left
  (crisp ear folds, neck shorter than the reference, collar high) needs a better generator or hand sculpting.
- Then "ears crumpled, check everything": every view checked zoomed (head on 5 sides, feet, plinth, STL) →
  `--ear-build --plinth`, cheek relax, seams off shadowed skin, old ear skin left in the hair repainted (v46): ears
  read as ears from every side, clean plinth with whole shoes, no face scratches; STL 58 × 55 × 121 mm, 4 closed
  shells, 0 non-manifold edges; side IoU 0.926, front 0.904. Left: a small dark speck under the right jaw.
- Then "the side never matches: size front and side to one height, sculpt both together, board every time, on both
  axes" (v47–v58): reference board with ortho views (above). Causes found in order: plinth press shifting the photo
  (`co_frame`), chin taken from the figure share, stray render pixels faking the figure bottom, curls growing the head
  after the fit (face 0.06–0.12 of the head too far back in profile while the internal fit plot matched), photo
  framed on the uncurled top. v58 = `--chin-share 0.365 --front-fit 265 --symmetrize 2 --profile-anchor head
  --fit-neck --ear-build --ear-flare 0.7`: every board deviation under 0.042 head heights, depth per row within 0.02
  from crown to jaw, ears visible from the front; STL 55 × 55 × 121 mm, 0 non-manifold, 4 closed shells. Left: the
  nape and back collar ~0.07 behind the reference (cloth is not moved), photo shadow smudges on the neck.

### Generation 7 — a curly-haired toddler from a view sheet (personal likeness, not MIT), 2026-12-13
- Input: one sheet image, a full-body figurine (front) beside face, profile, back and 3/4 head panels. Front cut-out
  from the figure (`cutout.py --crop`), each panel cut on white with its label pill rows cleared; panel hair-top and
  chin rows measured on zoomed crops (`landmarks.rows` fails on head-only panels). The model download needs
  huggingface.co and download.pytorch.org reachable from the session.
- TripoSR 39 s on CPU, 41.7 k vertices; flipped (IoU 0.940 flipped vs 0.728 upright), ref IoU 0.912, ΔE 27.6.
- v1, gen 6's options (`--cloth-hue 37`, `--profile`, `--ear-build`, `--fill-face 2.5 --fill-front`, `--curls`,
  `--seams`, `--plinth`, `--front-fit`, `--symmetrize 2`, `--profile-anchor head --fit-neck`): STL closed 55 × 55 ×
  121 mm, IoU 0.881, ΔE 23.2, board worst 0.052 (lower face too wide). Its inspection fitted the back of the
  symmetrised head (azimuth -74): `--rot-z 90` on every corrected inspection from then on.
- v2 `--proj-profile --proj-back`: the side and back panels textured the head (back registered at scale 1.04, outline
  error 5 %), but the profile's skin painted orange patches on the model's temple hair → class matching (v3).
  `--taper-front 263`: cheek +0.052 → +0.008. Worst 0.035.
- v3–v6, the sheet compare (`sheet_compare.py`) showed a sloping neck, a beige smeared back collar, pale low ears:
  `--neck-skin` (little change), `--proj-free-rows`, `--proj-ears` with the photo's skin tone, no `--fill-front`
  (the throat right under the chin then matched: 0.221 vs 0.236 head heights behind the chin pad).
- v7: rows measured on both profiles: the whole chest sat 0.10–0.13 head heights behind the reference, relative to
  the chin → `--fit-torso` (0.063 in the head-registered frame; chest rows now within 0.05 in front, 0.03 behind),
  `--seams` off (its groove drew a torn dark line around the collar), `--ear-flare 0.65` (ears stood out too far
  from the back), back free row below the hairline. Board worst 0.026 (eye 0.001, mouth 0.026, cheek 0.003, nose
  0.0, chin 0.022), IoU 0.880, ΔE 24.2; STL closed, 0 non-manifold, 57.7 × 55.2 × 121 mm (the head now overhangs
  the round base a little), 286 k faces.
- v8 (first delivery): back panel cut above the vest pattern's tips (`--proj-max-rows 455,436`): cut by the panel's
  edge, the tips of the back intarsia had read as two cream flecks mid-back. Side free row 375 instead of 360 did not
  remove the collar line. Same shape and scores as v7.
- Then (user, on the compare sheet): "the side view is not right: nose flattened, lips too triangular". The panel's
  outline drawn on the render: the nose tip in place, everything under it 0.03-0.06 head heights too far forward
  (dip under the nose and groove under the lower lip filled; the nose sculpt, lip pout and chin ball placed on the
  front photo, whose nose and lips sit 0.01-0.02 lower than the profile's). The board had passed it (worst 0.03).
  v9: `--profile-final`, no `--chin`, `--mouth` depth 0.005, nose sculpt on the photo's tip: silhouette within
  0.004, board worst 0.021 (chin 0.022 → -0.005), but the lips came out skin-coloured in profile. v10:
  `--front-rows`: pink lips on the relief, board mouth 0.021 → 0.011, but its eye pair moved the painted eyes (eye
  0.005 → 0.015). v11 (delivered) without the eye pair: board worst 0.013 (eye 0.005, mouth 0.011, nose -0.003,
  chin -0.005); STL closed, 0 non-manifold, 57.7 × 55.2 × 121 mm, 284 k faces.
- Left: the chin's underside ends 0.01-0.02 lower than the drawing's flat one; a ragged dark line where the
  collar meets the neck (the panel's collar shadow, see § 5); the nape hairline ends ~0.05 above the panel's; below
  the back panel, the legs and shoes are the generator's guess; curls are darker, blockier bumps than the drawn
  spirals; skin slightly more saturated than the drawing.

### Generation 8 — a curly-haired toddler from a view sheet, local CPU replay (personal likeness, not MIT), 2026-12-14
- Input: one sheet (full-body figurine plus face, profile, back and 3/4 head panels with label pills). Panels were cut
  above their pills, so there were no pill rows to clear (`cutout.py --crop ... --height 0`). Landmarks were read on
  zoomed, gridded crops.
- Local setup on Linux (8 cores, 15 GB, no usable GPU): TripoSR venv plus 1.6 GB of weights. TripoSR took 574 s on CPU
  (CPU busy and swapping; gen 7: 39 s), producing 42 k vertices. Raw IoU 0.903, ΔE 27.7. `inspect_mesh.py` took 5.5 min.
- v1: gen 7's v11 options replayed unchanged (`--profile-final`, `--front-rows`, `--fit-torso`, `--proj-profile
  --proj-back`, `--ear-build`, `--curls`, `--plinth`). Correction took 22 s. Shape and profile were right, but red
  patches showed on the temples and cheeks: the skin sat inside the soft edge of the cloth window (see § 2b).
- v2 (delivered): `--cloth-hue 36 --cloth-tol 6 --cloth-chroma 60` removed the patches. IoU 0.891, ΔE 22.7. STL
  closed, with 0 non-manifold edges; 59.4 × 55.5 × 121 mm; 188 k faces.
- Left: a dark line where the jaw meets the collar, a smeared nape and back collar, ears paler than the panel, and curls
  that read as blockier bumps than the drawn spirals.

- v3, 2026-12-15, pipeline v2 colouring test (owner: "test gen8-sheet"): `generate.py --engine-raw` on the raw
  TripoSR mesh (nothing sent out: a private likeness), front az 86, IoU 0.908. `paint_views.py` with the figurine and
  the face, profile, back and 3/4 panels as partial views (`@0.55`): all registered (IoU 0.85-0.94, profile +97).
  First paint: doubled eyes and mouth (two drawings averaged) → `--winner` (one view per point, resolution decides).
  Then an eye stretched where the 3/4 panel took over from the face panel → 3/4 left out, `--power 5`. Result: IoU
  0.897, ΔE 20.4 (raw 19.8), STL closed 56.5 × 53.4 × 120 mm. Colours right on every side, face still blurred: below
  v2. Lesson: colour projection needs the face relief first. Gallery: `gen8-sheet/v3`.
- The gallery files of this generation are committed at the owner's request (production gallery for moderators).
- v4, 2026-12-15 (owner, on v2's front view: "a hollow between the cheek and the chin"; with two box-modelling
  tutorial videos to follow). Diagnosis on the shaded shape: stripes from `--profile-final` (one-row smoothing of a
  2-3 vertex front line, 4 iterations), and the jaw tapered to the full-body figurine, 15-28 % narrower than the face
  panel. Fixes: `--pf-sigma 4 --pf-band 1.5`, `--taper-panel face_ref_cut.png@3,340 --taper-max 1.2`, `--part-smooth
  face=16,jaw=24,neck=10,body=4`. Round cheeks down to the chin, nose and lips kept; IoU 0.894, ΔE 22.8 (v2 0.891,
  22.7), STL closed, 0 non-manifold, 59 × 55 × 121 mm. A voxel cage +
  Catmull-Clark (the tutorials' method) also removed the stripes but resamples the mesh and its labels; not kept.
  Left: the collar's colour smeared under the chin, the neck in profile. Everything to regenerate (sheet, raw mesh,
  `run.sh`, the method of both videos part by part, the animation): `references/gen8-sheet/`, committed at the
  owner's request.
- v5 attempt, 2026-12-15 (owner, on v4: "the chin is wrong, the cheek and the collar are fused, the ears differ, the
  cheek pulls them down; you compared along X, never along Y"; then "lips and chin wrong from the side, the eye
  too"). Built `axis_board.py` (both axes), `sheet_compare.py --clay`, `grid_sheet.py`. Found: the face panel's chin
  at row 356, not 340 (fixed rows: features no longer "0.06 too high"); the raw TripoSR mesh has a round chin but no
  neck (chin on the collar); the fin under the chin is made by `--profile-final` pulling the chin's underside forward
  (gone without it; a forward-facing-normal weight shrinks it but does not remove it); `--carve-lower` (both panels'
  skin outlines, a superellipse per row) gave a neck from the front but a hollow under the ears, and a Y fit of the
  chin's underside made a hanging tongue. Not delivered: owner, "still a sawtooth, a big hollow after the ears".
  Conclusion: row-by-row fits on a coarse single-view mesh have reached their limit for the head. Next: the head
  box-modelled on a cage fitted to the grid sheet on both axes (the tutorials' method), the body kept.

### Bench 0 — TripoSR baseline for spec 19 (Doom, licensed character, not MIT), 2026-12-15
- Model: generation 4's raw TripoSR mesh (`references/gen4-doom-ai/gen/tripo_256/inspect/oriented.ply`, one front
  3/4 view in). References: the front product render (in the repo) and three private 201 px renders (front 3/4,
  back 3/4, back) cut with `cutout.py --crop 0,0,201,232 --keep-hue 136` (`--mode combined` for the backs).
- `qa_views.py --front-az 110 --search 40`: front_hi az -20 IoU 0.951 ΔE 18.9; front_lo az -10 IoU 0.811 ΔE 21.5;
  rear 3/4 az 100 (window edge) IoU 0.837 ΔE 24.8; rear az -160 (elevation at the window edge) IoU 0.882 ΔE 20.0.
- Seen on the sheet: the hood's back is a smooth dome without the drooping peak, the cape back has no folds, the
  face close-up is smeared, the pedestal is a lump. These are what the multi-view engine must beat.

### Bench 1 — TripoSR vs Hunyuan3D-2mv on Doom (licensed character, not MIT), 2026-12-15
- Owner approved sending the Doom references to the official `tencent/Hunyuan3D-2mv` Space. Views sent: the front
  product render and the private 201 px back render (front 3/4 and rear 3/4 renders are not orthogonal views, so
  not sent as left/right). The back cut lost the legs and base: scaled by hood width (`--scale-by top-width`).
- `/generation_all` (textured) failed in the Space ("Unknown format for load: ply"); `/shape_generation` returned
  1.76 M faces (turbo, 5 steps, octree 384, seed 1234), 3.4 s of GPU; the adapter run took 238 s (queue), its first
  try failed on the Space side. Reduced to 200 k faces, inspected: fitted front az -4 (front-az 16), size 73 × 66 ×
  120 mm.
- `qa_views.py --front-az 16 --search 40`, IoU against TripoSR's: front_hi 0.927 (0.951), front_lo 0.803 (0.811),
  rear 3/4 0.838 (0.837), rear 0.892 (0.882). ΔE ~60: untextured, not comparable.
- Grey clay at 7 angles (`/chibi`, bench 1): Hunyuan has the hood's drooping peak, deep cape folds on the back,
  a sharper mask and fists, a cleaner pedestal; TripoSR has a smooth dome hood and a flat cape. Hunyuan defect: a
  small hole in the cape's back. Next: colour the Hunyuan shape (project the front and back photos, then the
  palette), then the owner's verdict per part.

### Bench 2 — colouring the Hunyuan3D-2mv shape (Doom, licensed character, not MIT), 2026-12-15
- Owner's verdict on bench 1: Hunyuan3D-2mv is the engine; next, its colour. New module `pipeline/modules/
  paint_views.py`, then `pipeline/generate.py` (one command) and `METHOD.md` (the method, at the owner's request).
- Input: bench 1's shape (`oriented.ply`, front-az 16), the front product render and the 201 px rear render at the
  cameras the shape QA fitted (-20@6, -170@18); prior: generation 4's TripoSR `oriented.ply` (front-az 110).
- Rounds (renders at 7 angles each, `/chibi` bench 1, version "painted"):
  1. projection + mesh diffusion for unseen surfaces: right where seen, but grey and pink smears on the cape's right
     side: the cut-out's transparent RGB sampled between vertices, and 65 % of the vertices seen by no photo.
  2. transparent pixels pre-filled with the nearest figure colour, weight ramped over 2 % of the figure height from
     the photo outline: smears smaller.
  3. cross-view check (drop a photo's colour near its outline where the other views, diffused, disagree): the back
     view diffused is green everywhere, so the front lost its armour (16 622 vertices). Reverted.
  4. coverage map (red front, blue rear, green unseen): the cape's right side is unseen; the diffusion pulled the
     armour's grey across the mesh. Fill from same-facing nearest seen vertices: worse (the shoulder plates face the
     same way).
  5. TripoSR prior (ICP median 0.053 units): parts right on every side, armour grey on the left arm and leg.
  6. photo dropped on grazing surfaces where it contradicts the prior (arm in front of the cape): big smear gone,
     grey specks on the hood (dull prior green snapped to the palette's grey).
  7. prior distribution matched to the photos' (Reinhard, per Lab channel) before snapping: hood clean (delivered).
- QA (same settings as bench 0): IoU front 0.928, front lo 0.805, rear 3/4 0.832, rear 0.893; ΔE 17.5 / 23.3 /
  26.3 / 19.7 (TripoSR: 18.9 / 21.5 / 24.8 / 20.0). STL closed, 0 non-manifold, 73 × 66 × 120 mm, 200 k faces.
- Left: thin light streaks on the cape's right side and dark ones on its back edge; ~68 % of the surface coloured
  by the prior, as no profile photo exists. The owner's new orthographic sheet with a profile is the next gain.
- Machine pitfall found: `import bpy` hung on a dead GVFS mount; `XDG_RUNTIME_DIR` set to an empty folder fixes it.

### Generation 8, parts v1 — head and body modelled part by part on the grid sheet (personal likeness), 2026-12-16
- Owner: "build the skull first, then the hair: separate skills", then "specialist code and skills for every body
  part, skull, eyes, mouth, ears, hair, arm, hand, fingers, body, clothes, down to the feet", "review all the
  modelling skills, we need perfect 3D", "the other parts too". User-level modelling skills reviewed (orthographic
  registration, contour-to-mesh, reference-to-3d, character-artist, chibi-style, sculpting, validator): their
  contract (front locks X/Z, profile the depth, measured gates) is the grid sheet's; parts follow it.
- `cage_head.py` (one script) split into `ai/parts/` + `build_head.py`; skull: first try = outer minus the hair
  thickness kept the fringe's ledge and the curls (a helmet); cranium as wide as the cheek = an egg; trusting the
  outer surface to the face panel's hairline = a ledge at the brow (the profile's fringe overhangs a forehead the face
  shows bare). Fixed: cranium superellipsoid from the brow, the widest head row and the hair's back; skin line at the
  brow in front. Hair: bald back (skull clipped to the outer surface) → keep the thickness; shelf → thinning edge.
- Body (`build_body.py`): chin first taken on the centre line hit the lips, then the V-neck skin; eyes first hit the
  hair beside the forehead → eye and mouth rows + the head sheet's ratio (eye 247, mouth 335, chin 372). Legs never
  separated (the cut fills holes) → crotch on the background class. Ankle on one short run → smoothed. Shoes 1.9 x
  width were slabs → 1.45. Fingers 0.22 x half-width were claws → 0.3. Body front IoU 0.892 (head rows not in the
  check), trunk depth from the profile's chest (centre 0.059, 0.75 of the width).
- STL: 72 non-manifold edges from the neck's and the collar's bottom caps on one plane → the neck ends 0.02 higher:
  0 non-manifold, 0 boundary, 19 shells, 51.6 × 51.6 × 120 mm, 1.18 M faces. Files (private, not committed):
  `~/Téléchargements/chibi-boy-gen8/parties-v1/`.
- Left: the face is flat in clay (photo carries it), a small V ledge where the fringe ends, the shirt collar a flat
  slab at the shoulders, curls painted not modelled, body depth a ratio (no body profile panel).

### Generation 8, parts v2 — hairline and ears (personal likeness), 2026-12-16
- Owner, on the parts v1 front view: "the head is not even right: skin in the hair, the ears are not right; we need
  code and skills for that" → `ai/parts/hairline.py` and skill `chibi-hairline`; `chibi-ears` and `chibi-hair` updated.
- Causes, in order: the hairline was azimuth knots (a cap), so the side of the head above the ears was skull, painted
  skin by the profile; the temple skin was as wide as the side hair (the face panel's hair outline), so the profile's
  temple skin landed on wide sides; the hair took the profile's skin and the skull the panels' hair (no class rule).
- Rounds (p11-p20): front hairline column by column (V gone); temple narrowing per row (terraces) → smoothed, from the
  side hair's edge (the fringe is not the side hairline); side hairline = the profile's HAIR class (holes, a bald window
  at the temple) → non-skin component from the head's top; hair edge a 0.02 cliff → skull dip faded in, 0.008 minimum;
  colour by class (hair only hair, ears only skin, skull no panel hair outside the hairline). Ears: blob's straight
  front edge rounded by its ellipse, thinner tragus side, helix rim, antihelix, deeper concha, lobe hugging the head.
- Checks now in `head.json`: bare scalp share 0.106 (old probe) → 0.001; ear profile IoU 0.997, ear width 0.395 vs
  0.384. Left: the two panels place the ear 0.02-0.04 apart in height (profile kept); thin skin streak at the fringe's
  top corners; curls still painted, not modelled.

### Generation 8, head optimisation (personal likeness), 2026-12-16
- Owner: "optimise the head generation, it is still not right". Judged in clay first (front, side, 3/4, back, face
  close-ups) and on a shaded depth map of the skull field (`front - x` per (y, s), no mesher in the way).
- Found and fixed, in order (h1-h14):
  - a band from ear to ear at the nose and lips: the face's base kept them (opening 0.16 head) → 0.24;
  - lines across the face where a per-row smoothing switched (ridge at s 0.6, the lips' sigma band) → blended;
  - eyes as raised discs (the dome's sqrt edge) → a soft mound;
  - vertical flaps beside the eyes and holes at the fringe's corners (the outer head cut in front of the side hair)
    → a separate skin head, narrowed in front of the side hair only (a whole-slice narrowing opened bare windows;
    a reversed ramp grew a pillar above the ear);
  - a hollow forehead between the temples (skin trusted only from the brow, hair thickness cut from bare skin) → the
    profile's forehead skin under the fringe, skin line at the face panel's hairline;
  - a square notch under the ear and a shelf over the neck → occiput sloped into the neck, smooth max with the jaw;
  - rings above the ear: the head's outline taken as a hairline (the background next to the hair is hair now), the
    hair's edge cap binding far from the edge, and a margin almost vertical at the side (superellipse radius now);
  - stripes and a knob on the crown → width and depths smoothed as squares, point-reflected above the top;
  - the cheek seen from the side smeared by the front photo → front panel weight 2 → 1 (a sharper blend made seams).
- Checks: bare scalp 0.0001, ear IoU 0.997, 68 tests OK; full figure STL 1.18 M faces, 0 non-manifold, 0 boundary,
  51.6 x 51.6 x 120 mm. Left: a faint diagonal line from the eye's outer corner to the ear top (end of the temple
  narrowing), a light band across the cheek at the jaw in profile colour, the collar standing off the neck, curls
  painted.

### Generation 8, head fixes after the optimisation (personal likeness), 2026-12-16
- Owner: fix what was left: the diagonal line from the eye corner to the ear, the light band on the cheek in profile,
  the collar standing off the neck, painted curls.
- Diagonal line: not geometry. A panel-share map (each panel painted pure red, green, blue through the real
  `volume.project`) showed the face panel painting the wedge's place, so the wedge was the profile's drawn eye, which
  sits further back than the face panel's. Weight tricks (profile off around the eye ellipse, face panel forced)
  drew the zone's outline or let temple hair in; erasing the eye from the profile panel worked (`chibi-eyes`).
  First try erased it after the panels were sampled: check the order when a colour fix "does nothing".
- Cheek band: the face width per row had a kink where the ear's cheek bridge ends (flat 0.325, then -0.05 in 0.03
  head): smoothed over 0.03 head in the face rows (`sheet.py`); panel choice by normals averaged over the mesh
  (`volume.smooth_normals`, 80 passes), so a crease no longer flips the painting panel.
- Collar: hugs the neck, V opening in front (`chibi-clothes`). Curls: sculpted (`chibi-hair`).
- Checks: 68 tests OK; full figure STL in the delivery entry of the handoff.

### Generation 8, mouth and lower face rebuilt (personal likeness), 2026-12-16
- Owner: the head is almost right, but the mouth is not, and in front view the cheek-to-chin transition does not
  match the reference: redo the generation steps and the mesh there; code and skill for the mouth.
- Lower face: measured the front render's silhouette per row against the face panel, framed identically. The outline
  under the ear was the jaw contour's min (a straight line to a pointed chin, 0.03-0.04 inside the full cheeks), and
  the ear band stayed full width down to the lobe (a jowl corner). Now `sheet.lower_face` (outline of the face region,
  round superellipse chin), band at the cheek's width under the lobe (`chibi-skull`).
- The panels disagree on heights (lip line 0.870 on the profile, 0.892 on the face): built on the profile's rows,
  the lower face was 0.02 too long in front view. Every part is now warped onto the face panel's rows after colouring
  (`volume.front_warp`).
- Mouth: lips were the ridge's gaussian (a blob). Now: lip line on both panels, lips as their own volume over the
  skin chord, outline from colour (the red class found only 0.055 of 0.072 half-width), detail displaced on a
  conformingly refined mesh (`volume.refine`) because res-200 voxels blur anything under 0.01 head (`chibi-mouth`).
  Tries: cross-section power 0.6 = a box; a width switch at the lips' top = a crease across the upper lip.
- Checks: 72 tests OK, validate-architecture OK, full figure STL closed 51.6 x 51.6 x 120 mm, body IoU 0.892.

### Generation 8, bosses between cheek and face removed (personal likeness), 2026-12-16
- Owner: "bosses between the cheek and the face"; then: review, angle by angle, what is wrong.
- A shaded depth map of the skin field showed two horizontal bands across the face. (1) At the eyes: the skin's width
  in front of the side hair (W - temple_d) went 0.25 -> 0.35 -> 0.29, because the temple narrowing faded out while W
  was still the width with hair and ears. Now `skull.face_width`: the front half of each slice takes the smoothed face
  width (outer head too), the widest point keeps W. (2) At the nose: the nose's gaussian (sigma 0.075) pushed the
  cheeks forward; sigma 0.045 over the nose's rows (`chibi-skull` 1d and pitfalls).
- Tries: a correction table (creases at the sides); a cap at the cheek's width (gap under the side hair); the skin
  alone narrowed (the hair a slab over a hollow at the temples); the width up to the side hair (flaps, temple hair off
  the skin).
- Still wrong, by angle: front, the hairline is a step (the fringe's thickness) and the temple hair a wedge; 3/4, the
  side hair's edge is a hard seam at the temple; profile, faint horizontal streaks on the cheek's colour, the hair
  starts lower on the forehead than in the reference; back, the ears are flat slabs and a square tab shows at the nape.
- Checks: 72 tests OK, validate-architecture OK, STL closed 51.6 x 51.6 x 120 mm, body IoU 0.892.

### Generation 8, shelf from the eyes to the ears removed (personal likeness), 2026-12-16
- Owner: a bump runs from the eyes to the ears in front view; why is no generation a perfect match?
- Measured: at the eye rows the photo's skin is 0.285 wide (half), the model 0.34-0.37: the face panel's outline there
  is the side hair over the ear's top, the hairline ends above it, so it came out as skin. Now `skull.skin_width`
  (`chibi-skull` 1e): the photo's skin run in front of the ear, W behind it; the face's front half capped at that run.
- Lesson: every width read from a photo outline must say what it holds (hair, ears, skin). Compare per row with the
  photo's skin run before judging a render; the clay render shows shelves the colour hides.
- Checks: 72 tests OK, validate-architecture OK, STL closed 51.6 x 51.6 x 120 mm, body IoU 0.892.

### Generation 8, every angle fixed and an automatic row check (personal likeness), 2026-12-16
- Owner: fix what is still wrong; analyse a proposed pipeline (one photo, MediaPipe landmarks, parametric head,
  procedural curls, TripoSR as comparison only, staged CLI, QA report) and say which method is best.
- Analysis: the proposal is the parts path already built (§ 2d), with one input less (one photo, we use a view
  sheet: better for the profile and back). Taken from it: an automatic QA report before any render
  (`skull.check_rows` in `head.json`), curls as volumes, not a bumpy sphere. Not taken: a new repository and CLI
  (the skill's scripts already resume per part), TripoSR as a base (§ 2d step 5).
- Fixes: curls as round domes with a ring groove (`chibi-hair`), the back of the ears a bridged convex cup
  (`chibi-ears`), the neck smoothly united with a domed top (no box at the nape), temple skin narrowed 0.05 higher
  than the hair (`chibi-skull`), the profile's erased eye Laplace-filled (no light band, `chibi-eyes`).
- Row check: gen 8 v5 state 22 rows too wide (max 0.105 head), now 0 rows, bands 0.003 (tol 0.004).
- Left: the temple hair reads as square sideburns in front view; the fringe overhangs as a thick mass in profile
  (as the reference, but smoother); a light strip at the nape under the hair's edge in colour.
- Checks: 74 tests OK, validate-architecture OK, STL closed 51.6 x 51.6 x 120 mm, body IoU 0.892.

### Generation 8, temples and nape (personal likeness), 2026-12-16
- Owner: "continue" (left after v8: square sideburns, the nape's light strip).
- The skull alone showed it: behind the ear the skin kept the outline's width (fins above the ears in front view), and
  the nape's plane cut stood as a flat tab. Skin narrow behind the ear, nape cut curved, nape colours blended.
- Side hair: curls on the hair's own surface (the thin hair in front of the ear was smooth, a step against the curls),
  faded over 0.015 on the sides, thickness ramp 0.14 there. Checks before rendering: the skull alone, every time.
- Row check 0 rows, bands 0.003. Left: the side hair still overhangs the temple at the eye row (the photo's outline is
  hair there, so it is right in amount, but its underside reads as a ledge in clay).
- Checks: 74 tests OK, validate-architecture OK, STL closed 51.6 x 51.6 x 120 mm, body IoU 0.892.

### Generation 8, side hair and fringe edge (personal likeness), 2026-12-16
- Owner: "continue with what is left" (the side hair's ledge at the eye row, the fringe in profile).
- A profile sheet (photo and render framed alike) showed it: the side hair in front of the ear started 0.008 thick,
  under a voxel, so it was not meshed; the skull painted dark stood smooth under a ledge. Now 0.018 at the edge,
  ramp 0.11. Fringe: curls faded over 0.025 (not 0.06: a smooth headband), only domes where the hair is thin (dips
  punched holes).
- Left: the fringe's thin edge stays smoother than the curls above it.
- Checks: 74 tests OK, validate-architecture OK, row check 0 rows, STL closed 51.6 x 51.6 x 120 mm, body IoU 0.892.

### Generation 8, forehead and neck root (personal likeness), 2026-12-16
- Owner: the forehead slopes up into the hair; a big hollow between the jaw and the nape.
- Measured on slices, not guessed: the skin's centre front rose 0.444 -> 0.464 under the fringe (the profile's ridge
  is the fringe there); under the ear (Y 0.12-0.19) the head's underside stopped at s 0.86 and the neck (0.09 wide)
  never reached it. Skin front capped by the bare forehead's continuation; neck top flared to 0.18.
- Checks: 74 tests OK, validate-architecture OK, row check 0 rows, STL closed 51.6 x 51.6 x 120 mm, body IoU 0.892.

### Generation 8, skin colour and jaw outline (personal likeness), 2026-12-16
- Owner: colour stains on the jaw by the ears and on the nape; a small flaw between cheek and chin; check every mm.
- New close views (`--ear`, `--flat` = vertex colours alone) found: the back photo's skin 0.79 as bright (dark stains
  wherever it paints) -> `volume.match_back` gain on its non-hair pixels; jagged ear outlines from the binary class
  test -> soft class maps; ear backs painted with the front's folds -> plain skin; the neck beige-green from the back
  photo's collar -> skin only; the cheek-to-chin corner copied from the photo's outline -> `skull.round_jaw`.
- Checks: tests OK, validate-architecture OK, row check 0 rows (band 0.0024).

### Generation 8, body: shoulders, hands, feet (personal likeness), 2026-12-16
- Owner: a separation at the hands and the shoulders; optimise the body, clothes, arms and feet.
- Close views per region (`--body`, `--hands`, `--feet`, six angles, colour and clay) found: the head build's collar
  taken to the shoulders' cloth width and cut flat (a slab, the arms hanging under it); the vest's straps measured as
  trunk; the upper arm a stalk (only the strip outside the strap is visible); fingers 2 voxels thick fused into a
  mitten; shoes as rounded boxes whose upper stood out of the trousers as balls.
- Fixed in `collar.py`, `torso.prepare`, `arm.measure`, `hand.py` (own 3x grid), `foot.py`; the V shows the shirt.
- Checks: 76 tests OK, validate-architecture OK, row check 0 rows, STL closed 51.6 x 51.6 x 120 mm, body IoU 0.888
  (0.892 before: the slab filled the shoulders' outline; the arms now alike).

### Generation 8, parts v13 — neck, collar, garments, colour without light (personal likeness), 2026-12-16

- Owner: "a black stain on the neck and nape, a cut between arm and shoulder"; then "many wrinkles on the neck";
  "leave the skin colour as it is, do not model the shadows, the lighting does that, same for every part and the
  clothes". Every photo is now de-lit per material class before it paints (`volume.delight`, rule in § 2d step 4b).
- Asked whether to generate the body without clothes and model the clothes after: not for a real person, least of all
  a child; the body under the garments is a neutral mannequin measured from the clothed views, and each garment is a
  shell on it (already how the parts are built).
- Collar: a stand from the neck down into the vest's neckline and a fall folded over it at 56° (at 42° it floated as
  a disc over a ring of bare neck; before that it was a box round the neck), shirt cloth colour only.
- Vest strap wraps the top of the arm; vest back gets the front's knit; wrist 0.85 x the hand's half-width (no step
  under the cuff); trousers straight (thigh radius tapering 8 %, both legs alike).
- Follow-up: the collar was a ring apart from the clothes (reference: lying on the vest) -> built with the body as a
  shirt collar on the vest's surface (`clothes.collar`); the armhole covers the sleeve's top cap; neck and nape one
  skin tone (the throat's, de-lit) faded in from the jaw and the hair's back edge (the nape was greyer, like cement).
- Head n36 (rows: width_excess -0.0002, band 0.0024), body b19 (IoU body rows 0.889), STL 1,263,376 faces, 0
  non-manifold, 0 boundary, 51.6 x 51.6 x 120 mm. Tests 77 OK.

### Generation 8, parts v15 — the shirt collar folded like a real one (personal likeness), 2026-12-17

- Owner: "the collar is flattened along the vest, not like real collars"; then "it is there but not folded like
  the reference". The collar is a stand plus wings folded over it (`clothes.collar`, chibi-clothes), on its own 3x
  grid; one cloth colour (the photo's folds on it read as stains). Iterations: flat shell -> straight plate (shelf)
  -> wedge (fingers) -> thin plate (holed on the figure grid) -> folded plate on a fine grid.

### Generation 8, parts v16 — fold, shirt in the V, armhole (personal likeness), 2026-12-17

- Owner: "we still do not see the collar's fold, nor the shirt in the vest"; and the square collar points, the
  horizontal armhole edge. Collar as a swept centre line (stand, fold with a slit, wing), the stand closed in front;
  a wide V with a ribbed edge showing the shirt's placket and buttons, one cloth colour; an egg-shaped ribbed
  armhole. STL closed, body IoU 0.889.

### Generation 8, parts v17 — the open shirt collar (personal likeness), 2026-12-17

- Owner: "not yet the right collar; look, download images and redo it completely: no fold, no buttons, no join with
  the shirt". Compared side by side with the reference and with free photos of shirt collars under a vest
  (Wikimedia Commons): the collar is open. Redone: one opening line through the collar and the shirt's fronts,
  skin in the V, broad wings with outer points, placket and buttons between the wings (chibi-clothes).

### Generation 8, parts v18 — the collar cut from its pattern (personal likeness), 2026-12-17

- Owner: still not the right collar; download images, download patterns, fold correctly, make a skill and code for
  collars, shirts and pullovers. Downloaded free Commons photos and pattern diagrams; new skill
  `chibi-garment-patterns` and `ai/parts/garment.py`: the stand and the fall drafted flat (fractions of the neck's
  girth), folded on the neck (roll, drop, lay on the vest), solidified as closed cloth sheets.
- Owner, mid-way: "only a collar, not a whole shirt; make the shirt with the collar, then assemble". The shirt is
  now one garment: body (neckline = the stand's seam), sleeves, collar, two plackets from the stand's ends down under
  the vest, two domed buttons, the skin opening between the fronts.

### Generation 8, parts v27–v28 — wider collar points, crotch raised (personal likeness), 2026-12-17

- Owner: loop head to feet, as faithful as possible; the gallery link fell back to v22 (the local API reads
  `apps/api/.data/chibi-gallery`): versions now go through `scripts/chibi/gallery_version.py` (every API folder,
  3 latest kept; committed versions are protected by git in the gallery's own checkout).
- v27: fall 0.25 C at the point and chest angle 1.40 (crease, replaced). v28: angle back to 1.25, points Y ±0.164.
- v28 body: the crotch was 0.14 head low (the legs' gap sits 12 px off the head's centre): read near the centre line
  (`chibi-leg` § Method). Model-only pixels on the body 5419 → 4755; the blue triangle between the legs is the cut
  filling the gap (the IoU 0.888 cannot see it). Next: hands (open flat palms; the photo's fingers curl).

### Generation 8, parts v26 — the collar without pinches (personal likeness), 2026-12-17

- Owner: go on. The pinches over the buttons came from the chest lay starting at the drop's top where the cone
  began (largest kink along the collar 0.08 → 0.008); the cone now stays on the front sides, so the vest no longer
  shows under the collar in profile. Wings at |Y| 0.15-0.2 within 0.03 head (v25 0.02); profile, points
  unchanged. STL closed. Gallery and owner folders pruned to the 3 latest (v24-v26).

### Generation 8, parts v25 — the collar's sides rising from the neck (personal likeness), 2026-12-17

- Owner: go on; keep only the 3 latest versions. At the sides the fall drops out from the stand as a cone, kept off
  the fronts and the back, smoothed into one sheet: the collar's top at |Y| 0.15-0.2 within 0.02 head of the photo
  (v24 0.04-0.06 under); profile and points unchanged (≤ 0.018, ≤ 0.011). Left: small pinches at the roll over the
  buttons, the fall a little off the vest at 60 degrees. STL closed.

### Generation 8, parts v24 — the stand leaning to the neck, sharp points (personal likeness), 2026-12-17

- Owner: go on (and v23 missing from the gallery: added by hand to the served manifest, as v22). The stand now
  leans back toward the neck as it rises and the point stands out of the outer edge: profile within 0.018 head of
  the photo at every row (v23 0.062), points Y ±0.14, z -0.136 (photo ±0.15, -0.13). STL closed, body IoU 0.889.

### Generation 8, parts v23 — the collar's fronts laid on the chest (personal likeness), 2026-12-17

- Owner: go on with the collar. The fronts now lie on the chest itself at a fixed angle (`ChestTable`,
  `CHEST_ANGLE`): the points moved from Y ±0.10, z -0.18 to Y ±0.14, z -0.136 (photo ±0.15, -0.13); profile below
  z -0.10 within 0.02 head (was 0.05). Left: the collar's front 0.04 head over the photo in profile from z -0.025 to
  -0.075, the point tips a little rounder than v22's. STL closed, body IoU 0.889. Details in
  `chibi-garment-patterns` § What failed. Old local outputs (parts v1 to v22) deleted for disk space.

### Generation 8, parts v22 — the chest from the profile, cleaner collar points (personal likeness), 2026-12-17

- Owner: fix what was left (chest in profile, the points). The trunk now takes its front and back row by row from
  the profile panel under the collar: in profile it is within 0.006 head of the photo from z -0.20 to -0.30 (it was
  up to 0.05 in front, the back 0.027 behind). The collar's spread ramps gently (no crossed columns), the wrap's pull
  is eroded then smoothed (no red specks, no folds). Left: the points at Y ±0.10, z -0.18 (photo ±0.15, -0.13), so
  between z -0.10 and -0.17 they stand 0.04 head before the photo.

### Generation 8, parts v21 — the collar laid on the vest (personal likeness), 2026-12-17

- Owner: fix the collar's front and the red patches; the vest and the collar must hold together. The fall now lies
  on the vest's real surface (trunk and vest margins, ridges bridged), is pulled back onto the chest where it hung
  in front, and its edge drapes onto the vest. Grid: points at Y ±0.2 going out and down as on the photo, no red
  through the collar; profile front +0.04 over the photo, about half of it the chest itself (body build, not the
  collar). Details in `chibi-garment-patterns` § What failed.

### Generation 8, parts v20 — the collar measured on the X, Y and Z grid (personal likeness), 2026-12-17

- Owner: the collar is far too big compared with the image; always compare on X, Y and Z. Built `ai/axis_grid.py`
  (photo and ortho render on one head-unit grid, span and top tables). It showed v19's fronts 0.06–0.1 head too far
  forward (X) and standing off the chest, the back roll 0.04 too low (Z). Fixed in `garment.py`: body sampled
  under the fall's real lay path, the fronts lying on the chest, the roll line falling from the centre back, shorter
  points, clearance over the vest's rib. After: profile tops within 0.01 head from X -0.1 to +0.2; front reach
  +0.31 vs +0.27 (left: 0.04). Remaining: two small red specks of the vest's rib at the points' tips.

### Generation 8, parts v19 — the collar sewn on the shirt's opening (personal likeness), 2026-12-17

- Owner: "the collar and the shirt are very different; say what is wrong and fix it", then "the collar is attached
  to the shirt's opening too, it is part of the shirt". Wrong: a level roll line (two blocks beside the neck), the
  fall's front edge an L, a long opening with wide plackets apart from the collar, one dark button, no button-down
  points (the colour was right: 170, 143, 102 on the photo and the model). Fixed: the neckline drops in front and
  comes forward onto the chest, the stand narrows there, each stand's end sewn on its placket's top, the stands
  nearly meeting, a short opening, two light buttons, small buttons at the points.

### Generation 8, morpho v29 — rebuilt from anatomy, not from photo rows (personal likeness), 2026-12-23

- Owner: real shapes and real morphology, improve skills, code and generation; a gist of seven example prompts to
  use as a reference. They are Three.js scenes (trains, kayak, tornado), none models a character; their method was
  kept: every count and measure stated, parts carried by a skeleton, detail as geometry, critical contacts inspected
  before delivery. No Blender MCP server is connected here: headless bpy.
- v28 in clay showed the head had no features of its own. New modeller, § 2e. Rounds: head in clay on the panels; hair
  (wire roses, then fuzz, then clumps); collar torn by mesh-normal pushing; shirt over the V; stand reading as a second
  collar; temples from the front panel; shoes 1.13 larger; forehead depth (caught by the test).
- Silhouette IoU against the front panel 0.937, 0.944, then 0.943 after the forehead fix (figure without the plinth; another measure than the body IoU of v2-v28).
- Left: curls less glossy and less bundled than the drawing's; sleeves smoother; shoe straps mostly under the hems.

### Generations 1 to 5 through the modeller (`morpho-v1`), 2026-12-23

- Owner: update all the other chibis too, viewable on `/chibi`. Generations 6 and 7: no source on this machine, not done.
- Silhouette IoU: gen 5 0.887, 0.907, 0.920, 0.918 at full curls; gen 3 0.857, 0.889, 0.892, 0.890 with the hammer arm rebuilt;
  gen 1 0.875, 0.884, 0.883 with the new hood (its photo cuts off the fist and base). Gen 2: no source photo, by eye.
- Failed first: black steel, hood as a cut polygon with a crease at the crown, wall-eyed gaze, open hands, a wrist off its
  forearm, a collar under the skin, an STL without legs.
- Left: small nicks at the top of gen 1's hood; gen 5's beard is strands, so it is not in its STL; print text edges a little ragged.

### Generations 8 and 5, faces on the board — task 2.43, 2026-12-24
- Owner: gaps between cheek, eyes and ears; the side view and the lips in profile are not right; loop until it matches.
- New `morpho/faceboard.py`. Generation 8, overlap of the skin with the sheet: front 0.798 -> 0.873, profile 0.627 -> 0.828.
  Generation 5: front 0.803 -> 0.851, profile 0.682 -> 0.800 (0.803 / 0.682 is the child's tables on an adult).
- What moved most: the profile panel's scale, then the ears (set back, raked, lobe on the cheek), then the lines fitted row by row.
- Left: the sheet's panels differ by about 3 units at the nose and mouth; ear rims within 5 (10 at the top of one ear); the curls are
  bundled strands where the sheet draws loose ones. Generation 5's panel draws the far eye and brow in profile, the model cannot.

### Generation 5, every angle of the sheet — task 2.44, 2026-12-24

- Owner: a perfect chibi, exactly the image, on every angle; look at the panels first and re-adjust them before the 3D; say what is wrong in
  the code, the skills and the prompts (`DIAGNOSIS.md`, `PROMPTS.md`).
- Sheet measured first: the chin lies at 0.68 (profile), 0.72 (face), 0.75 (three-quarter) and 0.82 (figure) of the head height; the mouth from 0.39
  to 0.46. Panels redrawn on one middle (`morpho.panels`).
- New: `panels`, `boards`, `calibrate`, `posefit`, `join`; hair style `ringlets`; `NOSE`, `EAR_ROOT`, `EAR_SIZE`, pupils and catch lights as data;
  the sheet's 6.5 degree camera in every table; the chest print as its own film.
- Mean of five views (figure, face, profile, back, three-quarter): outline 0.876 -> 0.939, skin 0.727 -> 0.762. Last board, outline / skin: 0.943 / 0.767,
  0.962 / 0.878, 0.959 / 0.855, 0.925 / 0.540, 0.907 / 0.770. Eyes on the figure: 13.7 px off when the pose was typed by eye, 0.5 px fitted.
- What moved most, in order: hair taken in from five views (it was 40 to 80 units too big behind); the body tables through the camera; the pose;
  the jaw following the turn; curls as springs; a nose with flesh; bigger pupils.
- Failed first: yaw 15 by eye to fill a missing cheek (the cheek was missing because the turn stopped above the chin); width rows that held the
  ear lobes, a crease across both cheeks, invisible in colour and obvious in clay; an ear root thick enough to swell the jaw; a hard clamp round the neck;
  the far ear of the turned drawing projected on the cheek, a scar seen only from the side the sheet does not show.
- Left: the figure's far cheek a little flat and its jaw narrower than the drawing (the face panel is narrower than the figure); the profile drawn with the far
  brow showing; laces mostly under the hems; curls less loose than drawn; the body's back and depth guessed; brows and goatee not in the STL.

### Generation 5, true angles and TripoSR — task 2.45, 2026-12-24

- Owner: a big bump on the cheek at one angle; the nose flattened from the side; "if a view is not at the right angle but tilted, imagine it and redraw it at
  the right one before the 3D"; compare with TripoSR as in the old generation and see whether the two can be combined.
- Cause of both faults: the "profile" is drawn from 66 degrees, not 90, the three-quarter from 27, not 45 (`morpho.angles`, landmarks explained by one head, misfit 1 to 3 units).
  And the head was a child's, pushed onto the outlines row by row. The photo hid the bump; clay from every angle shows it (`morpho.turn`, 15 s).
- New head from its own outlines (`oval.py`); ears and hairline 40 units further forward; the photo at the head's own scale (it was 1.079 too small: lips painted
  7 units under the lips).
- TripoSR on the **head-only** cut-outs, on the CPU: 72 to 234 s a head. On our boards, four head views: 0.941 outline from the face drawing, 0.913 from the three-quarter, 0.889 from the profile;
  the modeller 0.958. It is better between the outlines (brow, sockets), worse on chin, nose, lips and eyes: table in `DIAGNOSIS.md`. Combined: what two of its heads agree on is
  added to the brow, sockets and upper cheeks (`morpho.prior --teach`), nothing else.
- Views redrawn at 0, 45, 90 and 180 degrees by laying the drawings on TripoSR's head and turning it (`morpho.rectify`).
- Mean of five views: outline 0.939 -> 0.955, skin 0.762 -> 0.742 (the old board compared the profile at 90 degrees and the new one at 66: outline is the fair number). Face 0.967,
  profile 0.961, back 0.948, three-quarter 0.954 (it was 0.907), figure 0.947.
- Failed first: all three TripoSR heads borrowed at once over the whole face (rough cheeks, a step at the hairline: the profile's head disagrees, the hair leaks in); its bridge
  added to a bridge already measured (nose root 8 units too far forward); hair mass filling the ear once the ear had moved.
- Round the ear the bare black cap showed: whole locks were refused there. `hair.clear` now only keeps strands off the ear's face, and small locks fill the rest
  (the skin seen from behind drops from 0.484 to 0.437: the nape and the backs of the ears are more covered).
- Left: curls less loose and less shiny than drawn; TripoSR's chin 25 units short, so the redrawn profile is right down to the lip only; ears a compromise between the
  face and the back drawing (they differ by about 5 units).

### Generation 8, the red vest, true angles and TripoSR — task 2.46, 2026-12-25

- Owner: the same work for the other character, the one with the red vest, TripoSR included; then "the face is not really identical in its shape yet: the cheeks, the eyes,
  the whole facial part".
- Sheet: the "profile" is drawn from 61 degrees, the three-quarter from 29 (`morpho.angles`; the best fits of TripoSR's heads say 55 to 61 and 25 to 30, found without the marks).
- Causes of the face, found with a new ruler, `morpho.closeface` (the face alone, each drawing at its own angle, its lines laid on the model): the eyes too deep, the brow a ridge, the
  cheeks hollow below, the nose 5 units and the mouth 3 to 7 units too high, the ears 45 units too far back. The old boards score whole heads: hair hid it.
- The head is now one skin from its own outlines (`oval.py`, tables in `cast/gen8.py`), eyes 22 units further forward. Cheeks have their own soft volume (`oval.CHEEK`): no outline of the sheet draws it,
  the front stayed a flat plate and only `morpho.turn` in clay showed it. The nose melts into the face (`NOSE["soft"]`) instead of a ball on a plate.
- Face outline, drawing against model: front within 7 units on every row from the brow to the chin's corner (z 20 to -130), three-quarter 7 to 11 units on the same side everywhere (a shift, not a shape).
- Five views, outline / skin: face 0.953 / 0.857, profile 0.923 / 0.740, three-quarter 0.930 / 0.795, back 0.931 / 0.151, figure 0.888 / 0.618; mean 0.925 / 0.632. Before: 0.927 / 0.692. **The mean did not
  rise although the face is visibly closer**: it is hair, and the ears seen from behind. Look at `closeface`, not at the mean, for a face.
- TripoSR, the head made from the face drawing alone: face 0.953 / 0.866, profile 0.928 / 0.820, three-quarter 0.946 / 0.810, back 0.915 / 0.488: as good or a little better in the one view it saw, no lids, no
  separate hair, lips and eyes smeared. Whole figure: good proportions, face lost, shoes melted. Used for: the angles, the depth of eyes and ears, a relief of -3.2 to +1.5 units (`--teach`).
- Owner, then: "sometimes a part of the other side of the face shows in the side view; detect it before the render, draw the fully turned view, and do it for every face". `morpho.tilt` does the
  first (face +2 and back 180: straight; three-quarter 29 by the landmarks, 28 by the outlines: 16 off; "profile" 61 and 65: 29 off, the other side shows; generation 5: 18 and 24 off), and is now
  asked for by `boards` and `lineup`. `morpho.rectify` redraws the tilted ones only, into a folder that `closeface` and `lineup` read as straight panels.
- What the straight profile changed on the model: the ear 14 units further forward, the sideburn with it, the nose bridge hollower under the pupils. Outline / skin after it: face 0.949 / 0.846,
  profile 0.915 / 0.762, three-quarter 0.937 / 0.803, back 0.939 / 0.170, figure 0.887 / 0.612; mean 0.926 / 0.639.
- Failed in the redrawing: laying the drawings on our own model as a second round (registration on a head that differs by up to 20 units: squeezed face, hair on the cheek; removed); two drawings as
  far from 45 degrees blended into a double nostril (now the one that shows more of the face rules).
- Failed first: warping the old volume head forward (grooves round the eyes); a meshing box that cut the nose tip and the eyeballs (black holes); distances too short on the wide sides of the oval (`oval.FLAT`), so
  the dark cap under the hair came out 1.4 times too thick and covered the curls at the temples; hair calibration asking for locks under the lobes; two builds measured at once, out of memory.
- Also: shirt fronts now cross over the vest as drawn; `boards.use(who)`: every tool reads the character's own head height; the print file of generation 8 takes its own hairline.
- Left: the far eye shows more at 61 degrees than drawn (the drawings disagree by up to 25 units there); curls tighter than the drawn loops; the crown a little narrow on top; nape hair 40 to 70 units short of
  the drawing under the ear in the two turned views, which the back drawing contradicts; body depth guessed.

### Generation 3 again, the hammer hero with the anatomical modeller — task 2.47, 2026-12-25

- Owner: "try to generate Thor now", and everything on one private page. One drawing only, seen from 21 degrees; no sheet.
- Straight views first, from one drawing: the drawing laid on TripoSR's mesh (`references/gen3-thor/model/thor.glb`) and turned to 0, 45, 90 and 180 degrees. Imagined, so used to look at the model, never to score it.
  They showed one real fault: the helmet's wings were a spike from the side; they are now nearly as deep as wide (`gen3.WING_THIN`).
- `Toy` can now follow a drawn face: `line` (one mouth line), `soft` (no lid ridge, one flush), `flat` (boxier jaw), `gaze`, `glint`, `pupil`, and `eye["inward"]` (a wide ball set nearer the nose). The defaults leave generation 2 as it was.
- Eyes: a ball as wide as its opening (r 125 for a half opening of 70) gives the big white of the drawing; at r 92 to 100 there was a dark step at the inner corner. A wide ball comes out at the temple: `eyeball` is cut at its own opening.
- Silhouette against the drawing, same search for both: the model 0.915, TripoSR 0.948 (`cast.score`: 0.890 before, 0.919 now). TripoSR keeps the better outline in the one view it saw; its face, belt and straps are melted.
- Failed first: horizontal ripples in the locks (too few points on the curve, then not enough relaxing); back locks through the helmet; the cowl over the two chest discs; the shoulder through the cape.
- Web files: positions on 16 bits and normals on 8 (`KHR_mesh_quantization`) take a third off a GLB and change nothing to see. The cape's sheen turns white in a web viewer: switch it off there.
- Left: painted light and dark reflections of the drawn steel, plates on the left bracer, front locks flicking outwards, the buckle and small chain under the belt. Nothing checks the profile and the back.

### Generation 3, third time: the face and the paint of the drawing — task 2.48, 2026-12-25

- Owner: "the render of Thor is not like the reference; the head, the eyes, the cheeks, the face". Two new rules the same day: every generation goes through TripoSR, and every generation starts from
  a brief (angle of each view, imagined images for the missing ones, where the person looks and how they stand). Both are in the rules and § 2, and `morpho.brief` fails when something is missing.
- The face had been judged at the drawing's own size (400 pixels for the whole figure). Read again at eight times that size under a grid: it was too round, 18 pixels too long, the near eye too wide, the irises misplaced.
  `gen3.Drawn` holds the new numbers: a wide block with round lower corners, eyes set flush and turned 19 degrees outwards, an iris offset for each eye (they are not the same: that is the gaze).
- Grey steel under a studio never looks like painted steel. `morpho.drawnpaint` lays the drawing's own colours on each part, bent onto it by about 80 pairs of points; the eyes are kept, the skin takes the broad tone only.
- Failed first: a mirror-like helmet (black in the dark room); meshes wound inside out (0 % painted); holes in the visibility map on coarse cloth (spots: cover the triangles, not the vertices); a blur that falls to black
  far from the known pixels (leopard hair); two layers of one cloth toned apart (camouflage sleeves: give them one tone, `same`).
- Measured at 21 degrees: colour distance to the drawing (mean Lab, both figures scaled to one box) 23.7 before, 17.8 now, TripoSR 22.1. Outline 0.911 (0.915 before), TripoSR 0.948: the gain is inside the outline, not on it.
- Left: the light is in the paint, so the reflections do not move; the back of the helmet is plain; the near lock is too wide, the wings' edge a little ragged, too many bands on the boots. Nothing checks the profile and the back.

### Generation 3, fourth time: the outline of the drawing, the back, moving reflections — task 2.49, 2026-12-25

- Owner: "correct the lock, the wings and the boots of Thor, and also what is not identical yet" (reflections that do not move, plain back of the helmet, outline behind TripoSR's, nothing checking the profile).
- **Solve a shape through the drawing's camera instead of judging it.** `drawnpaint.camera` gives the ray of every pixel: the edges of each lock, wing, boot and cape hem were read under a grid, sent back into the
  figure's space at their depth, and written as the tables of `gen3.py` (`HORN`, `FRONT_LOCK` by side, `boot`, `foot`, `ARMS`). The hammer's six pose numbers and three sizes were fitted on its drawn silhouette (0.84 to 0.94).
- A coarse whole build (steps x 1.9, one minute) with the overlay red = missing, blue = extra after every change; the full build (three minutes, four parts in parallel, `morpho.join`) only when the overlay is clean.
- Outline at 21 degrees, best fit, holes filled: 0.957, TripoSR 0.948, 0.923 before. Colour distance 16.2 (17.8 before, TripoSR 22.1). Once the shapes lie on the drawing the pins are nearly the identity and the paint is sharp.
- **Reflections that move**: the drawn steel gives a table of light by direction (`lights`); it is divided out of the paint and written as a room all round (`drawnpaint.room`), which the metal parts mirror. `render.shoot` turns
  that room with the camera, so the figure turns in a fixed light. In a web viewer: the same picture as the metal's own environment, its reflection vector turned back by the camera's azimuth. From the drawing's angle nothing changes.
- The back of the helmet carries the front's design (crest, two arches, low band, rivets). Patterns drawn seen from the front tear on the sides, where the surface turns away: lay them along the surface (`along`, `wrapped`), and
  measure the distance to a steep edge square to it (`rim`).
- The profile was as flat as a coin next to TripoSR's: the back of the head is now deeper (`place`); overlap with TripoSR at 90 degrees 0.780 to 0.815, at 45 degrees 0.863 to 0.874.
- Failed first: a squarer dome that swallowed the brow bosses; a relaxed hand on the handle (a chunky closed fist, `grasp`, reads better); blurred paint on the lock (patches: it now takes the drawing itself);
  back hair painted from the one orange lock the drawing shows (red hair: `borrow` lends it the front locks' tone); feather barbs counted in whole steps (chopped edges).
- Left: the red hollow of the drawn left hand; straps and skirt follow the drawing less closely; the cape's folds are more regular; profile and back stay guesses, checked only against TripoSR.

### Generation 9, Ondin the lighthouse keeper: a face traced on its drawing — task 2.50, 2026-12-25

- Owner: "see what can be improved in the generation of heads and faces", to be shown on generation 2. Generation 2 is a protected character and was left as it is: the work was done on an original one.
- What was wrong, seen on generation 3's face at full size: lids and mouth painted on a coarse skin (saw teeth), no brows, eyeballs leaving pits at the corners, a head made of balls, both eyes alike, no score of the face alone.
- New: `cast/traced.py` (head from rows, lines read on the enlarged head laid on it along the sight lines, each line its own thin part, eye flush with the lids) and `facescore.py`.
- Head pose solved from landmarks before modelling: turned -13, tilted -2.6, raised 5; residuals up to 3.7 px. The brief and the imagined views come from TripoSR's mesh.
- Same drawing, same camera, drawing's pixels (1024 x 1280). Outline 0.945, TripoSR 0.881. Line gaps, model / TripoSR: right eye 1.6 / 2.8, left eye 0.6 / 3.0, brows 1.9 / 4.5, mouth 0.5 / 2.8, jaw 4.2 / 4.0 (the box also
  holds the collar and the brim). Colour of the face 16.1 / 19.2; **colour of the whole figure 16.4 / 15.6, skin alone 12.2 / 12.1: TripoSR keeps the drawn shadows, the model does not.**
- Failed first: locks extruded through the hat (limit them in depth too); a background remover that ate the brim on the enlarged head (take the mask from the whole figure); a mouth line sunk in the skin (broken line);
  a belt loop touching nothing, found by `export.py`'s warning; a point viewer that let the far side show through as black specks and spoiled TripoSR's score (fill the gaps before scoring).
- Left: lower cheek a little less full on the image's left, simple ear hollow, thick hood flaps hiding the shoulder toggle, fingers where the drawing has a mitten. Profile and back are guesses.

### Generation 9 again, Ondin's cheek, ear, hood and hands — task 2.51, 2026-12-25
- Asked: "correct the cheek, the ear, the hood and the hand, and what is not identical yet"; put everything in the repository; show it on `/chibi`.
- Numbers: outline 0.945 -> **0.956** (TripoSR 0.881); colour distance over the figure 16.4 -> **13.2** (TripoSR 15.6): the model now passes TripoSR on both.
  Face lines: right eye 1.67, left eye 0.73, brows 2.04, mouth 0.48, jaw 3.32 (TripoSR 2.75, 2.98, 4.52, 2.79, 4.01).
- Cheek: `Rows` takes a fullness for the front quarters and a shift of the middle. An ellipse cannot hold a toy cheek; the drawn jaw is not centred under the eyes.
- Ear: its rim, helix and concha are points of the drawing sent through the camera to the ear's own plane. A generic ear, however good, was never this one.
- Hood: the cape's rows cut along two traced flap lines, a roll behind, a sack under it. Hand: a round mitten with a thumb, a fist closed on the chain; five fingers were wrong for this toy.
- Colour: a third of the distance was the light. The drawing is lit from its right; `scene["rig"] = "right"` does the same.
- Failed first: hair through the hat (kept under the hat's own form), a slit on the crown (a dent that stopped at once: fade it), a chain that missed the lantern.
- Left: the hat's highlight is softer and its dents fainter, the hood's fold is thinner, the grain of the painted cloth is absent; profile and back follow TripoSR.
- Gallery: `build_gallery.py` adds a new version to a generation whose old sources are gone, `--only GEN`. Generations 3, 5 and 8 got their `morpho` version, generation 9 is new.

### Generation 10, Kapiteny Ravinala, an original captain from Madagascar — task 2.52, 2026-12-25
- Asked: a chibi of a protected comic-book captain, then at once "a Malagasy captain, change the costume, the colour and the shape of the shield". An original one was made; no picture of the protected one was given to any tool.
- No drawing existed: shapes placed by hand in a script (`src/first_sketch.png`), refined by the local generator at strength 0.45 with no image prompt, head and body enlarged and refined again, then read under a grid.
- Numbers: outline **0.960** (TripoSR 0.933); colour over the figure **12.4** (19.4); right eye 0.87, left eye 0.92, brows 0.68, nose 3.09, mouth 0.94, jaw 3.13 (TripoSR 2.42, 3.71, 5.80, 3.24, 3.63, 5.92).
- `traced.py` now takes drawn lips, a broad nose with wings, dark nostrils, a thick iris rim, dark skin's lid edge; no crease when none is drawn. Generation 9 is unchanged (test).
- Sash, collar, shield and medals are drawn on the body's front in the enlarged picture's own pixels and laid on the tunic by the camera: first build at 0.945, second at 0.960.
- Failed first: a helmet edge measured without its perspective (hair gone, forehead bare), a tunic closed under the collar (green in the neck), shoulder boards flat and buried (bend them, raise them), two TripoSR runs at once (out of memory).
- Left: smoother folds than drawn, shield fields without their painted shading, darker nostrils; profile, back and the arm behind the shield are guesses.

### Three figures that move: skeleton, entrances, powers — task 2.53, 2026-12-25
- Asked: "a skill and skeleton code to animate the characters; powers, a stage entrance; look at the powers of the arena and fighting games". New skill `chibi-animate`, code in `chibi-animate/motion/`.
- Read first: how these games time a move (cast point and backswing; startup, active, recovery; hit stop of 8 to 16 frames; a freeze before the strongest move). Kept: the grammar. Not kept: any character's moves.
- Generations 10, 9 and 3 have eight moves each (24), 13 to 17 MB a file, 340 000 points, skinned to 18 shared joints plus a lantern, a hammer and a cape of three.
- `motion.check` first found a hammer 0.19 and a lantern 0.27 under the floor on the slams, invisible at thumbnail size: own grip for the slam, and swinging things land on the floor. Now all 24 pass (0.05 at most).
- Also corrected: lights placed beside the lantern (`follow`), a cape that came round to the front (degrees per joint), breathing written in the file but not in the checks (one function for both).
- Left out: generation 5 (crossed arms, one hand never modelled: needs an open pose) and generation 8 (a real child's likeness: no fight, no powers). Faces and fingers do not move yet.

### Light, lightning and living faces — task 2.54, 2026-12-25
- Asked: the powers "must be perfect, the lightning and everything, the light too", and what was listed as not perfect yet.
- Seen first: effects were flat stickers with hard edges, nothing lit the figure or the ground, no shadow, no tone mapping, faces of wood.
- Done: a shader for the effects (light adds, matter covers), fade and draw tracks, real lamps and a studio that goes down, trails along the real way of hammer, lantern, boot and horns, water as an open sheet with
  foam, bolts by repeated halving with a second strike; lids, squint, blink and shout as morph targets found on the head by itself; a shadow; less work for slow devices.
- Found on the way: **all parts of the figures exported by `morpho.export` looked inside themselves** (62 of 63 for the captain, 31 of 32 for the hammer hero, 56 of 59 for Ondin, 22 of 50 for generation 5, 12 of 28 for
  generation 8). Hidden by two-sided materials, it gave wrong light and dotted shadows. The five files are repaired (`morpho/outward.py`), the exporter turns parts out. Print files (STL) were right.
- What fixed what: burnt faces = lamp 0.35 from the face, moved to 0.8; star on the forehead = moved 0.6 behind; triangles in the water = drawing order; lids of another colour = skin read on hidden places.
- Left: Jack (generation 5) still has crossed arms and one hand never drawn, he needs an open pose modelled from an imagined drawing; fingers and brows do not move; no opponent; generation 8, a real child, stays still on purpose.

### Jack with open arms, Feo and her music, hands, brows and an opponent — tasks 2.55 to 2.57, 2026-12-25
- Asked: Jack with his arms open, his entrance and powers; a new chibi with headphones and a music player whose power is notes; then "fix what is not perfect yet": fingers, brows, an opponent.
- **Jack**: only the arms, the shirt and the hands were drawn again over the sheet's figure (`ai/sketch.py`, then `ai/refine.py` at 0.45), the head is v4's. Outline 0.932 (TripoSR 0.899), colour 14.1 (16.9).
- **Feo** (generation 11): sketch, refined drawing, face traced as for generation 10. Outline 0.890 (TripoSR 0.862), colour 13.8 (20.6). The camera is about 4 degrees above, not 10: found by the record's ellipse.
- **A step under the chin** was not in the shape: `kit.mesh` skipped blocks where the bent field said "far". A distance field that was warped is no distance; the mesher now follows the surface into the next block.
- The local image generator turned the player into a camera, a cup and an ice cream in the imagined side and back views: use those views for the hair, the hood and the thickness, never for props.
- Animation: 12 moves each. An impact lamp too low reddens a brown skin: lower its strength before its place. A fall needs its feet 0.11 up while the back is on the ground, or heels go under the floor.
- Left: hands that hold something do not open; profile and back of figures drawn once stay guesses.

### Five scouts and a wardrobe for everybody — tasks 2.58 and 2.59, 2026-12-25
- Asked: "add these variants (one picture, five boys), let me choose the clothes and the things of every character, everything"; then "their own powers too, more entrances".
- The picture was cut in five and each boy enlarged. TripoSR on each. **One boy was modelled once** (face, hair, body: `cast/gen12.py`), each outfit as loose pieces (`cast/gen12_wear.py`, `ITEMS`), 200 to 500 s a top at full detail.
- Angle: camera 8 degrees above; drawn at 24, 24, -12, 12, 12 degrees. For Lokanga 12 and 24 fit as well as each other.
- Outline: 0.834, 0.839, 0.835, 0.891, 0.808 (TripoSR 0.905, 0.837, 0.862, 0.876, 0.849). TripoSR wins where a thin thing is held out, for it copies the outline it sees; its faces are blind and its backs empty. Colour distance stays
  worse than TripoSR (24 to 26 against 18 to 21): the drawings are lit from one side, the model is not.
- `morpho.deliver` measured wrong while a staff moved the middle of the figure: the outlines are now laid on each other by their best overlap (`laid`), and the model turned to the drawing's angle (`--az`).
- Rivotra, last: wheel over the face, crumpled left sleeve (104 degrees of bend at the elbow; 60 is right), spokes lost in the light file, an emblem to redraw. All seen on the sheet, none by the checks.
- Wardrobe: ten figures, 87 pieces. First tries: hats sunk in the hair (the crown must be measured with the hair worn), skull through borrowed hair (a box is not enough: radius in every direction), a staff that leaned with the wrist.
- Left: profile and back are guesses; the harp's strings are invented; a borrowed cape does not flow; hands in gloves are the wearer's own hands in another colour.

### Vavahady, the doorway — task 2.60, 2026-12-25
- Asked: a teleporter who combines three film and comic heroes and "the ten rings", pictures to be downloaded. Made as an **original character**: archetypes only, no name, costume, gesture or picture of theirs.
- Photographs: the usual picture sites are closed here; **Open Images** (`storage.googleapis.com/openimages`, pictures on `open-images-dataset.s3.amazonaws.com`) is open, with author and licence for each: two coats, a bangle, sparklers, a
  grinder's sparks. Cropped so that nobody is shown, credited in `src/photos/CREDITS.md`.
- Drawing: `ai/sketch.py` on the scouts' proportions, `ai/refine.py` at 0.42 and 0.50, the best parts of two pictures joined, key and beard drawn again, refined at 0.24. Because the drawing stands on the scouts' body, their
  joints, hands, trousers and boots served again.
- **Outline 0.920** (TripoSR 0.841), the best of the figures built on the scouts' body (generations 9 and 10 are higher: 0.956, 0.960); colour 19.8 (17.9). TripoSR gave the profile of the hair (it comes forward over the brow) and the coat that widens behind.
- Fixed on the way: an arc on the cheek (the eyeball's bulge ended all at once on a narrow jaw: `fade` in the face file); bare smooth skull between the locks (three locks a side combed straight back from the temples); cut roots in front (first point sunk 15 under the
  hair); a saw-toothed painted border on the coat (now a ribbon, a part of its own); beard drawn on a mesh too thick.
- Moves: each ring has a joint (`free_ring_*`). A ring worn has no place in the air: `settle` gives it the one it leaves for or comes from, or it dips to the floor on its way. A tall door must not roll: it leans. Sinking under the floor was found by `motion.check`.
- Left: profile and back are guesses; no print file.

### Sakamanga, the elf of the cats — task 2.63, 2026-12-25
- Asked: two characters from two pictures, both advertisements of somebody else; "propose a power for the other one". Pictures, cut-outs and panels stay out of git; README: not MIT.
- The left figure was 400 x 470 pixels: enlarged four times, cut out, laid on the page (soles 1205, middle 536). TripoSR 38 s. Eyes, lash, brows and mouth read under the grid (`ai/grid.py`).
- **Outline 0.902** (TripoSR 0.861), colour 16.5 (17.9), at 9 degrees above, arms open as drawn and without the base. With the base, which the picture does not have, the same model scored 0.831: `morpho.deliver --without plinth`.
- New in the figure code: fur on a field, wavy tails of 40 locks, points along a lock by its length. New in the motion code: `cats.py`, `Clip.carry`, `Clip.track`, `CUT` (a onesie worn as a top and a bottom).
- Left: arms hang in the still pose; profile and back are guesses; no print file.

### Landy, the painter of dragons — task 2.64, 2026-12-25
- The picture shows a bust only: whole figure drawn first (sketch, four variants, best parts joined, light second pass), then modelled on the scouts' body. **Outline 0.867, worse than TripoSR's 0.903** (the sword hangs straighter, the base is
  seen lower); colour 18.7 (19.4).
- Powers: breaths of water, ember and ink that become dragons. Asked again: "improve the dragon, download pictures, very close to the dragons of Japanese anime". Eight temple dragons looked at, five kept with credits; own studies by the local image
  generator were of no use (wolves and eels).
- The look came from the shader, not from more points: two tones with a sharp edge, a black line made of the same shape turned inside out, scales inked one over the other, belly plates. Effects of this kind write depth and draw their front only.
- An hour lost: a backtick in a shader comment stopped the bundle, the old bundle was used and everything was black. `look/look.cjs bundle` stops now.
- 31.6 MB, the heaviest figure: three dragons at once and one body mesh for each way.

### The recipe — task 2.65, 2026-12-25
- Asked: "record and remember every step so that any agent can do the same, with as many details as possible". `memory/RECIPE.md`: 13 steps from the picture to the arena, commands, times, names, versions of the tools, what to look for.
- The scripts that lived in a scratch folder are now in the repository: `ai/grid.py`, `ai/photos.py`, `morpho/parallel.py`, `chibi-animate/look/`, `arena/check.cjs`. `test_memory.py` fails when the recipe names a script that does not exist.

### The cats, drawn again — task 2.66, 2026-12-25
- Asked: "the picture of the cats and of the great cat is not very good, download pictures of cats in anime, and their movements too; the entrance that chases the ball is not very realistic either".
- Anime and museum sites are closed to the session. Used instead: six free photographs (`src/photos/`), the order of the paws of a galloping cat, and studies drawn on the machine for the manner only (large eyes, wide ears, cheek tufts); none of the studies is kept.
- Made: `motion/feline.py` (bones as distance fields melted into one skin, coat as colour fields, strokes laid on the skin, paws by inverse kinematics, gallop and trot as functions of the distance run), `motion/prowl.py` (the figure on four paws),
  skinned effects from `Clip.puppet` to the shader.
- The chase takes 5.8 s: gallop, brake, creep, wiggle, pounce, the ball squirts out, a paw brings it back, she hugs it, throws it, it bursts into snow. Frames 0.04 s apart were looked at from the side: no paw slides.
- The first giant was hidden behind her and its open mouth showed the white chest: larger and further back, and a joint that grows the inside of the mouth.
- 26.0 MB (was 19.6). Left: under her raised arms the onesie stretches into a web; the cats' run was judged from the side and the front, not measured against film.

## Cinema mode, for every figure (2026-12-26)

- Asked: renders with the light and the detail of the videos the owner sees online, a camera like games and Japanese animation, a film with free tools, a skill any agent can follow.
- Made: skill `chibi-cinema` (read it, the values and the mistakes are there), `apps/web/src/xr/chibi-cinema*.ts`, `chibi-camera.ts`, `chibi-animate/motion/detail.py`, `look/film.cjs`; "Cinema" and "Anime pace" on `/chibi` and in the arena.
- What changed the picture most, in this order: large soft lamps, dark hollows that keep their colour, a tone curve at the very end, then the lost detail of the full model baked as differences.
- The full model is needed for the detail and is not in git (230 to 300 MB): **keep the rebuild line of every figure's README true**.
- First bakes showed the steps of the voxels (one nearest point): the mean of ten took them away.

## A place for every figure (2026-12-26)

- Asked: "besides the frame design, there should be decors proper to the environments of the characters around them; download pictures and references to feed them".
- Made: skill `chibi-decor` (13 places, `kit.py`, `sets.py`, `bake.py`, tests), `apps/web/src/xr/chibi-set.ts`, "Place" on `/chibi` and "Décor" in the arena: its own, another one's, or the studio.
- 32 free photographs (Open Images, CC BY 2.0) were looked at first and are kept with credits; nothing of them is pasted.
- What decided the look: one large thing that says where we are, light from behind, haze in three planes, and all the light computed once in Blender instead of in the browser.
- First pictures: things stood too near and were cut at 10 degrees up, cracks of lava hid the feet, rays of light were opaque. § 4 of the skill has them all.

### All animated figures — cloth looked at with the arms up (task 2.116), 2026-12-30
- Asked by the owner: Ondin's lower coat follows his hand "like a flying squirrel"; look at the others too.
- Thirteen figures in six plain poses (`motion.cloth`). Surface carried up, arms raised, before -> after: Landy 0.458 -> 0, Ondin 0.218 -> 0, Sakamanga 0.175 -> 0, Vavahady 0.159 -> 0.002, Rivotra 0.114 -> 0, Jiro 0.094 -> 0, Lokanga 0.030 -> 0,
  Feo 0.029 -> 0, Fanilo 0.017 -> 0, Voninafo 0.009 -> 0. Left as they were: hammer hero 0.032, Jack 0.027, Kapiteny Ravinala 0.002 (nothing to see).
- Cause: one surface from the armpit to the cuff. Weights alone were no cure; the mesh is unpicked and closed (`motion/seams.py`), files mended in place (`motion/mend.py`): light sources of these figures are not in the repository.
- On the way: the lining of an open coat was taken for the sleeve (its normals look at the trunk's axis: it stays with the coat); a spike past the cuff (what is beyond the end of the sleeve is the coat's); hem crumbs left on the side (pressed flat);
  Vavahady's boot through the back of his coat in the combo (long hems follow the shins).

## Generation 16, Tany, the listener — task 2.117, 2026-12-30

- Asked: a chibi of the person on a sheet, with the earth as her power, after a search of earth powers in animation and films; then a face much closer to the sheet.
- Read about, never copied: rooted stances and "listening" with the feet, walls, spikes and swamps, giants of rock, crystal attacks, how effect studios make earth heavy. Five free photographs for the shapes.
- One idea: her muffs shut out the noise so that she hears the ground. Everything comes from it: she taps, she listens, she knocks, and what gets up wears muffs too.
- Face: every line measured on the sheet (`src/face.py`); three rounds side by side with it. Fuller fringe, almond eyes, softer lips, brown brows, pink cheeks.
- Outline 0.925, colour distance 15.6 (TripoSR 0.905 and 16.1).
- New for all: `motion/earth.py`, "rooted" stone in `chibi-effects.ts`, `needle` and `tany` in `chibi-decor/sets.py`.
- Not in the public song cast: whose sheet it is, is not known. Added to the arena page on 2026-12-30 at the owner's request, her origin told there.

## Generation 16, Tany, her powers remade — task 2.118, 2026-12-30

- The owner: "the powers are too much like a cartoon, not 3D visuals like the others". True: flat tones and an ink line beside a figure lit like a photograph.
- Remade: a real lit material for stone (`xr/chibi-stone.ts`) and every mesh of `motion/earth.py`. Same moves, same times, same places.
- Rounds: smooth cones -> beds and necks; six-sided columns with crisp corners; crystals whose faces differ; the little one filled out, its band laid on its head.
- Packed file 12.4 MB at first, 10.8 MB after `tidy` and shared throws (10.5 MB before).

### All animated figures — armpits, skirts and trousers in the great moves (task 2.119), 2026-12-30
- Asked by the owner: take away the small fold at the armpit, and the stretching of trousers and skirts on very wide steps.
- Looked at with solid pictures of the files themselves, at the worst moment of the real clips. It was worse than said in 2.116: Landy's skirt and Vavahady's coat were rolled up between the legs in every somersault, knees came through coats, and a hole
  in Vavahady's new side showed his shirt.
- Causes: hips that turned without the feet, so that the legs crossed (177 degrees, five clips); a knee turned over by a kick above the level (two clips); cloth behind a leg tied to the shin; the seam of the sleeve ending too low; weights smoothed across long
  thin triangles.
- Made: joints `cap`, `hip`, `fall`, `drop` (`skeleton.py`, `pose.py`), feet that follow the hips, a seam that ends higher and goes between belt and shirt (`seams.py`), all thirteen files mended again from the originals (`mend.py`), wardrobe included.
- After: no thigh turned more than 80 degrees, skirts and coats keep over 80 % of their length in the leaps, all twelve clips of the figures pass `motion.check`. Tany (generation 16), made at the same time in another branch, was mended the same way: her skirt covers a raised thigh, no seam to unpick.

## Generation 17: a head of state in full dress, not a chibi (2026-12-27; numbered 16 until Tany took that number)

- Asked: "create this character, not a chibi but the methods will be the same, as faithful as possible", with an official portrait and a small standing photo. A real public figure: photos, module and model stay out of git.
- Made with the same gates at 7.4 heads: TripoSR on head, bust and standing photo, brief, head and body in the portrait's pixels, 129 parts. Standing, arms down, on a plinth with a name plate.
- Measured through the portrait's camera, head above the jaw: outline 0.977 (TripoSR 0.969), colour distance 13.0 (19.7). Only the portrait was measured; the other angles were compared by eye with TripoSR.
- The score did not move (0.977) while the likeness did: eye openings narrowed by a quarter, iris smaller, denser brows, rounder frame. An outline does not see eyes.
- Files: GLB 45 MB, STL 180 mm, one volume, 0 edges not shared. For the print, letters of the plate need 0.6 mm of relief (they had 0.1), and a part named `hair_mass` is dropped by the exporter: rename it when there are no curls.
- Left: back, true profile, hands, shoes and the engraving of the medals are guessed.
- Correction the same day ("the throat and neck are very long, the side view is a bit flat"): head 13 units lower, new middle line and nose, rounder rows, cheekbones and jaw. Outline 0.977, colour 13.2: unchanged from the front, which is why nobody saw it before.
- Shown in a private artifact (three.js, one GLB made lighter with gltfpack, 16-bit colours). A sash needs 0.7 of its faces or its stripes bleed.
- Second correction ("we broke the front view", "download several pictures to refine it"): free photos from Wikimedia Commons, kept out of git. The model rendered through each photo's own camera showed seven faults the portrait
  had hidden: nostrils, lips, muzzle, brows, lids, frame, skin. Outline 0.978, colour against the portrait 15.8 (13.0 before): the skin follows the candid photos, the portrait is over-lit.
- An artifact on a public link does not serve a `.glb` to visitors, only to its owner. Send the model as `.json` (glTF json + base64 rows, meshopt: 8 MB in place of 24).
- Wikimedia limits downloads: originals one at a time, and when it answers 429 wait the ten minutes it asks for.
- Third correction, with a near profile found among the previews (search every picture of a category as a contact sheet first: the useful one was a wide view of a ceremony). Profile line within 2.2 units of the photo, front outline still 0.978.
  Previews in the sizes Wikimedia offers (500, 1280, 1920) pass where originals are refused.
- Print version rebuilt from the published model alone (the build scripts had stayed in the old container): `ai/print_solid.py` unions every part as an SDF grid in Blender (5.3, `pip install bpy`), 0.05 mm voxels.
  Closed thin parts are pushed out (frame +0.22 mm, sash +0.20), open ones become a point cloud of a set radius (tassel 0.32: the 300 strands print as one block). Result at 180 mm: one shell, watertight, no floating part, 87 ml, frame 0.8 mm.
- Two lace bits of each shoe stuck out of the trouser hem: they sat in the trousers' material, small bodies above y 0.0805. Removed in the display model too.
- 2026-12-30: `ai/print_solid.py` takes any figure: what to do with each part is a file (`ai/print_parts/gen17.json` keeps the numbers of this one), a part that is not named is judged alone (closed or open), only the outer shell is kept and
  the edges are counted. Tested on a small made-up model (`tests/test_print_solid.py`); not run again on this figure, whose model is not in git. Its height in the file is only known to the script that made it: check 14.5 mm, the cut of the laces.

### Generation 9 — fight version of Ondin (spec 20, task A.5), 2026-12-30
- `motion.fight` on the animated file: 16.3 to 3.99 MB, 486,040 to 37,328 triangles at the worst moment, same twelve moves, joints and marks. Compared at eight angles, from near, on the face and at eight moments of the moves.
- Stains on a sleeve: two corrections (cloths told apart by their joints, the cloth under drawn in) changed nothing, for the cause was the picture: a patch folded over itself, 5,755 texels with two owners. One traced pixel said it. `unwrap.unfold`: 1 left.
- A line beside the nose: a triangle 0.002 wide with a normal of its own. Hollows told at the points of the mesh made grey bands down the coat's back: back to a picture, read inside one patch.
- Effects: needles and sparks flattened (error measured by length), a ring no longer round (its bright edge is a fiftieth of it), a shock ring burning white over the tide (drawn after the water). Weight won back on the text of the clips and the normals of the effects.

### Generation 11 — fight version of Feo (spec 20, task A.6), 2026-12-30
- `motion.fight` on the animated file: 19.1 to 3.98 MB, 809,603 to 39,142 triangles at the worst moment, same twelve moves. Compared at eight angles, from near, on the face and at eight moments of the moves.
- First build over both limits (42,147 triangles, 4.32 MB) and wrong to look at: a record without grooves, white notes, no ring on the floor. Notes, blocks, staves and records are grids: effects now lose whole rows and columns (`fight/lattice.py`) in place of single points; counting went from half a minute to three seconds.
- Colours came back with the order of drawing, not with colours: light joined before its matter stays under it, what lies on the floor goes by its height, smoke comes last, both sides of the record are drawn.
- Ondin's file was made before this change and was not built again: the owner had approved it; looked at once more with the new order of drawing, nothing moved.

### Generations 9 and 11 — both fight versions built again (spec 20, task A.7), 2026-12-30
- Seen in the duel itself at the quality of a phone, never on the boards, which show the finest level only: a blue mark on Ondin's forehead, splinters on the hat, wrong colours in Feo's hair. Triangles of the coarser levels lay across two patches of the picture:
  21 % of them at level 1 on Ondin, 7 % of the surface with a wrong colour. Outlines said 98 % all along.
- Holding the points of the seams in place cured Ondin (1.1 %) and not Feo (6.2 %: her curls are all seams, nothing was left to thin). Thinning freely, then laying each crossing triangle on one patch with a few new points, cures both: 0.9 % and 1.0 % at level 1,
  1.4 % and 2.6 % at level 2. The builder now measures it and refuses over 3 %.
- Ondin: 3.59 MB, 39,824 triangles; Feo: 4.00 MB, 38,138. Ondin's effects come from the grids of A.6 for the first time: tentacles, suckers and waves are nearer the full model; the foot of the tentacles now shows behind the wave, not in front of it.
- Drops under 0.005 heights have sixteen triangles: sixty of them weighed more than the wave.

### Generations 9 and 11 — the short moves of the duel (spec 20, task B.3), 2026-12-30
- 27 moves written once for the shared skeleton (`motion/fight/short.py`), packed without mesh nor picture: Ondin 0.27 MB, Feo 0.30 MB. Same joints and same shapes of the face as `fight.glb`, so the page lays them on it by name.
- They strike with the left arm and the legs: the lantern and the music player stay in hand. Ondin's wide hat hides a straight fist at the face: his blows end beside the brim.
- The loop of the dazed move did not close (0.017): found by a test, not by eye.
