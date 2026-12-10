# Handoff

> **Date:** 2026-12-10 · **Last updated by:** Claude Code (18-music-forge phases 11–13)
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).
> Previous sessions: `docs/handoff-archive/<YYYY-MM>.md` (not read by default).

Resume line for a new session or agent:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- `main` after the PRs of phases 11 (#61 place in a world), 12 (#62 print, VR handling) and 13
  (`phase-F13-forge-figurines`: collectible figurines, the Hollow Regent; forge fields re-baked).
  Dev DB migrated to `0010_forged_objects` (new table `forged_objects`).
- Tests (2026-12-10): web `pnpm vitest run` 305 files / 1820 pass, tsc + eslint clean, arch ✓; API
  `uv run pytest -q tests` 590 pass, ruff clean.
- Dev: web `next dev -p 3001` (**stale since phase 9: `/forge` answers 500 until restarted**), API on 8000 (reload,
  `--env-file .env`), worker `arq --watch`. Push: `git -c credential.helper= -c 'credential.helper=!gh auth git-credential' push origin <branch>`.

## 2. Last session (2026-12-10, Claude Code, spec 18 music forge, phase 11)

- Phase 11 added to `18-music-forge/tasks.md` (plan i47 § 3.3 *Place in a world*) and done, design § As built (phase 11).
- 11.1 `xr/shapes/forge-models.ts`: placeable forge objects are model kinds `recipe:forge_<id>` in `MODELS` (natural);
  `loadModelParts('forge_<id>')` builds houses / lighthouse / music box from their build (one part per stage, vertex
  colours) or loads the figurine's `/forge/<id>/model.glb`. Preload and `/models` file tests skip `forge_*`.
  Lion study not placeable (field only). Editor catalog stub footprint 1.5 (`FORGE_FOOTPRINT`).
- 11.2 *Place in a world* on `/forge` and `/forge/collection` → `/editor?from=rustic-village&place=forge_<id>`;
  `placeForgeLandmark` stands it at the centre (`appear: notes`, scale 2 figurine / 1.5 others), selects it, toast,
  drops `place` from the URL. i18n en/fr/mg. No API change. PR #61.
- Artifact for the owner: 3D plot of the four build objects at landmark scale next to village house stubs, with a
  "build by a note" replay, https://claude.ai/artifact/6aeFaybjiN1ZoRQB3knScD (private).
- Not checked: the landmark in a browser with a GPU (dev server stale), its size next to the real village houses.
- Phase 12 (`phase-F12-forge-print`): 12.1 `engine/forge/print.ts` binary STL (mm, Z up) + `openEdges` watertight
  check (carved figurine and build shells tested closed); 12.2 *Export for 3D print (STL)* on `/forge` (120 / 150 mm);
  12.3 `xr/forge/handling.ts` squeeze-grab, thumbstick turn, two-hand scale up to real size, wired to the XR frame.
  Design § As built (phase 12). Not checked: a slicer, a headset.
- Phase 13: owner asked for more realistic, then "reference style" figurines (a Monopoly GO! × Marvel image: its
  characters declined, req. 4.1; its premium collectible *style* applied). `scripts/blender/forge_anatomy.py` +
  `collectible` warp; four figurines rebuilt, new original *The Hollow Regent* (`hollow-regent`, director
  `forge-v4`). Gallery artifact https://claude.ai/artifact/NFahiQ9dG2SQRNPZEmE6kd. Design § As built (phase 13).

## 3. Next actions

0e. **Human** — restart `next dev -p 3001`; sign in, open `/forge?object=lighthouse`, *Save to my collection*, then
   `/forge/collection` (replay, remove). In a Quest browser: *View on my table* (skill `xr-verify`).
0f. **Human** — open `/forge` (Iron Warden), `/forge?quality=low`, `?object=cottage`,
   `?object=music-box` (guide lines, brass band, drum pins plucking the comb); also `lyra-strand`, `bassbreaker`, `echo-fox`; judge carving, paint, lights and the cutaway; with `META_API_KEY` set,
   press *Let the AI choose* once (badge must say Muse).
0g. **Human** — after restarting dev: `/forge?object=lighthouse` → *Place in a world*; in the editor press play,
   judge the landmark's size beside the village houses (tune `forgeLandmarkScale` in `xr/shapes/forge-models.ts`).
0h. **Human** — open an STL from *Export for 3D print* in a slicer; on a Quest, *View on my table* then grab (squeeze),
   turn (thumbstick), two-hand scale (skill `xr-verify`).
0i. **Human** — restart dev, open `/forge?object=hollow-regent` and the four others: judge the paint stage, lights
   and the bigger GLBs (0.46–0.71 MB) on a phone; say which figure needs another round.
0. **Human** — listen whether the LRCLIB lyrics of song `01a22849…` are ~15 s early; set `DIRECTOR_TIMEOUT_SEC=45` in
   `apps/api/.env` if it still says 30, then restart the API.
00000000. **Agent** — PICO VR budget at `low`: models batched (PR `phase-P3-pico-batch`), Living City in VR while playing 120 calls (was 170); next step waits for task 3.1's emulator or headset (multiview?); owner decided no scenery cut before (open question 29).
0000000a. **Human** — PICO task 1.3 when a Windows SSD / Mac / headset is available (emulator spike G6); gates G1–G3 (open questions 27–28, developer account).
0000000. **Human** — editor workspace: agent check done 2026-12-09 (`12-object-editor/design.md` § Editor workspace); left: drag with a real mouse and touch, themes by taste. Enable `BLENDER_ALLOW_SCRIPTS` only after answering `docs/open-questions.md` row 25.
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
5. **Human** — open questions 27 (eligible PICO teammate) and 28 (ask the PICO Discord about a WebView port);
   all others answered 2026-12-09 (`docs/open-questions.md`).
6. Agent-only tasks (no human, no credentials): `docs/backlog-agent.md` — B4 done (Caddy cache headers); see the file for the next free one.
   Backlog emptied 2026-12-08 (Q01). Optional: `02-music-analysis` 6.1 (Muse Voice); `01-foundation` 6.2/6.3/7.

## 4. Task ownership

| Task | Owner | Status | Note |
|---|---|---|---|
| Earlier done tasks | Claude Code / Kiro | done | 01-foundation 1–5, 6.1; 02-music-analysis 1–5, 6.2, 7–10; 03-world-engine-core 1–6; 04-default-template 1–5; 07-xr-mode 1–6; 05-ai-world-director 1–5; 06-template-store 1–6; 08-navigation-mode 1–6; 05-ai-world-director 6; Improvements I1, I2, I3; Improvement I4; 09-template-editor 1–8; 10-template-moderation 1–6; A4 design-system skill, My templates, Nemo Reef; 11-editable-notes 1–8, 10; I10 catalog, I11 long songs, I12, I13, I14, I15, I16, I17; I8 seven procedural object kinds + Living City; I8 lighting (blob shadows, wind), IWER check; I19-I21 polished, textured and modelled objects (12 CC0 GLB in `public/models`) (lit PBR, sky reflections, CC0 detail textures, `fx.material`); I39–I41 city, playlist, layouts, traffic; 12-object-editor phases 1–9 (1.1–9.4); 13-authored-models phases 1–2 (1.1–2.7); 13-authored-models phase 5 (5.1–5.7); 13-authored-models phase 8 (8.1–8.6, 8.8); 13-authored-models phase 6 (6.1–6.6); 13-authored-models phase 7 (7.1–7.4); 13-authored-models phase 3 (3.1–3.7); 13-authored-models phase 4 (4.1, 4.2, 4.4–4.6); 14-base-plans 1.1–1.7; 14-base-plans 2.1–2.6; 14-base-plans 3.1–3.4; UI redesign U0, U1 (part), U10 (P0), U4, U2; UI redesign U0–U11; Launch template thumbnails; 15-render-quality 4.1 (a–d), 4.3, 4.4; 16-pico-port 1.1–1.2, 2.1–2.7; 16-pico-port 3.2 (bundle part) (details: specs and `docs/handoff-archive/`) |
| 01-foundation 6.2, 6.3 | — | blocked | needs OVHcloud instance + bucket; `deploy.sh` ready (Phase 8) |
| 01-foundation 7 | — | blocked | needs API keys (human) |
| 02-music-analysis 6.1 | — | blocked | Muse Voice: needs `META_API_KEY` + format check (P2) |
| 03-world-engine-core 7 | — | blocked | needs a Quest 3 (human); IWER check done (07-xr-mode design.md) |
| 07-xr-mode 7 | — | blocked | Quest 3 check (human) |
| 05-ai-world-director 7 | — | blocked | real calls need `META_API_KEY` / AWS credentials (human) |
| 06-template-store 7 | — | blocked | real e-mail (SMTP credentials) + public URL (human) |
| Roadmap 8.1–8.3 | — | blocked | scripts + runbook ready; needs instance, domain, keys (human) |
| 11-editable-notes 9 | — | blocked | Quest 3 check (human): ray accuracy, drag comfort, tone latency |
| 13-authored-models 8.7 | — | blocked | Quest check with an edited bridge and river (human) |
| 13-authored-models 4.3 | — | blocked | imported model in IWER and on a Quest, perf budget (human) |
| 14-base-plans 8.9 | — | blocked | Quest check of plans, loop, walk ground, fog (human) |
| I8 GLB/LOD, Quest 3 check | — | blocked | human: GLB needs the sourcing decision (`docs/open-questions.md` 1–2, 12) |
| I10 R2 bucket + seed | — | blocked | human: bucket, API token, `--only` seed |
| I9 task 9, I16, I5–I7 Quest checks | — | blocked | human: Quest 3 |
| 10-template-moderation 7 | — | blocked | human: review a real hidden template on the public URL |
| Roadmap 9.3–9.5 | — | blocked | human: video, Devpost, posts; drafts in `docs/submission.md` |
| 15-render-quality 4.2 | — | blocked | mid phone + Quest 3 (human) |
| 18-music-forge 0.1–10.2 | Claude Code | done | PRs #50–#59, phase 10 PR; GPU look, browser and Quest not checked |
| 18-music-forge 11.1–11.2 | Claude Code | done | PR #61; browser check pending (human) |
| 18-music-forge 12.1–13.2 | Claude Code | done | PRs #62 and phase 13; slicer, headset, /forge look (human) |
| 17-directed-layouts 1.1–1.9 | Claude Code | done | branch `phase-L20-directed-layouts`; live check partial (rate limit) |
| 17-directed-layouts 2.1–2.2 | Claude Code | done | branch `phase-L21-layout-editing` |
| 17-directed-layouts 2.3, 3.1 | Claude Code | done | branch `phase-L22-layout-quality` |
| 16-pico-port 3.x | — | todo | needs task 1.3's machine or a headset; `pico-cli emulator doctor` on Linux: "Platform: unsupported" (2026-12-09) |

## 5. Active pitfalls

The daily ones; the rest by area in `docs/pitfalls.md`.
- pnpm is v12 here: offline installs need `--offline --trust-lockfile`; never interrupt a running install.
- torch / torchaudio must come from the PyTorch CPU index (`[tool.uv.sources]`); a plain PyPI torch pulls ~3 GB of
  CUDA. Disk was 98 % full (cleaned to ~19 GB free 2026-12-09): no full API image build; watch `df -h`.
- Generated TS (`templates/generated`) and `packages/schemas` come from `make schemas` — never edit by hand.
  zod does not re-check pydantic `model_validator`s (analysis invariants, zone bounds).
- Layout prompt: change it → bump `LAYOUT_PROMPT_VERSION` (`director/application/layout_prompt.py`). Stored layouts
  (`world_layouts`) are kept across prompt versions; only regenerate or a template inventory change replaces them.
- Director: change any prompt → bump `PROMPT_VERSION`; mock output changes → bump `MOCK_MODEL`.
  `director/infrastructure/default_template.json` must equal the web `neon-nocturne.json` (test).
- Never `docker volume prune` on the server (pgdata, storage, Let's Encrypt certificates).
- Never commit real e-mail addresses or secrets in `.env.example` or docs (the repo is public).
- Demo audio must be royalty-free.
- PICO: never commit `apps/pico/local.properties`, APKs or keystores; the SDK comes from Gradle, not git.
- A new i18n namespace or route can leave a running `next dev` on a stale graph (500): restart it.
- Never read `apps/web/public/forge/` (baked fields, generated): bake again with `make forge-figurines`.
- `low` tier changes apply at the next world build; a model a world view loads passes `modelDetailOf(qualityStore.quality)`.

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
| 14-base-plans | phases 1–7 done; phase 8: 8.1–8.8 done | 8.9 (Quest, human) | `docs/plans-next-steps.md` |
| ui-redesign (`docs/ui-redesign.md`, no spec yet) | U0–U11 done | — (open questions 21, 23, 24) |  `docs/ui-redesign.md` § 5–6 |
| 15-render-quality | phases 0–3 done; 4.1, 4.3, 4.4 done | 4.2 (human) | design.md § KTX2 surface textures |
| 16-pico-port | P1 1.1, 1.2; P2 2.1–2.7 done; 3.2 bundle part done | 1.3 (human machine), then P3 3.1 | tasks.md § Phase P3, design.md § Headset tier cuts, § Stock Android probe |
| 17-directed-layouts | complete (1.x, 2.1–2.3, 3.1) | — | design § As built (phases 1–3) |
| 18-music-forge | phases 0–13 done | human checks (0g–0i) | design.md § As built (phases 1–12) |
| 11-editable-notes | 1–8, 10 done | 9 (Quest, human); VR panel line list | design.md § As built |
