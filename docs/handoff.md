# Handoff

> **Date:** 2026-12-15 · **Last updated by:** Claude Code
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).

Resume line:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- Branch `phase-G3-chibi-engine-bench` (pushed), last task commit `520a210f 19-chibi-pipeline-v2: 2.7 one-command
  pipeline (generate.py) and the method guide (METHOD.md)…`; no PR yet (task 2.4 open). This handoff is committed apart.
- Not ours, left uncommitted: `infra/.env.example` and the untracked local reference viewer under
  `apps/web/src/{app/(bare)/forge/reference,app/dev-reference,features/forge-reference,xr/forge/reference-viewer.ts}`.
- Tests 2026-12-15: chibi skill `~/.venvs/bpy/bin/python -m unittest discover tests` (from
  `.kiro/skills/chibi-figure`) 35 OK; API `uv run pytest -q tests -k chibi` 5 passed; web chibi-gallery + i18n vitest
  39 passed, typecheck and eslint clean; `scripts/agents/validate-architecture.sh` OK.
- Bench scratch (Doom runs, QA folders) lives in the session scratchpad only; durable copies are in the git-ignored
  `docs/reference/figurines/copies/bench1-engines/` and the committed gallery `apps/api/chibi-gallery/bench1-doom-engines/`.

## 2. Last session (2026-12-15, Claude Code, spec 19 phase G3: engine bench, gallery ids, colour, method)

- 2.1 engine adapters (`pipeline/engines/`: run, prep, decimate, TripoSR) and 2.2 Hunyuan3D-2mv through the official
  HF Space (owner approved sending Doom's images). Shape only: the Space's textured endpoint fails.
- Bench 1 (Doom): IoU close to TripoSR, but Hunyuan has the hood peak, cape folds and a crisp mask. Owner chose
  Hunyuan3D-2mv (2.3 ticked).
- 2.5 `/chibi` gallery: figurine id `<generation>/<version>`, selection in the URL `?gen=&version=&view=`, copy link.
- 2.6 `pipeline/modules/paint_views.py`: photos registered on the model and projected; unseen surfaces (68 %, no
  profile photo) from the ICP-aligned TripoSR mesh, its colours distribution-matched and snapped to the photo palette;
  grazing photo colour dropped where it contradicts the prior. QA ΔE front 17.5 / rear 19.7 (TripoSR 18.9 / 20.0).
  STL closed, 73 × 66 × 120 mm. Gallery version `bench1-doom-engines/painted`.
- 2.7 owner request: `METHOD.md` (full method, setup, commands, numbers, failed attempts, checklist) and
  `pipeline/generate.py` (one resumable command, `--dry-run`, `run.json`). SKILL.md § 2c / pitfalls / § 7 bench 2,
  design.md, ADR 009 and the rules table point to it.
- Report artifact updated: https://claude.ai/artifact/Q136SkbYpomnc5y92nNp1r.

## 3. Next actions

1. **Human** — look at `/chibi?gen=bench1-doom-engines&version=painted&view=back` and give a verdict per part; send
   the new orthographic sheet (front, 90° profile, back, 3/4, flat light; prompt in `METHOD.md` § 2.2).
2. **Agent** — spec 19 task 2.4 (head generated alone, joined under the collar): `.kiro/specs/19-chibi-pipeline-v2/
   design.md` § engines, `METHOD.md` § 6. Then open the PR of `phase-G3-chibi-engine-bench` and merge it.
3. **Agent, when the sheet arrives** — run `pipeline/generate.py` with the profile as `--engine-view left=…` and in
   `--paint`; compare with bench 2 through `--baseline`.
4. **Agent** — phase G4: v1 corrections as Blender modules with region masks respecting the identity's locked parts
   (hole in the cape back, lumpy hem).
5. **Human** — spec 18 checks, PICO 1.3 / 3.1, release (OVH, video, Devpost) as before.

## 4. Task ownership

| Task | Owner | Status | Note |
|---|---|---|---|
| 19-chibi-pipeline-v2 2.4 | — | todo | head alone; then PR of phase G3 |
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
| 19-chibi-pipeline-v2 | 0–1, 2.1–2.3, 2.5–2.7 done | 2.4 | tasks.md; `.kiro/skills/chibi-figure/METHOD.md` |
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
