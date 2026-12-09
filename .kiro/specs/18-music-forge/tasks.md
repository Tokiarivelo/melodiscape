# Tasks — 18 music forge

One task = one commit (`18-music-forge: <n> <summary>`). One phase = one branch, one PR merged to `main`.

## Phase 0 — Spec and decisions (`phase-F0-forge-spec`)

- [x] 0.1 Plan `docs/improvements/i47-music-forge.md`, spec (requirements, design, tasks), decision 008, open question
  on third-party characters, product rule
  - _Requirements: 1–5_

## Phase 1 — Vertical slice: a block carved by the music (`phase-F1-forge-slice`)

- [x] 1.1 Engine `engine/forge`: types, `compileForgeTimeline`, `forgeStateAt`; unit and property tests
  - _Requirements: 1_
- [x] 1.2 Bake script `scripts/forge/bake_field.py` (GLB → `field.bin`, `field.json`), tests, first baked object; never-read lists
  - _Requirements: 2.5, 4.2_
- [ ] 1.3 Engine `field.ts` (CPU sampling of the carved field) and `surface-nets.ts`; tests
  - _Requirements: 2.2, 2.3, 2.6_
- [ ] 1.4 View tier `high`: ray-marched field material, pedestal, block drop
  - _Requirements: 2.1, 2.6_
- [ ] 1.5 View tier `low`: surface-nets worker path and tier switch
  - _Requirements: 2.6, 5.1_
- [ ] 1.6 Chips and chisel phase-locked to the events
  - _Requirements: 2.4_
- [ ] 1.7 `features/forge` page `/forge`: demo song, stage bar, seek; i18n en/fr/mg; tests
  - _Requirements: 3_
- [ ] 1.8 Check (desktop, low tier), docs, handoff, PR
  - _Requirements: 5_
