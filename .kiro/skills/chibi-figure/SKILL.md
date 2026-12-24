---
name: chibi-figure
description: Generate a chibi 3D figure (big head, small chunky body, base) from reference images — default for a person or character with a view sheet: the anatomical modeller of § 2e (ai/morpho: real head, eyes under lids, strand curls, knitted and sewn garments, jointed hands); otherwise pipeline v2 (METHOD.md; pipeline/generate.py: Hunyuan3D-2mv multi-view engine, colour projected from every photo with a TripoSR prior, multi-angle QA and regression history), with headless Blender (bpy 5) — proportions, head and mask built from faceted armour plates, hoods and capes with sculpted folds, props and plinth, studio renders from every reference angle, scored refinement loop (camera fitted to each reference, silhouette IoU, width per band, colour per cell) until it matches, sculpted-resin or smooth-vinyl style, one fused volume, GLB / STL / .blend export — and keep the generation log up to date so every new chibi starts from what was learned. Use whenever the user asks for a chibi, a figurine, a 3D printable mini or a stylised character model from photos. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi figures from reference images

Files in this folder: `chibi_kit.py` (toolkit), `template_chibi.py` (starter figure, runs as is), `score.py`
(**the loop's number**: silhouette IoU, width per height band, colour per cell, overlap map), `compare.py`
(reference vs render crops side by side). Related: `blender-3d-models` (bpy setup, modelling philosophy), `motion-design` (turntables).

**Memory rule: at the end of every generation, append an entry to § 7 (what was asked, the steps, what failed, what
fixed it) and fold any new reusable lesson into §§ 2–5.** That log is how the next chibi starts better than the last.

## 0. Rights and where files go

- A chibi of a licensed character (comics, games, films) or a copy of a commercial sculpt is for the user's personal
  use: say so and build it in the scratchpad. Commit it only when the user asks to keep it as a reference: then it goes
  to `references/gen<N>-<name>/` with a README stating the folder is not MIT, fan art, not for shipping. Third-party
  reference photos are committed only when the user asks for them explicitly (generation 3 onward: the user asked to
  commit everything, photos and generated files included, in `src/`). Original characters may be committed if asked.
- A chibi of the user or of any real private person: do not commit the photo, the generated images or the model
  to git unless the user asks. Showing them in the user's artifacts and gallery is allowed, no question needed (owner,
  2026-12-23).
- Deliverables: renders, `comparison.png`, `chibi.glb` (colours), `chibi.stl` (printing), `chibi.blend`, the build
  script. Send them to the user; the scratchpad is not durable.

## 1. Setup

bpy 5.x in a venv outside the repo (see `blender-3d-models` § 1):
`uv venv -p 3.13 ~/.venvs/bpy && uv pip install -p ~/.venvs/bpy/bin/python bpy pillow "rembg[cpu]"` (~410 MB + the
rembg model, 179 MB from GitHub on first use; rembg is MIT and cuts the figure out of a reference photo for `score.py`).
`import bpy` **before** `import bmesh`. Copy `template_chibi.py` to `<scratch>/chibi/build.py`, run
`~/.venvs/bpy/bin/python build.py --out r1 --views front,face --samples 16 --res 400` (seconds per view).
Final: `--samples 96 --res 800 --export` (3–6 min for six views: run it in the background).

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
   huggingface-hub imageio xatlas scikit-image`; torchmcubes from git with `--no-build-isolation` after installing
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

**Default path since 2026-12-15 (owner's choice): Hunyuan3D-2mv + `pipeline/modules/paint_views.py`.** The full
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

## 2e. Anatomical modeller (`ai/morpho/`, task 2.41): shape first, the photo only for pigment. **Default from now on**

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

