# Generation 3: winged-helmet hammer hero (Thor), AI generator path

**Not MIT.** Thor is a licensed character (Marvel). This folder is kept only as an internal reference for the
`chibi-figure` skill, at the user's request; the models, textures and renders are not covered by the repository
licence and must not be redistributed. The third-party reference photo is not committed (the sheet and comparisons
are cropped to our own renders).

## Pipeline (the user's method: generate with an image-to-3D model, inspect and correct in Blender)

`run.sh <photo>` replays it with the generic scripts in `../../ai/`.

| Step | What ran | Result |
|---|---|---|
| 1. Photo | rembg cut-out (the JPEG had a fake checkerboard baked in) | clean alpha |
| 2. Character sheet | `character.yaml`, written before generating | features to preserve |
| 3. Multi-view sheet | skipped: no image generator here | back and sides invented by the generator |
| 4. Generate | TripoSR (MIT), CPU, `--res 256`, 35 s | `raw/raw.glb`: 62 k verts, 125 k faces, 2 parts, 388 open edges |
| 5. Inspect | `inspect_mesh.py`: auto upright (0.947 vs flipped 0.722), reference azimuth 90° | IoU 0.937 |
| 6. Correct | repair, photo projection on 30 % of vertices, 4 Laplacian passes, rubber finish, 2048 bake | `model/` |
| 7. Verify | `stl_check.py` | 0 non-manifold, 0 boundary, 71.9 × 94.1 × 120 mm |

## Finish: glossy (pass 1) vs rubber (pass 2)

User feedback on pass 1: "it looks like glass, it must be soft like rubber, like the original image".

| Pass | Material | Mesh | IoU | Mean ΔE vs photo |
|---|---|---|---|---|
| 1 glossy (`renders/glossy/`) | roughness 0.42, coat 0.25 | raw generator ripples | 0.938 | 20.1 |
| 2 rubber (`model/`, `renders/`) | roughness 0.6, specular 0.35, no coat, no sheen | 4 volume-preserving Laplacian passes | 0.938 | 16.8 |

Glass came from three things together: low roughness, a clear coat, and the generator's fine surface ripples, each
catching a sharp highlight. A first rubber try with sheen 0.25 and subsurface 0.12 rendered milky: glTF does not
carry subsurface, and `KHR_materials_sheen` is re-imported as Sheen Weight 1.0 with a white tint. Keep exported
materials to base colour, roughness and specular.

## Files

- `model/thor.glb` (textured), `model/thor_120mm.stl.zip` (printable, closed), `model/thor.blend`,
  `model/thor_baked.png`, `model/correction.json`.
- `raw/raw.glb`: untouched generator output.
- `reports/`: inspection reports (raw, glossy, rubber), both corrections, the method report given to the user (French).
- `renders/`: ref/front/fl/side/back/bl, `sheet.png`, `glossy_vs_rubber.png`, `face_glossy_vs_rubber.png`.

## Limits

Soft geometry (eyes, smile and hair locks are shallow), invented back, projected texture only as sharp as the photo,
no slicer test. Next fixes: sculpt on the mesh (eyes, smile, hair), not rebuild it.
