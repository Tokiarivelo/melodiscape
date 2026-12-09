# Tasks — 17 directed layouts

One task = one commit (`17-directed-layouts: <n> <summary>`). One phase = one branch, one PR merged to `main`.

## Phase 1 — Stored AI layouts per song, template and plan (`phase-L20-directed-layouts`)

- [x] 1.1 Spec (requirements, design, tasks), spend cap default 10 USD, `.env.example` files
  - _Requirements: 4_
- [x] 1.2 Schema: `LayoutStep.district`, town roles in `ObjectRole`, `plan` and `regenerate` in the layout requests, `LayoutSaveRequest`, `stored` / `edited` in `LayoutResult`; `make schemas`
  - _Requirements: 1, 2, 3.3_
- [x] 1.3 API world kind and town classes (`world_kind.py`), parity test with `engine/town.ts`; inventory roles
  - _Requirements: 1.2, 3.1_
- [x] 1.4 API layout store: port, SQLAlchemy store, migration `0009_world_layouts`, fake for tests
  - _Requirements: 2.1, 2.6_
- [x] 1.5 API `DirectLayout` get-or-generate with plan, regenerate and seed; `SaveLayout`; routes (project POST/PUT, demo POST); tests
  - _Requirements: 1, 2_
- [x] 1.6 Prompt `layout-v3` (world kind, plan, districts) and a realistic town mock; tests
  - _Requirements: 3_
- [x] 1.7 Engine: town steps with a district take spots of that band; tests
  - _Requirements: 3.3_
- [x] 1.8 Web: `useDirectedLayout` keyed by plan, regenerate and save (`saveLayout`, PUT), "New AI layout" in the world picker; i18n en/fr/mg; tests
  - _Requirements: 1, 2.4, 2.5_
- [x] 1.9 Live check against the running API (`scripts/layout-live-check.mts`; partial, see design § As built), docs, handoff, PR merged

## Phase 2 — Edit a song's layout in the player (`phase-L21-layout-editing`)

- [x] 2.1 Player: edit the layout of the current song, world and plan (move or resize a patch, change a step's weight or district), live draft, saved with `useDirectedLayout().save`; demo song read-only; i18n en/fr/mg; tests
  - _Requirements: 2.5_
- [x] 2.2 World tab: "Generate world with AI" (`DirectorPanel`, embedded) back in the player, next to the layout editor
  - _Requirements: 2.5_
- [x] 2.3 Place one object on a chosen spot (entry in `placed`): drag from the World tab onto the world, or Place (centre) then position sliders; remove; saved with the layout
  - _Requirements: 2.5_

## Phase 3 — Layout quality from the live check (`phase-L22-layout-quality`)

- [x] 3.1 Every object in the mix: prompt `layout-v4` (each inventory object, no twins); `complete_layout` merges twins,
  rounds weights, puts a landmark without district where the mock puts it, adds forgotten objects from the mock, on
  every model layout (also stored ones, on read; never an owner's edit); director timeout 45 s; live check accepts the
  mock-then-model retry
  - _Requirements: 1, 2.4_

