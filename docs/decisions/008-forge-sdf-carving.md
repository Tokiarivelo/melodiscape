# 008. Forge sculpting by a carved signed distance field
**Date:** 2026-12-09 · **Status:** Accepted
## Context
Spec 18 makes a figurine out of a block on the music. The carving must read as matter removed, be scrubbable (pure
state at `t`) and run on Quest and PICO.
## Decision
- Each sculpt object is baked offline from its authored GLB into an 8-bit volume: final distance `d`, rough distance
  `c ≤ d`, carve order `τ` (`scripts/forge/bake_field.py`).
- The visible surface is `max(block, c − R(1 − s(rough)), d − R(1 − s(fine)))`, a pure function of two progress values.
- Tier `high` ray-marches the volume inside the block's box; tier `low` meshes it with surface nets in a worker after
  each step (decision 006 tiers).
- At the end of Detail the view cross-fades to the authored mesh for paint and light (phase 2).
## Rejected
- Morphing a block-shaped copy of the final mesh: concave parts fold and overlap, it reads as melting.
- Real-time mesh CSG: slow and unstable on mobile GPUs and headsets.
- Pre-rendered video: not scrubbable in 3D, not VR.
## Consequences
Detail is limited by the volume resolution (64³ low, 96³ high) until the hand-over to the mesh. Each object adds a
baked volume (≤ 3.5 MB at 96³ RGBA8) loaded only on the forge page.
