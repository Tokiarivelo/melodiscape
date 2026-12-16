# Handoff

> **Date:** 2026-12-16 · **Last updated by:** Claude Code
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).

Resume line:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- Branch `phase-G3-chibi-temple-shelf` (from `main` after PR #87): spec 19 task 2.19 and gallery parts v7; pushed and
  merged to `main` at the end of this session.
- Not ours, left uncommitted: `apps/web/src/app/oauth/complete/route.ts`, `infra/.env.example`,
  `infra/docker-compose.yml` and the untracked local reference viewer under
  `apps/web/src/{app/(bare)/forge/reference,app/dev-reference,features/forge-reference,xr/forge/reference-viewer.ts}`.
- Tests 2026-12-16: chibi skill `~/.venvs/bpy/bin/python -m unittest discover tests` (from
  `.kiro/skills/chibi-figure`) 72 OK; `scripts/agents/validate-architecture.sh` OK.
- Running: web on :3001 (`/chibi?gen=gen8-sheet&version=parts-v7`), API on :8000.
- Owner's files (private likeness, never committed): `~/Téléchargements/chibi-boy-gen8/parties-v7/`.

## 2. Last session (2026-12-16, Claude Code, spec 19 tasks 2.18-2.19: face bands, temple shelf)

- 2.18 (PR #87): horizontal bosses between cheek and face removed (`skull.face_width`, nose sigma 0.045).
- Owner then: a bump runs from the eyes to the ears in front view; why is no generation a perfect match?
- 2.19: the face panel's outline at the eye rows is the side hair over the ear's top, but the hairline ends above:
  that width (0.34-0.37) came out as skin, the photo's skin is 0.285. `skull.skin_width` (g.Wsk, g.Tskin): the
  photo's skin run in front of the ear, W behind it (no notch over the ear), face front capped at it, ears' root on it.
- Lesson logged (chibi-figure § 7): every width read from an outline must say what it holds (hair, ears, skin).
- Skills: `chibi-skull` steps 1d, 1e and pitfalls. Gallery parts v7; owner files `~/Téléchargements/chibi-boy-gen8/parties-v7/`.

## 3. Next actions

1. **Human** — look at `/chibi?gen=gen8-sheet&version=parts-v7` or `~/Téléchargements/chibi-boy-gen8/parties-v7/`
   (avant_apres.png, visage_argile.png) and pick what to fix next.
1b. **Agent** — an automatic per-row check (model slice width vs the photo's skin run, every row) so shelves are
   caught before the owner sees them. Still wrong by angle: front, hair a smooth helmet (no loose curls), hairline a
   step and temple hair a wedge; 3/4, hard seam at the side
   hair's edge; profile, faint horizontal streaks in the cheek's colour, hair starts lower on the forehead than in the
   reference; back, ears flat slabs and a square tab at the nape. Code: `ai/parts/{hairline,hair,ears,volume}.py`.
2. **Agent** — part improvements left (chibi-figure SKILL.md § 7): lid-crease line past the outer eye corner, curls
   as round bubbles (spiral locks), shirt collar a flat slab at the shoulders, body depth a ratio (ask for a body
   profile panel), lower lip's underside shadow a little strong. Code: `.kiro/skills/chibi-figure/ai/parts/`.
3. **Agent** — spec 19 task 2.4 (head generated alone) is superseded in practice by 2.12; decide with the owner.
4. **Human** — spec 18 checks, PICO 1.3 / 3.1, release (OVH, video, Devpost) as before.

## 4. Task ownership

| Task | Owner | Status | Note |
|---|---|---|---|
| Chibi parts v7 verdict (temple shelf) | Human | todo | files in § 3 |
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
| 19-chibi-pipeline-v2 | 0–1, 2.1–2.3, 2.5–2.19 done | 2.4, part improvements | tasks.md; chibi-figure SKILL.md § 2d |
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
