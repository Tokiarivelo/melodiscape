---
name: chibi-figure
description: Generate a chibi 3D figure (big head, small chunky body, base) from reference images with headless Blender (bpy 5) — proportions, head and mask built from faceted armour plates, hoods and capes with sculpted folds, props and plinth, studio renders from every reference angle, side-by-side comparison loop until it matches, GLB / STL / .blend export — and keep the generation log up to date so every new chibi starts from what was learned. Use whenever the user asks for a chibi, a figurine, a 3D printable mini or a stylised character model from photos. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi figures from reference images

Files in this folder: `chibi_kit.py` (toolkit), `template_chibi.py` (starter figure, runs as is), `compare.py`
(reference vs render sheet). Related: `blender-3d-models` (bpy setup, modelling philosophy), `motion-design` (turntables).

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
`uv venv -p 3.13 ~/.venvs/bpy && uv pip install -p ~/.venvs/bpy/bin/python bpy pillow` (~410 MB, a few minutes).
`import bpy` **before** `import bmesh`. Copy `template_chibi.py` to `<scratch>/chibi/build.py`, run
`~/.venvs/bpy/bin/python build.py --out r1 --views front,face --samples 16 --res 400` (seconds per view).
Final: `--samples 96 --res 800 --export` (3–6 min for six views: run it in the background).

## 2. Workflow (never skip the loop)

1. **Read the references**: list every view given (front, 3/4, back, 3/4 back, detail photos such as a mask or a
   prop). Write the parts list (head, face details, clothing, armour, hands, legs, props, base) with colours and
   materials. Measure proportions in pixels on the front view and convert to units (§ 3).
2. **Block out** the whole figure fast (one render front). Fix proportions first: head size, body width, limb
   thickness, base size. Nothing else matters until the silhouette matches.
3. **One part at a time**, each with a close-up render compared to a crop of the reference
   (`compare.py ref.jpg@x0,y0,x1,y1:render.png@...`): head/face → hood/hair → clothing folds → armour/limbs → props/base.
   For each part write down the 3–5 visible differences, fix them, render again. Stop a part only when the remaining
   differences need hand sculpting.
4. **Every angle**: render front, fl, back, bl, br (camera presets in `chibi_kit.VIEWS`; match the reference angles) and
   build the sheet. Back views catch cape length, hood shape and silhouette errors the front hides.
5. **Sculpt pass** (§ 4b), once the shapes match: cloth drape, fuse into one volume, rolled edges, joint folds.
   Compare close-ups before/after (`compare.py old.png@box:new.png@box`): it must soften joins, not details.
6. **Final** render + export (add the `legs` close-up view), sheet, send files, then update § 7 of this skill.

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
- Camera `ref`: match the product shot (here (2.2, -7.2, 3.1), ~17° to the figure's left, slightly from above).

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
- Raised leg on a prop: thigh forward so the knee sits in front of the hem, shin almost vertical, boot may overhang.

## 6. Quality checklist (every angle, before saying done)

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
- Final: 8 views at 720 px / 48 samples. Files: `references/gen2-captain/` if the user asks to keep it.

