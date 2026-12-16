# Handoff

> **Date:** 2026-12-16 · **Last updated by:** Claude Code
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).

Resume line:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- `main` at `eb38e6f0` (PR #77 merged: spec 19 tasks 2.12–2.13); this handoff on `phase-G3-chibi-parts-handoff`.
  Since the last handoff, PRs #73–#77 (gallery, v4 face fixes + tag v1.4.0, both-axes check and grid sheet, part
  modellers) were all merged.
- Not ours, left uncommitted: `infra/.env.example` (owner's real moderator e-mails) and the untracked local reference
  viewer under `apps/web/src/{app/(bare)/forge/reference,app/dev-reference,features/forge-reference,xr/forge/reference-viewer.ts}`.
- Tests 2026-12-16: chibi skill `~/.venvs/bpy/bin/python -m unittest discover tests` (from
  `.kiro/skills/chibi-figure`) 67 OK; `scripts/agents/validate-architecture.sh` OK.
- Generation 8 work files are in the session scratchpad only; the owner's copies (private likeness, never committed)
  are in `~/Téléchargements/chibi-boy-gen8/` (`grille/`, `parties-v1/`).

## 2. Last session (2026-12-16, Claude Code, spec 19 tasks 2.12–2.13: part modellers)

- Owner asked: skull built first and hair as a separate part; specialist code and skills for every body part
  (skull, eyes, mouth, ears, hair, arm, hand, fingers, body, clothes, feet); review all modelling skills.
- User-level modelling skills reviewed (orthographic registration, contour-to-mesh, reference-to-3d, character
  artist, chibi style, sculpting, validator): same contract as the grid sheet (front locks X/Z, profile sets depth).
- `ai/parts/` (one module per part, margin fields on slices, `volume.py` mesher) + `build_head.py`,
  `build_body.py`, `export_parts.py`, `join_head.py`; `cage_head.py` removed (split into the parts).
- Skull: cranium superellipsoid imagined under the hair (brow, widest row, hair back); hair = its own shell with a
  thinning edge. Body measured on the full-figure panel (chin from eye/mouth rows); trunk depth from the profile's chest.
- Gen 8 parts v1: body front IoU 0.892, STL 0 non-manifold / 0 boundary, 19 shells, 51.6 × 51.6 × 120 mm.
- 12 skills (`chibi-skull` … `chibi-clothes`) with rows in `rules.md`; chibi-figure SKILL.md § 2d and § 7 log.

## 3. Next actions

1. **Human** — look at `~/Téléchargements/chibi-boy-gen8/parties-v1/` (sheet.png, crane_nu.png, boy.glb) and say
   which part to improve first.
2. **Agent** — part improvements left (chibi-figure SKILL.md § 7, last entry): face relief flat in clay, V ledge at
   the fringe's end, shirt collar a flat slab at the shoulders, curls painted not modelled (a `chibi-hair` curl pass),
   body depth a ratio (ask for a body profile panel). Code: `.kiro/skills/chibi-figure/ai/parts/`.
3. **Agent** — spec 19 task 2.4 (head generated alone) is superseded in practice by 2.12; decide with the owner.
4. **Human** — spec 18 checks, PICO 1.3 / 3.1, release (OVH, video, Devpost) as before.

## 4. Task ownership

| Task | Owner | Status | Note |
|---|---|---|---|
| Chibi parts v1 verdict | Human | todo | files in § 3 |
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
| 19-chibi-pipeline-v2 | 0–1, 2.1–2.3, 2.5–2.13 done | 2.4, part improvements | tasks.md; chibi-figure SKILL.md § 2d |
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
