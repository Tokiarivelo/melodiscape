# 011. Phones start on the light tier, the sharpness follows the device
**Date:** 2026-12-28 · **Status:** Accepted · Changes part of [006](006-render-quality-tiers.md) · first tier and sharpness now from [012](012-the-device-is-read-then-measured.md)
## Context
On an Android phone the towns were very slow. ADR 006 started every device on `high` and measured for up to 8 s before it went down: by then the phone had loaded the full models, drawn the shadows and
grown hot. A fixed pixel ratio (2 or 1.25) was either too heavy or blurred for good.
## Decision
- A device whose main pointer is a finger (`(pointer: coarse)`) starts on `low`. `?quality=` and the stored choice still come first; the probe still takes a slow computer down once.
- `xr/sharpness.ts` replaces the fixed pixel ratios: it starts at 1.5 (`low`) or 2 (`high`), never under 1 nor over 2 or the screen's own ratio, and follows the measured pace. It only times frames, it never schedules visuals.
- Work is taken off without touching the picture: lists of triangles made beforehand for each distance (`public/models/*.lod`), only what is inside the view is drawn, one shader program for all sizes of a
  model, programs prepared while the world loads.
- The View panel holds a smoothness test whose text report can be sent (`docs/phone-test.md`).
## Consequences
A strong phone starts lighter than it could be: its owner turns on the high quality switch of the account menu. A tablet with a mouse counts as a computer, a computer with a touch screen and a mouse too. A model that changes needs its
`.lod` made again (`ship.sh` does it, `baked-lods.test.ts` fails otherwise). The figures of this work come from software drawing: real phones are still to be measured.
