---
id: gen15-landy
name: Landy, the painter of dragons
date: 2026-12-25
kind: third-party look (the bust), the rest original; not MIT
input: one advertisement picture showing a bust only, not kept
module: cast/gen15.py
moves: 12
outline: 0.867
triposr: 0.903/19.4
colour: 18.7
start_from_it_when: a bust only, a long skirt, wide sleeves, a sword, a straight bob, or dragons and brush strokes
---

## Asked
"Create these two characters, and for the power of one, dragons combined with the breaths of" a known series; then "improve the dragon, download pictures, very close to the dragons of Japanese anime". Breaths and dragons are our own forms.

## Do it again
The whole way is in `RECIPE.md`. Drawing: `references/gen15-landy/src/sketch.py`, `ai/refine.py` with `jobs.json`, `assemble.py`, `jobs2.json`, `face.py`. Model, from `ai/`: `$PY -m morpho.parallel gen15 OUT.blend --split "head,eye,lash,crease,brow,mouth,hair,hat|"`.
From `chibi-animate/`: `motion.lighten full.glb light.glb --ratio 0.04 --least 3600 --keep head=0.12,eye_l=0.3,eye_r=0.3`, `motion.build landy`. Dragons: `motion/dragon.py` (skill `chibi-animate` § 5h).

Place (`chibi-decor/sets.py`): landy: a terrace among peaks in the mist.

## What worked
- The missing body drawn first, on the scouts' body, before any modelling.
- Photographs of temple dragons (Open Images, `ai/photos.py`): brow, whiskers, belly plates.
- Anime look: two tones, black line, slit eye, blades of mane. The look is in the shader, not in the mesh.

## What failed, and what fixed it
- First dragon "a drum with feathers": jaws lofted row by row, brow and nose apart.
- Everything black: a backtick in a shader comment broke the bundle and the old one was used. `look.cjs bundle` now stops.
- The black line covered all: inked meshes must write depth and draw front faces only.
- The end of the neck hid the snout: cut the body hard at the window's end.
- Scales as small "v" marks: the front row is drawn first.
- Three dragons in one heap: one height each.
- Black silk as lacquer mirrored the studio: cotton. Painted threads in the hair: real thin locks.
- The wide sleeves stuck to the trunk by their inner half: a sleeve that is its own part takes `~arm_r` / `~arm_l`, never `~arms` (chibi-animate § 5k).

## Numbers to reuse
- 116 000 points of dragons, 31.6 MB; one head 11 800 points, shared; body radius 0.17 of the head.
- Under `--fine 0.6` earrings and borders vanish.

## Left
- The sword hangs straighter than drawn. Skirt, shoes, profile and back are guesses. Heaviest figure of all. No print file.
- The skirt was a ball of rags in every somersault: the hips spun without the feet and the legs crossed. A skirt now has its own joints behind and in front of the legs (chibi-animate § 5l).
- Fight version (`chibi-animate` § 5m, 2027-01-02): `--picture 1408 --normals 704 --triangles 18000 --effects 20900 --store 158000 --face 2.2`, 3.86 MB, 39,238 triangles at the worst moment, outlines the same at 98.6 / 97.8 / 96.5 %. Each dragon is whole in its power, simpler in the ultimate where three fly. Open to the duel alone by the owner's word (spec 20, rule 4.1).
