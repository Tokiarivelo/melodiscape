# Handoff

> **Date:** 2026-12-25 · **Last updated by:** Claude Code
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).

Resume line:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- Branch `claude/jolly-knuth-9tth8a` (from `main` after PR #108): spec 19 tasks 2.44–2.54, pushed, PR #109 to `main` opened at the owner's request (2026-12-25); not merged.
- PR #105 (`phase-G3-chibi-collar-points`, tasks 2.36–2.40 on the older `ai/parts/`) is merged, worktree in
  `.claude/worktrees/`; it holds `scripts/chibi/gallery_version.py`.
- Not ours, left uncommitted: `apps/web/src/app/oauth/complete/route.ts`, `infra/.env.example`,
  `infra/docker-compose.yml`, `ai/parts/garment.py`, the v20–v22 entries in `scripts/chibi/build_gallery.py`, the gen8-sheet gallery manifest
  and versions v28–v30, the `morpho-v1` / `morpho-v2` gallery versions and their manifests, the local reference viewer under
  `apps/web/src/{app/(bare)/forge/reference,app/dev-reference,features/forge-reference,xr/forge/reference-viewer.ts}`.
- Tests 2026-12-25: `~/.venvs/bpy/bin/python -m unittest discover tests` (from `.kiro/skills/chibi-figure`) 165 OK; `.kiro/skills/chibi-animate/tests` 19 OK;
  `scripts/agents/validate-architecture.sh` OK. Web and API not running.
- Owner's files: `~/Téléchargements/chibi-morpho/<character>/` and `~/Téléchargements/chibi-boy-gen8/parties-v30/`.

## 2. Last session (2026-12-25, Claude Code, spec 19 tasks 2.44–2.54: every angle of the sheet, then motion)

- 2.54, powers with real light (effect shader, lamps, shadow, new lightning and water), faces that blink and shout, five stored models turned right side out (`morpho/outward.py`). PR #109 is watched. Next: generation 5 in an open pose.
- 2.53, skill `chibi-animate`: skeleton, entrance, combo, powers and ultimate for generations 10, 9 and 3 (`references/<gen>/animated/`), buttons on `/chibi` (`xr/chibi-player.ts`).
- 2.52, generation 10, Kapiteny Ravinala, an original captain (`cast/gen10.py`, `references/gen10-ravinala/`): outline 0.960, colour 12.4 (TripoSR 0.933, 19.4).
- 2.51, Ondin corrected (cheek, ear, hood, hands, light): outline 0.956, colour 13.2, both past TripoSR. At the owner's request the renders and models of generations 3, 8 and 9 are committed and on `/chibi` (`gen3-thor/morpho`, `gen5-self/morpho`, `gen8-sheet/morpho`, `gen9-ondin/v2`).
- 2.50, heads and faces: lines traced on the enlarged drawing (`cast/traced.py`), face-only score (`facescore.py`), shown on generation 9, Ondin, an original character (`references/gen9-ondin/`): outline 0.945,
  TripoSR 0.881; eyes, brows and mouth closer than TripoSR's, overall colour not (16.4 against 15.6). Generation 2 (protected character) was not redone. Next: carry the traced face to other one-drawing characters.
- 2.47, generation 3 (hammer hero) modelled part by part from its only drawing (`cast/gen3.py`, `cast/toy.py`): outline 0.915, TripoSR 0.948. Committed in 2.51. A private page shows the three figures.
- 2.48, the same figure with the drawing's face and paint (`morpho/drawnpaint.py`): colour distance 23.7 to 17.8 (TripoSR 22.1), outline 0.911. New owner rules: TripoSR and a checked `brief.json` (`morpho.brief`) before every generation.
- 2.49, its lock, wings, boots, hammer hand and helmet back on the drawing's outline (0.957, TripoSR 0.948; colour 16.2), a deeper head, steel whose reflections move (`drawnpaint.room`).
- 2.46, generation 8 (red vest) on the same method; owner's feedback "the face is not identical: cheeks, eyes": one-skin head, cheek volume, new ruler `closeface.py`.
  Tilted drawings are detected first (`tilt.py`, required by `boards` and `lineup`) and redrawn straight (`rectify.py`). Renders, GLB and STL committed in 2.51 at the owner's request. Numbers and what is left: `LOG.md`, last entry.
- 2.45, owner's feedback (cheek bump, flat nose, redraw tilted views first, compare and combine with TripoSR): `angles.py`, `rectify.py`, `oval.py`, `turn.py`, `prior.py`, `lineup.py`.
  The sheet's profile is drawn from 66 degrees. Mean outline 0.939 -> 0.955; TripoSR alone 0.941 on the head. TripoSR needs the environment `melodiscape` (Hugging Face allowed),
  not the Default one; install: `LEGACY.md` § 2b.

- Owner: a perfect chibi from their own sheet (generation 5), every angle; panels compared and re-adjusted before the 3D; what is wrong in the
  code, the skills and the prompts; all of it in rules, skills and code.
- New in `ai/morpho/`: `panels.py`, `posefit.py`, `boards.py`, `calibrate.py`, `join.py`, `cast/gen5.json`. `cast/gen5.py` re-read on the sheet with
  its 6.5 degree camera; `hair.STYLE = "ringlets"`.
- Mean of five views: outline 0.876 -> 0.939, skin 0.727 -> 0.762 (`LOG.md`, last entry).
- `chibi-figure/SKILL.md` is one path of six gates (11 KB); old text moved, unchanged, to `LEGACY.md` and `LOG.md`; new `PROMPTS.md`, `DIAGNOSIS.md`.
- Renders, GLB and STL are in `references/gen5-jack-chibi/morpho/` (owner's request, 2026-12-25; not MIT). Rebuild:
  `references/gen5-jack-chibi/run-morpho.sh OUT_DIR`.

## 3. Next actions

1. **Human** — look at generation 5 (files sent on 2026-12-24) and at v30 (`parties-v30/`); say what to fix next, whether the renders and models may be
   committed (public repository) and shown on `/chibi`.
1a. **Human** — ask for a real model sheet with `chibi-figure/PROMPTS.md` § 1: the current one contradicts itself, it is now the largest limit.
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
| 19-chibi-pipeline-v2 2.42–2.54 | Claude Code | done | `ai/morpho/cast/`, `panels.py`, `boards.py`, `angles.py`, `oval.py`, `prior.py`, `facescore.py`, `chibi-animate/motion/` |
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
| 19-chibi-pipeline-v2 | 0–1, 2.1–2.3, 2.5–2.35, 2.36–2.54 done | 2.4 | tasks.md; chibi-figure SKILL.md § 2 |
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
