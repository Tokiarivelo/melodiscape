# Handoff

> **Date:** 2026-12-17 · **Last updated by:** Claude Code
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).

Resume line:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- Branch `phase-G3-chibi-collar-points` (from `main` after PR #104, worktree
  `.claude/worktrees/phase-G3-chibi-collar-points`): spec 19 tasks 2.36–2.40; pushed, PR #105 to `main` (not merged).
- Main checkout still holds the previous session's uncommitted `garment.py` experiment (now in this branch: discard
  it there after the merge) and local gallery edits (`manifest.json` with v26–v28, `build_gallery.py`, `parts-v26..v28/`).
- Not ours, left uncommitted: `apps/web/src/app/oauth/complete/route.ts`, `infra/.env.example`,
  `infra/docker-compose.yml` and the untracked local reference viewer under
  `apps/web/src/{app/(bare)/forge/reference,app/dev-reference,features/forge-reference,xr/forge/reference-viewer.ts}`.
- Tests 2026-12-17: chibi skill `~/.venvs/bpy/bin/python -m unittest discover tests` (from
  `.kiro/skills/chibi-figure`) 83 OK; `scripts/agents/validate-architecture.sh` OK.
- Running: web on :3001, API on :8000 (`/chibi?gen=gen8-sheet&version=parts-v28`).
- Owner's files (private likeness, never committed): `~/Téléchargements/chibi-boy-gen8/parties-v26..v28/` (3 latest kept, gallery v26–v28).

## 2. Last session (2026-12-17, Claude Code, spec 19 tasks 2.36–2.40: collar, gallery folders, crotch; disk)

- Owner: go on with the collar; always delete old versions, keep the 3 latest (memory); v23 missing from the gallery.
- Disk: deleted old job scratch (2.3 GB), `~/Téléchargements/chibi-boy-gen8/parties-v1..v23`, gallery `parts-v22`, old `page/` copies,
  scratch bench/textures, gallery `parts-v20/21` (manifest entries removed): 16 GB → 19 GB free.
- 2.36 `garment.py`: `ChestTable`; front columns laid in (Y, z) at CHEST_ANGLE 1.25, X on the chest (smoothstep).
- 2.37: STAND_LEAN 0.7 (the stand and the roll lean back to the neck as they rise), FALL_TIP 0.05 (sharp point).
- 2.38: DROP_OUT 1.5 (the sides drop out from the stand as a cone), SEAM_SMOOTH 6: collar top at the sides ≤ 0.02 head.
- 2.39: chest lay and wrap pull from the drop's foot (`r_lay`): pinches gone (kink 0.08 → 0.008); cone on the front
  sides only (|th| 0.6–2.0): no vest under the collar in profile, wings ≤ 0.03 head.
- 2.40: `scripts/chibi/gallery_version.py` (the local API reads `.data/chibi-gallery`; keeps 3), collar points
  Y ±0.164 (fall 0.25 C), crotch read near the centre line: 0.14 head higher (`chibi-leg` § Method).
- Grid: points Y ±0.14, z -0.136 (photo ±0.15, -0.13; v22 ±0.10, -0.18); profile front ≤ 0.018 head at every row.
- Rejected variants: `chibi-garment-patterns` § What failed (v23–v26). STL closed; body IoU 0.889; 84 tests OK.
- Gallery: `build_gallery.py` would wipe gen8 (its private sources hold only v22), so v23–v26 were added straight to
  the served `apps/api/chibi-gallery/gen8-sheet/manifest.json` (main checkout, local only, likeness not committed).
- Owner files: `~/Téléchargements/chibi-boy-gen8/parties-v28/` (avant_apres.png: v27 top, v28 bottom). Gallery and
  pruning: `scripts/chibi/gallery_version.py` (the API reads `apps/api/.data/chibi-gallery`: that is why v26 fell back).

## 3. Next actions

1. **Agent** — loop on: the trousers' top reads as a balloon (the deep round trunk bottom meets round legs: a
   shading break, the front silhouette is right; `torso.py` depth under the hem, `chibi-leg`); the hands (thin flat
   palms; `--curl 70` only splayed them); the sleeve end (no rolled cuff, skin colour on the cuff). Gallery:
   `/chibi?gen=gen8-sheet&version=parts-v28`.
1b. **Agent** — left: the fringe's thin edge smoother than the curls above it; a second character to test the method
   beyond gen 8 (needs a reference sheet from the owner). Code: `ai/parts/`.
2. **Agent** — part improvements left (chibi-figure SKILL.md § 7): lid-crease line past the outer eye corner, curls
   as round bubbles (spiral locks), body depth a ratio (ask for a body
   profile panel), lower lip's underside shadow a little strong. Code: `.kiro/skills/chibi-figure/ai/parts/`.
3. **Agent** — spec 19 task 2.4 (head generated alone) is superseded in practice by 2.12; decide with the owner.
4. **Human** — spec 18 checks, PICO 1.3 / 3.1, release (OVH, video, Devpost) as before.

## 4. Task ownership

| Task | Owner | Status | Note |
|---|---|---|---|
| Chibi parts v12 verdict (colour, body) | Human | todo | files in § 3 |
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

- Local API reads `apps/api/.data/chibi-gallery` (`CHIBI_GALLERY_DIR`), not `apps/api/chibi-gallery`: add a version with
  `scripts/chibi/gallery_version.py` (both folders, keeps the 3 latest), or `/chibi?version=` falls back to the latest.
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
| 19-chibi-pipeline-v2 | 0–1, 2.1–2.3, 2.5–2.40 done | 2.4, part improvements | tasks.md; chibi-figure SKILL.md § 2d |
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
