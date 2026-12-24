# Older ways to make a chibi (read only the section you were sent to)

Moved out of `SKILL.md` on 2026-12-24, text unchanged, section numbers kept. **None of this is the default path**: `SKILL.md` is.
Use it when there is no view sheet (one photo of an armoured or cloaked figure: §§ 2b, 2c), for a figure built from primitives
(§§ 3, 4, 4b, 4c) or to repair an older generation (§ 2d, `ai/parts/`). "§ 7" is now `LOG.md`.

## 2. Workflow (never skip the loop)

0. **References on disk.** Every reference image must be a file (`/root/.claude/uploads/<session>/`, or saved by the
   user). An image pasted inline may never reach the disk: look for it first, and if it is missing say so and ask for
   the file; without it the loop below falls back to judging by eye (generation 2 lost its score that way).
0b. **Grid sheet first, every generation (owner's rule, generation 8)**: `ai/grid_sheet.py OUT --panel face=FACE.png
   --panel profile=PROFILE.png [--panel NAME=PATH@TOP,CHIN ...]` scales every head panel to one head height (hair top
   to chin) and draws one set of landmark lines (hairline, ear top and bottom, eye, mouth, chin, collar) across all of
   them, with a centre axis per panel and a tick wherever a panel's own landmark is off the grid (`grid.json`: rows
   in pixels and head shares per panel). Face and profile panels are measured, never guessed: generation 8's face
   panel had its chin at row 356, given as 340 for two versions, and every jaw fit used the cheeks' width at the chin.
   Use the measured TOP,CHIN rows everywhere after (`sheet_compare.py`, `--taper-panel`, `--profile-rows`).
   Send the grid sheet to the owner: it is how they place and check every feature of the face and body.
1. **Read the references**: list every view given (front, 3/4, back, 3/4 back, detail photos such as a mask or a
   prop). Choose the **style**: sculpted resin (§ 4b: folds, fabric, plinth) or smooth vinyl toy (§ 4c: glossy, white
   shot). Write the parts list (head, face, clothing, armour, hands, legs, props, base) with colours and materials.
   Measure proportions in pixels on the main view and convert to units (§ 3).
2. **Block out** the whole figure fast. **Match the camera** to each reference view with
   `K.fit_view(ref, target, dist)` (25 s: 1-sample silhouettes on an azimuth × elevation grid, best IoU wins) and
   store it as `K.VIEWS["ref"]` (or `ref2`, `ref_back`…), so every comparison is at the reference's own angle.
3. **The scoring loop** (each round = one render + one score, write the numbers in § 7):
   `python score.py ref.jpg out/ref_rgba.png --out out/diff.png` (renders from `studio_white` keep `<view>_rgba.png`;
   on the dark studio, use the plain render). It prints:
   - `iou`: silhouette overlap. Noise floor ~0.94 (an image scored against itself after cut-out). **Target ≥ 0.90**;
     below 0.85 a proportion, pose or camera is wrong: fix that before any detail.
   - `worst_bands`: width per 5 % height band (head, shoulders, belt, boots…), `+` = render too wide.
   - `worst_cells`: colour ΔE per grid cell with both RGB means: > 15 is a visibly wrong colour or a missing part.
   - `diff.png`: reference | render | map (red = missing on the render, blue = extra).
   Fix the **largest** error first (bands, then cells), one change per round; stop when IoU ≥ 0.90, every band
   within ±4 and the face/emblem cells ΔE < 15, then go to close-ups.
4. **One part at a time**, each with a close-up render next to a crop of the reference
   (`compare.py ref.jpg@x0,y0,x1,y1:render.png@...`): head/face → hood/hair → clothing → limbs → props/base. For each
   part write down the 3–5 visible differences, fix them, render again. The **face** decides likeness: check eye
   size and how much they fill their openings, iris/highlight pattern, cheek and chin volume, nose, mouth, ears.
5. **Every angle**: render front, fl, back, bl, br and build the sheet. Back views catch cape length, hood shape and
   silhouette errors the front hides.
6. **One volume, always** (§ 4b sculpt pass or § 4c vinyl fuse): a figure delivered as assembled primitives reads as
   "loose parts" to the user (generation 2, first delivery). Fuse body, head, limbs, hands and boots with `fuse`;
   keep only thin coloured inlays (belt, emblems, eyes) and props separate. Compare close-ups before/after.
7. **Final** render + export (add the `legs` close-up), sheet + score of each reference view, send files, then
   update § 7 of this skill with the scores per round.

## 2b. AI generator path (user's method, generation 3): generate, inspect, correct, export

The user's method: do not build the figure from primitives as the final answer; reconstruct it with a specialised
image-to-3D model, then inspect and correct the mesh in Blender. Never fake a generation: if no model ran, say so.
Scripts in `ai/` (generic, MIT); the generator itself is cloned at setup.

1. **Photo**: `ai/cutout.py photo.jpg out --name x [--crop x0,y0,x1,y1] [--erase box ...] [--keep-hue H]` writes
   `x_ref.jpg` (prepared photo: the `--ref` of inspect and score), `x_ref_cut.png` (the name `score.load_ref` reuses)
   and `x_ref_check.png` (cut on magenta: look at it). It picks rembg OR background distance when the photo border is
   a plain background, plain rembg otherwise, and names the frame edges the figure touches (cut off: widen the crop).
   Hole filling also closes the set seen between the legs (a white web in the 3D): `--holes 400` (default) reopens
   enclosed background-coloured holes of 400 px or more below `--holes-from 0.45` of the height (above it, helmet
   highlights look like a white set and were punched out). Checked: Thor 0.995 / Doom 0.973 vs the committed cuts,
   the difference being the leg gap, now correctly open.
   **Real photo of a person** (generation 5): do not feed the selfie itself. A real face reconstructs as a real head
   with no chibi proportions, and a hand-drawn SVG cartoon loses the likeness. First have an image generator
   (the user's ChatGPT / ImageGen) make a stylised chibi figurine on white from the photo, with a view sheet (face,
   profile, back, 3/4); then cut the full-body figurine out of the sheet with `--crop` and run this path on it.
   **No image generator at hand** (generation 6): `ai/gen_figurine.py` runs one on CPU (venv `~/.venvs/sd`: torch
   CPU, diffusers 0.31, transformers 4.46, peft; DreamShaper 8 + LCM-LoRA + IP-Adapter Plus Face, ~45 s an image
   on 4 cores). Text alone gives a pale, generic child in the wrong clothes: build a chibi collage of the photo
   (rembg cut, head scaled up, torso scaled down, drawn trousers, shoes, black base, on white) and run img2img on it
   (`--init collage.png --strength 0.5 --ip 0.7 --steps 8`), with the skin tone in the prompt and "pale skin" in the
   negative. Four seeds a round, pick by eye. Views of a sheet are not consistent with this model: generate the
   figurine only.
   Checked: it reproduces the Doom cut (IoU 0.996) and the Thor cut (0.994). Product images often have a fake checkerboard baked into
   the JPEG: rembg removes it; check the cut on magenta. **Dark studio backgrounds** (generation 4): rembg makes dark
   parts (shaded cape, steel reflecting the blue) half transparent. Use rembg OR Lab distance (> 14) to a per-row
   background estimated only from border pixels close to the background colour (a fist touching the edge spoils a
   plain border median), 9×9 opening, largest component, fill holes; near the floor keep only rembg or the cloth
   colour. Inpaint overlaid captions (bright, low-chroma letters, saturated dots) from their neighbours first.
2. **Character sheet** (YAML: identity features, hair, helmet, outfit, props, pose, proportions, what to preserve,
   views available / missing), written before generating.
3. **Multi-view sheet**: needs an image generator (none here). With one photo the generator invents back and sides:
   say so. With a sheet (face / profile / back / 3/4 panels), the profile drives the head's depth (step 6) and the
   profile and back panels texture the sides and back (step 6, "A view sheet's other panels as texture").
4. **Generate** with TripoSR (MIT, runs on CPU in 35-90 s, 125 k faces, vertex colours):
   `TRIPOSR_DIR=<clone> ~/.venvs/tsr/bin/python ai/run_tripo.py cut.png gen/tripo --res 256 [--device auto]`. Keep
   `raw.*` untouched. `--device auto` takes CUDA if this torch build has it, then Apple MPS, then CPU; `cuda` fails
   clearly on a CPU-only torch (install torch with CUDA from the pytorch.org selector instead of the `/whl/cpu`
   index). The `run.sh` files pass `DEVICE` through (`DEVICE=cuda bash run.sh ...`).
   Setup: `git clone https://github.com/VAST-AI-Research/TripoSR`; `uv venv -p 3.12 ~/.venvs/tsr`; torch + torchvision
   from `--index-url https://download.pytorch.org/whl/cpu`; `omegaconf einops "transformers<4.50" trimesh "rembg[cpu]"
   huggingface-hub imageio xatlas scikit-image`; optional (`run_tripo.py` has stand-ins, and PyPI's torch works too): rembg, torchmcubes from git with `--no-build-isolation` after installing
   `scikit-build-core cmake ninja pybind11`. Network: huggingface.co, us.aws.cdn.hf.co (weights, Xet CDN),
   download.pytorch.org and download-r2.pytorch.org (a personal environment for the repository, not the Default).
   Running downloaded model code may need the user's explicit approval in auto mode.
   Cloud alternatives from the method (Meshy, Hyper3D Rodin, Tripo API) need the user's paid API key
   (`request_credential`); Hunyuan3D needs a GPU and its licence excludes the EU, UK and South Korea.
5. **Inspect** (`ai/inspect_mesh.py mesh out --ref ref.jpg --samples 48 --res 640`): faces, loose parts, non-manifold / boundary edges, normals,
   size in mm; orientation found automatically (tallest axis up, then upright vs flipped by silhouette IoU: the OBJ
   importer already converts Y-up, a second turn put Thor upside down); `fit_view` over a full turn finds the
   reference azimuth; renders ref/front/fl/side/back/bl + `sheet.png`; `oriented.ply` for the next step.
6. **Correct** (`ai/correct_mesh.py inspect_dir cut.png out`): drop loose parts < 1 %, fill holes, consistent
   normals (watertight); **project the photo** onto the faces that see the fitted camera (facing × visibility ×
   photo alpha; the camera silhouette box is mapped onto the photo's figure box, same height, centres aligned) and
   blend with the vertex colours elsewhere; `--smooth 4` volume-preserving Laplacian passes; `--finish rubber`
   (default); smart-UV + 2048 bake; export GLB (texture), STL in mm, .blend.
   **Colour and cloth** (generation 3, pass 3, user: "the cape and the colour are a bit dull"):
   - `--palette 8` (default): generators wash colours out and drift hue (red cape → pink). k-means the photo's figure
     pixels and the vertex colours in Lab (lightness at half weight), send each vertex cluster to the nearest photo
     cluster, shift by the difference, soft-weighted and **smoothed over the mesh** (a per-vertex shift makes specks).
   - `--cloth-hue <Lab hue deg>` (Thor's red cape: 35): cloth = hue within `--cloth-tol` 10° and chroma above
     `--cloth-chroma` 30 (skin is hue ~53°, chroma 25-35: a wider window folds the face). Its colour is set to the
     median of the photo's cloth pixels (keeping only the smooth light variation), then `--folds 11` vertical folds of
     `--fold-depth 0.022` × height open towards the hem, displaced along **mesh-smoothed normals**, valleys darkened.
   - `--cloth-smooth 20`: the cloth is ironed (Laplacian on the cloth only) before folding: a deep colour shows the
     generator's marching-cubes dimples as a grid of dark specks.
   - Cloth is detected on mesh-smoothed colours (dark shadow patches painted by the generator fall out of the window
     otherwise), mask ×1.5. No skin on the figure (Doom): widen to `--cloth-tol 18 --cloth-chroma 15`.
   - **Measure skin and cloth in Lab before choosing the window** (generation 8): weight falls to zero only at twice
     `--cloth-tol`, so hue 37 ± 10 still reaches hue 57. Saturated warm skin (hue 49-56, chroma 37-52) then turns red
     at the temples and cheeks. A red vest at chroma ~84 needs `--cloth-tol 6 --cloth-chroma 60`.
   - `--cloth-shade 0.3`: share of the generator's baked shading kept on the cloth.
   - Final cleanup: merge touching sheets as the STL will (1e-4), cut out and re-close any edge with more than two
     faces; ironed cloth lying on the body made 3 non-manifold edges on Doom.
   - `--name doom`: output stem (doom.glb, doom_120mm.stl, doom.blend, doom_baked.png).
   - `--despeckle 2`: snap vertices whose offset from their neighbours, along the normal, is a 3σ outlier.
   - After the bake every unbaked texel takes the nearest baked colour (gutter fill), so filtering never pulls black
     into the many tiny smart-UV islands of a generated mesh.
   **Finish = soft vinyl, never glass**: roughness 0.6, specular 0.35, no coat. Low roughness + coat + the generator's
   fine ripples give a wet, glassy look (user: "like glass, it must be rubber"). Do not put sheen or subsurface in an
   exported material: glTF drops subsurface, and sheen re-imports as weight 1.0 with a white tint (milky veil).
   Painted-figurine look with dark hair (generation 5): `--finish figurine` (roughness 0.8, specular 0.15); satin
   specular turns black curls into grey glass. If renders look washed out next to the reference, compare median L of
   texture / render / reference and lower the preview `inspect_mesh.py --exposure` (-0.6) rather than the texture.
   **Sculpt what the generator flattens** (generation 6; it sees only the front, so depth is guessed). Judge it on
   the true side views `profile_l` / `profile_r` (90°) that `inspect_mesh.py` renders, next to the sheet's profile:
   - `--profile panel.png --profile-rows TOP,CHIN --profile-eye ROW --front-chin ROW`: side silhouette of the head
     fitted row by row to the sheet's profile (skull back, forehead, face line); front anchored at the brow/eye
     band, measured on the face's centre line (wide cheeks hide a flat nose otherwise), moves capped
     (`--profile-max 0.15`), spread across the face by `--profile-width`. Check `profile_fit.png`.
   - `--nose X,Y,LEN,DEPTH` (button nose: low bridge, round tip, wings, undercut), `--mouth X,Y,W,DEPTH` (upper lip,
     pouting lower lip, mouth line, groove under the lip), `--chin X,Y,DEPTH` (round pad). Landmarks in cut-out
     pixels; relief pushed toward the reference camera so the projected photo stays registered; the mesh is refined
     around them first. Typical: nose 0.012, mouth 0.01, chin 0.012 (figure-height shares). A ridge-and-tip nose on a
     flat face reads as a beak: lips and chin must come forward too.
   - `--ear X,Y,W,H` (profile pixels): pulls the generator's pointed ear into a round outline, then sculpts helix rim,
     concha hollow and antihelix, and shades the hollow.
   - The profile fit also runs under the chin (skin only, the collar never moves) to carve the jaw underside toward
     the neck, then relaxes that band so it is a curve, not a shelf. Rows are median-filtered and degenerate rows
     move nothing: one bad row once threw a spike out of the nose (`profile_fit.png` shows it as a horizontal line).
     `--chin` stops at `--front-chin`: a chin pad running below it reads as an Adam's apple.
   - `--fill-face 2.5 --fill-jaw 0.78`: the profile fit only moves the centre line, so the cheeks and jaw stay as
     carved as the generator left them (from the side: a chin on a long diagonal neck). Fill pushes every face row
     between the eyes and the chin out to a superellipse centred on the ear depth, as deep as the profile's face line;
     `--fill-jaw` keeps that share of the widest cheek down to the chin, with the jaw underside rising from the chin to
     a jaw corner under the ear. 0.9 already gives mumps from the front; 0.75–0.8 matches. Adds volume only.
   - `--fill-front NOSE_X` (replaces `--fill-jaw`): below the ears, the half-width of each face row comes from the
     front cut-out's silhouette and what is wider is pulled in, so the lower face matches the front view and the side
     view at once (`--fill-jaw` alone gave a square jaw from the front); the chin underside is filled as an ellipse
     quarter, shaded underside skin included, and the jaw relax drops to 8 passes (25 undid the fill).
   - `--ear-move`: generators put ears too high. Finds the generator's ear (most lateral skin near the reference ear),
     slides it with the side of the head to the reference place, rebuilds it as a smooth shell, relaxes the zone,
     recolours it skin, then sculpts rim and concha. Keep `--ear-depth` at 0.28: 0.5 turns the shell spiky.
   - `--ear-build` (with `--ear-move`): the generator's ear is flattened into the skull and a modelled ear is joined
     there: a closed solid whose outer face is a height field over the ear oval (helix rim, scapha, antihelix,
     concha, tragus, narrower lobe), the back edge standing off the head, sunk into the skull, skin coloured. Any
     sculpt of the coarse generated mesh stays a crumpled pad, whatever the depth.
   - `--plinth`: the generator's lumpy base becomes a bevelled disc (top = median of the base's upward faces, around
     the feet). The old base is squashed inside it outside two shoe ellipses (one per trouser hem, reaching forward a
     shoe length), so the shoes stay whole. Squash, not clamp: vertices clamped to one plane are welded by STL
     readers into non-manifold edges.
   - Added parts are joined, not boolean-unioned: the exact boolean scrambles point attributes (the pending sculpt
     displacement split the face at the mouth; colours came out in wedges). They are tagged `added_part`, kept out of
     the photo projection, and out of its framing box (a wider plinth shifted the photo and the mouth relief).
     STL = one shell per part, each closed; slicers print the overlap as one volume.
   - Filled cheeks are relaxed (10 passes) after the push: stretched, folded triangles render as dark tick marks.
     Seams skip shadowed skin (hue 20–80°, chroma 8–35, L < 45): a groove there is a scratch across the jaw.
   - `--skin-even 40`: averages the lower face and jaw-side skin and lifts baked shadows; `--proj-facing 0.35` keeps
     the front photo off grazing faces (it smeared in streaks over the cheeks).
   - Collar standing in front of the neck under the chin is pushed back to the profile (cloth only, never forward).
   - Score the side view with `ai/score_profile.py INSPECT_DIR PROFILE TOP CHIN CHIN_SHARE` (head + neck IoU per
     band, `profile_match.png`), next to the front IoU of `inspect_mesh.py`. Stop when both plateau: the silhouettes
     sit at ~0.93 / ~0.91 and the residue is curl noise, the collar height and texture, not shape.
   - **Reference board, both axes, every iteration** (the user's method, gen 6): `inspect_mesh.py` also renders level
     orthographic `front_o`, `side_o`, `side_or` at one scale (same rows in all three). `ai/board.py INSPECT_DIR
     OUT.png --ref-front CUT.png --profile PROFILE.png --profile-top ROW --nose-row ROW` lays out ref front | model
     front | ref profile | model side | model other side (mirrored), all at one head height (hair top → chin), with
     the reference's eye / nose / mouth / chin rows (vertical axis) and its hair and cheek half-widths (front) and
     forehead, nose and chin depths from the back of the head (side) as vertical lines (horizontal axis). It prints
     every deviation in head heights. Loop: board → fix the largest → board, on both sides at once (`--symmetrize`),
     until all are under ~0.04. Gen 6 went from a 0.14 face set-back to: eye −0.009, mouth +0.014, hair −0.005,
     cheeks +0.009, forehead −0.01, nose −0.01, chin +0.042. `score_profile.py` and a chin share guessed from the
     figure are superseded by it.
   - Board pitfalls: the chin is the side silhouette's fastest front recession (colour finds the red vest), the
     figure is the largest alpha component (stray render pixels at the frame bottom gave a chin share of 0.32
     instead of 0.365, and a face 12 % too shallow), lips are searched above a known chin.
   - Fit options: `--chin-share S` (chin height as a share of the figure, curled top to bottom, measured on the board
     renders), `--profile-anchor head` (the profile centred on the whole cranium, front and back, not on the eye
     band), `--front-fit NOSE_X` (each hair row above the eyes scaled about the face centre to the cut-out's width),
     `--symmetrize 2` (head mirrored about the face plane, both sides sculpted together), `--fit-neck` (the back of
     the neck follows the profile, skin only), `--ear-flare 0.7` (the built ear's back edge stands off the head:
     seen from the front a child's ears stick out; 0.25 hid them).
   - Everything that changes the head after the fit must be paid for in the fit: the curls (`--curls`, displaced
     later) raise the hair by ~0.9 × curl depth, so the fit maps the reference's hair top to the curled top and
     fits the smooth cap that much inside the hair outline (front, back, widths), and the photo is framed on the
     curled top too (else eyes and mouth land 3 % of the head low). The photo is framed on the vertices as generated
     (`co_frame`, saved before any sculpt): pressing the old base into the plinth moved the lowest vertex and slid
     the photo 8 % up the face. Level orthographic projection was tried and rejected: it smears the face onto the
     neck; keep the fitted perspective camera.
   - Nose depth 0.004–0.006 on a toddler: the profile fit already brings the tip forward, a deeper button reads pointy.
   - `--seams 0.007`: groove + lifted cloth edge where skin, or hair at the nape, meets cloth (neck/collar, nape,
     wrists), body only.
   - `--curls 0.013 --curl-depth 0.011`: spiral curls with grooves on the hair (subdivided), hair colour evened out
     and lightness capped (the source image's highlights read as wet, glued hair), also on the projected photo.
   Sculpt displacements are applied after the UV unwrap: unwrapping sculpted curls first cuts thousands of tiny
   islands whose margins starve the texture (the face came out smeared).
   This brings back what the generator blurs (eyes and their highlights, emblems, engraving) from the reference side.
   **A view sheet's other panels as texture** (generation 7). The front photo only grazes the cheeks, jaw, ears and
   side hair (stretched streaks), and the back keeps the generator's guess. Cut each panel on white (`cutout.py
   --height 0`, composited on white, label pill rows cleared), then:
   - `--proj-profile`: the `--profile` panel is projected orthographically along the side axis onto both sides of
     the head (mirrored), registered by the profile fit itself (column = (shift - u) / k, row = rt + (ztop - z) / k).
   - `--proj-back back.png`: the back panel, registered on the head outline seen from behind (scale and top row
     searched, curls included; gen 7: scale 1.02 of the profile's, outline error 4 % of the half-width).
   - Every view is blended by facing (weight × facing⁴: the most frontal view wins), mixed with the vertex colours by
     the best weight, each view a UV map + weight attribute + image in the bake material.
   - **Classes must match** (hair, skin, red cloth, olive cloth, cream; per panel pixel and per vertex, in Lab): a
     panel's skin projected onto the model's side hair made orange patches at the temples. Panel hair includes
     light grey-brown highlights (chroma < 14), whose lightness is capped as on the front photo.
   - `--proj-max-rows SIDE,BACK` (the label pill, the panel's cut edge): masks fade out over the 30 rows above it,
     else a seam line crosses the cloth. `--proj-free-rows SIDE,BACK`: below these panel rows (under the chin, under
     the back hair) any vertex takes the panel's colour: the generator paints the collar beige and the sleeves
     smeared, so class matching left them as they were. Only where the compare sheet shows the panel's body lines up.
   - `--proj-ears` (with `--ear-build`): the profile panel paints the modelled ears too; the ears take the photo's
     skin tone anyway (the generator's skin made them pale plastic add-ons).
   - `--taper-front NOSE_X`: last shape step, each row of the lower face below the ears is scaled about the face plane
     to the front cut-out's half-width (gen 7: cheeks +0.052 → +0.008 head heights; the fills left them wide).
   - `--neck-skin`: under the chin the profile's silhouette front is the shirt collar, standing 0.1 head heights
     ahead of the neck; the neck skin is fitted to the profile's skin front instead.
   - `--fit-torso`: a profile panel that shows the chest also sets how far the head sits forward of the torso, which
     the generator guesses from the front view. The chest rows' mid-depth offset moves the head and neck along the
     face axis (fading out down the neck) and the panel registration follows, so the side panel's collar and vest
     land on the model's (gen 7: torso 0.063 head heights behind the head's place: a craned head, and the collar
     projected that far off read as olive smears on the neck).
   - Leave `--seams` off when the side panel paints the collar: on a generator's blurry neck the skin / cloth label
     is ragged and its groove drew a torn dark line around the collar (gen 7).
   - `--profile-final` (with `--profile-eye`): after the face sculpts, the face's centre line is fitted to the panel
     once more at the panel's own resolution (0.004 head-height steps, from under the eye to the chin; falloff 0.11
     across, 0.12 into the depth; ears untouched). The first fit, on the generator's coarse mesh with a 5-row median,
     keeps the nose tip but fills the dip under the nose and the groove under the lower lip (gen 7 feedback: "nose
     flattened, lips too triangular"; residual after it 0.003 head heights). Drop `--chin` with it: the chin ball,
     placed on the front photo, pushed the chin 0.03 out and filled the groove under the lip.
   - **Row-by-row fits leave stripes and creases** (gen 8: "a hollow in the face, between cheek and chin"). Judge the
     face with the texture off (ray-cast front and raking light) and leave one option out at a time. Then:
     `--pf-sigma 4 --pf-band 1.5` (the final profile fit smoothed over 4 rows, its front line the mean of the 3
     furthest vertices of a band: one slice of a coarse mesh holds 2-3 vertices and jumps row to row);
     `--taper-panel FACE.png@TOP,CHIN --taper-max 1.2` (the lower face tapered to the head-only face panel, never to
     a full-body figurine whose small face can be drawn 15-28 % narrower; rows below the ears may widen);
     `--part-smooth face=16,jaw=24,neck=10,body=4` (last shape step, Taubin per body part; hair, ears and plinth
     never move). Helpers and tests: `ai/face_shape.py`, `tests/test_face_shape.py`. Box-modelling lessons per
     part (cage + subdivision, 16 faces round the neck, 10 per leg, eyes as a PNG) and the Mixamo animation test:
     `references/gen8-sheet/README.md`.
   - `--front-rows PR:FR,...`: the face sheet's drawings do not agree on heights (gen 7: nose and lips 0.01-0.02 head
     heights lower on the front figure than on the profile panel). Pairs of matching rows, profile panel : front
     cut-out (nose tip, nose base, upper lip, lip line, lower lip, under the lip, chin) re-map the front photo, and
     the `--nose` / `--mouth` sculpts placed in its pixels, onto the profile's rows: without it the lips came out
     skin-coloured in profile, painted below their relief. Leave the eye out: it moves the painted eyes in the front
     view (board eye 0.005 → 0.015).
   - Check with `ai/sheet_compare.py MODEL.glb OUT --rot-z AZ --chin-share S --panel face=face.png,0,TOP,CHIN
     --panel profile=profile.png,90,TOP,CHIN --panel back=back.png,180,TOP,CHIN --panel threeq=threeq.png,35,TOP,CHIN`:
     the model rendered at each panel's angle, framed like the panel (same hair-top and chin rows, the head centred
     on the panel's head column), side by side. Measure the profile rows on both images (front column per row,
     relative to the chin pad) rather than judging by eye. `--clay`: grey clay, no texture, to judge the shape alone
     (the projected photo hides a missing neck and a fin under the chin).
   - **Compare on both axes, every iteration** (owner, generation 8: "you compared along X, never along Y"):
     `ai/axis_board.py PANEL.png RENDER.png TOP CHIN OUT.png [--view profile]` on `sheet_compare.py`'s renders. X:
     width per row (front), front column per row (profile). Y: per column the jaw contour (last face-skin row), the
     collar top and the visible neck between them, the rows of the hairline, eyes, mouth, chin and ears (front); the
     chin's underside per column behind the nose tip, the eye row and its depth behind the nose (profile). It
     prints the panel's measured TOP and CHIN and warns when the given ones are off. Widths alone passed a jaw
     running straight into the collar, a chin 0.04 head heights short and ears pulled down by the cheek.
   - **On the built parts, X, Y and Z on one grid** (owner, generation 8 v20: "always compare with the X, Y and Z
     axes; the generation is not always faithful to the image"): `ai/axis_grid.py BODY HEAD OUT --face … --profile
     … [--figure …] --parts NAMES` renders the PLY parts orthographically with each photo's exact framing (head
     units), draws the same grid on both and the outlines on the photo, and prints spans per row and tops per column
     in head units (see `chibi-garment-patterns` § Checks). Run it after every build that touches a part.
7. **Verify**: `ai/stl_check.py model.stl` (merge coincident vertices; 0 non-manifold, 0 boundary = printable). The
   GLB importer splits vertices at UV seams, so judge watertightness on the STL, not the GLB. Inspect the corrected
   GLB again (score + sheet) and compare face close-ups raw vs corrected vs reference.
   Generation 3 (Thor): IoU 0.938 at the fitted camera (noise floor ~0.94), ΔE 16.8, STL closed, 120 mm.
   Full run, files and comparisons: `references/gen3-thor/` (`run.sh` replays it).
   Limits to report: soft geometry (eyes, smile, hair locks are shallow), invented back, projected texture only as
   sharp as the photo. Next fixes are sculpting on the mesh (eyes, smile, hair), not rebuilding it.

## 2c. Pipeline v2 (spec 19, decision 009): identity, multi-view engine, projected colour, multi-angle QA

**Default from 2026-12-15 to 2026-12-23: Hunyuan3D-2mv + `pipeline/modules/paint_views.py`.** The full
step-by-step guide, with commands, what each step checks, numbers and what failed, is `METHOD.md` (this folder).
One command runs it all: `python pipeline/generate.py OUT --approved --ref ID=CUT@AZ … --engine-view front=ID
--engine-view back=ID --paint ID,ID [--prior TRIPOSR.ply@AZ] --name N [--dry-run]` (resumable, `run.json`).

Why: eight generations on TripoSR plateaued. It sees one view at 256³ for the whole body, so 46 of the 58
`correct_mesh.py` options compensate for missing input (30 for the single view, 9 for the grid, 7 for drawn lighting).
Fix the input, not the output. The § 2b path stays until the new one wins on several characters.

1. **Identity first**: `references/<gen>/character_identity.json`, checked by `python pipeline/identity.py FILE --root
   <repo>` (schema `pipeline/identity.schema.json`). A value is filled only with a `source` naming a reference id or
   `measured:<what>`, otherwise `null`. Personal likenesses are never committable. A part becomes `validated` or
   `locked` only with `verdict_by` (a person, never a metric); `identity.locked_parts()` lists what corrections
   must not touch. Example: `references/gen4-doom-ai/character_identity.json`.
2. **Reference sheet to ask for** (image generator prompt): one character, 4 orthographic views (front, left profile
   at 90°, back, front 3/4) side by side at one scale, crown and chin on the same rows in every view, flat even light
   with no cast shadows and no rim light, plain white background, neutral pose with the arms a little away from the
   body and the legs apart, no captions or labels over the figure; plus a head-only front and profile at least 1024 px
   tall. Shadows drawn into a sheet became the collar line of generations 7 and 8; labels became stray flecks.
3. **Engine**: multi-view, chosen by a bench (§ 7, bench entries). Every engine is an adapter behind one call
   (`pipeline/engines/`): `python pipeline/engines/run.py ENGINE OUT --view front=CUT.png [--view back=CUT.png]
   [--approved] [--decimate 200000] [-- adapter options]` writes `OUT/views/` (what the engine saw), `OUT/raw.glb`
   (never edited), `OUT/engine.json` (model, views, scales, parameters, timings) and `raw_<N>.glb` if asked.
   Each adapter runs in its own venv (`TSR_PYTHON` ~/.venvs/tsr, `HF_PYTHON` ~/.venvs/hf: `uv venv -p 3.12
   ~/.venvs/hf && uv pip install -p ~/.venvs/hf/bin/python gradio_client pillow numpy`, `BPY_PYTHON` for the
   decimation). Engines: `triposr` (local, front only) and `hunyuan2mv-space`.
   - Local: only TripoSR fits this laptop (GTX 960M 2 GB, 6 GB free disk; Hunyuan3D-2mv turbo checkpoint alone is
     4.93 GB; TRELLIS needs CUDA).
   - Free remote route: `hunyuan2mv-space`, the official `tencent/Hunyuan3D-2mv` Hugging Face Space (ZeroGPU,
     anonymous quota). It refuses to run without `--approved`: the owner approves sending each character's images.
     Shape only (its `/generation_all` textured endpoint fails: "Unknown format for load: ply"); 3.4 s of GPU, up to
     4 min in the queue; a first call can fail on the queue, run it again. 1.76 M faces: always `--decimate 200000`.
   - Views at one scale (`pipeline/engines/prep.py`): the front fills the canvas, other views get the same top row
     and the same height (`--scale-by height`) or the same width over the top 30 % (`top-width`, for a view whose cut
     lost the legs and base: Doom's rear came out 25 % too big by height). Look at `views/` before trusting a run.
   - Paid fallback: Tripo multiview API (owner's key). Hunyuan3D licence excludes the EU, UK and South Korea (allowed
     for this owner).
4. **Multi-angle QA** after every model or correction: `ai/qa_views.py MODEL OUT --front-az DEG --ref ID=CUT@AZ ...`
   renders front, both 3/4, both profiles, back, top and a face close-up, fits a camera to every reference
   within ±`--search` of its guessed azimuth and scores it (IoU, width per band, ΔE): `qa.json` + `sheet.png`
   (rows: 8 views, then reference | render | diff). Input is upright (`inspect_mesh.py`'s `oriented.ply`) or
   `--normalize`d. ~9 min for 4 references on this laptop.
5. **Regressions**: `python pipeline/regress.py BEFORE/qa.json AFTER/qa.json --history history.jsonl --label v2
   [--verdict "..."]` flags any reference view whose IoU drops > 0.01, ΔE rises > 2 or a band moves > 3 points
   away from the reference (first guesses, to calibrate), exit 1 on a regression. History lines keep automatic
   metrics and the owner's verdict apart.
6. **Colour** (`pipeline/modules/paint_views.py`, details in `METHOD.md` § 4.5): each photo registered on the model
   (silhouette FFT correlation around the QA-fitted camera), projected where visible, facing and away from its
   outline; transparent photo pixels pre-filled; unseen surfaces from a full-turn prior (TripoSR's `oriented.ply`,
   ICP-aligned, colour distribution matched then snapped to the photo palette); grazing photo colour dropped where
   the prior names another part. Bake 2048, GLB / STL / blend, `paint.json`, `check_<id>.png`.
7. Tests: `~/.venvs/bpy/bin/python -m unittest discover tests` (from this folder).
8. **Gallery**: every bench and generation goes to the moderators' `/chibi` page: add it to
   `scripts/chibi/build_gallery.py` (sources under `references/` or the git-ignored study folder
   `docs/reference/figurines/copies/`), then `python3 scripts/chibi/build_gallery.py` (writes
   `apps/api/chibi-gallery/`, read live by the API). Untextured engine output: render grey clay (white on the white
   studio shows nothing).
   Each figurine has an id, `<generation id>/<version id>` (the gallery entry's `id` and the version's `id`), shown
   on the page; link to one with `/chibi?gen=<generation id>&version=<version id>&view=front|three-quarter|side|back`
   (the page keeps the address in step with every selection; "Copy link" copies it).

Gallery folders: the local API may read another `CHIBI_GALLERY_DIR` (owner's laptop: `apps/api/.data/chibi-gallery`).
`build_gallery.py` finds every folder an API reads (environment, `apps/api/.env`, running API processes) and copies
the rebuilt generations there; check its `mirrored … to …` line. Private sources default to `~/chibi-private`.
**One new version at a time** (part-built iterations, private sources not all on this machine): never hand-edit a
manifest and never run `build_gallery.py` then (it rebuilds whole generations from their sources and drops every
version whose sources are gone). Run `python3 scripts/chibi/gallery_version.py GEN VERSION SRC_DIR --label ... --note
... --metric "Label=value" --owner ~/Téléchargements/<figure>` : it adds the version to `apps/api/chibi-gallery` and
to every folder an API reads (a version missing from the API's own folder makes `/chibi?version=...` fall back to
its latest), and **keeps only the 3 latest** untracked versions there and in the owner's `parties-v<N>` folders
(owner rule: the disk fills up). Check its `added …` line for each folder, then open the link.

Pitfalls of v2 (bench 2): with front + back only, ~2/3 of the vertices are seen by no photo (sides): ask for a
profile. Fill by mesh diffusion or by same-facing neighbours carries the armour's grey onto the cape: use the prior.
A cross-view check against another view diffused over the mesh strips real parts (the front lost its armour).
Generator colours are washed out: snapped as they are, a dull green lands on the grey; match the distribution first.
If `import bpy` hangs with no output, Blender is listing a dead GVFS network mount (`/run/user/<uid>/gvfs`): run
with `XDG_RUNTIME_DIR=<an empty 700 folder>`.

QA pitfalls: small dark product renders (201 px, navy set) lose the dark steel legs and the bronze base whatever the
cut-out mode (`combined` keeps the most); a reference without its base scores low against a model with one, the same
for every engine, so compare engines, not absolute values. Back views of a cloaked figure fit ambiguously: a fitted
azimuth or elevation at the edge of the search window is not a measurement. An untextured model (Hunyuan via the
Space) scores ΔE ~60 on every view and `regress.py` flags them all: compare its IoU only, and judge relief (hood
peak, folds, face) on grey clay renders at the same angles. Silhouette IoU does not see relief: TripoSR, fitted to
the one view it saw, keeps the best front IoU while its back is a smooth dome. A flat-shaded GLB export splits every
vertex (3 a face; `inspect_mesh.py` then reports each triangle as a loose part): shade smooth or weld first.

## 2d. Part modellers on the grid sheet (task 2.12, owner request): one specialist per body part

No generator: the figure is modelled part by part from the sheet's measures, each part its own closed mesh, its own
code (`ai/parts/`) and its own skill (`chibi-skull`, `chibi-hair`, `chibi-ears`, `chibi-eyes`, `chibi-mouth`,
`chibi-torso`, `chibi-arm`, `chibi-hand`, `chibi-fingers`, `chibi-leg`, `chibi-foot`, `chibi-clothes`; load the ones
the task touches). Frame: head units (hair top to chin = 1, chin z = 0, face +X, the figure's left +Y); a part is a
margin field on horizontal slices, meshed by `parts/volume.py`.
1. Head: `~/.venvs/bpy/bin/python ai/build_head.py OUT --face FACE_CUT --profile PROFILE_CUT --back BACK_CUT@TOP,CHIN`
   (`parts/sheet.py` measures both panels on one grid). Order: outer head, eyes and mouth relief, **the bare skull
   first** (cranium imagined under the hair), then the hair laid on it, ears, collar. Look at `slices.png` first,
   then the skull alone and the whole head (clay + colour, front / side / 3-4 / back). Every part is built on the
   profile's rows and warped onto the face panel's rows at the end (`volume.front_warp`; `--profile-rows` keeps the
   profile's): judge the front view against the face panel framed identically (same width, same centre row).
2. Body: `ai/build_body.py OUT --figure FIGURE_CUT --head HEAD_OUT --face FACE_CUT --profile PROFILE_CUT`
   (`parts/figure.py`: chin from the eye and mouth rows and the head sheet's (chin - mouth) / (mouth - eye), so body
   and head share one head height; the chest in the profile panel sets the trunk's depth). First check:
   `front_check.png` (model vs panel silhouette, grey / red / blue, landmark rows in green; prints the body IoU).
3. Export and check: `ai/export_parts.py OUT/parts HEAD_OUT/parts EXPORT --name N` (GLB vertex colours, STL in mm,
   blend), `ai/stl_check.py` (0 non-manifold, 0 boundary). Two parts must never share a cap plane (end one 0.02
   inside the other): the STL merge welds them into non-manifold edges.
4. Tests: `tests/test_parts.py`. Measures with no panel (body depth without a body profile) are chibi ratios: say so.
4b. **Colour is the material; the renderer's light makes the shadows** (owner rule, gen 8). Every photo is
   de-lit before it paints anything (`volume.delight`): per material class its shading (its own brightness blurred
   over 0.04 head, inside the class) is brought to the class median, every channel scaled alike (hue kept). Head
   panels: skin and shirt (the lips share the vest's red class); figure panel: skin, shirt, vest, its white motifs,
   trousers and shoes. Hair keeps its strands' light and dark (its texture). Painted, the photo's shadows stood on
   the model as stains, wrinkles on the neck and folds on smooth cloth.
   A body with no clothes is never generated or drawn for a real person, least of all a child: the body under the
   clothes is a neutral mannequin form measured from the clothed views (trunk inset 0.015 under the vest), and the
   garments are shells on it (`chibi-clothes`).
5. **Which method, and why** (owner question, gen 8): imagine every view first (a sheet: face, profile, back, 3/4,
   full figure, drawn or generated, approved by the owner), then build each part from those views' measures, then
   sculpt the detail procedurally on the parts (curls, lips, ears) and check every row and every view automatically
   (`skull.check_rows`, body IoU, `stl_check`). Image-to-3D engines are not the base: TripoSR sees one view at 256³
   (8 generations plateaued, 46 of 58 correction options compensated for missing input; sculpting its coarse mesh
   left a crumpled pad); Hunyuan3D-2mv needs a GPU this laptop lacks and a third party for a private likeness. Use
   an engine only as a prior for surfaces no view shows, or as a comparison. Landmark detectors (MediaPipe Face
   Landmarker, Apache-2.0) are a possible replacement for the colour-class measures of the eyes, nose and mouth on new
   characters (not installed: Python 3.13 venv; measured gen 8 already matches its panels).

## 2e. Anatomical modeller (`ai/morpho/`, task 2.41): shape first, the photo only for pigment. (the notes as written for generation 8; the path of today is `SKILL.md` § 2)

Why: v28 rendered in grey clay with the hair hidden had no eyes, no nose and a dented skull; the projected photo hid it.
Every part of § 2d was a stack of rows measured on photos: a barrel trunk, a box for hips, flat hands. Here each part
is built from what it is made of (bones, fat, cloth, yarn, strands), placed on the panel's measures.
1. **Measure on gridded crops of the panels** in one frame: units = figure panel pixels, x right, y depth (front
   negative), z up; the head in its own frame (origin between the pupils, its lean removed), the profile panel scaled
   to the same head height. Write the numbers in the tables at the top of each module; never guess a landmark.
2. `kit.py`: signed distance volumes with smooth unions (clay), meshed only next to the surface; `sheet` (cloth with
   thickness), `tubes` (strands), `folds`.
3. `head.py`: cranium, occiput, frontal bone, maxilla, cheek fat, jaw, orbits, **eyeballs under real lids** opened along
   the measured outline, nose with wings and nostrils, lips as two rolls that touch, ears hinged on the cheek (helix,
   antihelix, concha, tragus, lobe). `paint.py`: the front panel de-lit, eyes and hair painted out, feathered away
   before the outline; painted irises on the balls.
4. `hair.py`: clumps scattered on the scalp (Poisson), each a coil of strands over a dome, a dark mass under them,
   down on the hairline, lashes. The hairline is read on **both** panels. `printed()`: solid curls for a printer.
5. `cloth.py`: vest = a loft whose columns are stitch columns (stitches, ribs, motifs stepped by stitch are geometry);
   collar and shirt fronts drawn from their real lines (roll, outer edge, points, opening), pushed out of what is under
   them; sleeves with folds and a turned cuff; trousers with seat, knees, folds; shoes. `hand.py`: carpus, three
   phalanges a finger, thumb, nails.
6. Commands, from `ai/` (bpy venv): `-m morpho.figure SHEET OUT.blend [--parts head,hair,vest,arms,legs]` (3 min),
   `-m morpho.compare OUT.blend SHEET CMP.png` (IoU, edge gaps per height), `-m morpho.render OUT.blend PNG --shots
   front,face,hand,... [--clay]`, `-m morpho.export OUT.blend FILE.glb|FILE.stl`. Web model: `figure --curls 0.17
   --fine 0.75`, then `export --decimate 0.13` (29 MB; the head and eyes keep half their vertices). Tests: `tests/test_morpho.py`.
7. **Order of checks**: clay without hair, then the overlay on both panels, then colour, then every close-up (`face`, `ear`,
   `collar`, `knit`, `hand`, `shoes`). A part that is only right in colour is not modelled.

Pitfalls seen: a smooth union inflates (the forehead came 7 px too far: a test now holds the profile); chains of
capsules show beads (use `curve`); a white studio turns brown irises grey (glossy rays see a dark room in
`render.py`); pushing cloth out of a mesh by its nearest normal tears it at folded edges (use the smooth
`trunk_field`); strands need clearing off the ears; loose coils read as fuzz, perfect ones as wire roses.
What is guessed, not measured: the body's depth below the chest, the back of the trousers, the hands' palms.
A new character needs its own tables (they hold generation 8's numbers): see the cast below.

**The face, measured not judged (task 2.43).** `-m morpho.faceboard FIG.blend SHEET.png OUT.png` puts the panel and the model
on one grid in the head's frame, front and profile, and prints every gap: jaw, ear rims, eye whites, iris, temples, profile
line, sideburn, back of the ear, and the overlap of the skin. Run it after every change of the head, fix the largest gap.
A cast member: `--who gen5 --side PROFILE.png`, its module gives `FACE_PANEL`, `SIDE_PANEL`, `pose` and `K`.
- **Check each panel's scale before believing it.** The profile panel was drawn 7 % smaller than the front one: at the wrong
  scale the ear, the lips and the chin could never agree. Fit it on three rows (hair top, mouth corner, chin), not one.
  Panels still disagree a little (nose and mouth 6 units higher in profile): take the middle (`head.MIDFACE`).
- The outline is a **measured line, not a sum of volumes**: `head.LINE` (profile) and `head.WIDTH` (half width per row). The volumes
  give the shape, `residue()` moves the skin the last units onto the lines. Fade the fit out, else its end is a scratch.
- Lips in profile: two rolls ahead of the skin with a groove under each and a recess at the corners, not a flat print.
- The outer eye corner lies further back than the inner one (`recess`): flat eyes look wrong in profile and three-quarter.
- Black in the eye corners was the hair's dark mass seen through the orbit; grey between the lips and in the nostrils was a
  gloss: the skin's specular is driven by its red channel, so hollows do not shine.
- Another character needs its own `LINE`, `LID`, `EYE`, `HAIRLINE`, `EAR_RAKE`, `EAR_DROP`: gen 5 wearing the child's tables had
  bat ears and sunken lips. A beard is thinned by a density that grows downwards; a hard limit makes a hedge.
- **Moving an ear can detach it.** Gen 5's raked ears looked right in every colour render and were missing from its print file.
  The ear now has a root in the skull; `export.py` stops when a part as large as an ear touches nothing.

**The cast (`ai/morpho/cast/`, task 2.42): one module per other character.** `gen5` (owner's own chibi, sheet), `gen2`
(shield hero), `gen3` (hammer hero), `gen1` (hooded villain, also generation 4). From `ai/`:
`-m morpho.cast.gen3 SHEET|- OUT.blend [--parts ..] [--curls K] [--fine F]`, then `morpho.render`, `morpho.export`, and
`-m morpho.cast.score OUT.blend CUT.png CMP.png --az DEG --el DEG [--below SHARE]` (silhouette IoU, reference | model |
overlay; `--below` when the photo cuts the base off). To add one:
- `toy.Toy` is a round toy head (ball, cheeks, muzzle, lids round an eyeball, nose, lips, ears); a human head reuses
  `head.py` through a warp (`gen5.grow`: wider nose, jaw, chin) and one `place` for the turn, lean and position. The
  same warp goes to the face photo (`FacePhoto(warp=)`) and the hair (`hair.FRONT`, `hair.FADE`).
- `stage.py`: `frame`, `local`, `box`, `disc`, `ring`, `column`, `posed_hand` (`fist=True` closes it), `Stage.vol(..., ao=k)`:
  `wash` darkens the hollows, read on the field itself. Grey steel needs it: without it armour is one flat tone.
- The first score is never the end. Turning the owner's head 8 degrees and moving it 11 units took it from 0.887 to 0.920;
  a broader, lower helmet took the hammer hero from 0.857 to 0.892. Look at the overlay, move the largest patch.
- **Look at the clay from the side and the back**: the hammer hand held its handle, but its wrist pointed away from the
  forearm; invisible from the front. A hand may hold a handle aslant (30 degrees); a wrist may not leave its arm.
- Metal in a white studio reflects the dark room and turns black: metallic about 0.55, roughness 0.40, light grey.
- An opening drawn as a polygon stays a polygon: pass its points through `spline` first (hood mouth).
- **Render the STL itself before delivering it.** "0 open edges" was true of a file without legs (they touched nothing under
  the skirt, only the largest shell was kept) and of one whose boot, cut by its meshing box, had turned to lace.
  `export.py` now caps open parts and prints `WARNING loose part lost`: treat it as a failure.
- A bust wider than the neckline hides the collar: pull the skin inside the opening (`gen5.under_collar`).

## 3. Proportions and coordinates

- Z up, figure faces -Y, base top at z = 0, image-left = -X. Figure about 3.4 high without the plinth.
- Measure on the front reference: px per unit = figure height px / 3.4; head centre, mask width, shoulders, belt,
  hem, knee, fist positions all come from that.
- Chibi head (hood included) ≈ 45 % of the figure height, ≈ as wide as the shoulders + arms. Build the head at natural
  size, then `scale_group(head_parts, 1.2–1.32, neck_pivot)`: easy to tune afterwards. 54 % looked too big, 35 % too
  small (generation 1).
- Limbs are **chunky**: upper arm radius ≈ 0.15, forearm/gauntlet 0.17–0.2, fist 0.16, thigh 0.2, boot 0.32 × 0.46.
  Thin limbs are the first thing that reads "wrong" next to a sculpted chibi.
- A subdivided cube shrinks ≈ 20 %: scale it up by 1.25 first (`head` scale 0.585 × 0.55 × 0.70 gives 0.47 × 0.44 × 0.56).

## 4. Recipes by part (all in `chibi_kit.py`)

- **Hard masks / helmets** (generation 1): rounded block head (subdivided cube, jaw narrowed by a vertex pass), then
  **flat facets** with `facet_hull(planes)` + `boolean(..., "INTERSECT")`: flat front, cheek planes turned back
  ±35°, jaw planes for a tapered chin, flat temples, chin plane. Tilt the front plane slightly **up** (normal z > 0):
  a downward one renders the lower face dark. Fuse a chin block (UNION) before faceting if the chin needs volume.
  Raised plates = `shell_plate(head, region_xz, thick)`: head inflated along normals, cut to a front-projected
  polygon. Plates: forehead with an angry V lower edge (brow), cheekbone plates, eye frames (prouder, 0.06), mouth
  plate (0.07). Eye windows and mouth slot = `prism` cut through head **and** plates. Put a dark backing **in front
  of** the end of each cut (else the cavity shows lit metal). Rivets: `rivets(points_xz, plates)` ray-casts from the
  front onto the plates; place them 0.03 inside each plate edge.
- **Eyes**: cream sclera ellipsoid recessed in the window, big orange/colour iris, pupil, emissive glint; the brow plate
  covers the top for anger. Keep the eyeball inside the head silhouette (it pokes out at the sides otherwise).
- **Hoods**: deformed UV sphere (128 × 72) minus an inner ellipsoid, opening cut with an **elliptic prism** along Y
  that stops just in front of the face (`y1 ≈ -0.28`). An ellipsoid cutter either makes a tunnel or bares the cheeks.
  Peak drooping back: UNION a small flattened ellipsoid at the top-back. Gathered folds on the shoulders:
  `cloth_fold` on the lower third, slight noise (0.012) everywhere for a sculpted feel.
- **Capes, skirts, tunics**: `lathe(resample(profile), fn=cloth_fold(...))` with 144–192 segments and rings every
  0.03–0.035 (else the folds vanish). `cloth_fold` gives rounded crests and sharp creases with noise-varied depth and
  drifting phase; 6–8 folds, amplitude growing from 0.04 at the shoulders to 0.2 at the hem. Add U-shaped swags
  between the shoulders on a back cape (gaussian ridges along `z = z0 - 0.32 cos²(a - π/2)`). Delete the front faces,
  `SOLIDIFY` 0.05, wavy hem, push the hem sideways for wind. Stop the cape above the plinth if the reference shows the boots.
- **Materials**: `fabric(material)` adds fine weave bump (noise + wave) and **ambient-occlusion darkening in creases**,
  the main thing that turns smooth CG into a sculpt. Metal: same with weak bump (0.02) and `ao_dark` 0.55, roughness
  ≈ 0.5 (satin, not mirror). Cloth: base colour darker than you think (sRGB mid-green ≈ linear (0.085, 0.19, 0.04)).
- **Armour**: pauldrons = ellipsoid + 2 lower plates; bracer rings (`bands`); fists = sphere + 4 knuckles + curled
  fingers + thumb; boots = rounded box + toe + cuff + sabaton plates + ankle discs; knee pads as big ellipsoids.
- **Plinth and props**: stepped lathe plinth with a rivet ring; machinery from lathe profiles (finned cylinder =
  zig-zag profile), slotted housings (box minus slot boxes), `tube` pipes with elbows and flanges, junction boxes with
  a recessed square frame. Dark brown bronze (0.13, 0.085, 0.06), metallic 0.75, not copper.
- **Studio**: `studio()` = dark navy background, key from front-left-top, weak fill, cool rims, exposure -0.9,
  Khronos PBR Neutral (AgX washed the greens out). The rig turns with the camera, like a product shoot: back views keep relief.

## 4b. Sculpt pass (what turns assembled primitives into a sculpt)

Order: build everything and scale the head → `cloth_drape` → rolled edges → `fuse` → render.

- **Cloth drape** (`cloth_drape(cape, colliders, pin_z, ...)`, ~30 s for 25 k vertices): pin the top, collide with
  hood, cowl, tunic, armour, legs, plinth; light wind toward the side the hem flares. Raw physics collapses a chibi cape
  into a curtain (default stiffness, 50 frames) or crumples it like a bag. Use felt-like settings
  (`stiffness=40, bending=4, frames=24`), then keep only the broad drape: the displacement is smoothed
  (`smooth_iters=25`) and only `1 - keep` (keep 0.45) of it is added to the sculpted folds.
- **Fuse** (`fuse(parts, "body", voxel=0.009, group_of=...)`, seconds, ~600 k faces): voxel remesh of the body parts,
  colours taken back from the nearest original part, junctions smoothed into fillets. **Group** each limb with its
  rings, plates, fingers (`group_of`), else every ring counts as a junction and melts. Keep out of the fusion: thin
  coloured bands (belt: its edge goes ragged), the mask and its plates, rivets, gold, eyes, plinth and props.
  voxel 0.012 smears 0.02 rings; 0.009 keeps them.
- **Rolled edges**: `curve_tube` through `smooth_path(points)`. Hood rim: ray-cast from the front just outside the
  opening ellipse onto the hood (r 0.04). Cape: `boundary_loops(cape.data)` gives the front edges and hem (r 0.03); drop
  the top under the hood.
- **Joint folds**: tunic blousing over the belt (+0.035 bump and 14 small compression folds between belt and +0.2).
- **Armour legs** (`leg(...)`): knee cop (dome + rolled rim + boss + side wing), oval greave with end rims and a front
  ridge, segmented sabaton (`boot`: sole, heel, 3 overlapping lames, toe cap, ankle cuff and discs) scaled ×1.25.

## 4c. Smooth vinyl style (designer-toy chibi, generation 2)

Not every chibi is a sculpt. Glossy vinyl toys (huge round head, tiny body, no plinth, white product shot) want the
opposite of § 4b: **no cloth sim, no fuse, no fabric bump**; smooth subdivided primitives and clean bevels.

- Head ≈ 50 % of the figure height (more than a sculpted chibi), almost a sphere: `ellipsoid` radii ≈ (0.86, 0.80,
  0.86) at z 2.5. Build it at final size, no `scale_group`.
- Helmet / cowl = a slightly larger ellipsoid over the skin head; the face opening is one `prism` along Y whose top
  edge is a smooth curve `edge_z(x)` (dips under the eyes, rises over the ears); eye windows = rounded-rectangle
  prisms; then one `BEVEL` (angle limit 40°, 0.03) rounds every cut edge like a moulded rim.
- Eyes: big black glossy domes (coat 1, roughness 0.08) almost filling the windows, one large + one small emissive
  glint (make glints ≥ 0.025 deep or they render as square specks).
- Raised emblems (letters, stars) = `shell_plate` strokes on the surface + a strong bevel (0.034 × 5) for a puffy,
  moulded look. Piping / panel seams = `curve_tube` on the surface; start them above any window they would cross.
- Wings / small ornaments: flattened ellipsoids splayed **outward** (rotate about Z by ±28°), else the head hides them
  in the front view.
- Round shield: concentric `lathe` rings with a closed profile on a shallow dome (h = 0.15 (1 - (r/R)²)), torus rim,
  star prism on top, then one matrix to tilt it (normal ≈ (-0.7, -0.71, 0)) next to the arm.
- Materials: `mat(..., coat=0.35, rough 0.3–0.45)`; metallic red for gloves and shield (metal 0.75, coat 0.6).
- Studio: `studio_white()` + `flatten_white(out, views)`: white world, shadow-catcher floor, exposure 0.
- Camera `ref`: `fit_view` on the product shot (generation 2: ~17° to the figure's left, 11° from above).
- **Fuse** like § 4b, with one group per part (every join gets a soft fillet): skin head, ears, torso, hips, legs,
  boots and cuffs, arms, elbows, gloves (not the mask: its edges must stay crisp); voxel 0.008, `blend_rings=4`, smooth 0.8 × 8.
  Fuse the strokes of a raised letter into one piece (`group_of=lambda o: "A"`) or the overlaps show as cracks.
- **Face and mask (the likeness; three wrong tries in generation 2, user: "not correct at all")**:
  - Wrong: a mask on a bare ball (reads as a helmet); separate cheek/chin ellipsoids (jowls bulging over the mask);
    a mask edge notched between the eyes with the nose poking out; eye windows opening onto the skin; the mask fused
    with the skin (pink fringe around every window).
  - Right: **one skin volume** = head ball + a lower-face ellipsoid (0, -0.30, 1.92; 0.60, 0.50, 0.36) fused and
    smoothed (`fuse(..., voxel 0.012, blend_rings 8, smooth 1.0 × 20)` + SMOOTH ×10); the **mask is that skin
    inflated** (DISPLACE 0.035 along normals), so it follows the cheeks; then the face-opening prism and the eye
    windows; the mask stays a separate crisp shell (not fused), BEVEL 0.03.
  - Mask edge `edge_z(x)`: **continuous across the nose bridge** (1.89 at the centre, 1.905 under the eyes: a full
    blue band frames each eye), rising over the cheeks to the ears (2.06 at 0.62, 2.32 at 0.86).
  - Eyes: windows a little **smaller** than the eye domes (hw 0.19, hh 0.178 vs radii 0.212 × 0.202), domes in
    front of the skin (centre y -0.64), a black socket disc behind each, near-black pupil over a dark-brown iris
    shifted down (a thin crescent), roughness 0.18 / coat 0.6 (a mirror eye turns grey on a white studio), one large
    and one small glint. Smile = `curve_tube` ray-cast onto the skin (`K.surface_point`); no nose under the mask.
  - Cut the face opening with `radial_wedge(name, C, edge_fn(azimuth°) -> z, target=mask)`, never a prism along Y:
    the walls are radial, so the rim keeps the mask thickness all the way round, and the edge can climb **over the
    ears** (azimuth 84–98°: z 2.36) and come back down behind them (120°: 1.70). Edge points are ray-cast onto the
    mask itself (computing them on the ball put the edge too low and wavy over the cheek bulge).
  - Cut the eye windows through the skin as well (`prism` to y -0.45): the cheek bulge otherwise shows a pink
    crescent under each eye. A black socket ellipsoid behind each eye fills the hole.
  - Ears (`K.ear(c, sx, SKIN)`, c ≈ (±0.865, 0.04, 2.07)): a disc facing outward and 20° forward with a hollow and
    an inner fold, plus a root into the head; fused as one group. A plain ellipsoid half-buried under the mask read
    as a blob (user: "the ears are not right"). Check them on an `ear` close-up (camera (3.9, -3.0, 2.5) → (0.45, 0, 2.2)).
  - Booleans on the voxel mask take ~2 min (EXACT on ~150 k faces): block out the face on the ball first.

## 5. Pitfalls seen (check these before blaming the model)

- Exact boolean returns an **empty or partial mesh** on self-intersecting input (solidify on a faceted mesh, inflated
  shells over a fused seam, non-convex stepped regions). Print vertex counts and bounding boxes of every plate
  (`len(o.data.vertices)`); split non-convex regions into convex parts; where the surface is flat, a thin beveled box
  is a valid plate. `shell_plate` retries with FLOAT, but check its bounds: FLOAT can keep the cutter.
- `rivets()` treats a point as (x, z) only when its first item is a number; (origin, direction) pairs otherwise.
- A spliced script loses constants easily: keep `BROW`, `UNDER_EYE` etc. above the functions that use them.
- `mesh.set_sharp_from_angle()` after booleans, or smooth shading smears facets.
- Clean the scene of cutters (`boolean()` removes the cutter object).
- An empty object has no `field`: create force fields with `bpy.ops.object.effector_add`.
- `compare.py` must enlarge small crops (it does now), or close-ups are unreadable.
- Judge details on close-up views (`face`, `legs`), never on the full figure at 450 px.
- A part that "sticks out oddly" is often placed **inside** another one (a raised knee behind the skirt pokes its
  kneecap through the cloth). Check positions against the surfaces around it before reshaping the part.
- **Dark specks in a grid** on a generated cloth (Thor's cape, pass 3): the marching-cubes dimples of the generator
  (TripoSR grid 256), invisible on a pale colour, show once the cloth gets its deep colour. Not the texture (check
  `*_baked.png`), not render noise (same at 512 samples), not flipped faces (54 of 125 k). Fix: `--cloth-smooth 20`
  Laplacian passes on the cloth only, before the folds. Diagnose with one view at 48 and 512 samples and a texture zoom.
- Never run two inspections into the same folder: the second flattens `<view>_rgba.png` again and the score drops
  to nonsense (IoU 0.6 for an unchanged model).
- Inspect a corrected model with `--rot-z <ref_azimuth_deg of the raw inspection>`: a symmetrised head has the same
  silhouette from the back, `fit_view` took the back for the reference view (gen 7: azimuth -74 instead of 90) and
  the whole board compared the back of the head with the face.
- Renders on the white studio at exposure -0.6 put the skin ~10 L above the reference panel (73 vs 64): final
  renders and compare sheets at -1.0; the texture is right (it is the photo).
- A neck that "slopes from the chin to the collar" in profile while the profile fit plot matches: measure the front
  and back columns per row on the panel and on the render, relative to the chin pad. Every chest row off by the same
  amount = the head sits too far forward of the torso (gen 7: 0.11 head heights) → `--fit-torso`, not a neck sculpt.
- Projected panel shadows: the dark line where a drawn collar meets the neck, projected onto a neck that slopes more
  than the drawing's, reads as a ragged dark band (gen 7, not fixed: free rows from below the collar's top edge did
  not help; next try: paint the neck rows with the photo's skin tone before the projections).
- A pattern cut by a panel's bottom edge (the tips of a vest's intarsia) projects as stray flecks: stop the panel
  above the pattern (`--proj-max-rows`).
- The board samples three profile rows (forehead, nose, chin): a flat nose and a beak of lips pass it (gen 7, worst
  0.03). Draw the panel's outline on the profile render (a green line, panel and render at the same framing) and
  print the front column row by row from the eye to the chin before calling the side done.
- A figure that reads as **glass**: roughness too low, a clear coat, and surface ripples (generator meshes) each make a
  sharp highlight. Raise roughness to ~0.6, drop the coat, smooth the ripples. Check exported materials after a GLB
  round trip: sheen comes back at weight 1.0 (white veil), subsurface is lost.
- `score.py` on a white product shot without cut-out: white parts (wings, shield rings) vanish into the background and
  the floor shadow counts as figure (IoU 0.64 of an image against itself). Use the rembg cut-out (default).
- Workbench and EEVEE need a GPU/EGL that headless containers lack (`libEGL.so.1` missing): silhouettes use 1-sample
  Cycles with `use_persistent_data` (`fit_view` does).
- Raised leg on a prop: thigh forward so the knee sits in front of the hem, shin almost vertical, boot may overhang.

## 6. Quality checklist (every angle, before saying done)

- [ ] Every reference view scored with `score.py` at its fitted camera: IoU ≥ 0.90, bands within ±4, face ΔE < 15.
- [ ] One fused volume (no visible seams between body parts), only inlays and props separate.
- [ ] Silhouette and proportions match the front and back references (head %, shoulder width, cape length, base size).
- [ ] Face: every reference feature is present at the right place (brow, eyes, nose, cheeks, mouth, chin, seams, rivets).
- [ ] Clothing has deep, irregular folds and crease darkening; no regular sine pattern.
- [ ] Materials: satin metal, believable cloth colour, gold accents, dark plinth; nothing mirror-white or washed out.
- [ ] Props/plinth parts match the detail crops.
- [ ] Nothing floats; nothing pokes through (eyes, cutters, hood).
- [ ] Sheet built, files exported (GLB, STL, blend, script), remaining differences listed honestly to the user.
- [ ] § 7 updated.
