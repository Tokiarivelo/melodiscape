---
name: chibi-animate
description: Give a finished chibi a skeleton, a stage entrance, a combo, two powers, an ultimate, a hit and a victory, baked in one GLB that plays in the web viewer - joints and skin weights from the modelled parts, poses written as numbers, leg IK, swinging lantern or cape, effects as meshes with their own shader, real lamps that light the figure and the ground, lids and a mouth that move, timing learnt from fighting games and arena games (sign, blow, recovery, hit stop). Use whenever a chibi or figurine must move, fight, dance, enter a stage or have powers, or when a move looks weak, floats, slides or goes through the floor, or when lightning, water or light looks flat. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Animating a chibi

One skeleton for every chibi, one file of numbers per character, one GLB out. No keyframing by hand in Blender, no downloaded motion. Code: `motion/`; run every
command from this folder. `PY="$HOME/.venvs/bpy/bin/python -W ignore"` (only `lighten` needs Blender; the rest needs numpy, scipy, Pillow).

**Memory (owner): before a new character's moves, read `../chibi-figure/memory/README.md`, `RECIPE.md` (every command, from the picture to the arena) and the closest cards; after, write in its card what to reuse.**

## 1. Order of work

1. **Can it move?** Both hands modelled, arms free of the body, parts named (`chibi-figure`). Crossed arms or a hidden hand: model it again in an open pose first; never
   bend what is fused. **A real child's likeness gets no fight and no powers**; at most a wave or a dance, and only if the owner asks.
2. **Light copy**: `$PY -m motion.lighten FIGURE.glb light.glb --ratio 0.15` (looked at beside 0.28 at the size of a face: no difference; 16 to 23 MB animated).
3. **Read the joints** on the character's own module (`chibi-figure/ai/morpho/cast/genN.py`: sleeves, legs, trunk rows, head), in file units: x = X, y = Z + floor, z = -Y,
   divided by 1000. Write `motion/cast/WHO.py`: `SKELETON`, `PARTS`, `SPRINGS`, the moves, `clips()`. Copy `cast/ravinala.py` to start.
4. **Skin**: one rule per part, first match wins. Hard things are stiff (`=hand_r`), cloth follows trunk and limbs (`~arms`, `~legs`; sleeves against the side: `SEW`, § 5k), a neck blends (`~neck`), a cape is a
   chain (`~cape_1 cape_2 cape_3`), what is sewn on cloth follows the cloth (`on coat`, `with coat`).
5. **Hands and brows**: `HANDS` in the cast module (§ 5b); `FACE = dict(brows=...)` when they are only painted.
6. **Moves**, one at a time, each with its `foe(azimuth, distance)`: write, `$PY -m motion.build WHO light.glb out.glb --clips combo`, `$PY -m motion.play out.glb strip.png --clips combo --frames 12`, look, correct.
7. **Check**: `$PY -m motion.check WHO light.glb` (exit 1: a clip that does not come home, a sliding foot, something under the floor, no sign before a blow, no recovery).
   Then **the real viewer** (a strip shows neither glow nor lamps): `ESBUILD=.. node look/look.cjs bundle`, `node look/look.cjs moves out.glb moves.png` (35 s, every move at its blows), then `shot` for the sign, the blow and
   the end of every move, from the front, `--side quarter` and `back`, and the face close up (`--clip 0.38,0.2,0.24`). Bundle again after any change of `apps/web/src/xr/chibi-*.ts`.
   Cloth: `$PY -m motion.cloth WHO out.glb cloth.png --az 0,180` (§ 5k).
8. **Store**: `references/<gen>/animated/<name>.glb` and `moves.jpg`, a version `anim` in `scripts/chibi/build_gallery.py`, `--no-mirror --only GEN`; `/chibi` shows the buttons.
9. Tests: `$PY -m unittest discover -s tests`. An entry in `chibi-figure/LOG.md`.

## 2. The set every character has

| Clip | Kind | Seconds | What it must say |
|---|---|---|---|
| `idle` | idle, loops | 4.8 | it breathes and shifts its weight |
| `entrance` | entrance | 3.4-4 | where it comes from: fallen from the sky, out of the waves, on lightning; lands low, stands, one pose held |
| `combo` | attack | 2.4-2.7 | three blows, each different (hand, prop or foot, finisher), the last one the largest |
| `power_1` | power | 3 | goes to the opponent, or sends something |
| `power_2` | power | 3 | holds the ground: a shield, a wave, a slam |
| `ultimate` | ultimate | 5.2-5.6 | freeze, light, the whole stage changes, one last blow |
| `entrance_2`, `_3`, `_4` | entrance | 3.6-4.4 | three more ways in for everybody (`cast/common.entrances`): runs in and brakes, somersault from behind, a door of light; each ends on the character's own pose and sign (`LOOK`) |
| `hit` | hit | 1 | thrown back at once, slow to come forward |
| `down` | down | 2.6 | off the feet, on the back, up again: what the opponent does under a heavy blow |
| `victory` | victory | 3 | its own habit, never a copied one |

**Powers come from who the character is**: its props, its trade, its country. The captain has zebu horns, the ravinala's fan and baobabs; the lighthouse keeper has a beam, the tide
and what sleeps under it. Two characters never share a power with another colour. Learn the grammar of known games, never copy a named character's moves, poses, lines or effects.

## 3. Grammar of a blow

- **Sign, blow, recovery** (fighting games call them startup, active, recovery; arena games: cast point, then backswing). The sign goes the other way first: down before a jump,
  back before a fist. 0.2-0.35 s for a blow, 0.6-1 s for a power, 1-1.6 s for an ultimate. `active=[(from, to)]` says when it can hurt; at least 0.4 s to come back.
- **Speed is in the ease, not in the length**: into the sign `io`, out of it `snap` or `in`, then a hold of 0.1 s (`.key(t, "lin")` with nothing changed), then `over` to come home.
- **Hit stop**: on the blow the figure holds still for a moment, longer when stronger, and the stage shakes. The clip only says `.hit(t, power, kind)`; the player does it.
- **An ultimate stops the world first**: 0.3-0.5 s of a held pose with a star and a pillar of light, before anything moves.
- **The whole body strikes**: hips turn before the chest, the chest before the arm; the head stays on the target (turn it back against the chest). `squash` +0.05 to +0.15 in the air
  and -0.1 to -0.2 on landing, one frame of each at most.
- **Chibi limits**: a head this large hides the hands. Raise an arm outwards (`UP = (138, 88, 160, 70)`), not in front of the face; strike beside the head, not under it.
- **An effect tells where the blow is.** It grows in 0.1 s, stays 0.2 s, goes by getting thin (scale one axis to 0). It never covers the face for more than 0.1 s: pillars without a core
  (`beam(c, r, False)`) round somebody, fans behind or below the chin. Two or three colours, the character's own.

- **Light is half of a power.** Every blow lights the figure and the ground (`c.light`), and the studio goes down for it (`c.dark`, 0.4-0.9): the same effect on a grey stage looks like a sticker.
  A lamp stays at least 0.6 from the face, above and in front: at 0.3 it burns the face white. `fx` alone never lights anything.
- **Safe for everybody**: at most three strong flashes in any second (`motion.check` counts them). A storm has many small bolts and one steady lamp, not a lamp for each bolt.

## 4. Effects: `motion/fx.py` (shapes), `motion/powers.py` (whole blows)

Use `powers` first: `strike` (leader, bolt, second bolt, glow and arcs on the ground, sparks, lamp), `cling` (arcs that run over a prop), `impact`, `shock`, `split` (cracks), `dust`, `pillar`, `rise`,
`freeze`. A character adds its own: `splash` and `lit` for Ondin, `palm` for the captain.
- Every point of a shape has a `look` (soft, hot, rim, cover) and a `flow` (along, across, noise, speed), written in the GLB as `_LOOK` and `_FLOW`; `apps/web/src/xr/chibi-effects.ts` draws them. cover 0 is
  light (it adds to the picture), cover 1 is matter (water, wood, dust: lit, hides what is behind).
- `fade=[(t, 0-1)]` and `draw=[(t, tail, head)]`: a bolt comes down, a crack runs, a beam grows. Never make a thing appear by its scale alone.
- `c.wake(colour, t0, t1, joint, near, far)`: the trail of a blade, a boot, a horn, along the way it really goes (`band=` for a thing that spins in its flight). Never place an arc by eye.
- A bolt: a path broken in half again and again, forks that die, three tubes in one another: wide and dim, narrow and coloured, a white thread. It is thin; a thick one is a snake. It stays 0.3 s and
  strikes twice.
- Same colour, seed and size: same mesh, written once. New seeds cost bytes.

## 5. Faces: `motion/face.py`

Lids and an open mouth are laid on the modelled head by itself: where the eyeball is seen, the skin's colour round it, every step on the ball (morph targets `face_lid_l`, `face_lid_r`, `face_mouth`).
`acting(clip)` plays them from what the clip says: narrow eyes at the sign, a shout on the blow, shut eyes when struck or landing, a blink now and then. It needs parts named `head`, `eye_l`, `eye_r`; a mouth that
is only painted is given as `FACE = dict(mouth=(x, y, width))` in the cast module.

Brows: parts named `brow_l` / `brow_r` move by themselves; painted ones are lifted off the skin (`FACE = dict(brows={"l": (x0, y0, x1, y1), ...})`). They frown before a blow and rise when struck;
`c.look(brows=[(t, -1..1)], lids=..., mouth=...)` adds what a move needs. The face follows the line of the eyes, so a leaning head keeps straight lids.

## 5b. Hands: `motion/hands.py`

`HANDS = dict(l=hanging(elbow, wrist, 1, size, new="hand_l", rest=1))` replaces a closed lump by a modelled hand (palm, five fingers, two joints each) that prolongs its forearm; the part rule is `("hand_l", "~hand_l")`.
size: 0.00098 for a figure one unit high; `glove=True` has no nails. Channels `fingers_r` / `fingers_l`: 0 open, 1 fist, or five numbers from the thumb. Unsaid, they tighten before a blow and open on a power.
**A hand that holds something stays closed and stiff.** A cable from A to B is the rule `">A B"`.

## 5c. The opponent

`c.foe(azimuth, distance)`: where the other one stands (degrees from the front towards the left, file units: 0.7 for a fist, 1.1 for a beam). `apps/web/src/xr/chibi-duel.ts` reads it with `active` and `events`: a blow inside an
active window makes them play `hit`, from 0.8 of power (or kind `launch`) `down`; kinds `freeze`, `throw`, `catch`, `rise` hurt nobody. `c.view((t, k), ...)` takes the camera back for something large.
Look at every move against the largest and the smallest figure: a fist in the air shows at once.

## 5d. The wardrobe: everything one figure wears, on any other

`$PY -m motion.wear WHO light.glb wear.glb` writes the loose pieces of a figure (2 to 5 MB) with the measures of its body; keep it as `wear.glb` beside the animated file, `build_gallery.py` takes it from there.
1. Add the figure to `CAST` in `motion/wear.py`: slot -> (title, French title, part names). Slots: hat, hair, top, cape, gloves, bottom, shoes, prop_r, prop_l. A part in no slot is the body and stays.
2. `hold` says how a thing behaves in a hand that is not its owner's: `hand` (goes with it), `hang` (a lantern stays plumb), `upright` (a staff stays near the vertical). No `HANDS` chain: give the `grips` by hand.
3. `bald=True` when the hair was modelled for its own hat only: under another hat the figure borrows whole hair in its own colour, and its own hair is not lent.
4. `skin`: parts that are the owner's bare arms or legs; they take the wearer's skin.
`apps/web/src/xr/chibi-wardrobe.ts` does the fitting in the viewer: trunk by heights and widths of the joints, limbs along their bones, hats by the box of the crown **with the hair worn**, hair by the skull's radius in every direction.
Look at each new piece on the widest and the narrowest figure (the hammer hero, Jack), at rest, in `combo`, `down` and from the back. **Generation 8 (a real child) is never in this table.**

## 5f2. No plinth once the figure moves (owner's rule, 2026-12-26)

The plinth is for the making (sculpting, painting, print files, still versions). In every clip the viewer hides `skin_plinth` and puts the figure on the
floor: `xr/chibi-ground.ts` lets it down by what is left under its lowest foot, so a step written beside the plinth stays on the floor. Keep writing the clips on
top of the plinth (feet joints `foot_l`, `foot_r`; the part `plinth` carried by `root`). Light drawn on the floor (rings, cracks, dust) is lifted back on it
by the effect shader. A plinth with a joint of its own (Feo's `record`) shows while a move throws it. Judge with `look.cjs shot`: no disc under the feet, no
ring cut by the floor, nobody floating when lying down.

## 5g. The arena page: `arena/`

`python3 arena/build.py OUT ESBUILD` makes a page with no server: figures and clothes from `/chibi`'s files, `cast.json` (names, colours, sentences), `thumbs/`. A new figure: one entry and one
face there. No likeness of a real person in it: it is shared. `node arena/check.cjs OUT PREFIX` tests it at 390 and 1280 wide with the host's strict content policy (`--perf`: on a slow processor); then replace the files before the page. Figures, clothes and places are packed
without loss by `pack_figure.mjs` (meshopt, plain glTF; half the size, unpacked by a plain script in 0.2 s): the host refuses a page over 256 MB in all, and counts the old files with the new ones while they are replaced
(send the lightest first). Thirteen figures weigh 255.3 MiB: make room before the next (the fine detail, 95 MB in all, is what does not pack). **The host gives no 3D file to somebody who opens a public link**: its owner and invited people see the fights, a stranger sees the page without figures. Send strangers a film (`chibi-cinema`).

## 5f. Doors, and things that leave the body: `motion/doors.py`, `cast/vavahady.py`

`door(c, t0, t1, at, radius, colour, deep, turn)` opens a rim of sparks with a night behind it (radius as three numbers for a tall one: it then does not spin); `blink(c, t, a, b, ...)` shuts the figure in one and lets it out of another:
the figure shrinks to nothing (`grow=-1`) and only then changes `slide`. Give the pose it comes out with in `pose=`. A clip that goes higher than 1.4 needs `c.view`.
Things worn that must fly (ten rings): one part and one `extra` joint each, parent = the limb, then `free_NAME=(1, x, y, z, pitch, yaw, roll)`; `ringed` and `round_him` lay them on a standing or a lying circle, `turning` writes the keys of a round.
End with `settle(clip)`: it gives a worn thing the place it comes from, or it dips to the floor while its weight changes. On another body, a borrowed ring follows the forearm: the viewer goes up to the nearest joint both have.

## 5h. Dragons and breaths, anime: `motion/dragon.py`

`fly(c, paint, way, t0, t1, size, long)` swims a dragon (`way`, `coil`, `chain`); paints `water`, `fire`, `ink`, `petal`. The body is laid along its whole way, a moving window of it is seen; head, arms
and tail ride with it. `cut(c, paint, ...)` is a brush stroke that follows the blade, `breath` the air drawn in before it, `seal` the red stamp.
- What makes it anime, in order: two tones with a sharp edge, a black line, a slit eye under a hard brow, blades of mane, whiskers, inked scales, belly plates.
- `cel()` marks the points (`_look` hot 1, cover 1): the viewer then draws the whole mesh in two tones, hides what is behind, and seen from inside not at all: the line is the shape again, a little larger, turned inside out (`inked`).
  **One point that is not `cel` makes the whole mesh see-through**: glow, drops and streams are a separate effect.
- Keep it in the picture (`c.view`, coils under 1.3 high); a stroke seen edge-on vanishes: plane 28 degrees or more; dark ink needs a lighter wash.

## 5h2. Earth: `motion/earth.py`

`rock`, `column`, `causeway`, `organ`, `needle`, `needles`, `crystal`, `druse`, `shell` (half a geode), `plates`, `stones`, `giant` with `giant_arm`, `pebble`; blows `raise_` (out of the ground and back), `burst`, `crater`, `listen`.
- **Real matter, never drawing** (owner, 2026-12-30: "too much like a cartoon"): no `cel`, no ink. The viewer gives stone a lit material with shadows, grain, cracks, moss and thin beds (`xr/chibi-stone.ts`); the mesh brings worn edges and hollows (`block`, `matter`, `settle`) and crystals keep flat faces (`facets`).
- Marks: `look` = (`ROCK` 0, `GEM` 0.5, `GLOW` 1; 1; gloss; 1), `flow` = (hollow, moss, beds, -0.5 **rooted**: what is still under the floor is not drawn). A thing comes up by its place, never by its height.
- What gave it away as false, and the cure: cracks everywhere (few, thin, only here and there); round columns (six flat sides, two points a corner); needles like cones (hard beds and necks, `beds=1`); one pink for all faces (what a face shows is where its ray goes inside).
- Weight: `tidy` lays the numbers on a grid (packed file 0.5 MB lighter), `burst` shares five meshes for all its throws (1.1 MB lighter).
- Stone weighs: the ground tells first (`listen`, a crack), then it comes in 0.1 s, too high, and settles; it goes back into the ground, it does not fade.
- A glow is an effect beside the stone (`fx.orb`), never in its mesh (rule above): a giant with two soft eyes came out all black. 
- A giant stands 1.1 behind the figure at 2.35 high; nearer, its chest swallows her. Judge from the front, then from the side.

## 5i. Things that follow, garments cut in two

`c.carry(joint, keys)`: a loose joint follows an effect whatever the poses say. `c.track(channel, f)`: a channel computed frame by frame, for hair that must stay rooted on a head that is thrown back.
`CUT = dict(top_cloth=("bottom_cloth", y, x))` in the cast module: a onesie becomes a top and a bottom for the wardrobe. Wool, moon, ice, box: `motion/cats.py`.

## 5j. Animals, and a figure on four paws

`feline.Cat(t0, t1)`: `run`, `hop`, `pose`, `go(c, skin("snow" | "night" | "great"))`; joints in a skinned effect (`Clip.puppet`). `prowl.Prowl(SKELETON)`: `gallop`, `act` (places on the floor for each paw).
Judge a run on frames 0.04 s apart, from the side: a paw down does not move, the back bends.

## 5j2. On foot: `motion/gait.py` (owner's remark, 2026-12-26: "the walk is not natural: the foot, the hip, the body")

**Never write a walk by hand** (`slide` with a few `foot_*` keys): the feet skate, the hips stay level, the figure looks pushed along on wheels. One line does it, on any skeleton:

```
c.go(0.95, 2.72, (0, -1.0), (0, 0), 5)                                      walk: from one place of the stage (x, z) to another, five steps and the one that joins the feet
c.go(0, 1.04, (-2.3, 0), (-0.12, 0), 6, "run", moving=True)                 seen already running, not stopped at the end: the next pose brakes
c.go(0, 2.12, (0, -1.25), (0, 0), 6, "sneak", held=["arm_r"])               the right arm stays as the poses put it (a lantern, a shield, a hammer on the shoulder)
```

Styles: `walk`, `stroll` (at ease), `sneak` (low, careful), `run`. A new character's own way of going = a new `Style` (every number is explained in the class), plus what its poses say of `hips`, `chest`, `head`: they are added.
**Steps**: one step is 0.17 to 0.24 of the figure's height for a chibi, 0.30 to 0.40 s each in a walk, 0.15 to 0.18 s in a run. Fewer, longer steps than that and the legs cannot reach: the hips sink. Turn the figure towards where it goes (`turn`).

What makes it natural, in the order to judge it (side view first, then front):
1. a foot on the ground **does not move**; it lands on the heel, toes up, lies flat, then rolls on the ball, and past the ball it stands on its toes;
2. the knee bends when the leg passes, the ankle comes up behind;
3. the hips turn with the leg in front (11 degrees), hang on the side of the free leg (5), go over the foot that carries;
4. their height follows from the reach of the legs, never from a number; smoothed, so that it does not jolt;
5. the shoulders turn against the hips, the arms against the legs, the forearm late; the head stays still and looks ahead;
6. it leaves by shifting its weight (`SIGN`) and stops by bringing the feet together.

Two repairs run on every clip by themselves: `pivot` (a figure that spins on the spot turns on one foot, then the other) and `settle` (a slow slide with both feet down becomes two small steps). Fast lunges of a fight may slide.

Look, and measure:
```
$PY -m motion.stride WHO light.glb strip.png --clip entrance_4 --from 0.95 --to 2.75 --frames 10 --az 90,0       a strip over a ruled floor; prints the drift of every planted foot (under 0.002)
node look/look.cjs shot FIGURE.glb OUT.png --size 480 --columns 7 --side quarter entrance_4:1.0,1.05,...          the same in the real viewer; 20 pictures a second make a film (ffmpeg)
```
Tests: `tests/test_motion.py`, class `Gait` (planted feet, hips over the foot, arms against legs, steady look, home at the end).
Faults met: the figure jumped 0.4 at the end of the walk (the gait let go of the pose at `t1` and not of the next one); the first foot slid sideways while planted (it goes to the side only in the air);
a rigid shoe rolled on its ball sank 0.06 into the floor with its toe (lift the ankle by the lowest point of the sole); an arm "at rest" during the walk stayed stiff (only arms that hold something go in `held`);
five figures grew by 4 MB when rebuilt because the wrong light copy was used: **build from the file `motion.lighten --ratio 0.15` wrote, and compare the number of points with the file in the repository**.

## 5k. Sleeves that hang against the side: `motion/seams.py`, `cloth.py`, `mend.py` (owner's remark, 2026-12-30: "his coat follows his hand like a flying squirrel")

A garment is modelled in one volume with the arms down: sleeve and side touch, so they are **one surface** from the armpit to the cuff. No weights can part them: the side goes up with the hand.
1. **Look first**: `$PY -m motion.cloth WHO ANIMATED.glb STRIP.png --az 0,180`: the same six poses for everybody, no light and no effects (they hide it), and `web`, the surface below the armpit carried up by an arm. 0.2 is a wing, 0 is right.
2. **Unpick**: `SEW = dict(top_cloth={})` in the cast module. `hands.ready` cuts the surface where it is as near to the arm as to the trunk, opens it below the armpit, closes the side and the underside of the sleeve with new cloth, and tells the
   skin whose each point is. Both lips stay at the same place: at rest nothing is seen.
3. **What lies on it** (`on top_cloth`: pocket, belt, trim) follows by itself: below the armpit each loose piece belongs to the body or to one sleeve, whole.
4. **A sleeve that is a part of its own** (a kimono's): `~arm_r`, `~arm_l`, never `~arms`, where the trunk pulls its inner half.
5. **A long garment**: rule `skirt`, see 5l. What lies over or under the garment (a belt, a shirt) is known to the cut: the new side goes between them.
6. **A figure already animated, its light file lost**: `$PY -m motion.mend WHO IN.glb OUT.glb --detail detail.glb OUT_DETAIL.glb`, and once more for `wear.glb`. Only the changed parts are written; clips and effects keep their bytes; the fine detail is
   cut at the same places (its points must match, or the cinema mode refuses it). It always starts from a file that was never cut (`git show 3b5fc1f:<path>` for the thirteen of the gallery), adds the joints of 5l and sets the legs of the clips again. Then make `01-moves.jpg` again.
Tests: class `Sleeves` (a welded coat made in the test, every figure of the gallery, points of the detail).

## 5l. Cloth on moving limbs: four pairs of joints nobody keys (owner's remark, 2026-12-30: "a fold at the armpit, trousers and skirts stretch on wide steps")

`skeleton.build` adds them to every figure, `pose.solve` turns them; nothing to write in a cast module but the rule of the part (`~arms skirt` for a coat, `~skirt` without sleeves, `~legs` for trousers).

| Joint | Where | How it turns |
|---|---|---|
| `cap_r/l` | shoulder | half of the arm: the armpit bends twice instead of folding on itself |
| `hip_r/l` | hip | half of the thigh |
| `fall_r/l` | hip | the cloth **behind** a leg: hangs, and goes back only as far as the knee or the heel pushes it |
| `drop_r/l` | knee | the cloth **in front** of a shin: falls from the knee, never goes back under the thigh with the heel |

- **Legs that cross wring the skirt**: hips that spin (`hips` yaw) take the feet with them past 60 degrees (`pose.carried`), and a kick above the level keeps its knee up (`pose.pole`). `cloth.twist` measures it: under 90 everywhere.
- **Look at a real clip, not at a pose**: the skirt was right in the six plain poses and a ball of rags in the somersaults. `cloth.hung`: how long the garment still is, 1 when it hangs, under 0.6 when it is rolled up.
- Teeth along a hem: weights had been smoothed across long thin triangles (`spread` hardly counts them now). A lining that shows through its coat: a border has the weights of its cloth to the point (`sewn`).
- A small thing sewn on (button, badge) moves in one piece; a cord bends smoothly.
- Left: a short coat opens over the knees of somebody who squats; a hem may lie a little in the floor; a stiff collar goes through a sleeve that is straight up.
Tests: class `Hanging`.

## 5m. The fight version: the same character with a tenth of its triangles and a quarter of its weight (`motion/fight/`, spec `20-chibi-duel`)

`$PY -m motion.fight ANIMATED.glb OUT.glb` (WORK as for `scripts/blender/tools/setup.sh`: meshoptimizer; `basisu` and numba) reads the finished animated file and writes `fight.glb`: about 22,000 triangles of body at three
levels, 8 primitives, 2 to 4 MB, the same clips, joints and marks. Two minutes; `--draft` for a try, `--maps FOLDER` to look at its pictures. Keep it beside the full file (`anim/fight.glb`; `"fight": "fight.glb"` in the
manifest, `build_gallery.py` takes it from the sources). `/chibi` has a button that shows one in place of the other in the same light. Run it again after any change of the full file.

Look: `node look/look.cjs pair FULL.glb LIGHT.glb OUT.png --gpu 1` (eight angles), `--size 1600 --clip 0.28,0.22,0.44` (from near), then `combo:0.6,1.4 power_1:1.2 ...`. The tool prints the outline of each level: over 99 % the same for the first.
- **Effects lose whole rows and columns, never single points** (`lattice.py`): every piece `fx.grid` made is a grid, so a ring stays round, a record keeps its grooves, a star its rays. A general simplifier cut them into random triangles: flat drops, waves on a ring, a record like one grey plate.
  Distances are told in heights of the figure, at the largest size where something is left of the effect. A block is a box again (twelve triangles, the same volume); a small ball is not one: its corners stand out by 0.73 of its radius.
- **What touches keeps the same columns** (`pool.WIDE`): a record and its rim thinned apart had a gap between them.
- **White notes, rings gone, a glow over the smoke**: the order of drawing. The full model sorts by the middle of each effect, and draws a light before the matter of the same mesh when it was joined first. `pool.kind` and `pool.rank`: what lies on the floor by its height, the light of a thing with its matter, smoke last.
- **The near edge of the record gone**: three.js draws a see-through thing in two goes and counts each side as the front one in its turn; drawn in one go its back is thrown away. The floor material shows both (`LYING`).
- **Dark stains on a sleeve**: a patch that came back over itself on the picture (the fold between sleeve and side), so two cloths shared the same texels. `unwrap.unfold` cuts it into pieces that lie flat.
- **The line of the mouth and a button gone**: the nearest surface was the skin under them. What is drawn on a part (`body.hosts`) is looked for first.
- **A thin dark line beside the nose**: a triangle 0.002 wide looked sideways, with a normal of its own. A sliver takes the normal of the faces round it (`bake.corners`).
- **Shadows**: told on a picture four times coarser and read between texels of one patch (`bake.hollows`). Told at the points only, they were drawn out along the long triangles of a coat's back.
- **Five bytes a triangle**: neighbours follow each other (`thin.ordered`), the file is lighter and the card works out fewer points.
- **When a stain has several likely causes, trace one stained pixel first**: which triangle is seen, which triangle painted its texel, what the ray met. Two corrections went to wrong causes before that was asked, and it took a minute.
- **A blue mark on the forehead at the coarser levels** (the first one was right, and every outline too): a triangle whose corners lie on two patches of the picture shows what is between them. `seams.mended` lays it on one patch; the build stops over 3 % of wrong colours.
  Look at every level in the duel itself (`/duel?grade=weak`), not only at the first.
- **Drops heavier than the wave**: sixty of them, two points of a screen each, kept thirty triangles. Under a radius of 0.005 heights a ball has sixteen (`lattice.DROP`).
- **Blue and green patches on a dark felt**: ETC1S keeps five bits of a colour. Colours in UASTC.
- **A glow over the water**: one mesh for all the light is drawn after all the matter. What lies on the floor is a mesh of its own (`fx_floor`), drawn first, just after the ground; a shock ring that swells up to 0.174 is one too (`pool.LOW`), or it burns white over the tide.
- **The figure sank into the floor**: its plinth shares the table of the body. Read the points a mesh draws, never all of its table (`chibi-ground.ts`).
- **0.2 MB too many**: look at the table of weights before cutting triangles. Numbers finer than the eye (a turn under 0.01 degree, a place under a ten-thousandth of the height), a place along the form that no noise and no `draw` reads, and UASTC level 0 for the normals (0.8 degree more error in the mean, a fifth lighter) gave them back.
- **Fireflies gone, doors with eight sides, field lines with corners** (2027-01-01, the rest of the cast): one distance for all the moves was that of the heaviest. Each move has its own, each effect its own size (`pool.pool`, `pool.shown`), a ball of light keeps three rows (`GLOW`), a long glow is measured as a line (`LINE`).
  Look at every power and the ultimate beside the full model, not only at the figure: no number told these faults.
- **Over 4 MB**: `--picture 1792 --normals 896` first (nobody sees it), then `--store` lower. Zstandard at level 20 took a tenth off the pictures for nothing; a higher loss of UASTC takes minutes and gives 2 %.
- **More than 256 effects**: the number of the bone does not fit in a byte (Vavahady, 357). `file.py` writes two.
- After a new fighter: `node scripts/duel-combos.mjs --who=NAME` and `--write`, `duel-balance.mjs --all` (from `apps/web`; `--moves=` and `--fights=FOLDER` for files not in the gallery yet), its name in `WHO` (`scripts/lib/duel-rules.mjs`, `look/duel.cjs`) and in `gallery.fixture.ts`; the picture of its place in `apps/web/public/duel/places/<id>.webp` (320 x 200, the stage without its fighters).
- **Ink, stone, effects with bones of their own** (`solid.py`, 2027-01-02: cats, dragons, a stone giant): a second skin, drawn first. The black line keeps the triangles of its skin, or it comes through; the skin under paint moves less and the paint stands off it, or stripes sink. `solid.kind` tells them by their look.
- **A dragon without legs or horns**: too few triangles in the store, not a fault of the simplifier. They cost five bytes each: give `--store` what a smaller `--picture` frees (Landy: 92,000 to 158,000), and the move that holds one dragon is whole again.
- **A black patch for a goatee**: hairs that lie on a part are drawn on it (`body.beards`); only a crowd that stands off becomes one skin.
- **Domes, moons and whirls with corners**: `pool.circle` holds the circle of what is large and round. Look at every power from near, again.
- **A mouth smeared, a nose in facets, from near** (Tany, 2027-01-02; nothing seen at the size of a fight): a small picture leaves the face too little. `--face 2` and more gives the head twice the texels and the triangles, taken from hair and coat; the file gets no heavier. Look at each face filling the picture, beside the full one.
- **A brow gone**: one drawn on a piece of skin (Jack) keeps its colours on its points (`faces.DRAWN`).
- **No browser in the session**: the bundle of `look/` runs in Node with a WebGL 2 library and software drawing. Right for the picture, never for the speed.
Tests: `tests/test_fight.py` (budget and moves of every `fight.glb` of the gallery).

### The short moves of a duel (`motion/fight/short.py`, `moves.py`)

`$PY -m motion.fight.moves WHO ANIMATED.glb MOVES.glb` writes the 77 short moves every fighter needs (stance, walk, dash, crouch, jump, guards, parry, blows, punches and kicks, throws, ways of being struck, dazed, escape...) and its own six for the skeleton of one figure: joints and clips only, under 0.8 MB.
Files: `short.py` (moves and the first blows), `blows.py` (the blows of phase M), `chain.py` (punches and kicks), `taken.py` (the one who is struck), `poses.py` (shared poses). They leave as **one long animation**, a table for each joint, cut again by `xr/fight/fight-reel.ts`: a clip each cost more in names than in movement.
Keep it as `anim/moves.glb`, `"moves": "moves.glb"` in the manifest. The page plays them on `fight.glb` joint by joint, by their names. They are **written once**: a new character gets them all without a line, its string, powers and ultimate come from its own file.
- What the figure holds stays in its right hand: the short moves strike with the left arm, the legs and the body. `DUEL = dict(right=...)` in the cast module changes the right arm in guard.
- Their times are those of the rules (`apps/web/src/engine/duel/sheet.ts`, 60 ticks a second). The page fits the clip to the rules by its marks, so a rule may move by a few ticks without a new file.
- Feet of a walk go back as fast as the fighter goes forward (`steps`): on the line of the fight they do not slide.
- **A walk is a stride of `gait.py`, closed on itself** (`fight/going.py`), never two poses of the feet: weight, hips and heel come with it.
- Blows of one character (`style` in its rules says whose combos it has, `water` or `dance`): `own(name, title, rule)` in its cast module, listed by `own_moves()`; stance in `DUEL = dict(stance=...)`. The rule travels in the clip, `engine/duel/own.ts` checks it.
- How a blow is taken: `hit_head`, `hit_belly`, `hit_legs`, `hit_spin`, `slam`, `bounce`, `spun` (`taken()`). A head that hangs goes into the floor: the largest part of a chibi is the lowest one upside down.
- **Film it before judging it**: `node look/duel.cjs bundle`, then `node look/duel.cjs OUT.jpg look/scenes/duel-combo.json --every 2` (a board) or `OUT.mp4`; `--moves-left FILE` for a file not in the gallery yet. Both figures, the real rules, the real camera; also `--frame 390x844`.
- **A limb that stops short of the body**: `touch`, measured when the file is baked, lets the page lean the one who strikes by a few hundredths.
- **Look at the pose on both sides of a change of state** (held, then let go; struck, then in the air): each clip was right alone, and a body thrown backwards stood up for a tenth of a second between two of them.
- **Build the bundle before believing a board**: `duel.cjs` films the bundle, not the sources; a cure that "did nothing" had not been built.
- **A loop must end on its first pose**: the dazed one started from the stance and jumped by 0.017 at each turn; nobody saw it, a test did.
- Look at them as a strip, then in the duel itself (`/duel`, training): a fist that reads well alone may be hidden by a hat.

## 5e. A stance that is not the model's rest

`Skeleton(stance=...)`: the pose of the drawing when it is not the pose the parts were modelled in; `rest` in a clip then means the stance. `$PY -m motion.still WHO in.glb out.glb` writes the figure in it, for comparisons and printing.
Several outfits on one body share a cast module (`cast/scout.py`): joints, hands, entrances; each has its own stance, thing in hand and powers.

## 6. Pose channels (`motion/pose.py` lists them all)

`at` x y z (body, feet stay planted), `slide` (whole figure), `turn` degrees, `hips` / `chest` / `head` pitch yaw roll, `arm_r` / `arm_l` = (swing, plane, swing, plane) of the upper
arm then the forearm (swing 0 hangs, 90 level, 180 up; plane 0 forward, 90 outwards), `hand_*`, `grip_*` (weight, pitch, yaw, roll: a held thing keeps its own angle), `foot_*` (x, y, z,
pitch), `tuck` (feet leave the floor), `squash`, `grow` (-1: not there yet), `free_NAME` (weight, x, y, z, pitch, yaw, roll: a thrown thing). `"rest"` is the modelled pose. A channel not
named keeps its value. Several full turns: add 360 and finish on a multiple of 360.

Springs: `(joint, gravity, damping, stiffness[, degrees])`. A lantern on a chain has no stiffness; a cape has some and a limit of 30-38 degrees a joint, or it comes round to the front.

Effects: `.fx(mesh, (t, place, scale, turn, ease), ..., fade=, draw=)`; `parent="head"` carries it, `follow=("lamp", point)` keeps it at a moving point with its own turns. In another viewer they are
plain unlit meshes without fade or lamps; they do not exist outside their keys.

## 7. What went wrong, and why

- **A hammer 0.2 under the floor on every slam**: the arm was right, the prop was not looked at. Give the slam its own `grip`, and run `motion.check`.
- **Star and beam beside the lantern**: placed by eye while the lantern swung. Use `follow`.
- **Orbs far above the head**: places under a `parent` are written in the figure's frame, the clip subtracts the joint.
- **A lantern still swinging at the end jumped** when the next clip began: springs calm down over the last 0.7 s, breathing fades at both ends.
- **The checks passed and the file differed**: breathing was added when writing, not when checking. One function (`Clip.poses`) feeds both.
- **Weights through the air** glued a sleeve to the hip: they spread along the surface only.
- **Mesh and joint with one name**: skinned nodes are called `skin_<part>`.
- **White cores** inside trees and pillars read as holes in a lit viewer: soft, tinted, several layers.

- **Every part looked inside itself** (Blender's marching cubes, and nobody saw it because both sides are drawn): light came from the wrong way, dots of shadow on the skin, lids lighter than the face. `build`
  turns parts out; `chibi-figure/ai/morpho/outward.py` does it for a still figure, and its exporter calls it.
- **Milky cape**: a white sheen exported by Blender's cloth. `build.dress` keeps roughness and metal only.
- **Water in triangles**: a transparent sheet drawn one half of its squares after the other. Both halves together, far side first.
- **Lids with a colour of their own**: the skin was read behind the head and under the helmet. Only skin that is seen, in a ring round the eye.
- **A star on the face** at the start of an ultimate: put it 0.6 behind the head.
- **Notes and letters seen edge-on**: flat shapes turn less than 50 degrees away from the camera.
- **White rim under a shut lid**: the lid must reach past the white (`under`); lashes painted on the skin are a part of their own (`lashes_`).
- **The opponent hid the hero**: the ring is seen from the side (74 degrees), never from behind one of them.

- **A wheel lost its spokes, a medal its red centre**: colour lives on the points, and flat ground is the first thing a decimation removes. `lighten` keeps small parts whole; name the others: `--keep prop_wheel=0.6`.
- **Curls do not decimate** (thousands of open tubes): `wear.thin` merges near points instead.
- **A coat with wings, a pocket that flies, a sleeve open along its length**: § 5k. No check saw it for months: the strips were looked at for the effects, not for the cloth.
- **The guard did not come home**: two keys of `idle` still held the arm of an older stance. After any change of stance, `motion.check` on that figure.
- **An emblem with four hooked arms in a ring** reads as something nobody wants on a chest. Round flowers, eight petals; look at every emblem at thumbnail size.
- **A flame hung in the air** after its staff was put away: the glow of the guard belongs to the thing in the hand (`ChibiEffects.armed`).

## 8. In the web viewer

`apps/web/src/xr/chibi-player.ts` plays the clips (guard between two moves, hit stop, shake) and `chibi-viewer.ts` draws only while something moves. Titles, kinds, hits and active windows
are in each animation's `extras` (`title`, `title_fr`, `kind`, `loop`, `events`, `startup`, `active`, `recovery`): a game reads them. With reduced motion nothing starts alone or shakes.
Effects also have `fade`, `draw`, `lights` and `dark` in their `extras`. The three strongest lamps are lit; the key lamp throws a shadow. Under 34 frames a second the viewer drops sharp pixels,
then the cinema mode, then shadows. **Light, camera, films: skill `chibi-cinema`; its place: `chibi-decor`.**
`dress()` puts pieces of other figures on; `/chibi` has a panel for it and keeps the outfit in the address (`?wear=hat.gen11-feo.ff0000~top.none`).
Limits: a borrowed cape is stiff, powers and effects stay the figure's own; no health bar; hands holding a prop stay closed.
