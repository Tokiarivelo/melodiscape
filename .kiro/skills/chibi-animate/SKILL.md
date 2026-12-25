---
name: chibi-animate
description: Give a finished chibi a skeleton, a stage entrance, a combo, two powers, an ultimate, a hit and a victory, baked in one GLB that plays in the web viewer - joints and skin weights from the modelled parts, poses written as numbers, leg IK, swinging lantern or cape, effects as meshes, timing learnt from fighting games and arena games (sign, blow, recovery, hit stop). Use whenever a chibi or figurine must move, fight, dance, enter a stage or have powers, or when a move looks weak, floats, slides or goes through the floor. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Animating a chibi

One skeleton for every chibi, one file of numbers per character, one GLB out. No keyframing by hand in Blender, no downloaded motion. Code: `motion/`; run every
command from this folder. `PY="$HOME/.venvs/bpy/bin/python -W ignore"` (only `lighten` needs Blender; the rest needs numpy, scipy, Pillow).

## 1. Order of work

1. **Can it move?** Both hands modelled, arms free of the body, parts named (`chibi-figure`). Crossed arms or a hidden hand: model it again in an open pose first; never
   bend what is fused. **A real child's likeness gets no fight and no powers**; at most a wave or a dance, and only if the owner asks.
2. **Light copy**: `$PY -m motion.lighten FIGURE.glb light.glb --ratio 0.28` (about 340 000 points; the face stays readable).
3. **Read the joints** on the character's own module (`chibi-figure/ai/morpho/cast/genN.py`: sleeves, legs, trunk rows, head), in file units: x = X, y = Z + floor, z = -Y,
   divided by 1000. Write `motion/cast/WHO.py`: `SKELETON`, `PARTS`, `SPRINGS`, the moves, `clips()`. Copy `cast/ravinala.py` to start.
4. **Skin**: one rule per part, first match wins. Hard things are stiff (`=hand_r`), cloth follows trunk and limbs (`~arms`, `~legs`), a neck blends (`~neck`), a cape is a
   chain (`~cape_1 cape_2 cape_3`), what is sewn on cloth follows the cloth (`on coat`, `with coat`).
5. **Moves**, one at a time: write, `$PY -m motion.build WHO light.glb out.glb --clips combo`, `$PY -m motion.play out.glb strip.png --clips combo --frames 12`, look, correct.
6. **Check**: `$PY -m motion.check WHO light.glb` (exit 1: a clip that does not come home, a sliding foot, something under the floor, no sign before a blow, no recovery).
   Then strips from the front and from `--az 20` or `90`, then the real viewer.
7. **Store**: `references/<gen>/animated/<name>.glb` and `moves.jpg`, a version `anim` in `scripts/chibi/build_gallery.py`, `--no-mirror --only GEN`; `/chibi` shows the buttons.
8. Tests: `$PY -m unittest discover -s tests`. An entry in `chibi-figure/LOG.md`.

## 2. The set every character has

| Clip | Kind | Seconds | What it must say |
|---|---|---|---|
| `idle` | idle, loops | 4.8 | it breathes and shifts its weight |
| `entrance` | entrance | 3.4-4 | where it comes from: fallen from the sky, out of the waves, on lightning; lands low, stands, one pose held |
| `combo` | attack | 2.4-2.7 | three blows, each different (hand, prop or foot, finisher), the last one the largest |
| `power_1` | power | 3 | goes to the opponent, or sends something |
| `power_2` | power | 3 | holds the ground: a shield, a wave, a slam |
| `ultimate` | ultimate | 5.2-5.6 | freeze, light, the whole stage changes, one last blow |
| `hit` | hit | 1 | thrown back at once, slow to come forward |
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

## 4. Pose channels (`motion/pose.py` lists them all)

`at` x y z (body, feet stay planted), `slide` (whole figure), `turn` degrees, `hips` / `chest` / `head` pitch yaw roll, `arm_r` / `arm_l` = (swing, plane, swing, plane) of the upper
arm then the forearm (swing 0 hangs, 90 level, 180 up; plane 0 forward, 90 outwards), `hand_*`, `grip_*` (weight, pitch, yaw, roll: a held thing keeps its own angle), `foot_*` (x, y, z,
pitch), `tuck` (feet leave the floor), `squash`, `grow` (-1: not there yet), `free_NAME` (weight, x, y, z, pitch, yaw, roll: a thrown thing). `"rest"` is the modelled pose. A channel not
named keeps its value. Several full turns: add 360 and finish on a multiple of 360.

Springs: `(joint, gravity, damping, stiffness[, degrees])`. A lantern on a chain has no stiffness; a cape has some and a limit of 30-38 degrees a joint, or it comes round to the front.

Effects: `.fx(mesh, (t, place, scale, turn, ease), ...)`; `parent="head"` carries it, `follow=("lamp", point)` keeps it at a moving point with its own turns. They are plain unlit meshes, so
they play in any viewer, and they do not exist outside their keys.

## 5. What went wrong, and why

- **A hammer 0.2 under the floor on every slam**: the arm was right, the prop was not looked at. Give the slam its own `grip`, and run `motion.check`.
- **Star and beam beside the lantern**: placed by eye while the lantern swung. Use `follow`.
- **Orbs far above the head**: places under a `parent` are written in the figure's frame, the clip subtracts the joint.
- **A lantern still swinging at the end jumped** when the next clip began: springs calm down over the last 0.7 s, breathing fades at both ends.
- **The checks passed and the file differed**: breathing was added when writing, not when checking. One function (`Clip.poses`) feeds both.
- **Weights through the air** glued a sleeve to the hip: they spread along the surface only.
- **Mesh and joint with one name**: skinned nodes are called `skin_<part>`.
- **White cores** inside trees and pillars read as holes in a lit viewer: soft, tinted, several layers.

## 6. In the web viewer

`apps/web/src/xr/chibi-player.ts` plays the clips (guard between two moves, hit stop, shake) and `chibi-viewer.ts` draws only while something moves. Titles, kinds, hits and active windows
are in each animation's `extras` (`title`, `title_fr`, `kind`, `loop`, `events`, `startup`, `active`, `recovery`): a game can read them. With reduced motion nothing starts alone, nothing shakes.
Limits: nobody is hit (no opponent, no damage), faces do not move (no jaw, no lids), fingers stay closed.
