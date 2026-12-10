# Handoff

> **Date:** 2026-12-11 · **Last updated by:** Kiro
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).

Resume line:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- Branch `phase-F14-forge-faces`; last substantive commit `66006661 docs(18-music-forge): record private refinement validation`.
  This handoff is committed separately.
- Tracked tree is clean. The local-only reference viewer remains intentionally untracked under
  `apps/web/src/{app/(bare)/forge/reference,app/dev-reference,features/forge-reference,xr/forge/reference-viewer.ts}`.
- Private generator, GLB, exact measurements and notes remain ignored under `docs/reference/`; `git check-ignore` passes.
- Final private model: 33,400 triangles, 17,838 vertices, 772,312 bytes; 208 parts in 16 clusters all attached.
- Verification 2026-12-11: front/3q/true-profile/rear3q renders inspected; desktop 1280×800 and mobile 390×844
  inspected; mobile width 390/390; five reload cycles with no console warning; architecture validator passes.
- Local web dev server responds on port 3001. No deployment, push, Quest check or product asset change.
- Existing full-suite baseline from 2026-12-10: web 305 files / 1,820 tests pass; API 590 tests pass.

## 2. Last session (2026-12-11, Kiro, private refinement after spec 18 task 14.5)

- Reviewed external Blender skills before installing seven globally: chibi proportions, character art, procedural
  sculpting, reference reconstruction, measurable validation, orthographic registration and contour-derived meshes.
- Replaced the hood's shared radial ring with separate outer and inner contours and independent padded/rear layers.
- Moved the mask and all facial layers backward and reduced their depth; only the nose keeps enough projection for 3/4.
- Expanded the rear hood to eight loft stations and reduced its depth. A dark crown seam was rejected and removed.
- Rebuilt and inspected front, three-quarter, true profile and rear three-quarter previews.
- Attachment validation passes; desktop/mobile framing and five navigation cycles pass without overflow or WebGL warning.
- Private build notes contain the exact changes and measurements. No private geometry or identifier entered tracked assets.
- Remaining limit: overlay, IoU and contour extraction need the original reference images as workspace files.

## 3. Next actions

1. **Human** — open `http://localhost:3001/forge/reference`, rotate to front and rear, compare with the supplied images and
   say which silhouette still differs. Do not deploy or add the study to public assets.
2. **Agent, only on owner request** — exact matching after image files are supplied: load `chibi-reference-rebuild`,
   `reference-analysis-validator`, `orthographic-registration` and `contour-to-mesh`; create private overlays and metrics.
3. **Human** — decide whether the generic development-only viewer source should remain untracked. A tracked viewer must
   use a generic allow-list and must not contain the private model filename.
4. **Human, spec 18 checks** — inspect `/forge`, low quality, original figurines, collection, world placement, STL in a
   slicer and tabletop handling on Quest (`18-music-forge/design.md` § Human checks / phases 11–13).
5. **Human, PICO** — spec `16-pico-port` task 1.3 on Windows/macOS/headset, then task 3.1 emulator/headset budget checks.
6. **Human, release** — OVH instance/bucket and API credentials; roadmap 8 deploy and public checks, then roadmap 9 video
   and Devpost (`infra/README.md`, `docs/submission.md`).

## 4. Task ownership

| Task | Owner | Status | Note |
|---|---|---|---|
| 18-music-forge 14.5 | Kiro | done | Generic rebuild skill committed; private study remains ignored |
| Private hood and face refinement | Kiro | done | geometry, attachment and local viewer checks pass |
| Private local reference viewer | — | blocked | owner decision; untracked by design, never public |
| Private chibi visual approval | Human | todo | compare front and rear in local viewer |
| Exact overlay / IoU validation | Human | blocked | supply original reference images as workspace files |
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
- A hood torus reads as rubber tubing; use separate measured contours and shallow cloth layers.
- `preview_models.py --views side` equals the front camera for a -Y-facing figurine; use `flank` for its true profile.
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
