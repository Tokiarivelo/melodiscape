# Handoff

> **Date:** 2026-12-29 · **Last updated by:** Claude Code
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).

Resume line:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- Branch `claude/sweet-shannon-ygzoos`: tasks 2.94 to 2.113, with `main` (phases O1 and O2) merged in; its pull request to `main` waits for the owner's review.
- PR #105 (`phase-G3-chibi-collar-points`, tasks 2.36–2.40 on the older `ai/parts/`) is merged, worktree in
  `.claude/worktrees/`; it holds `scripts/chibi/gallery_version.py`.
- Not ours, left uncommitted: `apps/web/src/app/oauth/complete/route.ts`, `infra/.env.example`,
  `infra/docker-compose.yml`, `ai/parts/garment.py`, the v20–v22 entries in `scripts/chibi/build_gallery.py`, the gen8-sheet gallery manifest
  and versions v28–v30, the `morpho-v1` / `morpho-v2` gallery versions and their manifests, the local reference viewer under
  `apps/web/src/{app/(bare)/forge/reference,app/dev-reference,features/forge-reference,xr/forge/reference-viewer.ts}`.
- Tests 2026-12-28: all web suites 2446 OK after both merges and 2.113, tsc clean, eslint 0 errors, realistic-objects 5 OK. API without `torch` (its host is refused in the cloud):
  593 OK, 2 skipped, 1 failed only because of the AWS settings of the cloud container (`test_s3_client`, passes with `AWS_CONFIG_FILE=/dev/null`); mypy: one error, `torch` missing here. Web and API not running.
  Suites go two by two (`--maxWorkers 2`), under two minutes each; API: `uv sync --frozen --no-install-package torch --no-install-package torchaudio`, then `uv run --no-sync pytest`.
- Owner's files: `~/Téléchargements/chibi-morpho/<character>/` and `~/Téléchargements/chibi-boy-gen8/parties-v30/`.
- Branch `phase-O2-game-look` (from `main` d2cdbbcf), commits "15-render-quality: 5.1" to "5.5" and this handoff, merged to `main` by its pull request. Merging does not deploy: only a `v*` tag does.
- `v1.8.1` (4f7d1529, `main` with phases O2 and O3 and tasks 2.109 to 2.119) is live since 2026-12-30 07:55 UTC. Rollback: `v1.8.0` (9690bf75). Phase O4 (7.1, 7.2) is not in it. Page: https://claude.ai/artifact/2TFxXkaMreWzQyUWmmx7tj
  Checked online: `/api/health` and `/api/ready` ok, `/play/demo` 200, 9 public characters (Sakamanga, Landy and Tany stay private: rights), the .glb of Ondin served in `zstd` (8.4 MB). Not checked: the look in a browser, a phone, a headset, an upload.
  Before it, on 4f7d1529: web 2485, API 598, tsc, eslint, ruff, mypy, schemas, architecture OK. On a hot computer (91 °C) two web tests pass their 60 s limit (`miniature-scene`, `world-state.property`) and one API test its 200 ms: run again alone, they pass (`miniature-scene` with `--testTimeout=400000`).
- Never commit `.claude/worktrees/`: an old worktree, branch `phase-G3-chibi-curls`, whose pending work of 2026-12-24 is in two local commits, not pushed, not merged (main has gone further).

### Measured on a real phone (2026-12-29, `main` 66000977)

- TCL T702W (Mali-G57 MC2, 4 GB, Android 14, Chrome 159), production build over `adb reverse`, `docs/phone-test.md`. The phone was **hot** (44 °C, thermal status 3 to 4): the speeds are pessimistic, measure again cold.
- Tier `low` (auto), explore / walk / ride: default world 60 / 60 fps; Sunlit Village 7 / 11 / 9 fps (555 k, 1,050 k, 306 k triangles); Living City 3 / 9 / 3 fps (1,320 k, 1,064 k, 1,494 k).
- Right on the phone: loading, play, pause, exact seek, no page error, no sideways scroll.
- Memory: Living City keeps 1.86 GB of buffers after a clean-up (v1.8.0 online: 1.98 GB, so not new; default world 0.07 GB); the phone went down to 0.4 GB free and Android closed Chrome processes.
  Read in the code, not proved: `partsOfScene` keeps each detailed model flat (`toNonIndexed`) beside its indexed form and the merged one; the flat one is only needed by the editor and the baked objects.
- `xr/sharpness.ts` starts again after a gap of 400 ms: at 3 fps it never asks for fewer pixels (sharpness stayed at 2).
- Tests the same day on this commit: web 2446, API 598, chibi-figure 176, chibi-animate 51, chibi-decor 8, gallery 15, other skills 14, PICO app (JVM) 15, all OK; tsc, eslint, ruff, mypy, schemas and architecture clean.

## 2. Last session (2026-12-28, Claude Code, spec 19 tasks 2.109 to 2.113: back with the song, lighter to draw, phones, a truer picture)

- 2.109 Pressing Play built the town again with another seed: who was driving lost the vehicle, a phone stopped for seconds. The world shown before Play is now the one of the first run (`use-play-seed.ts`), a new run gives the vehicle back
  to the viewer (`world-host.ts` `currentRoute`). The way home of a flier follows the song on a slow device. Seen in the real page, song playing: light plane home in 14.3 s, helicopter in 16.9 s, no leap.
- 2.110 Same picture, less work: `public/models/*.lod` (261 files, made by `scripts/blender/lods/build.mjs`, `ship.sh` runs it), culling of each instance, one program for all sizes (150 → 31), programs prepared while loading, ground tile.
  Living city, light tier: walk 4.84 → 0.81 M triangles, 198 → 99 calls. First entry in Explore: frozen 18 s → no picture over 1.5 s (software drawing).
- 2.111 Phones start on `low`; `xr/sharpness.ts` follows the pace; View panel → "Test the smoothness (30 s)"; `make phone`; guide `docs/phone-test.md`; ADR 011.
- 2.112 Seen in pictures of both tiers and cured: staff burnt into a white slab, trees like green balls, bare blue hills, plastic green parks, dark corners. Light tier, rustic village from above: 107 calls, 0.91 M triangles.
- Limits: every figure comes from software drawing. **No real phone, headset or gamepad was tried**; the owner's Android was very slow before this work and must be measured again.
- Models: .glb and .lod together 214.6 of 215 MB: **nothing more fits** without making others lighter. The previous section 2 was added at the **end** of `docs/handoff-archive/2026-12.md` (the file may not be read from here).
- 2.113 The device is read (`xr/device-grade.ts`), measured, remembered (ADR 012); account menu: 3D quality Auto / Light / High. Tried in the real page with five simulated devices; the grades come from public ranks,
  the reports of real devices correct them. What the camera sees is tested with a box in place of a wide sphere: 0 pixel differs, city walk 1.7 → about 1.5 M triangles at 640x400, 0.77 M and 91 calls on a phone screen.
- Merge of phases O1 and O2: `LodTwins` keeps main's dealing (each picture's own camera, shadows whole, two eyes) over our levels (`levelsOf`, `.lod` lists, five of them) and leaves out what is smaller than two pixels;
  the shadows of O2 are cut from the same lists; `lightenStandIn` serves only the models without a `.lod`.

### Before it, the same day (phase O2: the look of a game; phase O1 is in the archive)

- Owner's request: use `docs/game-dev-terms.md` (branch `claude/game-dev-terms`, now in `main`) to get pictures as beautiful and real as a video game. Terms and files: spec 15 `design.md` § The look of a game.
- Every term is a switch of `apps/web/src/xr/lighting/look.ts` (`__mwLook` in development). `scripts/look-shots.mjs --compare` photographs the same instant with and without them, `--time` times the graphics card alone.
- 5.2 shadows: the box of the map follows the walker, the sky colours them, the sun has its own light shapes (`shadow-shape.ts`): 12.0 to 5.2 M triangles in the map in the town centre. 5.3 air in the colour of the sky behind each
  thing, sun through leaves. 5.4 blades of grass on the lawns. 5.5 contact hollows, sun shafts, colours of the hour, smooth edges only where the machine holds 60 pictures a second.
- Cost on the owner's GTX 960M: about +6 ms a picture at `high` (69 to 75, 40 to 46), nothing measurable at `low`. The default neon world does not change; the sea only gets finer shadows.
- Bug cured: the pools of light under street lamps were lit at noon while the song was paused.
- Limits: seen in Chrome on one computer only: no phone, no headset, not in IWER. Not done: reflections in wet streets, triplanar mountains, depth of field, blades outside the town.

## 3. Next actions

000. **Agent** — phones (§ 1, Measured on a real phone): free the flat copies of the models, let the sharpness fall on a very slow device, then find what costs in the towns; measure again on a cold phone.
00. **Agent** — O1, next gains with the same picture: (a) `?make=chibi` in cinema mode draws the scene five times a picture, three of them for shadow lamps (about 730 draws): refresh a lamp's shadow only when something
   moved, then compare pixels (`xr/post`, `chibi-quality.ts`); (b) pack the chibi figures with meshopt at image build (Landy 31.6 to 14.7 MB, 9.3 MB once compressed); (c) `compileAsync` and a bounded model cache for phones.
0-. **Human** — look at `v1.8.1` online: the demo, Living City, a chibi, on a computer and a phone; upload a short song; Enter VR in the Quest Browser.
0--. **Human** — answer the four questions of `docs/multiplayer-plan.md` § 8 (chibi duels, teams, clans). Online, the demo is still the old world: Living City waits for 7.2, its PR and a new tag.
00a. **Human** — look at Living City at sunset on the lawns, then open Living City and `?make=chibi` on a phone and a tablet; say which sources of the chibi references may stay in the public repository.
0. **Agent** — "every object, one by one" is finished. Next: a list for the other villages in `TOWN_HOUSES`; then life: zoo animals and crabs that walk, people on the rides (in the cabins they wait for the owner); driving with the controllers of a headset.
   Too heavy for a Quest as they are (look tool): `nemo-reef` 45–60 M triangles, `abyssal-currents` 25 M, `coral-bay` 22–40 M, `enchanted-realm` 80–94 M.
   2026-12-27 (`claude/quest-sea-budget`): `nemo-reef` keeps 60 copies per kind (was 300); at `low`, a model with levels gets a stand-in of 1,000 triangles or the fewest that keep 90 % of its surface (`lightenStandIn`: 18 of 28 sea models lighter, 156 k to 87 k triangles of stand-ins; 10 left as authored, 6 of them under 4 k). Still heavy and left as authored: `staghorn_coral` 17 k, `fish_school` 15 k, `coral_fan` 14 k, `shipwreck` 8 k (their branches break apart: a lighter stand-in has to be made in `build_reef.py` / `build_sea.py`). Not yet measured at `low`; the near level (30–150 k per model) is untouched.
00. **Human** — `docs/phone-test.md` on the Android phone: send the three reports (living-city, rustic-village, default). They decide what to lighten next.
0b. **Human** — drive a car, a plane and an airship on a computer, a phone and with a gamepad: say what is too fast, too slow or too low on the screen.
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
| O1 lighter project, 1–5 | Claude Code | done | archive 2026-12 |
| O1 next gains (a)–(c) | — | todo | § 3, item 00 |
| O2 the look of a game, 5.1–5.5 | Claude Code | done | § 2 |
| 19-chibi-pipeline-v2 2.41 | Claude Code | done | `ai/morpho/` |
| 19-chibi-pipeline-v2 2.42–2.113 | Claude Code | done | `ai/morpho/cast/`, `panels.py`, `boards.py`, `angles.py`, `oval.py`, `prior.py`, `facescore.py`, `chibi-animate/motion/` |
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
- One heavy program at a time (TripoSR, Cycles, image generator): two run out of memory at 15 GB. The laptop throttles near 90 °C: stop the dev servers before the test suites, compare times in turns (A-B-A).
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
| 19-chibi-pipeline-v2 | 0–1, 2.1–2.3, 2.5–2.112 done | 2.4 | tasks.md; chibi-figure SKILL.md § 2 |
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
| 15-render-quality | agent tasks done, O1 and O2 done | 4.2 phone + Quest | design.md § The look of a game |
