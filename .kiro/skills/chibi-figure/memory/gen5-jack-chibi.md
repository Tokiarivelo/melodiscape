---
id: gen5-jack-chibi
name: Jack, the owner
date: 2026-12-25
kind: the owner's likeness, committed at their request
input: a sheet: figure, face, profile, back, 3/4
module: cast/gen5.py
moves: 12
outline: 0.932
triposr: 0.899/16.9
colour: 14.1
start_from_it_when: a complete sheet, an adult face, a beard, short curls, or crossed arms that must open
---

## Asked
"Exactly the image, on every angle"; then no bump on the cheek, no flat nose; then open arms, an entrance and powers.

## Do it again
`$PY` is `~/.venvs/bpy/bin/python`, from `ai/`. `references/gen5-jack-chibi/run-morpho.sh OUT_DIR` (sheet to export). Open arms: `-m morpho.cast.gen5 SHEET OUT.blend --pose open`. Moves: `cast/jack.py`. Score of v4 on its five views: 0.955.

Place (`chibi-decor/sets.py`): jack: a roof above the clouds, a great clock.

## What worked
- Panels redrawn on one middle before any 3D (`morpho.panels`).
- The true angle of each panel, then straight views laid on TripoSR's head (`morpho.rectify`).
- The pose fitted, not typed: eyes 13.7 pixels off by eye, 0.5 fitted.
- To open the arms only arms, shirt and hands were drawn again; the head stayed.

## What failed, and what fixed it
- The selfie itself given to an engine: a real head, no chibi. Ask for a stylised sheet first.
- Black curls like grey glass: roughness 0.8, specular 0.15.
- A child's tables on an adult: bat ears, sunken lips. Each character has its own `LINE`, `LID`, `EYE`, `HAIRLINE`.
- Row by row fit made a bump on the cheek: head from its own outlines (`oval.py`), clay from every angle.
- All of TripoSR's relief borrowed: rough cheeks. Keep brow and sockets only.

## Numbers to reuse
- The "profile" is drawn at 66 degrees, the 3/4 at 27. Chin at 0.68 to 0.82 of the head's height depending on the panel.

## Left
- Curls tighter than drawn; ears a compromise between two panels; brows and beard not in the print file.
- Fight version (`chibi-animate` § 5m, 2027-01-02): `--picture 1792 --normals 896 --effects 17400 --store 125000 --face 1.3`, 3.95 MB, 39,510 triangles at the worst moment, outlines the same at 99.0 / 98.5 / 97.7 %. Curls are one skin, the goatee is drawn on the chin, the brows keep their colours on their points. Open to the duel alone by the owner's word (spec 20, rule 4.1).
