# Chibi reference rebuild

Use this skill when a private collectible study does not match supplied front, rear or three-quarter references and must
be rebuilt rather than patched. It complements `blender-3d-models` and `forge-figurine`; load all three. The output may be
an original product figurine or a private study, but the two paths have different rights and storage rules.

## 0. Rights and storage gate

Decide the path before modelling:

| Path | Allowed input | Output location | May ship? |
|---|---|---|---|
| Original product character | Style, anatomy and finish references only; no likeness, costume, emblem or name | normal model pipeline | yes |
| Private study of a supplied character | User-supplied images, used only for the requested comparison | `docs/reference/` or another git-ignored directory | no |

A private study never enters `apps/web/public`, Docker, README screenshots, demos, templates, baked forge assets or a
public URL. Its local viewer must return 404 outside development and use a fixed allow-list or strict filename validation.
Do not put the character name, reference images, model or exact measurements in tracked docs. The reusable skill stays
generic. Record study-specific details in a git-ignored `BUILD_NOTES.md` beside the model.

## 1. Intake: make a view contract

Before opening Blender, list every supplied view and what it proves:

- **Front:** head/body ratio, shoulder width, eye and mask shape, hand pose, tunic hem, foot spacing.
- **Rear:** hood volume, crown fold, cape width and folds, nape attachment, base pipework.
- **Three-quarter:** depth, overlap order, nose projection, pauldron volume, cape side wrap.
- **Side:** face projection, back-of-head depth, stance and centre of gravity.

If a required view is absent, name the unknown. Never invent a detail and later call it matched. If images exist only in
chat, visual comparison is possible but pixel overlays are not; ask for files when exact silhouette scoring matters.
When the harness saves chat attachments to disk, copy them at once into the git-ignored study folder (`refs/`) and
measure from the largest one; thumbnails only confirm the rear and three-quarter silhouettes.

## 2. Measure in normalized units

Set the figure without its base to height `1.0`. Record these values in the private build note:

| Measurement | How to read it |
|---|---|
| head + hood height | top of hood to chin / figure height |
| head + hood width | widest hood / figure height |
| shoulder width | pauldron edge to edge / figure height |
| torso and tunic length | collar to hem / figure height |
| knee and crotch heights | from sole / figure height |
| cape width and hem | widest span and height from sole |
| base diameter and height | relative to figure height |
| eye slot | width, height, gap and tilt / mask width |

For a chibi collectible, use the reference rather than a generic preset. Typical ranges are 2.8–4.0 heads tall, head and
hood 40–50% of figure height, hands 8–12%, feet 12–18%. These are checks, not targets.

## 3. Rebuild threshold

Rebuild instead of patching when two or more of these fail:

- outer silhouette differs in the front or rear view;
- head/body ratio is wrong by more than 5%;
- hood or hair is made from a sphere or torus but the reference is draped cloth;
- the true profile (`flank`) shows slabs: hood, tunic or cape thinner than about a third of their width;
- rings render as upright hoops (check the torus axis: `Builder.torus` takes X, Y or Z; before 2026-12-11 `Z` gave a vertical ring);
- face expression comes from protruding eye balls instead of the reference's inset slots;
- cape consists of detached tubes or panels instead of one cloth mass;
- limb pose or hand gesture differs;
- base footprint changes the apparent proportions.

Keep only helpers, palette and export plumbing. Replace the geometry in silhouette-first order.

## 4. Build order

1. **Base bounds:** establish the floor and footprint, but postpone small panels and pipes.
2. **Feet and legs:** match stance and centre of gravity in the front view.
3. **Torso and tunic:** use a loft or curved cloth sheet; never a flat rectangle when the reference has folds.
4. **Arms and hands:** match gesture before armour detail. Orient fingers in the image plane so they remain readable.
5. **Rear hood mass:** build the side/rear volume from a loft with enough vertical stations.
6. **Cape:** one connected thick sheet, pinned at the shoulders, with folds read from the rear view.
7. **Hood opening:** build a padded annular cloth strip around the face, rooted into the rear hood.
8. **Face or mask:** one base surface, then shallow overlapping panels, recesses and details.
9. **Belts, clasps and rivets:** detail only after all four silhouettes pass.
10. **Base detail:** keep pipes and panels inside the base bounds so they do not shrink object-fit framing.

Use `Builder`, `vloft`, `limb`, `hand`, `ell`, `chain` and polygon panels. A custom grid is preferred for hood rims,
capes and tunics because a torus reads as rubber tubing and separate chains read as detached folds.

## 5. Hood and cape geometry

### Hood

- Build a rear shell from 6–9 loft stations. Add stations at the nape, cheek bulge, crown shoulder and tip.
- Build the face opening as an annular strip with separate outer edge, padded crown and inner edge.
- Root both edges into the rear shell by at least 20% of the cloth thickness.
- A crown turnover or point is its own rooted fold, not a floating horn.
- Check the rear silhouette before adding the face; a correct front rim can hide a wrong spherical back.

- Build the hood as one thick polar shell around the face axis (two layers sewn, rolled lip at the rim), `u` closed all
  the way round. An open bottom slot runs to the back pole and lets the viewer see inside from behind; instead tuck the
  lower front rim back into the collar (push it toward +Y in the front hemisphere only, `cos(a) > 0`).
- Let the opening's top reach the mask dome: the reference hood is thin at the crown, the mask fills the opening.
- Rear creases must fade before the back pole, otherwise they converge into a pumpkin pattern.

### Cape

- Use one grid across width and height, with front and back layers and closed sides and hem.
- Read the fold count from the rear image. Use broad low-frequency displacement, not one tube per fold.
- Pin the top under a yoke; widen gradually; vary the hem from the reference.
- Curve side edges toward the arms only enough to wrap the body. A large wrap term creates triangular fins in 3/4 view.
- If the model will animate, add `_SWAY` only after the static silhouette matches.

### Folds and wrinkles (hood, chaperon, cape, tunic)

Folds are geometry, not paint: displace the cloth sheet along its radial direction with a profile of broad rounded
ridges and narrow valleys, `fold(t) = 2·(0.5 + 0.5·cos t)^0.6 − 1`, never a plain sine (it reads as corrugated tubes).
Starting values for a 1.2-unit chibi (tune from the rear view, one layer at a time):

| Cloth | Term | Amplitude | Frequency |
|---|---|---|---|
| Hood shell | creases from the crown toward the opening, front half only | 0.007 | 7 around the face axis |
| Hood, cheek | bunching beside the face | 0.010 | 4 |
| Chaperon (hood drape on the shoulders) | deep vertical folds, lower half only | 0.022 | 9 |
| Hood lip | soft ripple of the rolled edge | 0.004 | 7 |
| Cape | main back folds, deeper toward the hem | 0.040 | 9 across the back |
| Cape | diagonal drag from the shoulders, peaks mid-height | 0.016 | 7, phase shifts with height |
| Cape | fine secondary folds; hem follows the main folds | 0.006 / 0.010 | 17 |
| Tunic skirt | pleats gathered under the belt | 7.5 % of radius | 9 |
| Tunic skirt | pull over a raised knee | 3 % of radius | 5, diagonal |
| Tunic chest | seeded loft noise | 0.006 | — |

Give each sheet at least 12 vertices per fold wavelength (hood 128 × 34, cape 112 × 36, skirt 108 × 16). Check that
the outer silhouette stays smooth: small creases belong inside the outline, only the chaperon and cape hem may undulate.

## 6. Face or mask matching

Measure the face before modelling it, in face fractions: `u = x / mask half-width`, `v` from the dome top (0) to the
chin (1). Record the mask height/width ratio and the mask/hood width ratio, then the `(u, v)` of the eye corners, iris,
brow ends, nose bridge and tip, mouth, chin corners and the jaw width at `v = 0.8` and `0.95`. Author every plate in
`(u, v)` and convert once; never scale an old layout with a global factor. Give each head station its own depth centre
so the forehead, eyes and chin stay on one face plane, and project every plate onto that surface. The brow overhangs
the outer eye but must not cover the inner corner; chibi eyes sit near `v = 0.5`.

Proportions alone are not enough: compare a **head close-up** (camera on the face, long lens, about 700 px, crop of the
reference mask at the same size) and list every feature with its shape, not only its position:

| Feature | Read from the reference | Typical mistake |
|---|---|---|
| Forehead | crown cap seam (arc), rivet row under it, soft broad bulge | narrow ridge plate that extends the nose up |
| Brows | thick rounded pillows, arched top edge, rounded outer end | flat angled slabs, too thin |
| Eyes | sunken frame, dark groove, large white, big iris toward the nose, two catch-lights | small slit, iris too small |
| Nose | trapezoid, narrow at the brow V, broad bevelled tip | thin wedge |
| Cheeks | dark crescent hollow around a rounded inner plate, rivet row under the eyes | square hole touching the mouth |
| Mouth | lip band with rivets, plates pointing down at the corners, narrow dark grille | wide dark opening read as teeth |
| Chin | separate protruding plate, narrower than the jaw | merged into the jaw |

When the owner supplies a full-size object (a real helmet, prop or costume) as a second reference, it defines the
**structure**; the chibi reference defines the **proportions and stylisation**. Read the structure as a plate map:
which plates are separate, where the seams run and which seams carry rivet lines. An armoured face mask usually reads
like a skull from the front: crown cap with a seam (often dipping to a point mid-forehead), brow ledge, eye openings,
nose wedge, cheekbone plates, **separate jaw (mandible) plates** running down from the cheekbones and curving in to the
chin with a dark gap between cheek and jaw, a framed mouth whose corners step outward onto the jaw, and a long central
chin plate. The lower face must taper from the cheekbones to the chin; a square lower face loses the skull read. Build
seams as narrow dark strips (one convex quad per segment) and rivets as evenly spaced lines along each seam. Keep jaw
plates inside `|u| ≤ 0.90`; the hood usually hides their outer edge, so judge them in the three-quarter view too.

Raised plates need volume: give each plate concentric rings toward its centre and a rounded `bulge` profile
(`bulge · sqrt(1 − s²)`, `s` = ring scale). A flat offset plate looks cut from sheet metal. Keep recessed (dark) plates at
least 0.003 above the base surface or they z-fight and render as hatching. Keep plates inside `|u| ≤ 0.92` where the
mask turns away, or their edges show as hard vertical walls.

Work from large to small:

1. face opening and mask outline;
2. eye-slot quadrilaterals and their tilt;
3. brow line and inner-corner height;
4. nose length and projection in 3/4;
5. cheek, jaw and chin silhouette;
6. mouth opening or lips;
7. iris, pupil, catch-light, rivets and vents.

Eyes that must look inset use shallow polygon plates backed by a dark recess. Keep iris geometry flush with the eye plate.
Do not use large ellipsoids for narrow eye slots. Panel backs overlap the base mask; rivets overlap their panel by at least
0.002 model units. Judge the expression at 60 px and in a head close-up.

## 7. Hands and armour

- A hanging fist and an open hand need different local axes; do not reuse one pose with a rotation guess.
- For a palm facing the camera, put finger spread in the image plane. If fingers point toward the camera, they collapse
  into one blob in the front render.
- Layer order is joint core → ring → forearm plate → wrist ring → hand.
- Chibi hands are large enough to read, usually 1.7–2.2 times the realistic helper scale.
- Keep dark joint material narrow. Wide dark cylinders make the arm look missing.
- Use broad pauldrons, rounded knees, tapered greaves and long-front sabatons when the reference shows toy armour.

## 8. Iteration loop

Every pass has one question. Do not mix silhouette, surface and viewer changes in one pass.

1. Build the private GLB.
2. Render `front,3q,side,rear3q` at 760 px.
3. Inspect every image. Write `pass N: mismatch → geometry change` in private `BUILD_NOTES.md`.
4. Fix the largest mismatch only, then repeat.
5. After two visual fix rounds, run attachment and app checks.

Commands:

```bash
~/.venvs/bpy/bin/python <private-build-script>
~/.venvs/bpy/bin/python scripts/blender/preview_models.py <model-dir> /tmp/chibi-rN \
  --views front,3q,side,rear3q --size 760
~/.venvs/bpy/bin/python scripts/blender/check_figurine.py <model.glb>
```

If reference image files are available, crop them to the same square frame and compare side by side. An alpha overlay is
useful only after camera yaw, pitch, focal length and object scale match; otherwise the overlay measures camera error.

## 8b. Sculpt pass (when the primitive blockout plateaus)

A blockout of primitives stops improving once the layout matches: plates stay crisp, folds stay regular and a vertex
colour cannot show metal. Keep the blockout as the proportion source and add a separate sculpt script over it:

1. Build the blockout at full density with no baked occlusion. Split loose parts and classify each by colour and place
   (cloth, mask, armour, gold, leather, base, eyes, rivets).
2. Voxel-remesh the big masses one material at a time (mask ≈ 0.002, armour ≈ 0.0035, cloth ≈ 0.0045 of figure height).
   Keep small parts (rivets, eyes, gold) as they are. Plates and pieces fuse into one skin per material.
3. Taubin smoothing (λ 0.5, μ -0.53) does not shrink. Use 30 weighted iterations to erase thin procedural ripples on
   cloth, and protect the face opening (weight 0.15).
4. Brushes are vertex maths, never Sculpt Mode, which crashes headless. Each one projects a path onto the surface with
   BVH ray casts, then displaces vertices along their normal with a `(1-(d/r)²)²` falloff:
   - **crease** (negative depth plus a pinch toward the path): seams, eye frames, fold valleys;
   - **inflate**: brows, cheekbones, fold ridges;
   - **grab** (offset with falloff): hood point, silhouette fixes.

   Only vertices facing the stroke move, so a thin sheet is not pulled through itself.
5. Cape folds from a rear view are few, broad and uneven: 4–5 valleys (radius ≈ 0.045, depth ≈ 0.03) with ridges
   between them, deeper toward the hem. Many narrow strokes read as scratches.
6. Colour after remesh comes from the nearest blockout face. On thin cloth that face may be the darker inner side, which
   shows as streaks: paint cloth one colour, then add a curvature cavity.
7. Give every group a PBR material:

   | Material | Metallic | Roughness |
   |---|---|---|
   | satin metal | 1.0 | 0.46 |
   | matte cloth | 0 | 0.82 |
   | gold | 1.0 | 0.26 |
   | leather | 0 | 0.55 |
   | glossy eyes | 0 | 0.14 |

   Darken metal base colours (×0.8): with an environment light, a bright metal reads as chrome. The viewer needs an
   environment map (`RoomEnvironment` + PMREM) or metal renders black.
8. Judge in Cycles with a studio HDRI and a dark camera backdrop (light path `Is Camera Ray`). The workbench preview
   cannot show metal.
9. The attachment check reports fused islands as floating even when they touch. Measure the nearest distance per island
   (BVH `find_nearest`) before trusting it.

The result is heavy (≈ 270 k triangles, ≈ 6 MB). For any web use, bake normals from the sculpt onto a lighter mesh.

## 9. Local viewer check

- Use the development-only reference route, never a public asset URL.
- Frame from the complete bounding box after removing accidental outlier geometry.
- Check desktop `1280×800` and mobile `390×844`; no overflow and the figure remains large enough to judge.
- Rotate to the supplied rear angle and compare the hood, cape and base, not only the front default.
- Navigate away and back five times; no WebGL context warning.
- Dispose controls, geometry, materials, renderer, observers and listeners.

Typical capture:

```bash
MW_ANGLE=vulkan node apps/web/scripts/forge-shot.mjs \
  'http://localhost:3001/forge/reference' /tmp/chibi-app.png 3000
```

## 10. Quality gates

A rebuild is complete only when:

- [ ] front and rear outer silhouettes match the supplied views by eye;
- [ ] head/body, shoulder, hand, foot, cape and base ratios are written in private notes;
- [ ] mask height/width and mask/hood ratios are within 5 % of the reference;
- [ ] eye tilt and expression match at thumbnail size;
- [ ] hood, chaperon, cape and tunic folds read in the rear and three-quarter views without a lumpy outline;
- [ ] nose/mask depth works in 3/4 and side views;
- [ ] hood is joined at face, crown and nape;
- [ ] cape is one connected mass with the correct fold count and hem;
- [ ] hands show the intended gesture;
- [ ] no outlier pipe or prop changes framing;
- [ ] `check_figurine.py` says every part touches;
- [ ] triangle count and GLB size are recorded;
- [ ] local desktop and mobile views were inspected;
- [ ] TypeScript, targeted ESLint and architecture validation pass if viewer code changed;
- [ ] private files remain ignored by Git.

Report what still differs. Procedural matching is not a scan and should not be described as exact when the silhouette or
surface finish remains visibly different.

## 11. Files and documentation

- Private: reference images, exact measurements, generator, GLB, previews and `BUILD_NOTES.md`.
- Tracked: this generic skill, `.kiro/steering/rules.md` registry row and a dated `KIRO_USAGE.md` entry.
- Product figurine work still updates spec 18 design/tasks and follows `forge-figurine`.
- Never copy a private study into the original forge cast. Rebuild an original design from the learned modelling
  technique, not from the protected identity or costume.
