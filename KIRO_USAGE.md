# How Kiro was used to build Melodiscape

Write-up for the Kiroween 2026 submission (category Frankenstein). The first part is the final summary; the second
part is the dated session log it was built from (updated with the manual hook "Update Kiro usage log"). Sources: git
history (one commit per spec task, 7 merged phase PRs), the specs' `tasks.md` checkboxes and the session log below.
Numbers are only those recorded in the repository.

**Why Kiro made this possible.** Melodiscape stitches together four very different stacks (Python ML/DSP, FastAPI Clean Architecture, a deterministic 3D engine, and WebXR on Meta Quest). Building and keeping all four coherent solo or across sessions would not have been possible before Kiro: spec-first development (`.kiro/specs/`, one commit per task), shared steering and hooks, multi-agent handoff (`docs/handoff.md`) without losing context, and property-based tests that caught real data-loss bugs turned a sprawling Frankenstein into a single shippable app.

**How the work ran.** The `.kiro/` folder (specs, steering, skills, custom agents, hooks) is the project's operating
system. The logged coding sessions ran in a terminal agent (Claude Code) that loads the same files: `CLAUDE.md` and
`AGENTS.md` only point to `.kiro/steering/rules.md`, and `.claude/skills` is a symlink to `.kiro/skills`. Every
session started with the `start` skill and ended with the `handoff` skill, and took one spec task at a time.

## Specs

Seven specs in `.kiro/specs/`, each with `requirements.md` (EARS), `design.md` and `tasks.md` (tasks cite requirement
ids). 62 tasks ticked, 11 open — the open ones are almost all human checks (headset, credentials, server).

| Spec | How it was created | Tasks done / open | Open because |
|---|---|---|---|
| `01-foundation` | Written at project setup from `PROJECT.md` | 14 / 4 | server instance, API keys |
| `02-music-analysis` | Written at project setup | 10 / 2 | Muse Voice key (P2) |
| `03-world-engine-core` | Written at project setup | 16 / 1 | Quest 3 check |
| `04-default-template` | Created in Phase 4 from `PROJECT.md` §2 + the `world-template` skill checklist (reference-image breakdown table in the design) | 5 / 0 | — |
| `05-ai-world-director` | Requirements at setup; design + tasks generated in Phase 5 from the requirements, `ai-models.md` and the `llm-provider` skill, with provider facts verified in Meta's and Anthropic's docs | 5 / 2 | real provider calls; ShapeRecipe (P2) skipped |
| `06-template-store` | Created in Phase 6 from `PROJECT.md` §8 | 6 / 1 | real e-mail + public URL |
| `07-xr-mode` | Created in Phase 7 from `PROJECT.md` §7, `xr-iwsdk.md` and the `xr-verify` skill | 6 / 1 | Quest 3 check |

How the specs were used:

- **One task per session, one commit per task** (`<spec>: <task> <summary>`), so the git log maps 1:1 to `tasks.md`.
- **Design "As built" sections and recorded deviations**: whenever the implementation departed from the design (e.g.
  procedural glyphs then Bravura outlines, no post-processing bloom in WebXR, director port signature, generated
  thumbnail instead of a WebGL capture), the deviation was written into `design.md` and the handoff in the same change.
- **"Human checks" sections** (`05`, `06`, `07`): steps an agent cannot do (Quest 3, live credentials) are written as
  exact checklists instead of being ticked.

## Steering

`.kiro/steering/rules.md` is the single source of truth (index of rule files, skills, agents, workflow and absolute
rules); 13 rule files in total.

- **Always included:** `product` (vision, default look, MVP scope), `tech` (stack, non-negotiable rules, provider env,
  perf budget), `structure`, `coding-standards`, `handoff`, `documentation` (which doc to update for which change).
- **File-match:** `architecture` (`apps/api/**`), `api-specs` (routers), `frontend` (`apps/web/src/**`), `xr-iwsdk`
  (`apps/web/src/xr/**`), `ai-models` (director), `testing` (tests), `infrastructure` (`infra/**`), `env` (settings and `.env.example`:
  moved out of `tech.md` to cut the always-loaded context). Agents load only the rules of the area they touch.
- Steering is touched by 13 commits: it was corrected as the project learned, in the same commit as the code (e.g. body
  limits and security headers in `infrastructure.md` / `api-specs.md`, the `pnpm -C apps/web exec vitest` command, the
  rule that commits carry no tool attribution).
- `scripts/agents/validate-architecture.sh` turns steering rules into a check run by `make check`: Clean
  Architecture layer boundaries, pure engine, barrel imports, no secrets in the web app.

## Hooks (`.kiro/hooks/`, 9)

| Hook | Trigger | Action |
|---|---|---|
| Architecture check | file edited (api Python, web TS/TSX) | runs the architecture validator |
| Engine property tests on save | `apps/web/src/engine/**` edited | agent runs the engine property tests |
| Regenerate schemas | `apps/api/music_world/schemas/**` edited | agent runs `make schemas` |
| Director safety review | director / templates Python edited | agent reviews data-only LLM output, secrets, spend cap |
| Frontend rules review | pages / feature components edited | agent checks thin pages and feature-first rules |
| After spec task: docs and handoff | `postTaskExecution` | agent updates docs and the handoff |
| Start session · Write handoff · Update Kiro usage log | manual | run the `start` / `handoff` skills, append to this file |

**Honest note:** the session log records no hook firing — the sessions ran outside the Kiro IDE, where file-save
and post-task hooks do not trigger. The same checks still ran on every task through `make check` (architecture
validator, schema drift check, all tests) and through the skills' checklists.

## Custom agents (`.kiro/agents/`, 4)

| Agent | Owns | Used for |
|---|---|---|
| `world-builder` | `apps/web/src/engine`, `apps/web/src/xr` | Phase 2 (engine), Phase 4 (default look), Phase 7 (XR mode) |
| `audio-analyst` | `apps/api/music_world/analysis` | Phase 3 (analysis pipeline, demo song) |
| `ai-director` | `apps/api/music_world/director` | Phase 5 (providers, prompts, validation) |
| `reviewer` (read-only) | review checklist | Phase 8 whole-app security review (`docs/security-review.md`) |

Ownership of every task is recorded in `docs/handoff.md` § 4, so two agents never work on the same task.
`world-builder` is the only agent with `includeMcpJson: true` (see MCP below).

## Skills (`.kiro/skills/`, 11)

`start` and `handoff` framed every session. Area skills were used as checklists: `new-api-module` and `new-web-feature`
(projects, director, templates, auth contexts and features), `analysis-stage` (each analysis stage), `llm-provider`
(Muse, Bedrock, mock), `world-template` (default look and the Halloween template), `xr-verify` (IWER checks, Quest
steps), `review-change` and `deploy-ovh` (Phase 8). `shape-kind` was not needed (no new shape kind was added; the
Halloween template reuses built-in kinds). Skills were corrected in the same commit as the code when a command in them
turned out wrong (e.g. the `deploy-ovh` steps in Phase 8). `chibi-gallery` was added later (2026-12-28) to centralise
the gallery runbook learned the hard way: source vs served folders, sync after pull, cast key and rights, secret
rotation and post-deploy checks.

## Token budget and shared agent rules

`docs/token-budget.md` measures what every session loads (≈ 9 k tokens) and lists 18 rules for cheap code generation
(read by range, run only the touched tests, `/clear` between tasks, never open generated files). One "never read" list
is enforced for every agent: `.claude/settings.json` (Claude Code), `.cursorignore`, `.geminiignore`,
`.codeiumignore`, `.aiderignore`, and the rule in `rules.md` for agents that read `AGENTS.md` (Codex, Kiro). Area
pitfalls moved from the handoff to `docs/pitfalls.md`; tasks an agent can do alone are in `docs/backlog-agent.md`.

## Handoff between agents

`docs/handoff.md` has 6 fixed sections and ≤ 150 lines (repository state, last session, next actions, task ownership,
active pitfalls, open specs), with a monthly archive. Any agent resumes with one line: "Read docs/handoff.md and
continue with the next actions." The "Active pitfalls" section accumulated the traps that cost time once (IWSDK
concurrent `World.create`, the Basic Pitch / TensorFlow override, CPU-only torch, CSRF on web calls…).

## Property-based testing findings

fast-check (web engine, player clock, XR helpers) and Hypothesis (analysis, upload, director, store). After writing
a property, most sessions ran a **mutation check**: inject plausible bugs by hand and confirm a property fails.

**Real bugs found by properties**

1. `merge_stems` (analysis): exact duplicate notes kept the *last* copy, so a loud note could be replaced by a silent
   duplicate and then dropped by the "keep the loudest" note cap. Shrunk example: two notes at t = 1.0, velocities
   1.0 and 0.0, cap 1.
2. Analysis assembly: `start + (end - start)` rounding (3.5234000000000005 > 3.5234) silently dropped the last note of
   a song; found by "any stage output assembles into a valid `AnalysisResult`" (200 random inputs).
3. Basic Pitch split one held note into two touching notes (real-model test) → new pure `join_fragments` step with
   its own properties.

**Weak or vacuous tests found (by mutation checks)**

| Area | Mutants | Finding |
|---|---|---|
| Player clock | 1 | removing the playback-rate rebase fails with a 3-step counterexample |
| PRNG | 3 | hashing only the low byte of UTF-16 units survived random pairs → targeted bit-flip property |
| Engine mapping, layout, spawn plan, world state | 17 | 4 initial survivors: "target inside its zone" missed 3 layout bugs; "monotonic x" was vacuous (both notes shared one PRNG stream); a chord arc keyed on the first landing survived. All fixed with stronger properties; 1 survivor proven equivalent |
| Analysis schema validator + harmony/structure | 18 | 2 validator mutants survived (missing "chord notes overlap" check, zero-length sections) → mutations added; 1 equivalent survivor in `group_chords` |
| AI director output validation | 5 | first near-valid Hypothesis strategy produced 0 % renderable documents (shrinking biased toward the invalid branch), so the property held vacuously; fixed and checked with `--hypothesis-show-statistics` (~20 % renderable). The staff contrast mutant was caught only after adding contrast to the oracle |

Other lessons: a Hypothesis strategy had its own bug (sorted by duration before pitch), caught on its first run; a
20 000-note budget test built with `fc.filter` never finished and became a seeded generator; a full parallel
`vitest run` hit the 5 s default timeout, so the timeout was raised rather than weakening a property.

Properties that guard the product rules: `worldStateAt` determinism, purity, seek equivalence after random call
histories and "frame-by-frame play == direct seek"; any provider JSON is rejected or renderable; analysis
invariants; upload sniffing never crashes on arbitrary bytes; store ids always valid; XR tabletop placement for any
head pose; pinch hysteresis.

## MCP

`PROJECT.md` planned the Meta docs MCP server for IWSDK / WebXR facts, and `world-builder` is configured with
`includeMcpJson: true` and told to verify IWSDK API names against Meta's docs before coding. In the logged sessions,
IWSDK 1.1.0 and IWER 2.8.0 APIs were verified in the **installed typings and sources** (`World.create`, `launchXR`,
`createSystem`, `PanelUI`, `getPinchStrength`…), and provider facts in Meta's and Anthropic's published docs (links in
`05-ai-world-director/design.md`). No MCP call is recorded in the session log, and the repository has no workspace MCP
configuration.

## Spec-driven vs vibe coding

All seven features were built spec-first. The closest thing to a vibe-coded phase is Phase 8 (hardening and deploy
readiness), which had no spec — only a roadmap table and the `review-change` / `deploy-ovh` skills. Observed in the
repository:

- Spec phases produced reviewable traces for free: requirement ids on every task, "As built" sections with measured
  numbers (Demucs 325.7 s wall for a 3-minute song, 15–16 draw calls for the default look, ≈ 6.2 ms stereo frame in
  IWER) and explicit deviations.
- Phase 8 needed a written artifact to have the same value: the security review became `docs/security-review.md`
  (2 medium findings fixed, no high), and the runbook `infra/README.md`.
- Small fixes outside a spec task (wrong commands in skills, steering corrections) were done directly and recorded
  in the handoff; that worked because the change was small and the rules said where to document it.

## What worked

- One rule source for every agent, plus a fixed-size handoff: 7 phases merged through PRs, sessions resumed from one
  line, no two agents on the same task.
- Property tests + hand-made mutants: they found 3 real data-loss bugs and 6 weak or vacuous properties that plain
  example tests would have hidden.
- The schema pipeline (pydantic → JSON Schema → zod) with a drift check: it found that the generator turned nested
  `$ref`s into `z.any()` (unvalidated objects in TypeScript), fixed by inlining `$defs`.
- Turning steering into executable checks (`validate-architecture.sh`, `make check`) made the rules hold even where
  hooks did not fire.

## What did not work (or not yet)

- Hooks never fired in the logged sessions (outside the Kiro IDE); `make check` had to play their role.
- The Meta docs MCP was not exercised; API facts came from installed typings instead.
- Agent-only verification stops at the emulator and fixtures: the Quest 3 check, real Muse / Bedrock calls, real
  e-mail and the deployment are human tasks (see `docs/handoff.md`).
- Some agent shortcuts were traps recorded as pitfalls (e.g. `pkill -f` killing the agent's own shell, Next 16
  auto-writing `apps/web/AGENTS.md`).

---

## Log

<!-- Dated entries are appended below. -->

### 2026-11-23 — 01-foundation tasks 1 + 5 (Claude Code)

- Monorepo skeleton and root `Makefile`; schema pipeline pydantic → JSON Schema → TS + zod (`make schemas`),
  drift check in `make check`. First contract `music-world.health.v1`.
- Steering change: `rules.md` absolute rule — no AI attribution in commits, PRs or comments.
- No hooks fired (work done outside Kiro IDE); no property-test findings yet.

### 2026-11-23 — 01-foundation tasks 2, 3, 4, 6.1 + engine fixture (Claude Code)

- Task 2: Next.js 16 + IWSDK 1.1.0 demo cube; IWSDK API checked in the installed typings (`World.create`,
  `launchXR`, `exitXR`, `destroy`). Found that two concurrent `World.create` calls leave one pending (React
  StrictMode) → world creation is serialized; caught by a headless-browser check (2 canvases instead of 1).
- Task 3: `AudioPlayer` clock with a fast-check reference-model property (500 runs). Mutation check: removing the
  rate rebase makes the property fail with a 3-step counterexample.
- Task 4: FastAPI + arq + jobs (Clean Architecture `projects` and `system` contexts), Hypothesis test for monotonic
  job progress, end-to-end run on real postgres + redis containers.
- Task 6.1: Dockerfiles, Compose, Caddyfile, `.env.example`. Roadmap 1.7: hand-made `AnalysisResult` fixture.
- Steering/skill/hook fixes: `pnpm --dir apps/web vitest` does not work with pnpm 10 → `pnpm -C apps/web exec vitest`.

### 2026-11-23 — 03-world-engine-core task 1.1 (Claude Code)

- `engine/prng.ts` (FNV-1a + mulberry32, per-note streams) with 12 fast-check tests.
- Mutation check found a weak property: hashing only the low byte of each UTF-16 code unit survived the random-pair
  property (pairs rarely differ only in the high byte). Replaced by a targeted property that flips bits in either
  byte of the last code unit; all 3 mutants now fail. No hooks fired (outside Kiro IDE).

### 2026-11-23 — 03-world-engine-core phase 2 tasks 1.2–5 (Claude Code as `world-builder`)

- Task 1.2: new contract `music-world.template.v1` (pydantic → JSON Schema → zod). Found that the generator turned
  every nested `$ref` into `z.any()` (the `Health.checks` object was unvalidated in TS): `$defs` are now inlined
  before conversion. `engine/mapping.ts` with fast-check properties (first match wins, pitch threshold partition,
  AND semantics). Mutation check: 5 mutants (strict `>` → `>=`, `findIndex` → `findLastIndex`, inverted chord test,
  unordered `a-b` bounds, dropped velocity condition) all killed.
- Task 1.3: `engine/layout.ts` (zones in normalized plate units, jittered grid, pitch → column). Mutation check
  found weak properties: 3 of 5 mutants survived the first "target inside its zone" property (no cell margin,
  always the first zone, random column instead of pitch — the "monotonic x" property was vacuous because both notes
  shared one PRNG stream). Added a grid-cell property (column = pitch, jitter keeps the margin) and a "uses every
  zone" check; all 5 mutants now fail.
- Task 2.1: `engine/spawn-plan.ts` + `engine/staff.ts`. Mutation check: a chord arc keyed on the *first* landing
  instead of the last survived (the fixture's chord notes share one onset); added a random-analysis property.
- Tasks 2.2–2.3: `engine/world-state.ts` + `world-state.property.test.ts` (determinism incl. input order, purity
  and seek equivalence after random call histories, frame-by-frame play == direct seek, monotonic spawn count,
  exact phase partition, budget with distinct slots, 20 000-note budget check). Mutation check: 3 of 4 mutants
  killed; the survivor (wider falling window) is equivalent because of the `landAt <= t` guard. A first version of
  the 20 000-note test drew its data through `fc.filter` and never finished — replaced by a seeded generator.
- Task 4: rendering views (`xr/views/`) + IWSDK systems (`xr/systems/world-systems.ts`), IWSDK 1.1.0 API checked
  in the installed typings (`createComponent`, `createSystem`, `Types.Object`, `registerSystem` priority order).
  View tests in jsdom: triangle budgets, cracks pulse on kicks, structure slots match the state after any seek,
  particles depend on song time only, draw calls < 40. Deviations recorded in `design.md` (procedural glyphs
  instead of Bravura SDF; no post-processing bloom in WebXR).
- Task 5: `useSongPlayer` + `PlayerBar` (keyboard: space, arrows ±5 s) and `WorldHandle.load(scene)`; the demo
  analysis is synthesized to audio in the browser so `/play/demo` runs on the real audio clock. Verified in headless
  Chromium (SwiftShader) on a production build: the world renders, pause freezes the clock, arrows seek ±5 s and
  the world jumps to the matching state. A full parallel `vitest run` hit the 5 s default timeout on property tests:
  raised `testTimeout` (no property weakened).

### 2026-11-24 — 04-default-template (Claude Code as `world-builder`)

- Task 1: spec `04-default-template` written from `PROJECT.md` §2 and the `world-template` skill checklist (EARS
  requirements, design with a reference-image breakdown table, 5 tasks).
- Tasks 2–4: camera fitted to reference landmarks (the fit pointed to a near-orthographic camera), pure terrain height
  field and crack network with determinism / zone-avoidance tests, Bravura outlines extracted by a script (font and
  OFL license shipped) and rendered as instanced geometry, window shader and equalizer needle clusters for the city,
  staff-aligned arcs and round particles. Tests cover glyph triangle budgets and notehead centring, G clef holes,
  shader-chunk injection, needle fade, arc bounds and chord-arc height cap.
- Task 5: three side-by-side passes against the reference on a production build (Playwright + SwiftShader);
  draw calls 15–16 logged with `?perf=1`; remaining mismatches recorded in the spec design.

### 2026-11-23 — 02-music-analysis (Claude Code as `audio-analyst`)

- Task 1: contract `music-world.analysis.v1` (`schemas/analysis.py`) with a model validator for the requirement 7.2
  invariants. Hypothesis builds random well-formed results (must validate and round-trip through JSON); 21
  hand-written mutations of a valid result (unsorted notes, unknown chord ids, gaps between sections, …) must each be
  rejected. Mutation check on the validator: 8 mutants, 2 survived at first (dropping the "chord notes overlap" check,
  allowing zero-length sections) → two mutations added, all 8 now killed. The Hypothesis strategy itself had a bug
  (sorted by duration before midi), caught on its first run. The engine's `EngineAnalysis` is now a `Pick` of the
  generated `Analysis` type; the fixture is parsed with the generated zod schema.
- Tasks 2–3: upload (`projects` context) with content sniffing by magic bytes (Hypothesis: any 12 bytes either map
  to mp3/wav/flac or are rejected, never crash), 25 MB / 180 s / 64 KB `.lrc` limits, SHA-256 cache; ffmpeg decode.
- Task 5: Hypothesis caught a real bug in `merge_stems`: exact duplicates kept the *last* copy, so a loud note
  could be replaced by a silent duplicate and then lost when the note cap kept "the loudest" (shrunk example: two
  notes at t = 1.0, velocities 1.0 and 0.0, cap 1). Duplicates now keep the loudest. A real-model test showed Basic
  Pitch splitting one held C4 into two touching notes → new pure `join_fragments` step with its own properties.
- Task 7: mutation check on `harmony.py` (7 mutants) and `structure.py` (3): 9 killed; the survivor (dropping the
  "already used" check in `group_chords`) is equivalent — a later anchor can never reach a note already grouped,
  because group members always precede any rejected note in onset order.
- Task 8: the property "any stage output assembles into a valid `AnalysisResult`" (200 random note sets, beats,
  sections, lyrics) caught a silent data loss: `start + (end - start)` rounding (3.5234000000000005 > 3.5234)
  dropped the last note of a song; assembly now uses the validator's 1e-6 tolerance. The slow end-to-end test
  checks determinism (same audio analysed twice from scratch → identical result; Demucs runs with `shifts=0`).

### 2026-11-25 — 07-xr-mode tasks 1–6 (Claude Code, `world-builder`)

- Spec `07-xr-mode` created from `PROJECT.md` §7, `xr-iwsdk.md` and the `xr-verify` skill (7 requirements, EARS).
- IWSDK 1.1.0 / IWER 2.8.0 APIs checked in the installed typings and sources before use (`visibilityState`,
  `input.xr.gamepads`, `getPinchStrength`, `PanelUI` runtime `.uikitml` parsing, `Hovered`).
- Property tests: tabletop placement (distance, height, front edge faces the head for any head pose), yaw extraction
  independent of pitch/roll, pinch hysteresis (edges alternate, never press below 0.75).
- New verification tool `apps/web/scripts/xr-check.mjs`: drives IWER from Playwright (27 checks) and recompiles every
  program with super-three's multiview rewrite on `OVR_multiview2` — the building window shader is multiview-safe.
- No Kiro hooks fired (work done outside the Kiro IDE).

### 2026-11-25 — 05-ai-world-director (Claude Code, `ai-director`)

- Spec design + tasks generated from `requirements.md`, `PROJECT.md` §5–§6, `ai-models.md` and the `llm-provider`
  skill; provider facts verified in the Meta Model API and Claude-in-Bedrock docs (links in `design.md`).
- Property test (Hypothesis) "any provider JSON is rejected or a renderable template", with an oracle written from the
  web engine's rules. **Finding:** the first near-valid strategy produced 0 % renderable documents (Hypothesis shrinks
  toward index 0, which picked the invalid branch) — the property held vacuously. Fixed the bias, then checked with
  `--hypothesis-show-statistics` (~20 % renderable).
- Mutation checks, each caught by the property tests: recipe kinds allowed, staff/background contrast rule removed
  (caught only after adding contrast to the oracle), minimum clamp removed, NaN kept, model-provided `id` kept.
- No Kiro hooks fired (work done outside the Kiro IDE).

### 2026-11-26 — 06-template-store (Claude Code)

- Spec `06-template-store` created from `PROJECT.md` §8 (EARS requirements, design, tasks with requirement refs);
  tasks 1–6 implemented with the `new-api-module`, `new-web-feature` and `world-template` skills.
- Property tests (Hypothesis): e-mail normalization (idempotent, never keeps whitespace or control characters), store
  template ids always valid kebab-case ≤ 60 chars, thumbnail sniffing never crashes on arbitrary bytes.
- **Finding** (live Playwright check): an anonymous visitor playing another user's store template was offered
  "Sign in to publish" (republishing someone else's template); the publish button is now limited to templates
  generated in the session. Second finding: the VR panel has 4 template slots, so store templates listed before the
  generated ones would have pushed AI worlds out of VR — order changed and the IWER check extended.
- No Kiro hooks fired (work done outside the Kiro IDE).

### 2026-11-24 — Roadmap Phase 8 prep (Claude Code): hardening and deploy readiness

- Skills used: `start`, `review-change` (security review over the whole app, `reviewer` agent checklist),
  `deploy-ovh` (made executable end to end: `infra/deploy.sh`, `make check-env`, runbook), `handoff`.
- Review result in `docs/security-review.md`: no high finding; two medium findings fixed with tests (request bodies
  spooled to disk before the upload size check → body-limit middleware + Caddy `request_body`; missing CSP and
  clickjacking headers → Caddy CSP checked in Chromium). Production settings guard added.
- Uptime pieces: log rotation, backup/disk/health scripts and cron file, restore runbook, Demucs weights in the image.
- Steering updated: `infrastructure.md` (limits, headers, uptime), `api-specs.md` (body limit, production guard).

### 2026-11-24 — Roadmap Phase 9 submission docs (Claude Code)

- Skills used: `start`, `handoff`. README rewritten for judges (2-minute test path, features, architecture,
  third-party licenses, known limitations); this file gained the final write-up above from the git log, specs and
  the earlier entries; `docs/submission.md` holds drafts of the video script, Devpost text and social post for the
  human. No hooks fired (outside the Kiro IDE); no new property-test findings.

### 2026-11-24 — Improvement I1 back to upload (Claude Code)

- Skills used: `start`, `handoff`. `SiteNav` on both play pages, three catalogs updated, lifecycle tests.
  `scripts/play-layout.mjs` found a layout overlap that unit tests could not (nav stretched over the language switch).
  No hooks fired (outside the Kiro IDE).

### 2026-11-24 — Phase I9 editable notes (Claude Code)

- Skills used: `start`, `handoff`. Spec `11-editable-notes` tasks 1–8 and 10, one commit per task. Property tests
  (edit history round trip, monophony never overlaps) and `scripts/agents/validate-architecture.sh` caught a timer in the
  score player (replaced by the frame loop). No hooks fired (outside the Kiro IDE).

### 2026-11-25 — Phases I10–I17 and handoff (Claude Code)

- Skills used: `start`, `handoff`. Song catalog and S3 (I10), long songs (I11), layer colors (I12), automatic lyrics (I13, I17),
  motion functions (I14), VR layers page (I16), open questions file (I15). Steering: rules now merge finished phases and
  keep going. No hooks fired (outside the Kiro IDE).

### 2026-11-25 — I8 object kinds, motion, shadows and wind (Claude Code)

- Skills used: `shape-kind`, `xr-verify` (IWER, no Quest). Property-style tests on `objectPoseAt` (seek equals play); the
  IWER multiview check compiled the new foliage shader. No hooks fired (outside the Kiro IDE).

### 2026-11-25 — I19 polished objects (Claude Code)

- Skills used: `shape-kind`, `xr-verify`, `world-template`. New contract field `fx.material` through the schema pipeline;
  CC0 sky HDRI (Poly Haven) with its licence file; IWER multiview check compiled the lit materials. No hooks fired.

### 2026-11-25 — I20 object textures (Claude Code)

- Skills used: `shape-kind`, `xr-verify`. ambientCG CC0 maps (5 sets, 256 px) with licence file; box-projected UVs built into
  the geometry (no shader cost); IWER multiview check on Living City. No hooks fired (outside the Kiro IDE).

### 2026-11-25 — I21 authored models (Claude Code)

- Skills used: `shape-kind`, `xr-verify`. Web research of CC0 sources and their licences, Blender batch conversion to GLB,
  `model-catalog.ts` loader with procedural fallback; IWER check on Living City and Nemo Reef (84 draw calls). No hooks fired.

### 2026-11-26 — I39–I41 city, layouts by the director, traffic (Claude Code)

- Skills used: `blender-3d-models`, `world-template`, `handoff`. Template schema gained `layout` (pydantic → `make schemas`),
  a layout endpoint and prompt; property tests caught city-specific zone and determinism issues; the architecture check
  caught a director prompt imported from infrastructure (moved to `application/`). No hooks fired (outside the Kiro IDE).

### 2026-11-26 — Object editor phase 4, part tools and look (Claude Code)

- Skills used: `start`, `handoff`. Spec 12 tasks 4.1–4.4: part tools, material per part, procedural textures, extrude /
  bevel / boolean (`three-bvh-csg`). Schema gained `PartMaterial`, `extrude`, `bevel`, `operation` (pydantic → `make
  schemas`); a pydantic validator keeps outlines convex and combined parts under a plain parent. Volume tests of the
  boolean results caught a wrong cutter-wall group mapping. Template editor fields got explicit hints. No hooks fired.

### 2026-11-26 — Object editor phase 5, variants, history, budgets (Claude Code)

- Skills used: `start`, `handoff`. Spec 12 tasks 5.1–5.4: recipe variants (schema `RecipeVariant`, `make schemas`),
  undo / redo / reset / diff per object, live triangle and draw-call budgets (the old triangle estimate ignored part
  trees), acceptance test of the edit-and-save round trip. No hooks fired.

## 2026-12-01 — New York Skyline (Claude Code, phase J3)

- Authored buildings (17 variants), Statue of Liberty and a funfair block from Blender scripts; urban norms per template; tests in `new-york-skyline.test.ts`. No hook fired; nothing seen on a headset.

## 2026-12-01 — Authored models, phase 1 (Claude Code, phase K01)

- Spec 13 tasks 1.1–1.9: `ShapeRecipe.model` with part overrides as data, `loadModelParts` / `bakeModel`, model parts in the object editor (outliner, gizmo, colour roles), Blender `Builder.part` and `mw:` materials (elephant, cottage). No hook fired; not seen on screen or on a headset.

## 2026-12-01 — Authored models, phase 8 (Claude Code, phase K08)

- Spec 13 tasks 8.1–8.6: generator parameters (`generators.bridge|land|roads|rail`) in the schema, engine and editor; `rail_tie` recipe as an instanced mesh; moderation page lists tuned generators. No hook fired; nothing seen on a headset.

## 2026-12-01 — Authored models, phase 6 (Claude Code, phase K06)

- Spec 13 tasks 6.1–6.5: `mesh` node, `bakeToMesh`, Convert to mesh / Back to the built-in shape, face-group colours, boolean fallback note. No hook fired; nothing seen on a headset.

## 2026-12-01 — Authored models, phase 7 (Claude Code, phase K07)

- Spec 13 tasks 7.1–7.3: `moveVertices`, vertex tool in the stage with history, triangle counter and over-budget guard. No hook fired; nothing seen on a headset.

## 2026-12-01 — spec 13 phase 3 (model import)

- Tasks 3.1–3.7 of `13-authored-models`, one commit each. Hypothesis property tests on hostile GLB files (truncated, oversized counts, external URIs, NaN) drive the validator; the optimiser has a determinism test.
- Steering: `api-specs.md` gained the `/api/models` contract; `.gitignore` fix so the `models` backend package is tracked.

## 2026-12-01 — spec 13 phase 4 (model conversion)

- Tasks 4.1, 4.2, 4.4, 4.5, 4.6 of `13-authored-models`, one commit each; 4.3 stays a human Quest check. The conversion is tested against a real Blender in bubblewrap (skipped when absent), including a garbage file and a timeout.
- Steering: `env.md` (`BLENDER_BIN`, `BLENDER_TIMEOUT_SECONDS`), `tech.md` (Blender external, licence test), `api-specs.md` (formats).


## 2026-12-02 — spec 14 base plans

- New spec `14-base-plans`: tasks 1.1 to 1.7, one commit each. Placement (lots, gardens, monuments) is regenerated per plan, as the owner asked mid-task; requirement 10 and the task 1.1 scope were extended in the spec first.
- Checked with a top-view plot of `buildCity` for each plan (matplotlib from a vitest dump), which showed the island was too small and led to `town` 0.78.
- Steering: skill `world-base` gained the plan row.

## 2026-12-02 — spec 14 phase 2 (3D miniature carousel)

- Tasks 2.1 to 2.6, requirements 11 and 12 added to the spec first. The orbit camera is a pure class so its limits are unit-tested without WebGL; `check-bundle` caught nothing because the miniature is lazy-loaded (it would have failed the light-page rule otherwise).

## 2026-12-02 — spec 14 phase 3 (two choices)

- Owner clarified the carousel request: two independent selections, the world and the plan its objects stand on, default = the world's own plan. Requirement 13 added first; the phase 2 carousels were reused (`WorldPlanPicker`), not rewritten.

## 2026-12-02: spec 14 phase 8 (base plans polish)

- Tasks: 14-base-plans 8.1, 8.2, 8.5, 8.6, 8.8 done; 8.3, 8.4, 8.7 left as open questions 18–20; 8.9 is a human Quest check.
- Found by looking in a headless browser: the "pale" Explore/City views were fog sized with the wrong distance scale (`viewDistanceScale`).
- Steering: none changed. The commit refused with an agent trailer was redone without it, per the repo rule.

## 2026-12-02: Living City lit towers, sharp glass, one 3D philosophy

- Six authored city towers (La Défense / lower Manhattan references), glass lit by the weather view (sun, sky, rain, night),
  then a second pass driven by Walk view shots on the GPU: grain removed (flat small seeds, sine-free hash, `fwidth`
  anti-aliasing), facade surfaces, polished Living City objects, a new tree.
- Skills updated so every 3D generation follows the same philosophy: `blender-3d-models` (§ 0a philosophy, § 2 workflow
  with the in-app Walk view step, § 4b in-app checklist, § 5c colour contract and shader rules), `shape-kind`,
  `world-template`, `world-base`, `xr-verify`; `rules.md` skills table. New tool: `apps/web/scripts/walk-shots.mjs`.

## 2026-12-03: player-first UI redesign (Kiro, phases U1–U11)

- Plan and checklist written first (`docs/ui-redesign.md`, ADR 004), then one branch and one PR per phase: U1 tokens and
  themes, U10 ghost, U4 library, U2 shell, U3 persistent player, U5 side panel and cinema mode, U6 Add song drawer, U7 store
  browser, U9 account menu and moderation split view, U11 proof.
- Skills used on every UI change: `design-system` (tokens, recipes, checklist), `new-web-feature` (feature-first folders);
  the `context-gatherer` sub-agent mapped the audio clock and WebGL lifecycle before the persistent player was built.
- Property tests (fast-check) on the new pure modules: the queue never loses or duplicates a song across next / previous;
  store filters never mutate their input; the energy lane stays inside its box. A fast-check `return expect(...)`
  mistake was caught by the property itself (a property returning `undefined` from `expect` reads as false).
- Automated proof scripts added: `ui-check.mjs` (8 workspaces × 3 themes × 3 widths, fails on horizontal scroll),
  `a11y-check.mjs` (axe-core: found the accent-as-text contrast in two themes, fixed with a `--mw-primary-text` token),
  `keyboard-check.mjs` (9 keyboard-only steps), `first-load-js.mjs` (found three.js in the first load of library pages
  through barrels; `"sideEffects": ["*.css"]` took `/` from 522 to 255 KB gzip).


## 2026-12-04 — Ride view phases R0–R5 (checklist-driven)

- Plan written first as a phase checklist (`docs/improvements/v01-ride-view-next.md`): one branch per phase, one commit per
  task, PR + merge + tag at the end (v1.0.6 → v1.0.13).
- Skills used: `blender-3d-models` (vehicles rebuilt from Wikimedia Commons photos, Blender previews, in-app shots),
  `handoff`. A screenshot script (`apps/web/scripts/ride-shots.mjs`) found what the tests could not: a gangway box and closed
  window backs walling the cab views, a full disc acting as a floor in the bathysphere, the sky ring running through crystals,
  and the follow camera without the vehicle size.
- Property tests added: soft start of the tour (monotonic, never faster than cruise), halo pure in time, follow camera above the vehicle.

## 2026-12-03: skills `motion-design` and `video-scriptwriter`
- Two new skills in `.kiro/skills/`, built from web research (demo-video structure and word budgets, Devpost judge advice,
  YouTube loudness, Disney's 12 principles applied to UI). Listed in the `rules.md` skills table.
- `video-scriptwriter` carries a 12-point audit used on `docs/video-scenario.md`; `motion-design` carries timing, easing,
  music-sync rules and ffmpeg recipes for the demo video, the web UI and the 3D world.

## 2026-12-08 — 15-render-quality phase 4 (Claude Code, R12)

- Spec task 4.1 split into 4.1a–d in `tasks.md`; 4.1a (anisotropy per tier), 4.1c (shadow catchers on the unlit ground)
  and 4.1d (AO already baked, recorded as a decision) done; 4.1b KTX2 deferred to open question 26.
- Skills used: `start`, `blender-3d-models` (its model contract settled 4.1d: no textures on authored models), `handoff`.
- Screenshot scripts (`render-diagnosis.mjs`, `walk-shots.mjs`) compared `high` and `low`: they showed lawn and river
  stripes in both tiers, so the stripes were already there and are not from the catchers.
- `validate-architecture.sh` reports 3 rule violations that were already on `main` (`engine/sky.ts`, two `setTimeout`s in `xr/`).

## 2026-12-08 — 15-render-quality task 4.3 (Claude Code, R13)

- New task 4.3 added and done: the lawn and river stripes were depth fighting of stacked ground layers seen from a far
  orbit view; the orbit near plane now scales with the camera distance (`orbitNear`, fast-check property test).
- Skills used: `start`, `handoff`. A scratch Playwright probe hid ground meshes one at a time to find the fighting pair.
- `validate-architecture.sh`: the same 3 pre-existing violations on `main`, none added.

## 2026-12-08 — 15-render-quality task 4.4 (Claude Code, R14)

- New task 4.4 added and done: city buildings (unlit shader) now cast sun shadows on the ground in worlds whose ground
  catches shadows; `walk-shots.mjs` fixed (system language, wrong Play button) and given `MW_HIDE` A/B shots.
- Skills used: `start`, `handoff`. A first A/B method (hiding the catchers) gave false negatives because `SunShadow`
  re-shows them; recorded in design.md and `docs/pitfalls.md`.
- `validate-architecture.sh`: the same 3 pre-existing violations on `main`, none added.

## 2026-12-08 — xr-check fix (Claude Code, R15)

- `xr-check.mjs` failed on the immersive start pose: a stale copy of `IMMERSIVE_START_Z_M` (−30 m, now 35); the
  script now reads `xr/constants.ts`. A second stale locator (two range inputs since the Volume slider) fixed by name.
- 30/30 IWER checks pass. Skills used: `start`, `handoff`. `validate-architecture.sh`: same 3 pre-existing violations.

## 2026-12-08 — 15-render-quality task 4.1b (Claude Code, R16)

- Open question 26 answered by the owner; `basisu` v1.60 built and installed. KTX2 twins of all surface textures with
  JPG fallback (`xr/textures/surface-texture.ts`), Basis transcoder in `public/basis/`; task 4.1 ticked.
- New asset test (every JPG has its KTX2) and `scripts/ktx2-check.mjs`; `xr-check.mjs` 30/30. Skills used: `start`,
  `handoff`. `validate-architecture.sh`: same 3 pre-existing violations.

## 2026-12-08 — xr-verify of the shared player (Claude Code, R17)

- New IWER script `xr-shared-player-check.mjs` (5 library round trips while playing, sync after return, VR on the
  returned world). It caught a real bug: the run's world seed was salted per play-page mount, so the city rearranged
  after a return mid-song; fixed with a per-page-load salt and a unit test. Skill `xr-verify` step 6 now names the script.
- Skills used: `start`, `xr-verify`, `handoff`.

## 2026-12-08 — Living City towers look check (Claude Code, R18)

- I44 towers seen in the Walk view at day, sunset and rain (GTX 960M); no material change needed. `walk-shots.mjs`
  gained `MW_SKY` (dev hook `__mwWeather`). Skills used: `start`, `handoff`.

## 2026-12-08 — plan and New York look checks (Claude Code, L17)

- Spiral and organic plans seen in the Walk view (no defect); plan URL note fixed (needs a town template). New York
  Skyline seen at street level; its overview checks need an Explore shot mode. Skills used: `start`, `handoff`.

## 2026-12-08 — New York overview (Claude Code, L18)

- `render-diagnosis.mjs --view` preset; New York seen from above, black blobs traced to horizon trees, birds and bridge
  pylons (hide-and-count). No code change to the world. Skills used: `start`, `handoff`.

## 2026-12-08 — quality pass (Claude Code, Q01)

- B1 audits re-run (clean); web lint to 0 errors; `validate-architecture.sh` green (pure engine colour helpers with a
  parity test against three, comment-aware DOM rule, explicit opt-out marker for non-sync timers; steering `tech.md`
  § 4 updated). Skills used: `start`, `handoff`.

## 2026-12-08 — tag v1.2.0, PICO shell APK (Claude Code, P1)

- Tag `v1.2.0` deployed. Spec `16-pico-port` created; `apps/pico/` (Kotlin, PICO Spatial SDK 6.3.4) hosts the web app
  in a spatial WebView window and builds on Linux. Skills used: `start`, `handoff`, PICO `pico-cli` and
  `pico-project-icon` (layered launcher icon with its quality checker).

## 2026-12-08 — PICO headset budget baseline (Claude Code, P2 task 2.1)

- `16-pico-port` 2.1: `make pico-budget` measures both worlds at `?quality=low`; Living City is 8.54 M triangles, 69 %
  of it the horizon, which makes task 2.3 mandatory. Skills used: `start`, `handoff`.

## 2026-12-08 — PICO phase P2 (Claude Code, tasks 2.2–2.7)

- `16-pico-port` P2 closed: headset tier at `?quality=low` (in-house QEM model LOD, horizon, mountains, street
  furniture; Living City 8.54 M → 473 k triangles, 109 → 96 calls), PICO CI workflow with env-only release signing,
  shared WebView setup + stock-Android probe checked on a real Android 14 phone, `?embed=pico` embed mode. Steering:
  `tech.md` (budget restored at `low`), `pico-android.md` (CI, signing). Skills used: `start`, `world-base`, `xr-verify`,
  `design-system`, `new-web-feature`, `handoff`.

## 2026-12-09 — Editor workspace browser check (Claude Code)

- Agent half of the M02 check (drop on world and plan, zone outline, 390 px, 2D plan, three themes) in Playwright;
  fixed the world stage containing block (panel hid the world dock) and the clipped Walk map on short worlds
  (size container). Skills used: `start`, `design-system`, `handoff`.

## 2026-12-09 — PICO web build in the APK (Claude Code, 16-pico-port 3.2 bundle part)

- `pico-bundle.txt` manifest from the web build, Gradle `-Pmelodiscape.webBundle`, `BundledWeb` / `BundlePolicy` serve
  hash-matched files from the APK. aapt silently dropped `_next/` (`<dir>_*` ignore rule) until the bundle set its own
  pattern; caught by diffing the APK against the manifest. Steering: `pico-android.md`. Skills used: `start`, `handoff`.

## 2026-12-09 — Stored AI layouts per song, template and plan; Whisper fix (Claude Code, 17-directed-layouts phase 1)

- New spec `17-directed-layouts` (requirements, design, tasks); tasks 1.1–1.9 done, one commit each. Skills used:
  `start`, `llm-provider`, `design-system`, `handoff`. Steering: `ai-models.md` (layout prompt and store).
- Tests that caught bugs: the town district engine test showed a district-only rotation made the whole centre a chapel
  (fixed: steps without a district stand everywhere); the live check script found the director rate limit counted
  stored reads (fixed: only model calls count). A live Whisper run found PyAV 19 broke every transcription.

## 2026-12-09 — Song layout editing in the player, lyrics chain, Blender jail (Claude Code, 17-directed-layouts phase 2)

- 17-directed-layouts 2.1–2.2 done (layout editor and AI world director in the World tab); 2.3 split out (place one
  object). 02-music-analysis 11 (Whisper `small` first, Muse Voice fallback). 13-authored-models 8.9 (snap Blender in
  the jail, faceless imports refused). Skills used: `design-system`, `new-web-feature`, `handoff`.
- A live headless-browser check found the arrow keys of a dock slider were taken by the seek shortcut (fixed with
  `data-own-arrows`); the full API run found the jail could not start a snap Blender.

## 2026-12-09 — AI layout quality from the live check, placing objects (Claude Code, 17-directed-layouts 3.1, 2.3)

- With the spend cap raised, the live check script showed Muse layouts naming 1–4 objects of 12, twins and landmarks
  in every district; fixed by prompt `layout-v4` and `complete_layout` (unit tests from the real replies). 2.3: drag
  an object onto the song's world. Spec 17 complete. A headless-browser check confirmed Place, drag and Undo.

## 2026-12-09 — Music forge, spec 18 phases 0–6 (Claude Code)

- Spec `18-music-forge` written from the plan, then 6 phases, one commit per task, one PR per phase (#50–#56).
- Property tests: forge timeline (monotonic, pure, bounded), build timeline (parts after their dependencies, house
  finished at the end), Hypothesis on the forge director. A field test found inward-wound meshes flipping the sign
  (normals now flipped by enclosed volume); a benchmark found the low tier mesher at 30–95 ms (now 5–7 ms).
- Steering: product rule "forge objects are original"; `apps/web/public/forge/` added to every never-read list.


## 2026-12-09 — 18-music-forge phase 8 (machine mechanics)

- Spec tasks 8.1 (drum pins, plucked teeth) and 8.2 (guide lines, growing cable) added and done.
- Property tests: pins and plucks over arbitrary melodies (tooth and angle bounds, the first note's pin faces the
  comb), cable growth monotone from 0 to 1 whatever the notes. A float-edge test caught `t = note + PLUCK_SEC` not
  reading exactly 0 (test now checks just past the decay).

## 2026-12-09 — 18-music-forge phase 9 (lighthouse, collection, VR tabletop)

- Spec tasks 9.1–9.4 added and done on `phase-F9-forge-collection`, one commit each.
- The lighthouse test caught the contract bound: spiral-stair angles over three turns broke `rotationY ≤ 7` (now wrapped).
- Lint caught `setState` inside effects in the new hook and the save state, and an older ref write during render.
- New backend context pieces followed skill `new-api-module` (port, use cases, SQLAlchemy + in-memory store, migration).
- Phase 10 (`phase-F10-forge-houses`): 10.1 cottage gable walls (found in the render artifact), 10.2 townhouse.

## 2026-12-10 — 18-music-forge phase 11 (`phase-F11-forge-place`)

- Spec tasks 11.1–11.2 added and done, one commit each; skills `start`, `handoff` loaded automatically.
- Tests caught the catalog's file guards: `/models` existence and GLB-parse tests now skip `forge_*` models, which are
  made in code or served from `/forge`.
- The transform step caught a name clash: the editor already had a `place` function, so the new prop is `forgePlace`.
- No steering change.

## 2026-12-10 — 18-music-forge phase 12 (print and handle)

- Spec tasks 12.1–12.3 added and done on `phase-F12-forge-print`, one commit each.
- tsc caught possibly-undefined indexes in the print test (fixed before push); a property test (fast-check) bounds
  the handling scale and keeps the pose finite.

## 2026-12-10 — 18-music-forge phase 13 (collectible figurines)

- Skill `blender-3d-models` loaded automatically; four preview rounds (eyes buried in the head, hair shell over the
  face, warped staff and pauldrons found on the previews and fixed).
- A reference image of third-party characters was declined as content (requirement 4.1); its style was applied to
  the original cast and one new original figurine.

## 2026-12-10 — Backlog B1: dependency audit re-run (Claude Code)

- Skills `start` and `handoff` loaded automatically; no spec task was free for an agent.
- `scipy` had been added after the 2026-12-08 audit, so `pip-audit` (101 pinned API packages, torch excluded) and
  `pnpm audit --prod` were re-run: no known vulnerabilities. Recorded in `docs/security-review.md`.

## 2026-12-11 — 18-music-forge phase 14 (faces, spray can, encore)

- Skills used: `blender-3d-models`, `start`; new skill `forge-figurine` (`.kiro/skills/forge-figurine/SKILL.md`, listed in
  `rules.md`): proportion and clothing data, attachment rules, sway, encore tables, judging steps.
- Steering messages handled live: a spray can that paints the figure instead of an automatic colouring, and a dance /
  powers encore per figurine while the music goes on.
- A detachment checker (`scripts/blender/check_figurine.py`, `make forge-check`) found floating lips, nose, whistle, sword,
  feet and spikes that the previews had not shown; all fixed. Browser shots through Playwright (`apps/web/scripts/forge-shot.mjs`).
- Faces rebuilt as one sculpted and painted skin surface after comparing with 24 downloaded reference models; each
  round was judged on head close-ups (a band across the cheeks was traced to its cause by removing one feature).

## 2026-12-11 — Private chibi reference rebuild workflow

- Skills used: `start`, `blender-3d-models`, `forge-figurine`, `design-system` and `xr-verify`.
- Added the generic `chibi-reference-rebuild` skill and registered it in `rules.md`: rights/storage gate, normalized
  front/rear measurements, rebuild threshold, silhouette-first geometry order, hood/cape/mask recipes, multi-view
  iteration, local-only viewer checks and completion gates.
- The private generator and GLB remain under the git-ignored `docs/reference/` tree. Three front/3q/rear preview rounds
  replaced the spherical hood, protruding eyes, tube folds, flat tunic and overlapping hand pose with measured cloth,
  inset mask panels, one connected cape, a readable open gauntlet and bounded base details.
- The workflow explicitly separates private studies from product figurines; protected names, costumes and likenesses
  never enter the original forge cast or public assets.
- The skill was refined after a fourth render pass exposed two framing traps: base pipes projected below the plinth and
  a belt pushed too far forward hid its buckle. Both are now explicit checks.

## 2026-12-11 — Private hood and face correction

- Searched and reviewed external Blender skills before global installation. Added `chibi-style`, `character-artist`,
  `blender-sculpting`, `reference-to-3d`, `reference-analysis-validator`, `orthographic-registration` and
  `contour-to-mesh`; no downloaded code or model entered the repository.
- Applied their silhouette-first guidance only to the ignored private study: separate hood contours, a flatter layered
  face and a shallower eight-station rear shell. A dark crown-crease experiment was rejected during visual review.
- Validation found all 208 parts attached. The desktop and 390×844 mobile viewer passed without console warnings or
  horizontal overflow after five navigation cycles. Exact overlay and IoU remain blocked until reference image files
  are provided outside chat.

## 2026-12-11 — Private hood and face reconstruction passes

- Reworked the ignored private study through nine additional corrective passes: open cowl instead of a closed tube,
  a shorter rear shell, shallower mask layers, narrower centre lock and nose, then an integrated chin root.
- Every pass produced front, three-quarter, true-profile and rear-three-quarter Blender captures; final app capture
  used `forge-shot.mjs`. The attachment check passes at 208 parts in 28 clusters.
- The user requested exact photo matching and a final commit/push. Exact scoring remains impossible without source image
  files: the chat images cannot be registered, masked or overlaid. Only generic session documentation is committed and
  pushed; all private assets remain ignored.

## 2026-12-10 — Private v14 chibi rebuild (Claude Code)

- Loaded `chibi-reference-rebuild`; reference images saved privately, so front comparisons now use the real source.
- Found a helper pitfall: `Builder.torus(axis="Z")` draws a vertical hoop; the private generator uses its own ring.
- Full silhouette-first rebuild over six render passes; attachment check and local viewer capture pass. Private assets
  stay ignored; only this log and the handoff are committed.

## 2026-12-10 — Private v15 face and folds; 3D skills updated (Claude Code)

- Owner feedback pass: face re-measured in face fractions, cloth folds on hood, chaperon, cape and tunic.
- Skills updated: `chibi-reference-rebuild` (save chat images privately, profile-slab and torus-axis rebuild triggers,
  closed hood shell, folds table, face fractions, two new quality gates), `blender-3d-models` (torus axis limit),
  `forge-figurine` (thick sheet cloth over pleat tubes). Found six product `torus(axis="Z")` calls, left for approval.

## 2026-12-10 — Private v16 face details (Claude Code)

- Owner feedback on brows, nose, eyes, cheeks and forehead. Head close-up renders compared with a same-size crop of the
  source; seven features redrawn as rounded plates. `chibi-reference-rebuild` gained the face close-up checklist,
  the pillow-plate rule and the z-fighting and edge limits.

## 2026-12-10 — Private v17 skull-like jaw (Claude Code)

- Owner sent a full-size helmet photo as a structure reference. Mask lower face rebuilt with separate jaw plates,
  seams and rivet lines. `chibi-reference-rebuild` now separates structure references from proportion references and
  documents the skull plate map for armoured masks.

## 2026-12-11 — Private v18 sculpt pass and PBR (Claude Code)

- The primitive blockout had plateaued. A headless sculpt pass now runs over it:
  - voxel remesh per material;
  - Taubin smoothing;
  - brushes as vertex maths, because Sculpt Mode crashes headless;
  - colour transfer;
  - PBR materials.
- Recorded in `chibi-reference-rebuild` § 8b and `blender-3d-models` § 5d.
- Lessons:
  - thin cloth needs flat colour after remesh;
  - metal needs an environment map;
  - the attachment check misreads fused islands.

## 2026-12-15 — Spec 19 phase G3: engine bench, gallery ids, colour, method (Claude Code)

- Tasks 2.1–2.3 and 2.5–2.7 of `19-chibi-pipeline-v2`:
  - engine adapters, with Hunyuan3D-2mv through its Space chosen by the owner;
  - `/chibi` ids and URL selection;
  - `paint_views.py` colour projection with a TripoSR prior;
  - `generate.py` one-command pipeline and `METHOD.md`.
- Steering: the `chibi-figure` row of `rules.md` now points to `METHOD.md`.
- Tests that caught bugs:
  - the palette-snap test showed washed-out prior colours landing on the grey, fixed by matching the Lab distribution first;
  - a silent `import bpy` hang was traced to a dead GVFS mount (pitfall in the handoff and SKILL.md).

## 2026-12-16 — Claude Code, spec 19 tasks 2.12–2.13 (part modellers)

- Specs and tasks: 2.12 (head part by part on the grid sheet: skull imagined under the hair, hair, ears, eyes, mouth,
  collar) and 2.13 (body part by part: torso, arms, hands, fingers, legs, shoes, clothes, plinth; export, printable STL).
- Steering: 12 specialist skills added to the `rules.md` skills table (`chibi-skull` … `chibi-clothes`).
- Tests that caught bugs (`tests/test_parts.py`):
  - the drawn-figure test found the eye search taking the hair beside the forehead for eyes, fixed by excluding the
    highest dark mass;
  - the STL check found 72 non-manifold edges from two parts' caps on one plane (neck and collar), fixed by ending
    the neck 0.02 inside the collar.

## 2026-12-16 — Claude Code, spec 19 task 2.14 (hairline and ears)

- Task 2.14 done: hairline all around from both panels, temples, colour by class, ears rebuilt.
- Steering: skill `chibi-hairline` added to the `rules.md` table.
- Checks that caught bugs: the bare-scalp check (0.106 with the first probe, 0.001 after), the ear checks in `head.json`;
  a slice debug showed the profile's HAIR class leaving holes in the curls (a bald window at the temple).

## 2026-12-16 — Claude Code, spec 19 task 2.15 (head optimisation)

- Task 2.15 done: skin head under the side hair, forehead skin, superellipse-radius margin, face base, crown, occiput.
- Skills updated: chibi-skull, chibi-hairline, chibi-hair, chibi-eyes, chibi-mouth, chibi-figure § 7.
- What caught the bugs: a shaded depth map of the skull field (no mesher) showed the ear-to-ear band and the hollow
  forehead; clay renders of the hair alone showed the rings came from the hair, not the skull.

## 2026-12-16 — Claude Code, spec 19 task 2.16 (head fixes)

- Task 2.16 done: profile eye erased before projection, cheek width kink, collar around the neck, sculpted curls.
- Skills updated: chibi-eyes, chibi-hair, chibi-clothes, chibi-figure § 7.
- What caught the bug: a panel-share map (each panel painted a pure colour through the real projection) showed the
  "line" was a colour from one panel, not geometry; a fix that changed nothing revealed it ran after sampling.

## 2026-12-16 — Claude Code, spec 19 task 2.17 (mouth and lower face)

- Task 2.17 done: lower face outline and round chin, face-row warp, lips rebuilt as a volume plus mesh detail.
- Skills updated: chibi-mouth (rewritten), chibi-skull, chibi-figure § 2d and § 7; steering rules.md skill table.
- What caught the bugs: the front render's silhouette read per row against the face panel framed identically (the
  "kink" was the ear band, not the outline); the mesh's centre line compared with the profile's front line (the lips
  were in place, the lighting misled); a Lab sample across the lips (the red class missed their ends).

### 2026-12-16 — spec 19 task 2.18 (Claude Code)
- Chibi gen 8: horizontal bosses between cheek and face removed (`skull.face_width`, nose sigma); per-angle review
  logged in the chibi-figure skill. Skill `chibi-skull` updated (step 1d, pitfalls) and its rules.md row. No hook
  fired; 72 tests OK, validate-architecture OK.

### 2026-12-16 — spec 19 task 2.19 (Claude Code)
- Chibi gen 8: shelf from the eyes to the ears removed (`skull.skin_width`: the photo's skin run, not the outline
  with the side hair). Skill `chibi-skull` 1e. No hook fired; 72 tests OK, validate-architecture OK.

### 2026-12-16 — spec 19 task 2.20 (Claude Code)
- Chibi gen 8: every angle fixed (curls, ears' back, nape, temples, profile eye fill) and an automatic per-row check
  (`skull.check_rows`) that would have caught the last two owner reports. Method choice recorded in chibi-figure.
  No hook fired; 74 tests OK, validate-architecture OK.

### 2026-12-16 — spec 19 task 2.21 (Claude Code)
- Chibi gen 8: temples and nape fixed (skin narrow behind the ear, curved nape, nape colours blended, curls on the
  hair's own surface). No hook fired; 74 tests OK, validate-architecture OK, row check 0 rows.

### 2026-12-16 — spec 19 task 2.22 (Claude Code)
- Chibi gen 8: side hair and fringe edge (side hair meshed from its edge, curls to the fringe's edge without holes).
  No hook fired; 74 tests OK, validate-architecture OK, row check 0 rows.

### 2026-12-16 — spec 19 task 2.23 (Claude Code)
- Chibi gen 8: forehead no longer leans into the fringe, neck root fills the pocket under the ear. No hook fired;
  74 tests OK, validate-architecture OK, row check 0 rows.

### 2026-12-16 — spec 19 tasks 2.24-2.25 (Claude Code)
- Chibi gen 8: skin colour (back exposure, soft class maps, ear backs, neck) and the body (shoulder slab removed,
  arms, hands with fingers, shoes). No hook fired; 76 tests OK, validate-architecture OK, row check 0 rows.

### 2026-12-16 — spec 19 task 2.26 (Claude Code)
- Chibi gen 8: colour without the photo's light (`volume.delight`, new steering in chibi-figure § 2d 4b), shirt collar
  as stand and fall, vest strap over the arm, knitted vest back, straight trousers. No hook fired; 77 tests OK
  (new `DelightTest`), validate-architecture OK, row check 0 rows.

### 2026-12-16 — spec 19 task 2.27 (Claude Code)
- Chibi gen 8: the shirt collar built with the body on the vest's surface, armhole over the sleeve's top, one skin
  tone round the neck. No hook fired; 77 tests OK, validate-architecture OK, row check 0 rows.

### 2026-12-17 — spec 19 task 2.28 (Claude Code)
- Chibi gen 8: the shirt collar folded over its stand like the reference, on its own fine grid. No hook fired; 77
  tests OK, validate-architecture OK.

### 2026-12-17 — spec 19 task 2.29 (Claude Code)
- Chibi gen 8: collar fold as a swept section, shirt placket in a wide ribbed V, egg-shaped armhole. No hook fired;
  77 tests OK, validate-architecture OK.

### 2026-12-17 — spec 19 task 2.30 (Claude Code)
- Chibi gen 8: the open shirt collar (one opening line through collar and shirt, broad wings, placket and buttons).
  No hook fired; 77 tests OK, validate-architecture OK.

### 2026-12-17 — spec 19 task 2.31 (Claude Code)
- New skill `chibi-garment-patterns` (listed in steering rules.md) and `ai/parts/garment.py`: collar from its sewing
  pattern folded on the neck; the shirt assembled (body, sleeves, collar, plackets, buttons). 83 tests OK,
  validate-architecture OK. No hook fired.

### 2026-12-17 — spec 19 task 2.32 (Claude Code)
- Chibi gen 8: the collar sewn on the shirt's opening (roll line down to the front, stands on the plackets).
  83 tests OK, validate-architecture OK. No hook fired.

## 2026-12-17 — spec 19 task 2.33 (Claude Code)

- Collar measured on an X, Y and Z grid in head units (`ai/axis_grid.py`), photo and orthographic render framed
  alike; garment.py resized from the tables. Steering: the grid made mandatory in chibi-garment-patterns and
  chibi-figure. 83 tests OK.

## 2026-12-17 — spec 19 task 2.34 (Claude Code)

- The collar laid on the vest (trunk and vest surface, wrap back onto the chest, edge draped), checked on the
  X, Y and Z grid (`ai/axis_grid.py`). Steering: chibi-garment-patterns § What failed. 83 tests OK.

## 2026-12-17 — spec 19 task 2.35 (Claude Code)

- Chest depth per row from the profile panel; collar spread ramp and wrap pull reworked; checked on the X, Y and Z
  grid. Steering: chibi-torso, chibi-garment-patterns. 83 tests OK.


## 2026-12-17 — spec 19 task 2.36 (Claude Code)

- Collar fronts laid on the chest (`ChestTable`, fixed lay angle, smoothstep blend): points within 0.01 head of the
  photo on the X, Y and Z grid. Steering: chibi-garment-patterns § What failed, chibi-figure log. 83 tests OK.

## 2026-12-17 — spec 19 task 2.37 (Claude Code)

- Collar stand leaning back to the neck and a sharp point on the fall's edge: profile within 0.018 head of the photo.
  New property test on the fall's outer edge (the point's corner). Steering: chibi-garment-patterns. 84 tests OK.

## 2026-12-17 — spec 19 task 2.38 (Claude Code)

- Collar sides dropping out from the stand as a cone, smoothed where it meets the chest lay: collar top at the sides
  within 0.02 head of the photo. Steering: chibi-garment-patterns § What failed. 84 tests OK.

## 2026-12-17 — spec 19 task 2.39 (Claude Code)

- Collar pinches traced by the sheet's largest second difference along the collar (0.08 at the chest lay's start)
  and removed (0.008); the sides' cone kept to the front sides. Steering: chibi-garment-patterns. 84 tests OK.

## 2026-12-17 — spec 19 task 2.40 (Claude Code)

- `gallery_version.py` (+ tests): one version to every gallery folder an API reads, 3 latest kept, git-tracked
  versions protected. Body crotch read near the centre line (0.14 head higher). Steering: chibi-leg, chibi-figure,
  chibi-garment-patterns, env.md. 84 + 7 tests OK.
## 2026-12-23 — spec 19 task 2.41 (Claude Code)

- Anatomical modeller `ai/morpho/`: real head under the paint, strand curls, knitted vest, jointed hands. A test on the
  profile caught a forehead 6.7 px too far forward. Steering: rules.md (chibi-figure row), chibi-figure § 2e; the
  "never publish a private likeness" rule removed from the chibi skills at the owner's request. 94 tests OK.

## 2026-12-23 — spec 19 task 2.42 (Claude Code)

- The other chibis (generations 1 to 5) through `ai/morpho/cast/`, scored against their references, added to `/chibi`.
  The clay view from the back caught a hand cut off from its forearm. Steering: chibi-figure § 2e.

## 2026-12-24 — spec 19 task 2.43 (Claude Code)

- Faces of generations 8 and 5 fitted on a control board (panel and model on one grid). The board showed the profile panel
  drawn at another scale than the front one, the cause of the side view's gaps. Empty gallery generations 6 and 7 removed.
  Steering: chibi-figure § 2e.

## 2026-12-24 — spec 19 task 2.44 (Claude Code)

- Generation 5 rebuilt against all five views of its sheet. The new `morpho.panels` showed that the sheet's own drawings place the chin 14 % of a
  head apart; clay renders showed a crease that colour hid. Steering: rules.md (chibi rule and row), chibi-figure split into one path
  (125 KB to 11 KB) plus PROMPTS, DIAGNOSIS, LEGACY and LOG, a pointer in the 14 part skills, spec 19 requirements 4.6 and 4.7.

## 2026-12-25 — spec 19 task 2.53 (Claude Code)

- New skill `chibi-animate`: one skeleton for every chibi, moves written as numbers, two powers and an ultimate per character. Its checker found props 0.2 to 0.3 under
  the floor that the pictures had not shown. Steering: a row in rules.md, a pointer in chibi-figure.
- Powers with light (task 2.54): the skill's rule "look at it in the real viewer, at the sign, the blow and the end" found what strips could not show: every stored figure was modelled inside out. Now a tool, a
  test and an exporter step.

## 2026-12-25 — spec 19 tasks 2.55 to 2.62 (Claude Code)

- Eight more figures or poses that move, a wardrobe shared by all, an original teleporter, an arena page. A picture of the page showed a colour laid on the straps instead of the
  tunic: points were counted, not surface; now a test. Steering: chibi-animate §§ 5b to 5g.
- Memory for agents that start with none: one card per generation, an index, a search, and a test that fails without the card. Steering: rules.md (chibi rule), chibi-figure `memory/`.
- Two more figures from pictures that belong to others (kept out of git, "not MIT"), dragons drawn as in Japanese animation by the viewer's shader, and a recipe any agent can replay from the picture to the
  arena: a test fails when it names a script that is not in the repository. Steering: rules.md (chibi rule), chibi-figure `memory/RECIPE.md`, chibi-animate §§ 5h, 5i.

## 2026-12-26 — spec 19 task 2.67 (Claude Code)

- New skill `chibi-cinema`, invoked by itself: light, detail, camera and films of every chibi, with the values that were wrong first and why. Decision 010 compares the usual video tools with what an agent
  can drive for free. A picture of the arena showed a frozen move filmed from the wrong place and stairs on the outlines: both now corrected at the source. Steering: rules.md (table of skills).

## 2026-12-26 — spec 19 task 2.68 (Claude Code)

- New skill `chibi-decor`, invoked by itself: a place for each character, from free photographs to one small file. A first set took more than ten minutes to compute; fewer samples and the denoiser
  made it a matter of minutes. Its rules (nothing near where they fight, weight, limits) are tests on the committed files. Steering: rules.md (table of skills).

## 2026-12-26 — spec 19 task 2.84 (Claude Code)

- New skill `making-stage`, invoked by itself: a song that sculpts and paints a chibi or puts an object together. The rule that held it together was written first: every picture is a pure function of
  the time of the song. Nine moments looked at instead of one found the framing faults. Steering: rules.md (table of skills).

## 2026-12-26 — spec 19 task 2.88 (Claude Code)

- Skills `realistic-objects`, `city-plan` and `pro-render` followed for a haunted town: the memory cards gave the kit to start from, the look rounds found what tests could not (houses with their back to the
  street, an advert read at every corner). Both are now rules and tests. Steering: `WIRING.md` § 1b, faults in both skills, card 2.88.

## 2026-12-26 — spec 19 tasks 2.90 to 2.93 (Claude Code)

- Skills `realistic-objects`, `world-landscape` and `pro-render` followed for clouds, zoo, funfair and sea life; one commit and one memory card each. Looking at each model **in its world** found what no test
  could: 62 wrecks in one sea, sharks frozen on the horizon, towers with windows under water, feet of the funfair under the lawn. Each is now a rule in the engine with a test. A new test on the track of the
  coaster found a loop one step too long. Steering: `WIRING.md` § 1c, cards 2.90 to 2.93.

## 2026-12-27 — spec 19 tasks 2.94 to 2.96 (Claude Code)

- Skill `realistic-objects` followed for sixteen things that sail and fly; one memory card a task. The test of the weight of the catalogue stopped the new models at 219 MB: the limit was kept and our own hulls
  lightened, each compared side by side; two that went too far were seen from the seat, not from outside. Steering: `WIRING.md` (tour craft, fleet), cards 2.94 to 2.96.

## 2026-12-27 — spec 19 tasks 2.97 and 2.98 (Claude Code)

- Skill `realistic-objects` followed for ten posts of pilots, each looked at from its seat, then in a true town. A test written for the propellers found blades inside a cowl and a strut through a duct; the picture
  of a ride found the wrong aeroplane over the town. Steering: `deck_kit` in `SKILL.md`, `WIRING.md` § 1, 3 and 6, card 2.98.
- Skill `realistic-objects` followed again for the inside of the aircraft (needles, walls, places to walk), then `design-system` for the controls of a game on desktop and phone: the real page, looked at in both, showed what the
  tests could not (stick over the map, list over the road). Steering: `people_kit` in `SKILL.md`, `WIRING.md` § 6, cards 2.99 to 2.101.

## 2026-12-28 — phase O1, a lighter project with the same pictures (Claude Code)

- Five commits: one copy of each heavy chibi file, only what the camera sees, models compressed on the wire, no catalog fetched ahead on small devices, a player clock at 20 renders a second.
- Property test: `lod-twins.test.ts` (any camera, any town: no instance seen by the camera is ever left out). It found no bug; the pixel comparison (`scripts/cull-check.mjs`) confirms it on the real graphics card.
- Steering changed: `tech.md` (every device is a target, "draws less" is proved by pixels), `infrastructure.md` (compression of GLB). Skills changed: `chibi-gallery` (one copy of each heavy file), `xr-verify` (step 7).

## 2026-12-28 — phase O2, the look of a game (Claude Code)

- `docs/game-dev-terms.md` (71 terms) compared with the code: seven were missing in the worlds and are now switches of `lighting/look.ts` (spec 15 tasks 5.1 to 5.5).
- Property tests: `sun-shadow.test.ts` (the box holds the walker at any height and look), `lens.test.ts` (sun on the picture always finite), `grass.test.ts` (a lawn drawn from above has no hole). They found no bug; the switches
  term by term (`look-shots.mjs --each`) found two: a grid drawn by the contact pass, and lamp pools lit at noon while the song was paused.
- Skills used: `pro-render`, `world-landscape`, `xr-verify`; each has a new line of memory.

## 2026-12-29 — phase O3, a world for every device (Claude Code)

- Spec 15 tasks 6.1 to 6.6, from measures on the owner's phone and computer: Living City three to seven times faster on the phone, twice on the computer, a third of the memory, the same picture.
- Property test: `detail.test.ts` (levels never out of bounds for any screen and lens). Tests of the behaviours that were wrong: sharpness at three pictures a second, asked again after a change of view, no `discard` in the program of a wall.
- What the pictures caught and the tests did not: black shutters and flat trees on the light tier, a white plain. What the phone caught and the computer did not: the sharpness that never fell.
- Skills used: `pro-render`, `xr-verify`; both have new lines.

## 2026-12-29 — spec 19 task 2.114, vehicles built like in a workshop (Claude Code)

- The song that builds a car now starts with the engine and ends with the lamps: nine running gears drawn after photographs, car bodies cut in true panels, a room one can see in.
- What the pictures caught and the tests did not: the joint of a windscreen 2 to 4 cm in the air above the roof, dotted panel lines, a body assembled in three seconds. Tests: `mechanics.test.ts`, `cut.test.ts`.
- Skills used: `making-stage`, `realistic-objects`; both have new lines.

## 2026-12-30 — spec 19 task 2.115, an inside for every vehicle (Claude Code)

- Ships, aircraft, the metro and the cable car are now built by a song like the cars: engine first, then bones cut to the shape of the model, then the skin sheet by sheet. Fourteen files, eight trades.
- What the pictures caught: bright dotted seams between two sheets (a rounding of the shader, not a frame coming through), an engine hidden behind its frames, sails out of the picture. Tests: `machines.test.ts`, `cut.test.ts`.
- Skills used: `making-stage`, `realistic-objects`; both have new lines.

## 2026-12-30 — spec 19 task 2.116, clothes that do not follow the hand (Claude Code)

- The owner saw a yellow coat rise with the hand "like a flying squirrel". Weights were not the cause: sleeve and side were one surface. The mesh is unpicked and closed by a tool, and ten finished figures were mended in place.
- What the pictures caught: a boot through a long coat in a somersault, a figure already painted at the first chapter of its own making. Tests: class `Sleeves` in `chibi-animate/tests/test_motion.py`.
- Skills used: `chibi-animate`, `chibi-figure`, `making-stage`; the first has a new section (5k).

## 2026-12-30 — spec 19 task 2.117, Tany, the listener (Claude Code)

- A chibi after a character sheet, with powers of the earth drawn from one idea (she listens to the ground). Face measured on the sheet and compared side by side, three rounds.
- What the pictures caught: a black giant (a soft glow in the same mesh as stone), columns seen through the floor, a mountain without a neck. What the tests caught: an ultimate that made the rival wait 4.5 s, a rival standing too far.
- Skills used: `chibi-figure`, `chibi-animate` (new § 5h2), `chibi-decor`, `chibi-gallery`.

## 2026-12-30 — spec 19 task 2.118, Tany's stones in real matter (Claude Code)

- The owner found her powers too much like a cartoon beside the others. Flat tones and ink are gone: a lit material with shadows (`xr/chibi-stone.ts`) and new meshes (`motion/earth.py`).
- What the pictures caught: needles like cones, painted cracks, a head band in the air, crystals with no two faces apart. Compared with another character's powers, plain and in cinema mode.
- Skills used: `chibi-animate` (§ 5h2 rewritten), `chibi-cinema`.

## 2026-12-30 — spec 19 task 2.119, armpits and skirts in the great moves (Claude Code)

- The owner asked for the last two faults of 2.116. Looking at the real clips instead of plain poses showed that both were larger than reported: legs that crossed in somersaults wrung skirts and coats into a ball.
- What the pictures caught and the numbers did not: teeth along a hem, a lining through its coat, a hole in a new seam. Now measured: `cloth.twist`, `cloth.hung`. Tests: class `Hanging`, `chibi-wardrobe.test.ts`.
- Skills used: `chibi-animate` (new section 5l), `chibi-figure`.

## 2026-12-30 — spec 20 phase B and task C.1, the duel becomes a game (Claude Code)

- Tasks B.2 to B.9 and C.1. The spec was written before the code (requirements 5 to 8 from a research with sources), then one commit a task. B.10 (headset) was cut out of B.9.
- What tests found and nobody saw: the loop of the dazed move did not close; the mirror of a fight must mirror the held buttons; the computer never used its ultimate, because the gauge filled too slowly for anybody (one match in six, now one in two).
- What pictures found: a phone measure that had clicked the wrong button and timed the demonstration; an opponent who stood still during an ultimate; the end panel over the winner.
- Skills used: `chibi-animate` (§ 5m, short moves), `chibi-gallery`, `new-web-feature`, `design-system`, `handoff`.

## 2026-12-30 — spec 20 task C.2, rooms and signalling (Claude Code)

- New backend context `duels` with the skill `new-api-module`: contract first, then domain, ports, use cases, two adapters (memory, Redis) held to the same tests.
- What a test of types found: the generated web contract of a message union was `any`. The generator now writes a zod union told apart by one field.
- What two real workers found and the tests did not: closing a line whose device had already hung up was an error in the log. Fixed, with its test.
- Steering changed: `api-specs.md` (WebSocket rules), `infrastructure.md` (rooms in Redis, `--ws-max-size`), `env.md` (`DUEL_ICE_URLS`).
- Skills used: `start`, `new-api-module`, `handoff`.

## 2026-12-30 — spec 20 tasks C.2b to C.4, two devices, one fight (Claude Code)

- The relay question went to the owner with its three ways and their prices; the answer (ours, then Cloudflare's beside it) is in `docs/open-questions.md` 33 and requirement 8.11.
- What a false network found: a `start` lost while the line was cut, a stop said to nobody, a letter of an older call taken for a new one. Each has its test in `room.test.ts`.
- What two real browsers found and no test did: one player frozen, the other told "they left". Changing one condition at a time led to a loop of pictures that never started again after a load; it is now a class with its own test.
- A measure that proved nothing was thrown away: the line was at 56 ms, not 100. The script now sets the delay during the fight, refuses a line that is too good, and a control at 250 ms must fail.
- What the real phone found: "the same network" is not enough, the home Wi-Fi keeps its devices apart.
- Skills used: `start`, `new-api-module`, `new-web-feature`, `design-system`, `handoff`, `deploy-ovh`.

## 2026-12-31 — spec 20 phase M, tasks M.1 and M.2, moves and a film (Claude Code)

- Research first (about eighty pages, what could not be read is said), then rules for the whole repertoire, then three moves and one combo to show before the rest.
- What a script found and no eye did: five of the first twenty-five combos did not hold; a heavy blow pressed after two low ones became a duck, because the direction of a blow counted as a step.
- What pictures found: on an upright phone the camera was under a wave of the set; a loser lying out of the picture.
- Skills used: `start`, `chibi-animate` (§ 5m), `chibi-cinema`, `handoff`.

## 2026-12-31 — spec 20 phase M, tasks M.3 to M.9 (Claude Code)

- 77 short moves and 6 for each character, two more buttons (Punch, Kick), 35 combos, five tempers for the computer, a floor that breaks, training that shows and counts.
- One list of combos feeds training, computer and tests; the rules find when to press. A change of one number is then a command, not a day.
- What a search found and no match did: the largest combo there is (451 of 1500), by trying every blow after every blow.
- What pictures found: a body that stood up in the middle of a throw. What a test on a phone's touch found: presses too short to be read.
- Skills used: `start`, `chibi-animate` (§ 5m), `chibi-cinema`, `design-system`, `review-change`, `handoff`.

## 2027-01-01 — spec 20 phase N, the whole public cast in the duel (Claude Code)

- Seven more light fighters and fourteen lighter sets; the menu by portraits, with an opponent left to chance.
- What pictures found and no number did: fireflies gone, doors with eight sides, field lines with corners. What the rules found: two combos Lokanga cannot do, which training would have asked for.
- A premise checked before the work: the sets of the two first fighters had never been lightened; all were done together and the requirement was corrected.
- Skills used: `start`, `chibi-animate` (§ 5m), `chibi-decor`, `chibi-gallery`, `design-system`, `handoff`.

## 2027-01-02 — spec 20 phase O, all fourteen in the duel (Claude Code)

- The five figures only moderators saw (Thor, Jack, Sakamanga, Landy, Tany) have a light fighter and may be picked by everybody, for the duel alone: the owner's decision, their rights told one by one before he answered.
- The work began in a session that stopped before its first commit: its edits were played again from its record, one script after the other, each checked before the next.
- What pictures found and no number did: a goatee that was a black patch, stripes under the fur, dragons without legs, and, only from near, smeared mouths and a brow gone. The last cost 70 kB to cure: triangles are cheap in the file, pictures are not.
- No browser could be used: the real viewer was drawn by Node, in software, to compare the full and the light models.
- Skills used: `start`, `chibi-animate` (§ 5m), `chibi-gallery`, `making-stage`, `handoff`.
- Same day, after the owner looked for the grid online: the tag `v1.12.0` was on the commit of `v1.11.0`, so the old version had been deployed again. Then the place chosen by pictures and combo tips while one chooses (O.7).
