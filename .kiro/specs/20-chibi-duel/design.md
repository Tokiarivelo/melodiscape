# Design — 20 chibi duel

## Phase A: where the weight is (measured 2026-12-30, `main` 191863bc)

| | Ondin | Feo |
|---|---|---|
| Body: triangles, primitives | 486,040 / 57 | 439,459 / 66 |
| Face that moves (lids, mouth, brows) | 13,891 / 5 | 14,980 / 5 |
| Effects in the file: nodes, triangles counted once for each node | 156 / 270,332 | 197 / 520,428 |
| Effects at the worst moment (ultimate) | 60,420 triangles, 27 draws | 134,364 triangles, 20 draws |
| Text of the file (tables of the animations) | 0.49 MB | 0.57 MB |

The effects weigh as much as the body: a light body alone would not hold requirement 1.2.

## The light file

Made by `python -m motion.fight` (skill `chibi-animate` § 5m) from the animated file. Eight primitives, of which a fighter draws two between two moves (body, face) and at most five in one:

| Node | What it is |
|---|---|
| `fight_body_0`, `_1`, `_2` | The body at three levels: three index tables over **one** table of points |
| `fight_face` | Lids, mouth, brows in one piece, carried by the head, moved by morph weights |
| `fight_plinth` | The plinth: read for its height, drawn only when a move throws it (Feo's record) |
| `fx_floor`, `fx_matter`, `fx_light` | Every effect of every move, in the order they are drawn: what lies on the floor, matter that hides and its own light, light that adds |

1. **What nobody sees goes first.** Each triangle is looked for from all round in poses taken in every clip; what is never in front is left out.
2. **Fewer points**: `meshoptimizer` keeps a share of the points of the full model, never new ones, so weights and lips of the unpicked sleeves stay exact. The face and the
   hands are measured as if they were larger. A coarser triangle whose corners lie on two patches of the picture shows whatever is between them (7 to 18 % of the surface had a wrong colour, and no outline told it):
   it is laid on one patch, and the builder refuses a level with more than 3 % of wrong colours (`fight/seams.py`).
3. **One picture for the whole figure**: patches unwrapped by Blender, the face given more room.
4. **What was lost is laid on the picture**: for each texel a ray goes from the light surface to the full one and brings back its colour, its normal and its matter.
   No patch of the picture may cover itself, and hollows are read inside one patch only.
   The normal is written in the frame three.js works out by itself (`getTangentFrame`): no tangents in the file.
5. Colours and normals in UASTC, matters in ETC1S (KTX2, the transcoder of the site). ETC1S keeps five bits of a colour: the dark hat came out in blue and green patches.
6. **Effects**: each piece (a drop, a sucker, a ring) loses whole rows and columns of the grid it was made of, to a distance told in heights of the figure, the finest that holds in 17,500 triangles at the worst moment.
   Measured beside its whole effect a drop is nothing, and the first try lost them all. They are one skinned mesh: each effect is one bone. The triangles are sorted by move, so a move draws one range. Fade, head and tail of each effect are read in a small table by its bone.
7. Tables of the animations in small numbers, everything packed by meshopt.

## On the screen

- `xr/fight/fight-file.ts` reads the marks and the pieces of the file: levels, face, plinth, store. `xr/fight/fight-effects.ts` draws the effects with the interface of `ChibiEffects`, so `/chibi` shows both versions in the same light.
- `engine/duel/types.ts`: `DuelState`, all that a picture of a duel depends on: for each fighter its move, the time in it, the move it leaves, its place on the line and its turn. Who writes it does not matter to the picture:
  `engine/duel/rehearsal.ts` today (both come in, then give each other all their blows), the simulation of phase B tomorrow. Lengths are in heights of a fighter.
- `xr/fight/fighter.ts` draws one fighter at a state, `xr/fight/fight-stage.ts` two of them in one set with the camera from the side (`engine/duel/side-view.ts`). Every move is shown once behind the curtain while loading,
  so that programs, points and pictures are on the card before the first blow.
- `xr/fight/fight-ratio.ts`: how many pixels. A world asks for more when the pace is good (`sharpness.ts`); in a duel that made every ultimate late (3 % of the pictures on the TCL), for two fighters on guard cost little and an ultimate covers the
  screen with light. Here the late pictures of an exchange decide, between two exchanges only, and only down.
- `xr/fight/fight-quality.ts`: what each grade of device is asked.
- `/duel` (`features/duel`): the rehearsal. `?grade=weak|fair|strong` draws as such a device does, `?at=6.2` holds one moment. Phase B gives it its rules and its buttons.
- `apps/web/scripts/duel-check.mjs`: the measure over USB. It counts the pictures of the page itself; the stage only writes on its element what it draws (`data-duel`).
- Contract: `fight_url` beside `detail_url` and `place_url`, in the gallery and in the cast.

## Measured on the TCL T702W (2026-12-30, production build over USB, phone at 40 °C, thermal status 3)

| | First try (`sharpness.ts`) | With `fight-ratio.ts` |
|---|---|---|
| Pictures a second, each half minute | 60.2 | 60.2 (three minutes) |
| Later than 25 ms | 3.1 to 4.1 % | 0.14 % |
| Slowest in a hundred | 33.2 ms | 16.7 ms |
| Pixels for each point of the page | up to 2 | 1.2 |

At most 154,497 triangles and 26 draws in a picture (two fighters, effects, the set of Ondin). What is left late: the first entrance, and Feo's ultimate.

# Phase B — the fight

## The rules (`engine/duel/`)

- `buttons.ts`: nine bits, one number a tick. `rules.ts`: the numbers of the fight. `sheet.ts`: the blows of a fighter as data; the short ones are the same for everybody, the string, the powers and the ultimate are read
  from the marks of the fighter's own clips, so **a new character brings its own fight with its file**.
- `fight.ts`: `step(match, state, buttons)` gives the next sixtieth of a second. In this order, for both sides at each step: read the buttons, decide, hold (throw, ultimate), move, part the bodies, blows, judge. What one does is always worked
  out from what the other one was before: seen in a mirror it is the same fight, and two blows at the same tick both count.
- Lengths are thousandths of a height, shares thousandths, every division cut to a whole number. A state is about eighty numbers; a tick takes 4 millionths of a second on the computer, so eight ticks played again cost nothing.
- `computer.ts`: sees the other one 26, 18 or 12 ticks late, never its buttons; what is too quick to be seen it guesses, as everybody does. 400 matches between equals: 195 won on the left, 204 on the right.
- Tests (`fight.test.ts`): every rule, whole numbers, the mirror, the bounds of every gauge, and that no series of buttons holds somebody for ever.

## The short moves (`motion/fight/short.py`)

Twenty-seven clips written once for the shared skeleton, baked for each figure in `anim/moves.glb` (0.3 MB, joints and clips only) and named by `moves_url` in the cast and the gallery. `Fighter.load` lays them on the light file by the names of the
joints and of the shapes of the face. The duel offers only the characters that have both files.

## The game (`features/duel`)

- `lib/` has no React: `hands.ts` (keys, gamepad, fingers to nine bits), `arena.ts` (asks the players, moves the fight on, tells picture, screen and sounds), `bout.ts` (a match from what was chosen), `song-clock.ts`, `sounds.ts` (the blows, made on the
  spot, no file), `dummies.ts` (training), `frame.ts` (what the controls leave of the page).
- **One tick a picture** on a screen of 60 (`engine/duel/pace.ts`): the clock of a page is uneven by a few milliseconds, and a fight that follows it to the letter jumps by two ticks, then none. The debt is paid only over half a tick.
- **The song is the clock of the page, not of the rules**: `SongClock` follows the time of the sound without its steps; the length of the match is a number of ticks read before the first one. A song that cannot be loaded or a browser that refuses
  the sound leaves a fight on the clock of the page.
- The gauges are read by React only when a number that can be seen changes (`hud.ts`), never at each picture; nothing over the picture is blurred during a fight.
- The camera leaves room for the thumbs: the stage is told which edges are taken (`FightStage.reserve`) and frames both fighters in what is left. Upright phone: gauges, fighters, thumbs, from top to bottom.
- A match is kept as rows of buttons (`replay.ts`): under 25 kB for the busiest 100 seconds, and refused under other rules.
- **The light version stays in the ultimate** (6.8): seen from near at 1920×1080 it holds; 38 MB more for one second a match are not worth it (`docs/open-questions.md`).
- Tuned by counting 60 matches between computers: gauges filled too slowly for an ultimate (one match in six); now one match in two.

## Proof (2026-12-30, phase B)

`node apps/web/scripts/duel-engines.mjs [--phone]` plays 48 matches in every engine at hand: Chromium 161, WebKit 27.2, Firefox and Chrome 159 on the TCL end in the same states, to the last number.

| | Chromium | WebKit | Firefox | TCL T702W |
|---|---|---|---|---|
| One tick, computers thinking (µs) | 2.2 | 1.6 | 4.0 | 2.5 |
| Going back and playing 8 ticks again (ms, median / slowest in a hundred) | 0.008 / 0.016 | under 0.04 | 0.04 / 0.08 | 0.012 / 0.024 |

`node apps/web/scripts/duel-check.mjs` now lets two computers fight, one match after the other (`--show`: the demonstration). TCL, production build over USB, **hot** (39 to 40 °C, thermal status 3), 120 s: 60.2 pictures a second, 0.04 % late,
152,585 triangles and 27 draws at most. Not measured cold, nor in a headset.

## Rooms and signalling (`apps/api/music_world/duels/`, C.2)

- The server brings two devices together and nothing more: no button, name or result comes to it. Contracts: `schemas/duel.py` (`DuelSeat`, `DuelSaid`, `DuelTold`); routes and close codes in `PROJECT.md` § 9.
- **A place is a token**, given once, kept sealed (SHA-256), said in the first message of the line. It is what lets a player come back (8.8): the page keeps it, opens a new line and enters again; the newest line has the place, the older one ends with 4409.
- **Side 0 makes the offers.** It offers at every `other: here`, which is said again when the other one came back on a new line: the old way between them is dead by then.
- **The room is looked at, not told**: a letter between two API workers says only "look again", and a line tells its device the difference between the room now and what it told before. A letter that is lost is made good at the next beat (15 s).
- Nothing is kept (8.7, 8.11): `leave` removes the room at once for both; otherwise it is forgotten 15 minutes after the last sign of life (time to send the link with another app), and 3 hours after it was made whoever is in it.
- The ten seconds of 8.8 are counted by the page that stays, not by the server: a player can lose the server's line while the fight goes on between the devices.
- **Our own relay** (owner, 2026-12-30; question 33): service `turn` (coturn) on the instance of the site. One switch, `TURN_SECRET`: the API signs with it a pass for each player (`infrastructure/coturn.py`), which dies with the room; the two never talk to each other. Empty: no relay, devices of the same network only.
- **Cloudflare's relay beside it** (owner, 2026-12-30): `infrastructure/cloudflare_turn.py` asks Cloudflare for a pass per player, 3 s at most; a refusal or a silence gives an empty list and a warning, never an error. `relays.py` asks both at once and gives the page every relay that answered, each marked `by: own | cloudflare`.
  The browser tries all of them and keeps the best way that works: this is the load balancing, and the replacement when one is full. The room also has a switch (Automatic, ours, Cloudflare's) which makes the two devices look for a new way through that one only. Tried with false answers of Cloudflare only: no key exists yet.
- Our relay was tried with a browser that may only go through it: a right pass carries the fight, a wrong one and an old one get nothing, a private address is refused. Not tried yet: the instance itself and its firewall.
- Seen on two uvicorn workers and Redis (2026-12-30): ten rooms at once, a line cut without a goodbye and taken up again, `leave`; no error in the log. The time of a letter was not measured seriously, the computer was busy with other work.

## The direct line and the room (`features/duel/lib/net/`, C.3)

- `ServerLine` (WebSocket: who is there, letters), `DirectLink` (WebRTC), `NetDriver` (the fight, on `Session`), `Room` (holds the three, the only one the page knows). No React in any of them: `room.test.ts` plays whole duels between two rooms on a false network.
- **Two channels, agreed in advance**: `buttons` (no order, never sent again: a late input is worthless, the next packet carries it, 8.4) and `talk` (in order, sure: fighter, place, song, ready, start, stop).
- **Every call has a number** (`call` in offer, answer and candidate): a letter of an older call, still on its way after somebody came back, is dropped. Side 0 offers, again after 4 s without an answer.
- The host chooses the place and the song, each their own fighter. The start holds the length, the intro and a sum of what both loaded: two versions of the game do not fight, they say so.
- **Who has left**: nothing heard for 1 s, the page says so and counts; 10 s, the other one wins (8.8). A page that was loaded again comes back to the room (its place is in `sessionStorage`), not to the fight: the inputs are gone with the page. A phone that slept more than 2 s knows that it is the one who was away.
- The end of a match is shown only when its tick is certain (8.6): the picture holds still for a few ticks.
- The quality of the line is always in sight: milliseconds, direct or through a relay, good / fair / weak.
- **The time goes on when the sound stands still** (`song-clock.ts`): without it, a call on the phone would freeze the fight and count as leaving.
- **The drawing loop is a class of its own** (`xr/fight/picture-loop.ts`): a load of new fighters took back the picture that was asked for but kept its number, so the loop never started again. On line this froze the host whenever the other one's fighter came late.

## Proof of the line (2026-12-30, C.4)

`scripts/duel-line-check.mjs`: both press keys as somebody in a hurry, the quick channel is made late and lossy, the delay is set during the fight from the trip the game measures. It refuses to conclude when the line was not bad enough or when nobody was hit.

| Wanted | There and back, middle (most) | Corrections of more than 3 ticks a second | Most ticks at once |
|---|---|---|---|
| Two pages, 100 ms, 2 % lost, 30 s | 101 (113) ms | 0.03 and 0.00 | 4 |
| Computer and TCL T702W, 100 ms, 2 % lost, 41 s | 100 (111) ms | 0.02 and 0.00 | 4 |
| The same, through our relay only, 20 s | 101 (111) ms | 0.05 and 0.05 | 4 |
| Computer and phone, the line as it is, 25 s | 4 (11) ms | 0.36 and 0.00 | 4 |
| Control: two pages, 250 ms, 2 % lost, 12 s | 254 (298) ms | 14 (must fail, and does) | 8 |

- The goal of 8.9 (less than 1 a second) holds. The two devices saw the same fight in every run: the sums never differed.
- The home Wi-Fi of the test keeps its devices apart (not even a `ping` goes through): they met only once a relay told them their addresses, here a `coturn` on this computer reached by USB. **"Same network" is not enough on such a box**: without a relay the page says that no way was found.
- Not measured: a mobile network, two real homes, the relay on the instance, Cloudflare's relay.
