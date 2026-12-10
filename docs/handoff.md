# Handoff

> **Date:** 2026-12-11 · **Last updated by:** Kiro
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).

Resume line:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- Branch `phase-F14-forge-faces`; last commit `be4d463b docs(18-music-forge): 14.5 add chibi rebuild skill`.
- Untracked, intentionally not committed: local-only reference viewer under
  `apps/web/src/{app/(bare)/forge/reference,app/dev-reference,features/forge-reference,xr/forge/reference-viewer.ts}`.
- Private generator, GLB, exact measurements and notes are under git-ignored `docs/reference/`; never publish or add to
  product assets. `git check-ignore` confirms the generator and GLB are ignored.
- Final private model: 33,020 triangles, 763,536 bytes; `check_figurine.py` reports every part touches the figure.
- Verification 2026-12-11: web `npx tsc --noEmit -p .` pass; targeted viewer ESLint pass; architecture validator pass;
  desktop 1280×800 and mobile 390×844 inspected, no console error, mobile scroll width 390; traversal request returns 404.
- Local web dev server responds on port 3001. No deployment, push, Quest check or production asset change.
- Existing full-suite baseline from 2026-12-10: web 305 files / 1,820 tests pass; API 590 tests pass.

## 2. Last session (2026-12-11, Kiro, spec 18 task 14.5)

- Rebuilt the git-ignored private chibi study from zero using the supplied front and rear views rather than patching
  the old primitive mesh.
- Four visual passes replaced the spherical hood, protruding eyes, tube-like cape folds, flat tunic and overlapping
  hand pose with a teardrop hood, padded opening, inset angular mask, connected cape, curved cloth and readable hand.
- Added layered armour, belt and buckle depth, an uneven cape hem, rear crown fold and bounded mechanical plinth detail.
- Attachment validation found five floating plinth details; all were rooted and the final check is green.
- Added `.kiro/skills/chibi-reference-rebuild/SKILL.md`: rights/storage gate, normalized measurements, rebuild threshold,
  front/rear workflow, hood/cape/mask recipes, iteration loop, viewer checks and completion gates.
- Registered the skill in `.kiro/steering/rules.md`, linked it from `forge-figurine`, documented spec 18 task/design 14.5
  and recorded Kiro usage. No protected identity or exact private measurement appears in tracked files.
- The local viewer remains untracked so its private filename cannot enter public history. The model and build notes remain
  ignored. Nothing was deployed or copied into the original forge cast.
- Remaining limit: procedural geometry and local lighting cannot reproduce a commercial sculpt or scan exactly; a pixel
  overlay needs the original reference files rather than images available only in chat.

## 3. Next actions

1. **Human** — open `http://localhost:3001/forge/reference`, rotate to front and rear, compare with the supplied images and
   say which silhouette still differs. Do not deploy or add the study to public assets.
2. **Agent, only on owner request** — further private matching: load `chibi-reference-rebuild`, `forge-figurine` and
   `blender-3d-models`; edit only the ignored generator; verify front/3q/side/rear3q plus `check_figurine.py`.
3. **Human** — decide whether the generic development-only viewer source should remain untracked. Never commit its private
   model filename or model; a tracked viewer would need a generic allow-list with no protected identifier.
4. **Human, spec 18 checks** — restart dev and inspect `/forge`, low quality, all original figurines, collection, place in
   world, STL in a slicer and tabletop handling on Quest (`18-music-forge/design.md` § Human checks / phases 11–13).
5. **Human, PICO** — spec `16-pico-port` task 1.3 on Windows/macOS/headset, then task 3.1 emulator/headset budget checks.
6. **Human, release** — OVH instance/bucket and API credentials; run roadmap 8 deploy, public cross-user/Muse/Quest checks,
   then roadmap 9 video and Devpost (`infra/README.md`, `docs/submission.md`).

## 4. Task ownership

| Task | Owner | Status | Note |
|---|---|---|---|
| 18-music-forge 14.5 | Kiro | done | Generic skill committed in `be4d463b`; private study remains ignored |
| Private local reference viewer | — | blocked | owner decision; untracked by design, never public |
| Private chibi visual approval | Human | todo | compare front and rear in local viewer |
| 18-music-forge human checks | Human | todo | browser, phone, slicer, Quest and real provider |
| 16-pico-port 1.3 / 3.1 | Human | blocked | requires supported machine, emulator or headset |
| 01-foundation 6.2–7 / roadmap 8 | Human | blocked | instance, bucket, domain and credentials |
| 03-world-engine-core 7 / 07-xr-mode 7 | Human | blocked | Quest 3 |
| 05-ai-world-director 7 | Human | blocked | real Muse/AWS credentials |
| 06-template-store 7 / 10-template-moderation 7 | Human | blocked | public URL, SMTP and real users |
| Roadmap 9.3–9.5 | Human | blocked | video, Devpost and posts |

## 5. Active pitfalls

- Private studies, generators, exact notes and GLBs stay in git-ignored `docs/reference/`; never public or product assets.
- Product forge figurines remain original: no third-party name, likeness, costume, logo or emblem.
- A hood torus reads as rubber tubing; use an annular cloth grid. A cape uses one connected sheet, not fold tubes.
- Keep base pipes and props inside the plinth bounds or object-fit framing shrinks the character.
- Run `check_figurine.py`; tiny rivets and grille bars can float even when previews look attached.
- Never read generated `apps/web/public/forge/`; rebuild it with `make forge-figurines` for product changes.
- Generated schemas and lockfiles are not hand-edited; secrets and `.env` never enter Git.
- New UI must pass mobile 390×844 and dispose WebGL resources; Quest remains a separate human check.

## 6. Open specs

| Spec | Status | Next task | Section to read |
|---|---|---|---|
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
