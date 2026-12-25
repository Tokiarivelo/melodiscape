---
id: gen14-sakamanga
name: Sakamanga, the elf in the cat onesie
date: 2026-12-25
kind: third-party look, not MIT
input: one advertisement picture (its left figure, 400 x 470 pixels), not kept
module: cast/gen14.py
moves: 12
outline: 0.902
triposr: 0.861/17.9
colour: 16.5
start_from_it_when: anime eyes, very long side tails, elf ears, fur, a onesie, arms drawn straight out, or cat powers
---

## Asked
"Create these two characters", then "propose a power for the other one": the moon of the cats was proposed and made.

## Do it again
The whole way is in `RECIPE.md`. `$PY` is `~/.venvs/bpy/bin/python`, from `ai/`: `-m morpho.parallel gen14 OUT.blend --split "head,eye,lash,crease,brow,mouth,hair,hat!hair_tail|hair_tail|"`. Compare with `--wide` (arms as drawn) and
`morpho.deliver .. --el 9 --without plinth`. From `chibi-animate/`: `motion.lighten full.glb light.glb --ratio 0.022 --least 5000 --keep head=0.10,top_cloth=0.09,eye_l=0.3,eye_r=0.3`, `motion.build sakamanga`.

## What worked
- Eyes, lash, mouth read one by one on the head enlarged three times, under a grid at seven times.
- Tails as 40 wavy locks each, their own part and their own process (hair was half of the build time).
- Fur: noise on the field plus a soft colour from white to blue by height.
- Moves from one idea (cat, wool, moon, winter): the proposal was accepted as it was.

## What failed, and what fixed it
- Upper lid over the iris: join only the skin's field with neck and ear, never the lids.
- Fringe in front of the face like a visor: lay the locks on the dome, blend by height.
- Beads on long locks: points along a lock by its length (`lock_field`).
- Tails that left the pom-poms when she is struck: `Clip.track`, from the head's real place.
- One onesie, no top or bottom for the wardrobe: `CUT`.
- The base, absent from the picture, cost 0.07 of outline: `--without plinth`.
- Paw prints and ice came before the paw: draw them after it lifts.

## Numbers to reuse
- Four paws at y -0.09; light file 19.6 MB; the crescent sweeps 240 degrees; mid-tone colours (near white burns out).

## Left
- Arms hang in the still pose, the picture has them out. Profile and back are guesses. No print file.
