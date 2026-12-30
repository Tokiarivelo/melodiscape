# Handoff

> **Date:** 2026-12-30 · **Last updated by:** Claude Code
> **Format:** 6 fixed sections, **150 lines max**, rewritten at each handoff (see `.kiro/steering/handoff.md`).

Resume line:
```text
Read docs/handoff.md and continue with the next actions.
```

## 1. Repository state

- **Branch `phase-C-duel-online`** (from `main` a2fb7426): task C.2 committed (2a55fab8), not pushed, not merged, not deployed; tree clean, no service left running. Page: https://claude.ai/artifact/3qm6Mmp3T4daeqC58n2qi3
  Tests of C.2: API 165 (HTTP, accounts, system, duels, schemas), of which 34 new, the Redis ones included; web 2 new; ruff, mypy, architecture OK. The whole suites were not run: to do before the merge of the phase.
- **Chibi duel, phases A and B, and task C.1** (spec `20-chibi-duel`) are in `main` (pull requests #131, #132) and in **`v1.9.0`** (4e2524d2, live since 2026-12-30 16:02 UTC, a match played on the public site). **`v1.9.1`**: the same, with the choices of the duel's menu on one line (they were cut at 1280×720). Rollback: `v1.9.0`; before the duel, `v1.8.3`.
  Tests before the merge: web 2594 (four parts, two at a time), API 601, `test_fight` 29, gallery scripts, tsc, eslint (0 errors), ruff, mypy, architecture, all OK. No service left running.
- **`v1.8.2`** (7db86913) came on 2026-12-30 at 09:15 UTC: the demo is the Living City (phase O4, pull request #128) and generation 17 (#127). Rollback: `v1.8.1` (4f7d1529). Page: https://claude.ai/artifact/2TFxXkaMreWzQyUWmmx7tj
  Seen online in a real browser: the town at sunset, song playing, health and ready ok, 9 public characters, new cover. On the owner's phone (production build, thermal status 3): 15 / 20 / 25 pictures a second (explore, walk, ride). Not checked: headset, upload.
- **`v1.8.3`** (68cfae36) is live since 2026-12-30 09:37 UTC: the same with the compressed textures, which the security rule of the site used to block (7.4, #129). Rollback: `v1.8.2`. `models/civic_stadium.lod` is missing (404, the full model is drawn): `scripts/blender/lods/build.mjs`.
- Generation 17 (true proportions, `ai/print_solid.py` for any `.glb`): merged, pull request #127; it holds all of `claude/exciting-noether-kp5ehh`. `claude/game-dev-terms` was deleted (its text is `docs/game-dev-terms.md`, `pro-render` § 9 points to it).
- Tasks 2.94 to 2.120 and phases O1 to O3 are in `main`. Generation 18 (Nofy, task 2.121) is on `claude/trusting-cori-rsymp1`, made by another session: not merged, the owner has not said what to do with it.
- Not ours, left uncommitted: `apps/web/src/app/oauth/complete/route.ts`, `infra/.env.example`,
  `infra/docker-compose.yml`, `ai/parts/garment.py`, the v20–v22 entries in `scripts/chibi/build_gallery.py`, the gen8-sheet gallery manifest
  and versions v28–v30, the `morpho-v1` / `morpho-v2` gallery versions and their manifests, the local reference viewer under
  `apps/web/src/{app/(bare)/forge/reference,app/dev-reference,features/forge-reference,xr/forge/reference-viewer.ts}`.
- Owner's files: `~/Téléchargements/chibi-morpho/<character>/` and `~/Téléchargements/chibi-boy-gen8/parties-v30/`.

### Measured on a real phone (2026-12-29, `main` 66000977)

- TCL T702W (Mali-G57 MC2, 4 GB, Android 14, Chrome 159), production build over `adb reverse`, `docs/phone-test.md`. The phone was **hot** (44 °C, thermal status 3 to 4): the speeds are pessimistic, measure again cold.
- Tier `low` (auto), explore / walk / ride: default world 60 / 60 fps; Sunlit Village 7 / 11 / 9 fps (555 k, 1,050 k, 306 k triangles); Living City 3 / 9 / 3 fps (1,320 k, 1,064 k, 1,494 k).
- Right on the phone: loading, play, pause, exact seek, no page error, no sideways scroll.
- Memory: Living City keeps 1.86 GB of buffers after a clean-up (v1.8.0 online: 1.98 GB, so not new; default world 0.07 GB); the phone went down to 0.4 GB free and Android closed Chrome processes.
  Read in the code, not proved: `partsOfScene` keeps each detailed model flat (`toNonIndexed`) beside its indexed form and the merged one; the flat one is only needed by the editor and the baked objects.
- `xr/sharpness.ts` starts again after a gap of 400 ms: at 3 fps it never asks for fewer pixels (sharpness stayed at 2).
- Tests the same day on this commit: web 2446, API 598, chibi-figure 176, chibi-animate 51, chibi-decor 8, gallery 15, other skills 14, PICO app (JVM) 15, all OK; tsc, eslint, ruff, mypy, schemas and architecture clean.

## 2. Last session (2026-12-30, Claude Code, spec 20 task C.2: rooms and signalling)

- `apps/api/music_world/duels/`: `POST /api/duels`, `POST /api/duels/{room}/seat`, WebSocket `/api/duels/{room}/line`. No account. Contracts `schemas/duel.py`, routes and close codes in `PROJECT.md` § 9, choices in `design.md` § Rooms and signalling.
- For the page (C.3): keep the token (never in the address), enter again with it to come back; side 0 offers at **every** `other: here`; the ten seconds of 8.8 are counted by the page that stays; close code 4409 means "opened elsewhere", do not reconnect.
- Played on two uvicorn workers and Redis: ten rooms, a line cut and taken up again, `leave`. It found a server error when the device hung up first (fixed, tested). The speed was not measured: the computer was busy and hot.
- `packages/schemas/scripts/generate-ts.mjs`: a pydantic union told apart by one field was typed `any` in the web; now a zod union. Keep such unions flat (no alias inside another).
- New variable `DUEL_ICE_URLS`, empty: **two devices of different networks cannot meet until the owner answers question 33** (`docs/open-questions.md`; proposed: our own `coturn`).
- **Nothing is copied from Tekken, Naruto or another game** (`docs/fighting-game-research.md`): moves, pictures and sounds are ours. Keep it so: the repository is public.
- The session before (phase B, the game itself): `git show a2fb7426:docs/handoff.md` and `design.md` § The game. A character is in the duel when it has both `fight.glb` and `moves.glb`.

## 3. Next actions

**Duel, in this order** (branch `phase-C-duel-online`; `requirements.md` § 8, `docs/fighting-game-research.md` § 2)
D2. **Agent** — C.3: the direct line (first check that the Next dev server passes the WebSocket of `/api` on; Caddy does it by itself, not tried). A WebRTC data channel, unordered, never sent again; `pack` / `unpack` of `rollback.ts`; a `Driver` around `Session` for `features/duel/lib/arena.ts` (the place is ready); room page, quality of the line before and during,
   coming back within ten seconds, rematch; knock-out, victory and near camera only when their tick is sure (`Session.sure`); no pause on line; a word about addresses (8.10).
D3. **Agent** — C.4: computer against phone, measured at 100 ms and 2 % lost: under one correction of more than 3 ticks a second.
D4. **Human** — question 33 (`docs/open-questions.md`): how two homes find each other. Proposed: our own `coturn` on the OVHcloud instance (address and relay, no account, no third party; ports to open). Until then: same network only, and the page says so.
D5. **Human** — play `/duel` on the computer and the phone: which blow is too strong, too slow, too hard to do on a screen? Numbers: `engine/duel/rules.ts` and `sheet.ts`. Listen to the sounds.
D6. **Human** — A.10: `/duel` in a Quest 3, 72 pictures a second. **Agent** — B.10: play with the controllers of a headset.
D7. **Agent** — more fighters: the other characters of the public cast have no `fight.glb` nor `moves.glb` (two commands each, `chibi-animate` § 5m; each shown beside its full model to the owner). Effects with bones, ink and stone are refused by the tool: to be added for those who have them.
D8. **Agent** — a local API reads its own copy of the gallery: `python3 scripts/chibi/build_gallery.py --only gen9-ondin --only gen11-feo` once, or `/duel` says that two fighters are missing.
D9. **Later** — phase D (accounts, friends, clans) and phase E (teams on line): `docs/multiplayer-plan.md` § 5.

**Rest of the project**
**Agent** — the demo is a heavy town: 15 to 25 pictures a second on the owner's phone. Next gain (`design.md`): do not draw what the houses hide, more than half of the triangles. The phone answers `adb` while it shares its connection (`docs/phone-test.md`).
00. **Agent** — O1, next gains with the same picture: (a) `?make=chibi` in cinema mode draws the scene five times a picture, three of them for shadow lamps (about 730 draws): refresh a lamp's shadow only when something
   moved, then compare pixels (`xr/post`, `chibi-quality.ts`); (b) pack the chibi figures with meshopt at image build (Landy 31.6 to 14.7 MB, 9.3 MB once compressed); (c) `compileAsync` and a bounded model cache for phones.
0-. **Human** — look at `v1.9.1` online: the duel, the demo, Living City, a chibi, on a computer and a phone; upload a short song; Enter VR in the Quest Browser.
00a. **Human** — look at Living City at sunset on the lawns, then open Living City and `?make=chibi` on a phone and a tablet; say which sources of the chibi references may stay in the public repository.
0. **Agent** — "every object, one by one" is finished. Next: a list for the other villages in `TOWN_HOUSES`; then life: zoo animals and crabs that walk, people on the rides (in the cabins they wait for the owner); driving with the controllers of a headset.
   Too heavy for a Quest as they are (look tool): `nemo-reef` 45–60 M triangles, `abyssal-currents` 25 M, `coral-bay` 22–40 M, `enchanted-realm` 80–94 M.
   2026-12-27 (`claude/quest-sea-budget`): `nemo-reef` keeps 60 copies per kind (was 300); at `low`, a model with levels gets a stand-in of 1,000 triangles or the fewest that keep 90 % of its surface (`lightenStandIn`: 18 of 28 sea models lighter, 156 k to 87 k triangles of stand-ins; 10 left as authored, 6 of them under 4 k). Still heavy and left as authored: `staghorn_coral` 17 k, `fish_school` 15 k, `coral_fan` 14 k, `shipwreck` 8 k (their branches break apart: a lighter stand-in has to be made in `build_reef.py` / `build_sea.py`). Not yet measured at `low`; the near level (30–150 k per model) is untouched.
00. **Human** — `docs/phone-test.md` on the Android phone: send the three reports (living-city, rustic-village, default). They decide what to lighten next.
0b. **Human** — drive a car, a plane and an airship on a computer, a phone and with a gamepad: say what is too fast, too slow or too low on the screen.
0a. **Human** — play `?make=object:car_sedan`, `car_suv`, `lorry_box`, `metro_head`, `boat_tug`, `plane_light`: say what is missing in the mechanics and whether the room is light enough; play `?make=chibi` and `?make=object` on a computer with a graphics card and on a phone; listen to the atelier's tune.

1. **Human** — look at generation 5 (files sent on 2026-12-24) and at v30 (`parties-v30/`); say what to fix next, whether the renders and models may be
   committed (public repository) and shown on `/chibi`.
1a. **Human** — ask for a real model sheet with `chibi-figure/PROMPTS.md` § 1: the current one contradicts itself, it is now the largest limit.
1a0. **Human** — look at Tany on `/chibi`: is the face close enough to the sheet, whose picture is it, may she go in the public cast?
1a'. **Human** — look at Tany, Landy, Sakamanga, Vavahady, the scouts and the wardrobe on a real phone (only emulated here); decide whether the red vest may ever move.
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
| 20-chibi-duel A, B.1–B.9, C.1 | Claude Code | done | in `v1.9.1` |
| 20-chibi-duel C.2 | Claude Code | done | branch `phase-C-duel-online` |
| 20-chibi-duel C.3–C.4, B.10 | — | todo | § 3, D2, D3, D6 |
| 20-chibi-duel A.10, TURN, balance | Human | todo | § 3, D4 to D6 |
| O2 the look of a game, 5.1–5.5 | Claude Code | done | § 2 |
| 19-chibi-pipeline-v2 2.41 | Claude Code | done | `ai/morpho/` |
| 19-chibi-pipeline-v2 2.42–2.119 | Claude Code | done | `ai/morpho/cast/`, `panels.py`, `boards.py`, `angles.py`, `oval.py`, `prior.py`, `facescore.py`, `chibi-animate/motion/` |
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
| 20-chibi-duel | A, B, C.1, C.2 done (A.10, B.10 open) | C.3 | requirements.md § 8; design.md § The game, § Rooms and signalling |
| 19-chibi-pipeline-v2 | 0–1, 2.1–2.3, 2.5–2.119 done | 2.4 | tasks.md; chibi-figure SKILL.md § 2 |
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
