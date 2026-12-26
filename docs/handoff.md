# Handoff

> **Date:** 2026-12-26 · **Last updated by:** Claude Code
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).

Resume line:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- Branch `claude/gracious-planck-tg4ppj` from `main` (4212a224): tasks 2.88 and 2.89, in pull request #112 to `main` (the owner merges).
- PR #105 (`phase-G3-chibi-collar-points`, tasks 2.36–2.40 on the older `ai/parts/`) is merged, worktree in
  `.claude/worktrees/`; it holds `scripts/chibi/gallery_version.py`.
- Not ours, left uncommitted: `apps/web/src/app/oauth/complete/route.ts`, `infra/.env.example`,
  `infra/docker-compose.yml`, `ai/parts/garment.py`, the v20–v22 entries in `scripts/chibi/build_gallery.py`, the gen8-sheet gallery manifest
  and versions v28–v30, the `morpho-v1` / `morpho-v2` gallery versions and their manifests, the local reference viewer under
  `apps/web/src/{app/(bare)/forge/reference,app/dev-reference,features/forge-reference,xr/forge/reference-viewer.ts}`.
- Tests 2026-12-26: web 2165 OK (`src/engine`, `src/xr`, the rest, side by side), tsc and eslint without error; API 595 OK, 2 failed because `torch` could not be installed in the cloud session (`test_real_models.py`), ruff OK, mypy: only the missing `torch`;
  `make arch` OK; skills: chibi-figure 176, chibi-animate 51, realistic-objects 5, city-plan 3 OK. Web and API not running.
- Owner's files: `~/Téléchargements/chibi-morpho/<character>/` and `~/Téléchargements/chibi-boy-gen8/parties-v30/`.

## 2. Last session (2026-12-26, Claude Code, spec 19 tasks 2.88 and 2.89)

- `haunted-hollow` is a town: nine new buildings (`scripts/blender/build_hollow.py`) and the manor, ten houses behind `recipe:haunted_manor`. Card 2.88 in `realistic-objects/MEMORY.md` (sizes, faults, photo credits).
- `TOWN_HOUSES` / `dealHouses` (`engine/town.ts`): landmarks first, then the type whose twin is the farthest. Seeds 1, 2, 7, 42, 99: 179 to 192 houses, 2 manors, nearest twin 39 to 47 m. Adding a house: `WIRING.md` § 1b.
- `engine/city.ts`: every house of a grid town now looks at the street of its gate (44 of 190 did). This also changes `rustic-village`, `enchanted-realm` and the others (looked at: these two).
- 2.89: the scenery of `haunted-hollow` has no `cloud` any more, its parks are dry grass (`wildParks`, `CityTone.park`), rooms are lit warmer at night in every world (`mwRoom`, looked at in `living-city` too).
- Total size of the models: limit raised knowingly from 150 to 160 MB (156 MB now); the 4 MiB per model is untouched.
- Kits: `twins` moved up to `Legend`, `clapboards` drawn as one sheet far away, `stack(clay=)`.
- Tag `haunted-hollow-before` on 4212a224 could not be pushed from the cloud session (HTTP 403): the owner pushes it.
- Before (merged or on earlier branches): 2.44–2.87, see `docs/handoff-archive/2026-12.md` (history only). For any chibi work read first `chibi-figure/memory/README.md`, `RECIPE.md` and `INDEX.md`; full chibi models are not in git.

## 3. Next actions

0. **Agent** — left of "every object, one by one": `cloud`, `zoo_gate`, `fair_*`, `tour_*`, ocean (22); the other villages may get a list in `TOWN_HOUSES` too;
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
| 19-chibi-pipeline-v2 2.42–2.89 | Claude Code | done | `ai/morpho/cast/`, `panels.py`, `boards.py`, `angles.py`, `oval.py`, `prior.py`, `facescore.py`, `chibi-animate/motion/` |
| 19-chibi-pipeline-v2 2.90+ (last old objects: zoo, funfair, sea life) | Claude Code | in progress | `beast_kit.py` |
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
| 19-chibi-pipeline-v2 | 0–1, 2.1–2.3, 2.5–2.89 done | 2.4 | tasks.md; chibi-figure SKILL.md § 2 |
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
