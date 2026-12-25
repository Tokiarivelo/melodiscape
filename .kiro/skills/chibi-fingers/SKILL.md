---
name: chibi-fingers
description: Model chibi fingers as three-phalanx round-cone chains with a curl, used by chibi-hand (and any gesture: fist, open hand, pointing). Use when a hand needs a pose or fingers look like sticks or a single blob. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi finger modeller

> Order of work and the default code: `chibi-figure` § 2. There this part lives in `ai/morpho/hand.py`; the code named below is the
> older `ai/parts/`. The measures and checks hold for both.

Code: `ai/parts/fingers.py` (`finger_points`, `margin`).

## Method
`finger_points(base, direction, bend_axis, length, curl)`: phalanges 0.42 / 0.32 / 0.26 of the length; each joint
turns by curl x (0.2, 0.4, 0.4) about `bend_axis` (the hand's side axis), so a curled finger hooks toward the palm and
stays in its plane. `margin(...)`: round cones through the points, radius tapering to 0.8 at the tip, joints united
(k 0.006).
Poses: open hand curl 10-20°, relaxed 35°, fist 150° (fingertips back to the palm), pointing = one finger at 0°.
Chibi rule: short (palm length or less) and thick (radius ~ 0.2 x length); the thumb shorter and thicker.

## Checks
`tests/test_parts.py` (straight length, curl stays in plane); close-up render: separate fingers from the front.

## Frame and contract (every part skill)

Head units: hair top to chin = 1; chin at z = 0, z up (the body is negative), face along +X, the figure's left +Y.
Every part is a **margin field** on horizontal slices (> 0 inside, in head units): parts combine by max (union),
`sdf.smooth_union` (a fillet), min (intersection) and offsets (inset, relief), and each part is meshed and coloured on
its own (`ai/parts/volume.py`: anti-aliased occupancy, marching cubes, outward winding, Taubin). One part = one closed
mesh = one PLY in `OUT/parts/`. Measures come from the grid sheet (`ai/parts/sheet.py`, head panels) and the full
figure front panel (`ai/parts/figure.py`); nothing is guessed when a panel shows it, and a guessed value (a depth with
no profile) is named as such in the delivery.
Orchestrators: `ai/build_head.py` (skull, hair, ears, eyes, mouth, collar) and `ai/build_body.py` (torso, arms,
hands, fingers, legs, feet, clothes, plinth; `--head` merges the head). Export: `ai/export_parts.py` (GLB, STL mm,
blend); printable check: `ai/stl_check.py` (0 non-manifold, 0 boundary). Tests: `tests/test_parts.py`.
Load `chibi-figure` first (rights: a real person's likeness is not committed to git).
