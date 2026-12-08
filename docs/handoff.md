# Handoff

> **Date:** 2026-12-08 · **Last updated by:** Claude Code (PICO P2, task 2.1)
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).
> Previous sessions: `docs/handoff-archive/<YYYY-MM>.md` (not read by default).

Resume line for a new session or agent:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- Branch `phase-P2-pico-linux` (from `main` at `622bad0`), last commit = task 2.1 + this handoff; not pushed yet (push and PR at 2.7). Clean tree.
- Tests: `make pico-budget` reruns the baseline; arch ✓; `make pico-test` 5 pass, `make pico-apk` builds; web: 969 + 128 vitest, `tsc`, `eslint` 0 errors, arch ✓.
- Dev: web `next dev -p 3001`, API `DATABASE_URL='sqlite+aiosqlite:///.data/dev.db' make dev-api` (port 8000). `MW_ANGLE=vulkan` for the GPU.
- Push: `git -c credential.helper= -c 'credential.helper=!gh auth git-credential' push origin <branch>`. Older notes: `docs/handoff-archive/2026-12.md`.

## 2. Last session (2026-12-08, Claude Code, PICO P2 task 2.1)

- New `apps/web/scripts/budget-baseline.mjs` + `make pico-budget BUDGET_URL=http://localhost:3001`: draw calls,
  triangles, geometries, textures, JS heap of the default world and Living City at `?quality=low`, Overview + Walk,
  plus the 15 heaviest meshes. Table in `.kiro/specs/16-pico-port/design.md` § Budget baseline; shots in `docs/screenshots/budget/`.
- Default world is within budget (31 calls, 77 k triangles). Living City: 109 calls, **8.54 M** triangles.
- The **horizon** (`horizon-view.ts`: far hills, forest, mountains) is 69 % of Living City's triangles (5.86 M);
  car GLBs 11 % (~33 k triangles each), buildings 6 %. So task 2.3 (horizon impostors) is needed, not optional.
- Instanced meshes are not frustum-culled: Walk draws the same triangle total as the Overview.

## 3. Next actions

00000000. **Agent** — spec `16-pico-port` P2 on branch `phase-P2-pico-linux`: task **2.2** (Living City cuts: car low LOD at `low`, building/tree caps via `townInstanceCap`, merge lamps/territory) then **2.3** (horizon impostors, `horizon-view.ts`, needed: 5.86 M triangles), then 2.4 → 2.7. Read tasks.md § Phase P2 and design.md § Budget baseline; skills `world-base`, `xr-verify`; rerun `make pico-budget` for before/after.
0000000a. **Human** — PICO task 1.3 when a Windows SSD / Mac / headset is available (emulator spike G6); gates G1–G3 (open questions 27–28, developer account).
0000000. **Agent/Human** — editor workspace (PR phase-M02): check by eye in a real browser: dropping an object on the 3D world, zone outline on the 3D ground, /editor at 390 px, the 2D plan at 1280 px, three themes (`design-system` checklist). Enable `BLENDER_ALLOW_SCRIPTS` only after answering `docs/open-questions.md` row 25.
000000. **Human** — phase RQ of `docs/improvements/v01-ride-view-next.md` (ride in VR) needs a Quest 3; listen to the R10 sound.
000. **Agent** — `docs/backlog-agent.md` next free item (spec 14 phase 8 left: 8.9, Quest, human; spiral/organic seen in L17).
0a. **Human** — New York Skyline on a Quest 3 (traffic cost); the agent checks are done (L17 street level, L18 overview).
1. **Human** — roadmap Phase 0: OVHcloud instance + bucket, `META_API_KEY`, AWS Bedrock access. New demo song (optional):
   `scripts/analyze_file.py`, then replace the analysis JSON, `demo-song.ts` **and `DEMO_AUDIO_HASH`** (`director/domain/demo.py`).
2. **Human** — roadmap 8.1–8.3 deploy: `infra/README.md` § Deploy (`DRY_RUN=1` first), verify with skill `deploy-ovh`,
   cron + one backup, then replace `TODO(deploy)` in `README.md` / `docs/submission.md`; set `MODERATOR_EMAILS=` first.
3. **Human** — checks on the public URL: `06-template-store` task 7 (real e-mail, cross-user), `05-ai-world-director`
   task 7 (real Muse / Bedrock; if Muse rejects `response_format` json_schema, drop it in `providers/muse.py`),
   `07-xr-mode` task 7 on a Quest 3 (`07-xr-mode/design.md` § Human checks) then tick `03-world-engine-core` task 7,
   `10-template-moderation` task 7 (review one real hidden template).
   Update README § Known limitations once done.
4. **Human** — roadmap 9.3 video, 9.4 Devpost form, 9.5 posts from the drafts in `docs/submission.md` (checklist at
   its top). Run `uvx pip-audit` / `pnpm audit --prod` once before submitting.
5. **Human** — answer `docs/open-questions.md` (14 rows; I8 assets, R2 bucket, Whisper size, lyrics notice, note filters).
6. Agent-only tasks (no human, no credentials): `docs/backlog-agent.md` — B4 done (Caddy cache headers); see the file for the next free one.
   Backlog emptied 2026-12-08 (Q01). Optional: `02-music-analysis` 6.1 (Muse Voice); `01-foundation` 6.2/6.3/7.

## 4. Task ownership

| Task | Owner | Status | Note |
|---|---|---|---|
| 01-foundation 1–5, 6.1 | Claude Code | done | merged |
| 01-foundation 6.2, 6.3 | — | blocked | needs OVHcloud instance + bucket; `deploy.sh` ready (Phase 8) |
| 01-foundation 7 | — | blocked | needs API keys (human) |
| 02-music-analysis 1–5, 6.2, 7–10 | Claude Code (audio-analyst) | done | merged with Phase 3 PR |
| 02-music-analysis 6.1 | — | blocked | Muse Voice: needs `META_API_KEY` + format check (P2) |
| 03-world-engine-core 1–6 | Claude Code (world-builder) | done | task 6 with Phase 4 PR |
| 03-world-engine-core 7 | — | blocked | needs a Quest 3 (human); IWER check done (07-xr-mode design.md) |
| 04-default-template 1–5 | Claude Code (world-builder) | done | merged with Phase 4 PR |
| 07-xr-mode 1–6 | Claude Code (world-builder) | done | merged with Phase 7 PR |
| 07-xr-mode 7 | — | blocked | Quest 3 check (human) |
| 05-ai-world-director 1–5 | Claude Code (ai-director) | done | merged with Phase 5 PR |
| 05-ai-world-director 7 | — | blocked | real calls need `META_API_KEY` / AWS credentials (human) |
| 06-template-store 1–6 | Claude Code | done | merged with Phase 6 PR |
| 06-template-store 7 | — | blocked | real e-mail (SMTP credentials) + public URL (human) |
| Roadmap 8.4, 8.5 | Claude Code (deploy/hardening) | done | `docs/security-review.md`, `infra/README.md` |
| Roadmap 8.1–8.3 | — | blocked | scripts + runbook ready; needs instance, domain, keys (human) |
| Roadmap 9.1, 9.2 | Claude Code (submission docs) | done | `README.md`, `KIRO_USAGE.md` |
| 08-navigation-mode 1–6 | Claude Code (world-builder) | done | branch `feature-navigation-mode`, one commit per task; PR to open |
| 05-ai-world-director 6 | Claude Code (ai-director) | done | phase 10 branch, one commit per sub-task |
| Improvements I1, I2, I3 | Claude Code (world-builder) | done | all merged (I1 PR #17) |
| Improvement I4 | Claude Code (world-builder) | done | tasks 1–5 and I4b merged (PRs #18, #19); Neon Nocturne stays the default |
| 09-template-editor 1–8 | Claude Code (world-builder) | done | branch `phase-A2-template-editor` (backlog A2), one commit per task |
| 10-template-moderation 1–6 | Claude Code | done | PR #22 `phase-A3-moderation`, one commit per task; req 4.1 closed in A4 |
| A4 design-system skill, My templates, Nemo Reef | Claude Code (world-builder) | done | branch `phase-A4-design-system`, stacked on #22 |
| 11-editable-notes 1–8, 10 | Claude Code | done | branch `phase-I9-editable-notes`, one commit per task; 8 partly (panel line list, IWER, screenshots open) |
| 11-editable-notes 9 | — | blocked | Quest 3 check (human): ray accuracy, drag comfort, tone latency |
| I10 catalog, I11 long songs, I12, I13, I14, I15, I16, I17 | Claude Code | done | merged PRs #31–#39; I14 = I8 task 4 only |
| I8 seven procedural object kinds + Living City | Claude Code | done | PR phase-I8-realistic-objects; motion wired in I8b (PR phase-I8b-object-motion) |
| I8 lighting (blob shadows, wind), IWER check | Claude Code | done | PR phase-I8c-object-lighting; 58 draw calls in IWER |
| I19-I21 polished, textured and modelled objects (12 CC0 GLB in `public/models`) (lit PBR, sky reflections, CC0 detail textures, `fx.material`) | Claude Code | done | PR phase-I19-polished-objects; report `docs/improvements/i19-polished-objects.md` |
| I39–I41 city, playlist, layouts, traffic | Claude Code | done | branch `phase-I39-living-city`, PR to open |
| 12-object-editor phases 1–9 (1.1–9.4) | Claude Code | done | branches `phase-I45-part-tree` … `phase-I53-city-colours` |
| 13-authored-models phases 1–2 (1.1–2.7) | Claude Code | done | branches `phase-K01-model-parts`, `phase-K02-model-params`, one commit per task |
| 13-authored-models phase 5 (5.1–5.7) | Claude Code | done | merged PR #76 |
| 13-authored-models phase 8 (8.1–8.6, 8.8) | Claude Code | done | branch `phase-K08-generator-params`, one commit per task; 8.5c open |
| 13-authored-models 8.7 | — | blocked | Quest check with an edited bridge and river (human) |
| 13-authored-models phase 6 (6.1–6.6) | Claude Code | done | branch `phase-K06-bake-to-mesh`, one commit per task |
| 13-authored-models phase 7 (7.1–7.4) | Claude Code | done | branch `phase-K07-vertex-edit`, one commit per task |
| 13-authored-models phase 3 (3.1–3.7) | Claude Code | done | merged PR #81 |
| 13-authored-models phase 4 (4.1, 4.2, 4.4–4.6) | Claude Code | done | branch `phase-K04-model-convert`, one commit per task |
| 13-authored-models 4.3 | — | blocked | imported model in IWER and on a Quest, perf budget (human) |
| 14-base-plans 1.1–1.7 | Claude Code | done | branch `phase-L01-base-plans`, one commit per task; plans seen only in a top view |
| 14-base-plans 2.1–2.6 | Claude Code | done | branch `phase-L02-plan-carousel`; miniature carousel not seen in a browser |
| 14-base-plans 3.1–3.4 | Claude Code | done | branch `phase-L03-template-and-plan`; two choices, not seen in a browser |
| 14-base-plans 8.9 | — | blocked | Quest check of plans, loop, walk ground, fog (human) |
| UI redesign U0, U1 (part), U10 (P0), U4, U2 | Kiro | done | U4 drag and drop moved to U6; right dock and mini player wait for U3/U5 |
| UI redesign U0–U11 | Kiro | done | owner decisions: open questions 21, 23, 24 |
| Launch template thumbnails | Kiro | done | rendered WebP per template; see section 2 |
| I8 GLB/LOD, Quest 3 check | — | blocked | human: GLB needs the sourcing decision (`docs/open-questions.md` 1–2, 12) |
| I10 R2 bucket + seed | — | blocked | human: bucket, API token, `--only` seed |
| I9 task 9, I16, I5–I7 Quest checks | — | blocked | human: Quest 3 |
| 10-template-moderation 7 | — | blocked | human: review a real hidden template on the public URL |
| Roadmap 9.3–9.5 | — | blocked | human: video, Devpost, posts; drafts in `docs/submission.md` |
| 15-render-quality 4.1 (a–d), 4.3, 4.4 | Claude Code (world-builder) | done | branches `phase-R12-render-materials`, `phase-R13-ground-zfight`, `phase-R14-walk-shadows`, `phase-R16-ktx2` |
| 15-render-quality 4.2 | — | blocked | mid phone + Quest 3 (human) |
| 16-pico-port 1.1–1.2 | Claude Code (world-builder) | done | branch `phase-P1-pico-shell` |
| 16-pico-port 2.1 | Claude Code (world-builder) | done | branch `phase-P2-pico-linux` |
| 16-pico-port 2.2–2.7 | — | todo | same branch; 2.3 required (horizon = 69 % of triangles) |

## 5. Active pitfalls

The daily ones. The rest (API, web/XR, tooling): `docs/pitfalls.md`, read the group of the area you touch.

- pnpm is v12 here: offline installs need `--offline --trust-lockfile`; never interrupt a running install.
- torch / torchaudio must come from the PyTorch CPU index (`[tool.uv.sources]`); a plain PyPI torch pulls ~3 GB of
  CUDA. Disk on this laptop is ~98 % full: watch `df -h` before adding models or images.
- Generated TS (`templates/generated`) and `packages/schemas` come from `make schemas` — never edit by hand.
  zod does not re-check pydantic `model_validator`s (analysis invariants, zone bounds).
- Layout prompt: change it → bump `LAYOUT_PROMPT_VERSION` (`director/application/layout_prompt.py`).
- Director: change any prompt → bump `PROMPT_VERSION`; mock output changes → bump `MOCK_MODEL`.
  `director/infrastructure/default_template.json` must equal the web `neon-nocturne.json` (test).
- Never `docker volume prune` on the server (pgdata, storage, Let's Encrypt certificates).
- Never commit real e-mail addresses or secrets in `.env.example` or docs (the repo is public).
- Demo audio must be royalty-free.
- PICO: never commit `apps/pico/local.properties`, APKs or keystores; the SDK comes from Gradle, not git.

## 6. Open specs

| Spec | Status | Next task | Section to read |
|---|---|---|---|
| 01-foundation | 1–5, 6.1 done | 6.2 / 7 (blocked on credentials) | design.md § Infra |
| 02-music-analysis | 1–5, 6.2, 7–10 done | 6.1 (P2, blocked on key) | design.md § As built (Phase 3) |
| 03-world-engine-core | 1–6 done | 7 (Quest) | design.md § Rendering "As built" |
| 04-default-template | 1–5 done | — (polish P2) | design.md § As built (Phase 4) |
| 05-ai-world-director | 1–6 done | 7 (human real calls) | design.md § Human checks, § As built |
| 06-template-store | 1–6 done | 7 (human: real e-mail, public URL) | design.md § Human checks, § As built |
| 07-xr-mode | 1–6 done | 7 (Quest, human) | design.md § Human checks |
| 08-navigation-mode | 1–6 done | — (human: try it on a phone) | design.md § As built |
| 09-template-editor | 1–11 done | — (recipe editing done, phase A5) | design.md § As built |
| 10-template-moderation | 6/7 done | 7 (human: review a real hidden template) | design.md § As built |
| 12-object-editor | all phases done (1.1–9.4) | — (optional: variants for scenery) | design.md § As built (phases 1–9) |
| 13-authored-models | phases 1–8 done | 4.3 and 8.7 (Quest, human) | design.md § As built (phases 1–8) |
| 14-base-plans | phases 1–7 done; phase 8: 8.1, 8.2, 8.5, 8.6, 8.8 done | 8.3, 8.4, 8.7 (open questions 18–20), 8.9 (Quest, human) | `docs/plans-next-steps.md` |
| ui-redesign (`docs/ui-redesign.md`, no spec yet) | U0–U11 done | — (open questions 21, 23, 24) |  `docs/ui-redesign.md` § 5–6 |
| 15-render-quality | phases 0–3 done; 4.1, 4.3, 4.4 done | 4.2 (human) | design.md § KTX2 surface textures |
| 16-pico-port | P1 1.1, 1.2; P2 2.1 done | 2.2, 2.3 (Linux track); 1.3 human machine | tasks.md § Phase P2, design.md § Budget baseline |
| 11-editable-notes | 1–8, 10 done | 9 (Quest, human); VR panel line list | design.md § As built |
