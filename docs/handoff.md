# Handoff

> **Date:** 2026-12-26 · **Last updated by:** Claude Code
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).

Resume line:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- Branch `claude/jolly-knuth-9tth8a`: PRs #109 (2.44–2.54) and #110 (2.55–2.80) are merged. **Tasks 2.81–2.87 are on the branch, in a new pull request to `main`** (the owner merges).
- PR #105 (`phase-G3-chibi-collar-points`, tasks 2.36–2.40 on the older `ai/parts/`) is merged, worktree in
  `.claude/worktrees/`; it holds `scripts/chibi/gallery_version.py`.
- Not ours, left uncommitted: `apps/web/src/app/oauth/complete/route.ts`, `infra/.env.example`,
  `infra/docker-compose.yml`, `ai/parts/garment.py`, the v20–v22 entries in `scripts/chibi/build_gallery.py`, the gen8-sheet gallery manifest
  and versions v28–v30, the `morpho-v1` / `morpho-v2` gallery versions and their manifests, the local reference viewer under
  `apps/web/src/{app/(bare)/forge/reference,app/dev-reference,features/forge-reference,xr/forge/reference-viewer.ts}`.
- Tests 2026-12-25: chibi-figure 176 OK, chibi-animate 44 OK (`~/.venvs/bpy/bin/python -m unittest discover -s tests` in each skill), web 1886 OK (then only `src/xr/chibi*` again: 32 OK), API 594 OK (one needs the setting of § 5),
  `make arch`, ruff, mypy, eslint, tsc OK. Web and API not running.
- Owner's files: `~/Téléchargements/chibi-morpho/<character>/` and `~/Téléchargements/chibi-boy-gen8/parties-v30/`.

## 2. Last session (2026-12-26, Claude Code, spec 19 tasks 2.55–2.68)

- **Read first for any chibi work**: `chibi-figure/memory/README.md`, `RECIPE.md` (every step and command) and `INDEX.md` (one card per generation, `python3 ai/memory.py find WORD`; `check` is a test).
- 2.55–2.57: Jack with open arms, Feo and her music, fingers, brows, a fall, four entrances each, an opponent (`xr/chibi-duel.ts`, `?rival=`).
- 2.58: five scouts from one picture, one body and loose pieces of clothing, their own powers.
- 2.59: wardrobe for every figure but the red vest (`motion/wear.py`, `xr/chibi-wardrobe.ts`, `wearUrl` / `wearItems`, `?wear=`).
- 2.60: generation 13, Vavahady, an original teleporter (`cast/gen13.py`, `motion/doors.py`): outline 0.920 (TripoSR 0.841), colour 19.8 (17.9).
- 2.61: the arena page (`chibi-animate/arena/`, now twelve figures, no real person's likeness); a chosen colour is laid on the cloth that covers most, by surface.
- 2.63: generation 14, Sakamanga (outline 0.902, TripoSR 0.861), cats and moon. 2.64: generation 15, Landy (0.867, TripoSR 0.903), dragons drawn as in Japanese animation (`motion/dragon.py`, inked meshes in
  `xr/chibi-effects.ts`). Both looks come from third-party advertisements: not MIT, pictures not in git. 2.65: the recipe, and the scratch tools moved into the skills.
- 2.66: Sakamanga's cats are bodies with joints drawn as in Japanese animation (`motion/feline.py`), she chases the ball on four paws (`motion/prowl.py`); effects may have bones (`Clip.puppet`, shader in `chibi-effects.ts`).
- 2.67: the cinema mode, its camera, the fine detail of the full models, films: read skill `chibi-cinema` and decision 010 before touching `xr/chibi-cinema*.ts`, `chibi-camera.ts`. Full models are not in git: rebuild them to bake `detail.glb` again.
- 2.68: a place for each of the 13 animated figures (`set.glb`, skill `chibi-decor`, `xr/chibi-set.ts`), fine detail of the last four figures. A set takes minutes to bake: `--quick` first.
- 2.62: memory of the generations. Earlier tasks 2.44–2.54: `docs/handoff-archive/2026-12.md` (history only).

- 2.69–2.80 (merged): every 3D object remade at real size with true matters (skill `realistic-objects`, one memory card a family), city plan generator (`city-plan`), landscapes and skies (`world-landscape`), fleet on land, sea and in the air.
- 2.87 enchanted realm `build_enchanted.py` (matter `crystal`, `twins` for far versions) and `oldStreets` (skill `city-plan` § 7c); 2.86 riders `build_cycles.py`, kerbs and street ground (skill `city-plan` § 7b); 2.85 walks and runs come from `motion/gait.py` (`c.go`), never from hand-written `slide` keys; 2.81 island `coral-bay`; 2.82 vehicles seen from inside and the cinema ride; 2.83 no plinth once a chibi moves; 2.84 the song makes a chibi or an object: read skill `making-stage` before touching `engine/making`, `xr/making`, `features/making`.

## 3. Next actions

0. **Agent** — left of "every object, one by one": `cloud`, `zoo_gate`, `fair_*`, `tour_*`, ocean (22); same manor everywhere in haunted-hollow;
   `airplane.glb` still used by `template-editor/lib/object-source.ts`. `coral-bay` (22–40 M triangles) and `enchanted-realm` (80–94 M) are too heavy for a Quest as they are.
0a. **Human** — play `?make=chibi` and `?make=object` on a computer with a graphics card and on a phone; listen to the atelier's tune.

1. **Human** — look at generation 5 (files sent on 2026-12-24) and at v30 (`parties-v30/`); say what to fix next, whether the renders and models may be
   committed (public repository) and shown on `/chibi`.
1a. **Human** — ask for a real model sheet with `chibi-figure/PROMPTS.md` § 1: the current one contradicts itself, it is now the largest limit.
1a'. **Human** — look at Landy, Sakamanga, Vavahady, the scouts and the wardrobe on a real phone (only emulated here); decide whether the red vest may ever move.
1a''. **Human** — look at the cinema mode on a computer with a graphics card and on a phone: it was only measured with software rendering. Jack (gen 5) has no `detail.glb`.
1b. **Agent** — open points in `chibi-figure/DIAGNOSIS.md` (character object instead of overwritten tables; profile photo on the cheeks), then the same
   five-view loop for the other cast members.
2. **Agent** — older `ai/parts/` path, only if kept: improvements left (chibi-figure LOG.md): lid-crease line past the outer eye corner, curls
   as round bubbles (spiral locks), body depth a ratio (ask for a body
   profile panel), lower lip's underside shadow a little strong. Code: `.kiro/skills/chibi-figure/ai/parts/`.
3. **Agent** — spec 19 task 2.4 (head generated alone) is superseded in practice by 2.12; decide with the owner.
4. **Human** — spec 18 checks, PICO 1.3 / 3.1, release (OVH, video, Devpost) as before.

## 4. Task ownership

| Task | Owner | Status | Note |
|---|---|---|---|
| 19-chibi-pipeline-v2 2.41 | Claude Code | done | `ai/morpho/` |
| 19-chibi-pipeline-v2 2.42–2.87 | Claude Code | done | `ai/morpho/cast/`, `panels.py`, `boards.py`, `angles.py`, `oval.py`, `prior.py`, `facescore.py`, `chibi-animate/motion/` |
| Chibi v30 verdict | Human | todo | § 3 |
| 19-chibi-pipeline-v2 2.4 | — | todo | head alone; superseded by 2.12? |
| Chibi bench 2 verdict + new sheet | Human | todo | gallery link in § 3 |
| 18-music-forge 14.5 | Kiro | done | Generic rebuild skill committed; private study remains ignored |
| Private v14 full rebuild | Claude Code | done | refs stored privately; remaining: glossy metal, cloth wrinkles, chin |
| Private local reference viewer | — | blocked | owner decision; untracked by design, never public |
| Private chibi visual approval | Human | todo | compare front and rear in local viewer |
| Exact overlay / IoU validation | — | todo | images now in private `refs/`; needs camera registration |
| 18-music-forge human checks | Human | todo | browser, phone, slicer, Quest and real provider |
| 16-pico-port 1.3 / 3.1 | Human | blocked | requires supported machine, emulator or headset |
| 01-foundation 6.2–7 / roadmap 8 | Human | blocked | instance, bucket, domain and credentials |
| 03-world-engine-core 7 / 07-xr-mode 7 | Human | blocked | Quest 3 |
| 05-ai-world-director 7 | Human | blocked | real Muse/AWS credentials |
| 06-template-store 7 / 10-template-moderation 7 | Human | blocked | public URL, SMTP and real users |
| Roadmap 9.3–9.5 | Human | blocked | video, Devpost and posts |

## 5. Active pitfalls

- `import bpy` hangs silently on this laptop (dead GVFS mount): run bpy scripts with `XDG_RUNTIME_DIR=/tmp/claude-1000/xdg`.
- One heavy program at a time (TripoSR, Cycles, image generator): two run out of memory at 15 GB.
- `test_s3_client` fails in a container whose `~/.aws/config` signs payloads: run it with `AWS_CONFIG_FILE=/dev/null`.
- Cloud chibi engines send images to a third party: the owner approves per character (`--approved`).
- Private studies, generators, exact notes and GLBs stay in git-ignored `docs/reference/`; never public or product assets.
- Product forge figurines remain original: no third-party name, likeness, costume, logo or emblem.
- A hood torus reads as rubber tubing; use separate measured contours and shallow cloth layers.
- `preview_models.py --views side` equals the front camera for a -Y-facing figurine; use `flank` for its true profile.
- Run `check_figurine.py`; tiny rivets and grille bars can float even when previews look attached.
- Never read generated `apps/web/public/forge/`; rebuild it with `make forge-figurines` for product changes.
- Generated schemas and lockfiles are not hand-edited; secrets and `.env` never enter Git.
- New UI must pass mobile 390×844 and dispose WebGL resources; Quest remains a separate human check.

## 6. Open specs

| Spec | Status | Next task | Section to read |
|---|---|---|---|
| 19-chibi-pipeline-v2 | 0–1, 2.1–2.3, 2.5–2.87 done | 2.4 | tasks.md; chibi-figure SKILL.md § 2 |
| 18-music-forge | phases 0–14.5 done | human visual/Quest checks | design.md § phases 11–14e |
| 16-pico-port | 1.1–1.2, 2.1–2.7 done | 1.3, then 3.1 | tasks.md § P3; design.md § Headset tier cuts |
| 01-foundation | 1–5, 6.1 done | 6.2 / 7, credentials | design.md § Infra |
| 02-music-analysis | all agent work done | 6.1 Muse Voice, key required | design.md § As built |
| 03-world-engine-core | 1–6 done | 7 Quest | design.md § Rendering As built |
| 05-ai-world-director | 1–6 done | 7 real calls | design.md § Human checks |
| 06-template-store | 1–6 done | 7 public cross-user/e-mail | design.md § Human checks |
| 07-xr-mode | 1–6 done | 7 Quest | design.md § Human checks |
| 10-template-moderation | 1–6 done | 7 public moderation | design.md § As built |
| 11-editable-notes | 1–8, 10 done | 9 Quest | design.md § As built |
| 13-authored-models | phases 1–8 done | 4.3 / 8.7 Quest | design.md § As built |
| 14-base-plans | 8.1–8.8 done | 8.9 Quest | `docs/plans-next-steps.md` |
| 15-render-quality | agent tasks done | 4.2 phone + Quest | design.md § KTX2 surfaces |
