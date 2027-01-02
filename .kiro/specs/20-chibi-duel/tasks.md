# Tasks — 20 chibi duel

One task = one commit (`20-chibi-duel: <n> <summary>`). One phase = one branch, one PR merged to `main`. No `v*` tag without the owner's word.

## Phase A — light fighters (`phase-A-light-fighters`)

- [x] A.1 Spec with the owner's decisions
  - _Requirements: 0_
- [x] A.2 `motion/fight/`: hidden faces out, fewer points, one picture, three levels, face in one piece; tests
  - _Requirements: 1.1–1.6, 1.8, 2.1_
- [x] A.3 Effects in one store: made by the tool, drawn by `xr/fight/`; the viewer opens both kinds of file; tests
  - _Requirements: 1.2, 1.3, 2.2, 2.3, 2.5_
- [x] A.4 `fight_url` in the gallery and the cast, a switch on `/chibi`; schemas, tests
  - _Requirements: 4_
- [x] A.5 Ondin: fight version, comparison board shown to the owner **before A.6**
  - _Requirements: 0.5, 1_
- [x] A.6 Feo: the same, shown to the owner before the measure
  - _Requirements: 0.5, 1_
- [x] A.7 `/duel`: two fighters and their set, levels by device; `duel-check.mjs`: the measure over USB; tests
  - _Requirements: 2.1, 2.5, 3.3_
- [x] A.8 Moved to B.8: from the side of a fight the full model cannot be told from the light one; it matters when the camera comes near
  - _Requirements: 2.4, 6.8_
- [x] A.9 60 pictures a second for three minutes on the TCL T702W, cold: held on a **hot** phone (40 °C, thermal status 3), which is harder: 60.2 in each half minute, 0.14 % late, 2026-12-30
  - _Requirements: 3.1_
- [ ] A.10 **Human** — Quest 3: 72 pictures a second
  - _Requirements: 3.2_

## Phase B — the fight (`phase-B-duel-rules`)

- [x] B.1 Research, requirements and design of phases B and C
  - _Requirements: 5–8_
- [x] B.2 `engine/duel/`: the simulation in whole numbers (a small plain state, moves as data, step, sum); tests of every rule, replay of random matches
  - _Requirements: 5, 7.1_
- [x] B.3 The short moves every fighter needs (walk, dash, crouch, jump, guards, blows, throw, dazed, rise): written once for the shared skeleton, packed beside each fight file
  - _Requirements: 5.2–5.8, 1.6_
- [x] B.4 The picture of a fight: state to `DuelState`, effects of a blow, camera
  - _Requirements: 2.3, 5_
- [x] B.5 Keyboard, gamepad, touch; gauges; pause, end, rematch; en, fr, mg
  - _Requirements: 6.1, 6.2, 6.5, 6.6, 5.16_
- [x] B.6 Against the computer, two on one machine, training
  - _Requirements: 6.3, 6.4_
- [x] B.7 The song: its length is the match, its sound follows
  - _Requirements: 0.2_
- [x] B.8 Near camera of the ultimate, full model where it can be held; matches kept and seen again
  - _Requirements: 6.7, 6.8, 2.4_
- [x] B.9 Proof: three browser engines, 8 ticks on the TCL, pace of real matches on the TCL
  - _Requirements: 7_
- [ ] B.10 Controls of the headset: the page opens in the headset's browser, but no controller plays a fight yet (cut out of B.9)
  - _Requirements: 6.1, 3.2_

## Phase C — online (`phase-C-duel-online`)

- [x] C.1 `engine/duel/rollback.ts`: session, guesses, going back, clocks kept together, sums; tests on a false network (delay, jitter, loss)
  - _Requirements: 8.1–8.5, 8.9_
- [x] C.2 Rooms and signalling in the API (`apps/api/music_world/duels/`); tests
  - _Requirements: 8.7, 8.11_
- [x] C.2b Our own relay: service `turn`, passes signed by the API; tests
  - _Requirements: 8.10, 8.11_
- [x] C.2c Cloudflare's relay beside ours, both given to the page; the player may choose
  - _Requirements: 8.10, 8.11_
- [x] C.3 WebRTC line, quality, coming back; the page of a room
  - _Requirements: 8.6–8.10_
- [x] C.4 Computer against phone, measured (`scripts/duel-line-check.mjs`)
  - _Requirements: 8.9_

## Phase M — many moves, and a film (branch `claude/busy-lovelace-ujabu0`)

- [x] M.1 What real fighting teaches: `docs/combat-moves-research.md`; requirements, repertoire and combos
  - _Requirements: 9, 10, 11, 12_
- [x] M.2 Prototype: rules of the new moves, three of them and one combo animated, reactions, walk, camera, entrances, end; shown to the owner
  - _Requirements: 9.1, 9.5, 11_
- [x] M.2b The owner said yes to the style (2026-12-31)
- [x] M.3 The common moves (`short.py`, `blows.py`, `chain.py`), punches and kicks, reactions (`taken.py`), one clip that holds them all
  - _Requirements: 9.1–9.3, 9.5, 9.5b, 9.6_
- [x] M.4 The moves of Ondin and of Feo in their cast modules
  - _Requirements: 9.4, 9.6_
- [x] M.5 Rules of the chains and of the ground; a test for each combo, the largest one, new files in the gallery, `RULES_VERSION`
  - _Requirements: 10.1–10.3, 12.3_
- [x] M.6 The computer by its level and its ways of fighting, the balance
  - _Requirements: 12.1, 12.2_
- [x] M.7 Punch and Kick on every device; training: lists, demonstration, success; three languages
  - _Requirements: 10.4_
- [x] M.8 Film: entrance skipped, dust of a dash, calm mode, tests of the camera
  - _Requirements: 11_
- [x] M.9 Looked at picture by picture, line; documents, release (the speed on a real phone is left to D0 of the handoff: no phone was within reach)
  - _Requirements: 7, 8.9, 11.3_

## Phase N — the whole public cast

- [x] N.1 `chibi-decor/light.py`: lighter sets, compared picture by picture (`same.cjs`); the 14 sets of the gallery
  - _Requirements: 13.2, 13.3_
- [x] N.2 The builder of a light fighter: a distance for each move, lights that do not vanish, doors that stay round, more than 256 effects
  - _Requirements: 1.2–1.8_
- [x] N.3 Ravinala, Fanilo, Jiro, Lokanga, Rivotra, Voninafo and Vavahady: `fight.glb`, `moves.glb`, seen beside their full models
  - _Requirements: 0.5, 13.1_
- [x] N.4 Everybody's combos for those without blows of their own; balance of every pair
  - _Requirements: 13.4, 12.1_
- [x] N.5 Menu: fighters by portrait, opponent chosen or left to chance, in three languages
  - _Requirements: 13.5_
- [x] N.5b The figures only moderators see: opened to the duel by the owner (rule 4.1), phase O
- [ ] N.6 Human: play them on a phone and in a headset; say who is too strong (`design.md` § Phase N) and whether they should have blows of their own
  - _Requirements: 3, 12.1_

## Phase O — all fourteen

- [x] O.1 The store holds ink, stone and effects with bones of their own; a beard is drawn on its chin; large round things stay round (`solid.py`, `pool.py`, `lattice.py`, `body.py`)
  - _Requirements: 14.2, 1.2–1.8_
- [x] O.2 The page draws them: one skin more, a fade for each bone, pooled stone, heaps for the new places
  - _Requirements: 14.2, 2.2, 2.3_
- [x] O.3 Thor, Jack, Sakamanga, Landy and Tany: `fight.glb`, `moves.glb`, portrait, seen beside their full models
  - _Requirements: 14.1, 0.5_
- [x] O.4 A cast open to the duel alone: manifest, API, choice of a song
  - _Requirements: 4.1, 14.3_
- [x] O.5 Combos and balance of the 55 new pairs
  - _Requirements: 14.4, 12.1_
- [x] O.7 The place by pictures, and combo tips on the screens of choice (owner's request, 2027-01-02)
  - _Requirements: 14.5, 14.6_
- [ ] O.6 Human: play them on a phone and in a headset; say who is too strong
  - _Requirements: 3, 12.1_
