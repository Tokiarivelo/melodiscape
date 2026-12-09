# Design — 18 music forge

Detailed plan: `docs/improvements/i47-music-forge.md` (§ 4 event compiler, § 5 sculpt, § 6–7 build and assemble,
§ 11 files and budgets). Decision: `docs/decisions/008-forge-sdf-carving.md`.

## Overview

```
analysis (sections, beats, kicks, notes by stem, energy)  +  forge object (field.json: stages, regions)
   └─ engine/forge/timeline.ts  compileForgeTimeline()  ─►  ForgeTimeline (stage spans, events)
        └─ engine/forge/state.ts  forgeStateAt(timeline, t)  ─►  ForgeState (stage, block drop, rough, fine, …)
             ├─ xr/forge/sculpt-view.ts   tier high: ray-marched field   (Data3DTexture RGBA8)
             └─ xr/forge/sculpt-view.ts   tier low : surface nets mesh   (xr/forge/surface-nets.worker.ts)
```

## Carved field

The baked volume covers the block with a margin; texel channels (8 bit):

| Channel | Meaning |
|---|---|
| R | `d(x)`: signed distance to the authored surface, `(v / 255 · 2 − 1) · dMax` |
| G | `c(x)`: signed distance to the rough shape (blurred target, never inside the final: `c ≤ d`) |
| B | `τ(x)`: carve order of the region nearest `x`, 0 first, 1 last |

At progress `rough(t)` and `fine(t)` (0 → 1 + w), with `s(p) = smoothstep(0, 1, (p − τ) / w)`:

`D(x) = max(block(x), c(x) − R · (1 − s(rough)), d(x) − R · (1 − s(fine)))`

`block(x)` is the analytic box SDF; `R` the block margin. Before any step `D = block`; after Rough the rough shape; after
Detail `D = d` (since `c ≤ d`). Regions are k-means clusters of surface samples; τ sweeps round the figure, top to bottom.

## Timeline

- Stage spans: sections mapped in order to the stage list (default weights per stage), clamped to the minimum span.
- Events per stage from its channel (`heavy`: kicks and bass, `light`: drums, `detail`: vocals and other), thinned to a
  minimum gap of 0.12 s, falling back to beats, then a 0.5 s grid.
- Progress of a carving channel is stepped: event `k` of `N` moves it from `k / N` to `(k + 1) / N` with an ease of
  `min(0.15 s, gap / 2)`.
- `forgeStateAt` binary-searches the events: `O(log n)`, no history.

## Files (phase 1)

| Path | Role |
|---|---|
| `engine/forge/types.ts`, `timeline.ts`, `state.ts`, `field.ts`, `surface-nets.ts` | Pure logic |
| `scripts/forge/bake_field.py` | GLB → `field.bin` + `field.json` (numpy, scipy) |
| `xr/forge/sculpt-view.ts`, `sculpt-material.ts`, `chips.ts`, `surface-nets.worker.ts` | Rendering |
| `features/forge/` + `app/forge/page.tsx` | Page, stage bar |

## As built

(filled per phase)
