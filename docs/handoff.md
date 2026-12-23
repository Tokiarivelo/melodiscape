# Handoff

> **Date:** 2026-12-23 · **Last updated by:** Claude Code
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).

Resume line:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- Branch `phase-G3-chibi-morpho` (from `origin/main` after PR #104): spec 19 task 2.41; pushed and merged to `main` at
  the end of this session.
- PR #105 (`phase-G3-chibi-collar-points`, tasks 2.36–2.40 on the older `ai/parts/`) is still open, worktree in
  `.claude/worktrees/`; it holds `scripts/chibi/gallery_version.py`.
- Not ours, left uncommitted: `apps/web/src/app/oauth/complete/route.ts`, `infra/.env.example`,
  `infra/docker-compose.yml`, `ai/parts/garment.py`, `scripts/chibi/build_gallery.py`, the gen8-sheet gallery manifest
  and versions v27–v29, the local reference viewer under
  `apps/web/src/{app/(bare)/forge/reference,app/dev-reference,features/forge-reference,xr/forge/reference-viewer.ts}`.
- Tests 2026-12-23: `~/.venvs/bpy/bin/python -m unittest discover tests` (from `.kiro/skills/chibi-figure`) 94 OK;
  `scripts/agents/validate-architecture.sh` OK. Web and API not running.
- Owner's files: `~/Téléchargements/chibi-boy-gen8/parties-v29/` (STL, GLB, blend, renders).

## 2. Last session (2026-12-23, Claude Code, spec 19 task 2.41: anatomical modeller)

- Owner: real shapes and real morphology; improve skills, code and generation, a gist of example prompts as reference.
- v28 in grey clay had no eyes, no nose and a dented skull: the photo painted them. New modeller `ai/morpho/`
  (`kit`, `head`, `paint`, `hair`, `cloth`, `hand`, `figure`, `render`, `compare`, `export`), now the default path
  (chibi-figure SKILL.md § 2e).
- Silhouette IoU against the front panel 0.943 without the plinth (a different measure than the 0.889 of v2–v28); edges
  within 12 px but at one ear lobe (25 px). STL: one closed volume, 56 x 56 x 120 mm. Web GLB 28.6 MB.
- Owner removed the rule "never publish a private face without an explicit request": all chibi skills updated. Not
  committing likeness files to git is a separate rule and stays.
- Gallery version `parts-v29` added locally; v26 pruned (3 latest kept).

## 3. Next actions

1. **Human** — look at v29 (`parties-v29/`, or `/chibi?gen=gen8-sheet&version=parts-v29` with web and API running) and
   say what to fix next; decide PR #105 (merge the old modeller's fixes, or keep only `gallery_version.py`).
1b. **Agent** — v29 gaps: glossier, better bundled curls (`morpho/hair.py`), more sleeve folds, shoe straps hidden by
   the hems, one ear lobe hangs too low (25 px of edge gap) (`morpho/head.py`). Read chibi-figure SKILL.md § 2e.
1c. **Agent** — a second character through `ai/morpho/`: its tables hold generation 8's numbers (needs a sheet).
2. **Agent** — older `ai/parts/` path, only if kept: improvements left (chibi-figure SKILL.md § 7): lid-crease line past the outer eye corner, curls
   as round bubbles (spiral locks), body depth a ratio (ask for a body
   profile panel), lower lip's underside shadow a little strong. Code: `.kiro/skills/chibi-figure/ai/parts/`.
3. **Agent** — spec 19 task 2.4 (head generated alone) is superseded in practice by 2.12; decide with the owner.
4. **Human** — spec 18 checks, PICO 1.3 / 3.1, release (OVH, video, Devpost) as before.

## 4. Task ownership

| Task | Owner | Status | Note |
|---|---|---|---|
| 19-chibi-pipeline-v2 2.41 | Claude Code | done | `ai/morpho/` |
| Chibi v29 verdict, PR #105 | Human | todo | § 3 |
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
| 19-chibi-pipeline-v2 | 0–1, 2.1–2.3, 2.5–2.35, 2.41 done (2.36–2.40 in PR #105) | 2.4, v29 gaps | tasks.md; chibi-figure SKILL.md § 2e |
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
