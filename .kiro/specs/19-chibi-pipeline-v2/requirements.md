# Requirements — 19 chibi pipeline v2

The `chibi-figure` skill turns reference images into a chibi figurine (GLB for rendering, STL for printing). Eight
generations with TripoSR (one view, 256³ grid) plus 58 correction options plateaued: the nape, collar line, curls,
ears, legs and face likeness are still wrong. Audit and engine comparison: decision 009. Owner decisions (2026-12-15):
both outputs (print and render), start with local means only (a Tripo key comes only if that fails), Hunyuan3D is
allowed (owner outside its excluded territories), bench characters Thor or Doom, a new reference sheet will be made.

## 1. Character identity lock

1.1 Every generation starts from a `character_identity.json` validated by a JSON Schema: proportions, face, hair,
clothing, accessories, colours, reference views with their azimuths, parts and their lock state.
1.2 A field is filled only from a measurement or a named reference view; otherwise it stays `null`.
1.3 The identity file is read by every later stage (reconstruction, Blender modules, QA); none of them invents values.

## 2. Reconstruction engines

2.1 Engines are adapters behind one interface (`images by view → raw mesh + metadata`): TripoSR (baseline),
Hunyuan3D-2mv, TRELLIS multi-image, Tripo multiview API.
2.2 An engine is chosen only after a bench: same identity, same references, same QA, results side by side.
2.3 The head can be generated alone from head panels and joined to the body under the collar.
2.4 Each engine's licence, hardware needs, cost and limits are recorded (decision 009).

## 3. Modular Blender corrections

3.1 Curls, ears, eyes, clothing, shoes, materials and assembly are independent modules.
3.2 Each module acts only inside its region mask; a test proves it moves no vertex outside it.
3.3 A locked part is never changed without the owner's approval.

## 4. Quality assurance

4.1 Every model is rendered from 8 views (front, back, left and right profiles, left and right 3/4, top, face
close-up) and from every reference view at its fitted camera.
4.2 Automatic metrics (silhouette IoU, width per band, colour ΔE) are stored per view in `qa.json`, with before and
after renders of every correction.
4.3 A change that improves one view but degrades another beyond tolerance is flagged as a regression.
4.4 Every run is appended to a history; automatic metrics and human verdicts are stored apart.
4.5 Personal likeness data (photos, sheets, models of real people) never enter the repository; the versioned
regression set uses licensed references already committed at the owner's request and original characters.
4.6 Before any 3D, the sheet's drawings are measured on one ruler, their contradictions (over 2 % of the head height) printed, and every
panel redrawn on one weighted middle; the model is compared with the redrawn panels only (owner, 2026-12-24).
4.7 A figure modelled from a sheet is measured on every view of the sheet, at computed cameras where the camera is known, on material
classes (skin, dark, pale) and not on its silhouette alone.

## 5. Documentation

5.1 The skill (`SKILL.md` § 2 for the default path, `LEGACY.md` § 2c for the engines) describes architecture, setup, engines, costs, limits, the generation
and the validation procedure, updated in the same commit as each change.
