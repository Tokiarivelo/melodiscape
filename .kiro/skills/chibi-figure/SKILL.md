---
name: chibi-figure
description: Generate a chibi 3D figure (big head, small chunky body, base) from reference images with headless Blender (bpy 5) — proportions, head and mask built from faceted armour plates, hoods and capes with sculpted folds, props and plinth, studio renders from every reference angle, scored refinement loop (camera fitted to each reference, silhouette IoU, width per band, colour per cell) until it matches, sculpted-resin or smooth-vinyl style, one fused volume, GLB / STL / .blend export — and keep the generation log up to date so every new chibi starts from what was learned. Use whenever the user asks for a chibi, a figurine, a 3D printable mini or a stylised character model from photos. Invoke automatically when this applies, without being asked, whatever the agent.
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
  to `references/gen<N>-<name>/` with a README stating the folder is not MIT, fan art, not for shipping. Never commit
  third-party reference photos themselves. Original characters may be committed if asked.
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

