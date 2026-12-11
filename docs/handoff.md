# Handoff

> **Date:** 2026-12-10 · **Last updated by:** Claude Code
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).

Resume line:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- Branch `phase-F14-forge-faces`; last substantive commit `13983f44 docs(18-music-forge): record hood reconstruction passes`.
  This handoff is committed separately.
- Tracked tree is clean. The local-only reference viewer remains intentionally untracked under
  `apps/web/src/{app/(bare)/forge/reference,app/dev-reference,features/forge-reference,xr/forge/reference-viewer.ts}`.
- Private generator, GLB, exact measurements and notes remain ignored under `docs/reference/`; `git check-ignore` passes.
- Final private model v17: 82,982 triangles, 1,872,508 bytes; 267 parts in 6 clusters all attached.
- Verification 2026-12-11: thirteen private rebuild captures, each from front/3q/true-profile/rear3q; final desktop
  viewer capture inspected; architecture validator passes. Exact reference overlay remains blocked by chat-only images.
- Local web dev server responds on port 3001. No deployment, push, Quest check or product asset change.
- Existing full-suite baseline from 2026-12-10: web 305 files / 1,820 tests pass; API 590 tests pass.

## 2. Last session (2026-12-10, Claude Code, private v14 rebuild then v15 face and folds)

- 2026-12-11, v18: added a private sculpt pass (`docs/reference/figurines/copies/sculpt_ref_doom.py`) over the
  blockout. Each material gets a voxel remesh, Taubin smoothing and scripted crease, inflate and grab brushes, then a
  PBR material. The dev viewer `reference-viewer.ts` (untracked) now keeps GLB metal/roughness and uses a
  RoomEnvironment. Method: `chibi-reference-rebuild` § 8b. Still open:
  - a normal bake to a light mesh (the GLB is 6 MB);
  - eye whites too large;
  - lumpy upper cape folds.
- The four source images are now stored privately in `docs/reference/figurines/copies/refs/` (ignored).
- v13 failed the rebuild threshold: `Builder.torus(axis="Z")` silently draws a vertical hoop (loops round the legs and
  base); hood, tunic and cape were thin slabs; the raised hand was open instead of a fist.
- Replaced the private generator with v14: local any-axis `ring()`, thick `sheet()` cloth for hood, cape and skirt,
  curved mask plates, both fists, foot on a ribbed step. v13 kept as `build_ref_doom_v13.py`.
- Six render passes (front/3q/flank/rear3q) plus side-by-side crops against the hi-res front; notes in private
  `BUILD_NOTES.md` pass 9. Result: 52,034 triangles, 1,180,260 bytes, 231 parts in 7 clusters, attachment check OK.
- Local viewer desktop capture inspected; architecture validator passes. No tracked code, product asset or deploy changed.
- Private owner-only artifact "Chibi rebuild v14" (before/after turntables, renders only) published at the user's request.
- v15 on owner feedback: face rebuilt from measured fractions (mask H/W 1.14 like the source), folds on hood, chaperon,
  cape and tunic. 76,210 triangles, 1.72 MB, 229 parts in 9 clusters, attachment OK. Artifact updated (v14 → v15).
- Generic lessons added to skills `chibi-reference-rebuild` (face fractions, hood shell, folds table),
  `blender-3d-models` (torus axis) and `forge-figurine` (sheet cloth).
- v16 on owner feedback (brows, nose, eyes, cheeks, forehead): features redrawn from a 700 px head close-up as rounded
  plates (`face_panel` rings + bulge); skill gained a face close-up checklist. Artifact updated v15 → v16.
- v17 from a full-size helmet photo (private `refs/mask-real.jpg`): separate jaw plates, riveted stepped mouth frame,
  long chin, V crown seam, tapered lower face. Skill gained the structure-reference and skull plate-map rule.
- Still different: flat silver, crisp procedural plates, regular folds, simplified greaves; no registered overlay.

## 3. Next actions

0. **Human decision** — `scripts/blender/build_forge_figurines.py` calls `b.torus(..., axis="Z")` six times (lines
   66, 209, 273, 348, 574, 580): those rings are built upright. Fixing them changes product forge assets
   (`make forge-figurines`, spec 18 checks); not done without approval.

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

- Private studies, generators, exact notes and GLBs stay in git-ignored `docs/reference/`; never public or product assets.
- Product forge figurines remain original: no third-party name, likeness, costume, logo or emblem.
- A hood torus reads as rubber tubing; use separate measured contours and shallow cloth layers.
- `Builder.torus` supports only axis X/Y; `Z` silently builds a vertical hoop.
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
