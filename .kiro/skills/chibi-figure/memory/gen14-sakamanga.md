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
start_from_it_when: animals that run, a figure on four paws, anime eyes, very long side tails, elf ears, fur, a onesie, arms drawn straight out, or cat powers
---

## Asked
"Create these two characters", then "propose a power for the other one": the moon of the cats was proposed and made.

Asked again: "the picture of the cats and of the great cat is not very good, download pictures of cats in anime, and their movements too, and the entrance that chases the ball is not very realistic" (task 2.66).

## Do it again
The whole way is in `RECIPE.md`. `$PY` is `~/.venvs/bpy/bin/python`, from `ai/`: `-m morpho.parallel gen14 OUT.blend --split "head,eye,lash,crease,brow,mouth,hair,hat!hair_tail|hair_tail|"`. Compare with `--wide` (arms as drawn) and
`morpho.deliver .. --el 9 --without plinth`. From `chibi-animate/`: `motion.lighten full.glb light.glb --ratio 0.022 --least 5000 --keep head=0.10,top_cloth=0.09,eye_l=0.3,eye_r=0.3`, `motion.build sakamanga`.

Place (`chibi-decor/sets.py`): sakamanga: roofs under a large moon.

## What worked
- Eyes, lash, mouth read one by one on the head enlarged three times, under a grid at seven times.
- Tails as 40 wavy locks each, their own part and their own process (hair was half of the build time).
- Fur: noise on the field plus a soft colour from white to blue by height.
- Moves from one idea (cat, wool, moon, winter): the proposal was accepted as it was.

- Cats, second version: one skin melted round 41 bones (`feline.py`), nine of them one mesh, a real gallop (fore, fore, hind, hind, then nothing on the ground), a claw, a kick off. The great one drops out of the moon, sits, breathes in, roars.
- The chase, second version: every paw has a place on the floor (`prowl.py`); the ball bounces lower and lower, then turns by what it rolls, and lies on its own thread. Creep, wiggle, pounce, bat, hug: what a cat does, in that order.

## What failed, and what fixed it
- First cats: one still mesh thrown through the air. No joint, no cat. A picture of an anime cat is not enough, the **order of the paws** is what the eye checks.
- Black line in every fold of a melted skin: the line stands a little behind the body (`_flow.z = -1`), it is seen round it only.
- Stripes painted on the points were jagged: strokes laid on the skin (`stroke`).
- White chest seen through the open mouth: a joint `maw` that grows a dark inside while the jaw opens.
- The great cat hidden behind her: twice as large, further back, the moon goes up behind it.
- Hands out of reach while she brakes hang in the air: shoulders low enough first (pitch 74 to 80, hips at -0.10), then the hands.
- Upper lid over the iris: join only the skin's field with neck and ear, never the lids.
- Fringe in front of the face like a visor: lay the locks on the dome, blend by height.
- Beads on long locks: points along a lock by its length (`lock_field`).
- Tails that left the pom-poms when she is struck: `Clip.track`, from the head's real place.
- One onesie, no top or bottom for the wardrobe: `CUT`.
- The base, absent from the picture, cost 0.07 of outline: `--without plinth`.
- Paw prints and ice came before the paw: draw them after it lifts.
- The onesie's side and paw pockets rose with the arms: `SEW` (chibi-animate § 5k).

## Numbers to reuse
- Four paws at y -0.09; animated file 26.0 MB (cats: 5.5); gallop of a cat: stride 1.9 body lengths, a paw down 24 % of it; hers: stride 0.86; the crescent sweeps 240 degrees; mid-tone colours (near white burns out).

## Left
- Arms hang in the still pose, the picture has them out. Profile and back are guesses. No print file.
- Fight version (`chibi-animate` § 5m, 2027-01-02): `--picture 1280 --normals 640 --effects 17400 --store 95000 --face 2.4`, 3.92 MB, 39,327 triangles at the worst moment, outlines the same at 98.7 / 97.5 / 94.2 %. The cats keep their bones; some lose a few stripes in the ultimate. Open to the duel alone by the owner's word (spec 20, rule 4.1).
