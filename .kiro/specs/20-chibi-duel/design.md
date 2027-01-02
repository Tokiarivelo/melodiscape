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

- `buttons.ts`: eleven bits (nine until phase M), one number a tick. `rules.ts`: the numbers of the fight. `sheet.ts`: the blows of a fighter as data; the short ones are the same for everybody, the string, the powers and the ultimate are read
  from the marks of the fighter's own clips, so **a new character brings its own fight with its file**.
- `fight.ts`: `step(match, state, buttons)` gives the next sixtieth of a second. In this order, for both sides at each step: read the buttons, decide, hold (throw, ultimate), move, part the bodies, blows, judge. What one does is always worked
  out from what the other one was before: seen in a mirror it is the same fight, and two blows at the same tick both count.
- Lengths are thousandths of a height, shares thousandths, every division cut to a whole number. A state is about eighty numbers; a tick takes 4 millionths of a second on the computer, so eight ticks played again cost nothing.
- `computer.ts`: sees the other one 26, 18 or 12 ticks late, never its buttons; what is too quick to be seen it guesses, as everybody does. 400 matches between equals: 195 won on the left, 204 on the right.
- Tests (`fight.test.ts`): every rule, whole numbers, the mirror, the bounds of every gauge, and that no series of buttons holds somebody for ever.

## The short moves (`motion/fight/short.py`)

Seventy-seven clips since phase M (`short.py`, `blows.py`, `chain.py`, `taken.py`; twenty-seven in phase B) written once for the shared skeleton, baked for each figure in `anim/moves.glb` (0.3 MB, joints and clips only) and named by `moves_url` in the cast and the gallery. `Fighter.load` lays them on the light file by the names of the
joints and of the shapes of the face. The duel offers only the characters that have both files.

## The game (`features/duel`)

- `lib/` has no React: `hands.ts` (keys, gamepad, fingers to eleven bits), `arena.ts` (asks the players, moves the fight on, tells picture, screen and sounds), `bout.ts` (a match from what was chosen), `song-clock.ts`, `sounds.ts` (the blows, made on the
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

# Phase M: many moves, and a film

Bodies and techniques: `docs/combat-moves-research.md`. Numbers of the tables are worked out by the rules themselves, never by hand: `apps/web/scripts/duel-combos.mjs` (does a combo hold, for how much, how wide is its tightest button) and `duel-balance.mjs` (who wins, with what).

## The repertoire

Eleven buttons: the nine of phase B, then Punch and Kick. `commands.ts` says what a button gives by what the fighter does (stands, dashes, hops back, is in the air, on the floor, has parried, ducks) and by the direction held; the first row that fits is given, and the list of training is written from it.
**Light and heavy together** give what only this character has. Everything that existed keeps its buttons: light, light, light; ↓ + light; ↓ + heavy (sweep); → + heavy (launcher); power, ↓ + power, power + heavy or throw; guard + light and throw; light held plays the plain string.

Ticks are sixtieths of a second; reach in heights of a fighter; *touched* and *on guard*: who may act first after it, in ticks (under 0: the one who struck is late).

| Blow | Buttons | Height | Sign / hurts / recovery | Damage | Reach | Touched | On guard | Beaten by | Goes on to |
|---|---|---|---|---|---|---|---|---|---|
| Elbow | → + Light | mid | 10 / 10–12 / 18 | 46 | 0.70 | +2 | -7 | Staying out of reach | string, any ground blow, powers |
| Hook, stepping back | ← + Light | high | 11 / 11–13 / 22 | 52 | 0.86 | +0 | -12 | Crouching | string, powers |
| Turned fist | ← + Heavy | high | 19 / 19–22 / 25 | 94 | 1.08 | +3 | -11 | Crouching, or a quick blow in its sign | powers |
| Rising knee | Guard + Heavy | mid | 12 / 12–14 / 22 | 66 | 0.68 | +2 | -7 | Distance: very short | launcher, powers |
| Duck | ↓ ↓ | - | 26 ticks in all | - | - | - | - | Low and mid blows, throws | body blow, falling heel, throws |
| Body blow | ↓ ↓, Light | mid | 9 / 9–11 / 19 | 58 | 0.76 | +8 | -7 | A low blow during the duck | any ground blow, powers |
| Falling heel | Heavy, Heavy (or ↓ ↓, Heavy) | from above | 17 / 17–20 / 28 | 82 | 0.90 | lifts | -13 | Standing guard, then a string | - |
| Forehead | → →, Light | mid | 9 / 9–12 / 25 | 56 | 0.72 | -3 | -14 | Guard, then anything | string, powers |
| Flying knee | → →, Heavy | mid | 14 / 14–18 / 30 | 78 | 0.76 | lifts | -18 | Guard, then a launcher | - |
| Slide | → →, ↓ + Light or Heavy | low | 12 / 12–18 / 28 | 54 | 0.82 | lifts | -24 | Low guard, a jump | - |
| Lunge | ← ←, Light or Heavy | mid | 14 / 14–17 / 29 | 76 | 1.12 | -8 | -17 | A side parry, guard then a dash | powers |
| Low kick, getting up | On the floor: Light | low | 11 / 11–13 / 27 | 34 | 0.88 | -9 | -20 | Low guard | - |
| Turning kick, getting up | On the floor: Heavy | mid | 14 / 14–17 / 29 | 54 | 0.90 | lifts | -20 | Guard, then the largest punish | - |
| Riposte | After a parry: Light | mid | 6 / 6–8 / 21 | 60 | 1.00 | +2 | -11 | Not being parried | string, any ground blow, powers |
| Turning answer | After a parry: Heavy | mid | 12 / 12–15 / 31 | 84 | 0.88 | lifts | -21 | Not being parried, escape | powers |
| Dive | In the air: ↓ + Heavy | from above | 8 / 8–24 / 16 | 68 | 0.72 | -10 | -19 | Standing guard, turned fist | - |
| Throw forward | → + Throw | throw | 10 / 10–12 / 26 | 118 | 0.66 | holds | - | Throw in time, crouching, a jump | - |
| Throw back | ← + Throw | throw | 10 / 10–12 / 26 | 112 | 0.66 | holds | - | Throw in time, crouching, a jump | - |
| Take-down | ↓ + Throw | throw | 16 / 16–19 / 31 | 100 | 0.68 | holds | - | A jump, a quick blow, Throw in time | - |
| Throw in the air | In the air: Throw | throw in the air | 5 / 5–9 / 25 | 120 | 0.70 | holds | - | Throw in time, staying on the ground | - |
| Feint | Guard during the sign of a Heavy or a Turned fist | - | 9 ticks in all | - | - | - | - | A quick blow at once | - |

### Punches and kicks

Two buttons more (owner, 2026-12-31): the height is in the direction. Each may be followed by any other one, by a character's own blow or a power, touched or guarded, in the order they are pressed; each once in a chain, and the second blow of a height only after its first. They take less than a light or a heavy blow: their strength is in going on, and in changing height in front of a guard.

| Blow | Buttons | Height | Sign / hurts / recovery | Damage | Reach | Touched | On guard | Beaten by |
|---|---|---|---|---|---|---|---|---|
| Straight punch | Punch | mid | 8 / 8–10 / 18 | 30 | 0.82 | +2 | -8 | Crouching out of reach |
| Hook punch | Punch, again | mid | 11 / 11–13 / 20 | 36 | 0.86 | +2 | -9 | Low blow, guard |
| Rising punch | ↑ + Punch | high | 10 / 10–12 / 22 | 38 | 0.78 | 0 | -11 | Crouching |
| Skyward punch | ↑ + Punch, again | mid | 13 / 13–16 / 30 | 52 | 0.84 | lifts | -20 | Guard, then a string |
| Low punch | ↓ + Punch | low | 9 / 9–11 / 20 | 28 | 0.80 | +1 | -11 | Low guard |
| Body punch | ↓ + Punch, again | mid | 10 / 10–12 / 21 | 38 | 0.80 | +2 | -10 | Guard |
| Front kick | Kick | mid | 12 / 12–14 / 22 | 42 | 0.96 | +1 | -10 | A quick blow in its sign |
| Side kick | Kick, again | mid | 14 / 14–17 / 22 | 50 | 1.00 | +1 | -11 | Guard, then a string |
| High round kick | ↑ + Kick | high | 14 / 14–17 / 25 | 52 | 0.96 | -1 | -13 | Crouching |
| Falling heel | ↑ + Kick, again | from above | 16 / 16–19 / 29 | 60 | 0.90 | lifts | -16 | Standing guard |
| Shin kick | ↓ + Kick | low | 10 / 10–12 / 20 | 32 | 0.90 | +1 | -11 | Low guard, a jump |
| Leg sweep | ↓ + Kick, again | low | 16 / 16–19 / 29 | 46 | 0.98 | lifts | -20 | Low guard, then a launcher |
| Air punch | In the air: Punch | from above | 8 / 8–14 / 18 | 40 | 0.82 | -4 | -12 | Standing guard, turned fist |
| Air kick | In the air: Kick | from above | 8 / 8–15 / 17 | 42 | 0.84 | -4 | -12 | Standing guard, turned fist |

### Ondin: water and lantern

| Blow | Buttons | Height | Sign / hurts / recovery | Damage | Reach | Touched | On guard | Beaten by | Goes on to |
|---|---|---|---|---|---|---|---|---|---|
| Ebb and flow | Light + Heavy | mid | 16 / 16–19 / 23 | 88 | 0.90 | lifts | -9 | Guard; a quick blow while it draws back | powers |
| Rolling wave | → + Light + Heavy | mid | 14 / 14–18 / 26 | 80 | 0.78 | +0 | -12 | Guard, then a string | powers |
| Undertow | ← + Light + Heavy | low | 15 / 15–18 / 26 | 58 | 1.12 | +1 | -17 | Low guard, a jump | string, any ground blow, powers |
| Whirlpool | ↓ + Light + Heavy | low | 12 / 12–14, 22–25 / 25 | 30 + 45 | 0.96 | lifts | -17 | Low guard, a falling heel | - |
| Crest | → →, Light + Heavy | from above | 16 / 16–20 / 28 | 76 | 0.90 | -6 | -16 | Standing guard, a throw in the air | powers |
| Breaker | In the air: Light + Heavy | from above | 10 / 10–22 / 18 | 78 | 0.76 | -6 | -15 | Standing guard, stepping back | - |

### Feo: dance and beat

| Blow | Buttons | Height | Sign / hurts / recovery | Damage | Reach | Touched | On guard | Beaten by | Goes on to |
|---|---|---|---|---|---|---|---|---|---|
| Two-step | Light + Heavy | mid | 10 / 10–12, 25–28 / 22 | 36 + 52 | 0.96 | +1 | -11 | Parrying the second one | powers |
| Offbeat | → + Light + Heavy | high | 21 / 21–24 / 22 | 92 | 1.06 | +5 | -7 | Crouching, a quick blow | powers |
| Half-moon | ← + Light + Heavy | mid | 18 / 18–22 / 26 | 88 | 1.06 | +1 | -13 | Guard, a low blow | powers |
| Floor step | ↓ + Light + Heavy | low | 10 / 10–12, 25–28 / 18 | 28 + 34 | 0.96 | lifts | -10 | Low guard, a falling heel | - |
| Freeze kick | → →, Light + Heavy | mid | 15 / 15–20 / 32 | 74 | 0.88 | lifts | -22 | Guard, then anything | - |
| Syncope | In the air: Light + Heavy | from above | 6 / 6–9, 16–20 / 16 | 34 + 46 | 0.84 | +2 | -7 | Standing guard, parrying the late one | - |

## The combos

Health is 1500. Without the ultimate no combo may take more than 525 (35 %): the largest one there is, found by trying every blow after every blow (`duel-combos.mjs --worst`), takes 451 (30 %). Two numbers: Ondin / Feo. `engine/duel/combos.ts` holds the list, `combo-times.ts` what the rules make of it (written by `duel-combos.mjs --write`), `xr/fight/combos.test.ts` plays every one.

| Combo | Buttons | Damage (share of the health) | Level | Tightest button | Way out |
|---|---|---|---|---|---|
| One, two, three | Light, Light, Light | 142 (9 %) | easy | 12 ticks | guard the first blow, escape |
| Shut the door | → + Light, Light, Light | 150 (10 %) | easy | 13 ticks | guard the first blow, escape |
| Watch your feet | ↓ + Light, ↓ + Light, ↓ + Heavy | 119 (8 %) | easy | 5 ticks | low guard, escape |
| Hammer | Heavy, Heavy | 167 (11 %) | easy | 11 ticks | guard the first blow, escape |
| Three fists | Punch, Punch, ↑ + Punch | 98 (7 %) | easy | 14 ticks | guard the first blow, escape |
| Two kicks | Kick, Kick | 92 (6 %) | easy | 16 ticks | guard the first blow, escape |
| Ladder | ↓ + Kick, Kick, ↑ + Kick | 118 (8 %) | easy | 14 ticks | low guard, escape |
| Down the stairs | ↑ + Punch, Punch, ↓ + Punch, ↓ + Kick | 114 (8 %) | middle | 14 ticks | guard the first blow, escape |
| Fists and feet | Punch, Kick, Punch, ↓ + Kick, ↑ + Kick | 156 (10 %) | middle | 9 ticks | guard the first blow, escape |
| Rain of fists | ↓ + Punch, ↓ + Punch, Punch, Punch, ↑ + Punch, ↑ + Punch | 164 (11 %) | middle | 11 ticks | low guard, escape |
| Duck and dig | ↓ ↓, Light, → + Heavy | 128 (9 %) | middle | 20 ticks | guard the first blow, escape |
| Up you go | Light, Light, → + Heavy, ↑, Light, Heavy | 216 (14 %) | middle | 12 ticks | escape before the lift |
| Sky fists | Punch, ↑ + Punch, ↑ + Punch, ↑, Punch, Kick | 165 (11 %) | hard | 14 ticks | escape before the lift |
| Knee lift | Guard + Heavy, → + Heavy, ↑, Light, ↓ + Heavy | 222 (15 %) | hard | 17 ticks | escape before the lift |
| Head first | → →, Light, Light, → + Heavy, Power | 293 / 256 (20 %) | hard | 9 ticks | guard the first blow, escape |
| Answer in kind | Parry, Light, Light, Light | 164 (11 %) | easy | 13 ticks | do not strike into guard |
| Caught in the sky | Parry, Heavy, ↑, Light, Throw | 249 (17 %) | hard | 20 ticks | do not strike into guard |
| Open window | Counter: → + Light, Guard + Heavy, → + Heavy, Power | 316 / 279 (21 %) | hard | 9 ticks | do not strike late |
| Back to the wall | At the edge: Light, Light, Heavy, Heavy | 211 (14 %) | middle | 9 ticks | leave the edge, escape |
| Windmill | At the edge: Kick, Punch, ↑ + Kick, Punch, ↓ + Kick, ↓ + Kick | 183 (12 %) | hard | 6 ticks | leave the edge, escape |
| Last word | Light, Light, Heavy, Power + Heavy | 609 (41 %), ultimate | hard | 12 ticks | guard the first blow, escape |

### Ondin

| Combo | Buttons | Damage (share of the health) | Level | Tightest button | Way out |
|---|---|---|---|---|---|
| Rising tide | Light, Light, → + Light + Heavy | 148 (10 %) | easy | 12 ticks | guard the first blow, escape |
| Undertow | ← + Light + Heavy, Light, Light | 162 (11 %) | middle | 13 ticks | low guard, escape |
| Backwash | Heavy, → + Light + Heavy, Power | 326 (22 %) | middle | 13 ticks | guard the first blow, escape |
| Whirlpool | ↓ + Light, ↓ + Light + Heavy | 100 (7 %) | easy | 11 ticks | low guard, escape |
| Breaking wave | Light, → + Heavy, ↑, Light, Light + Heavy | 202 (13 %) | hard | 10 ticks | escape before the lift |
| Swell | Punch, Kick, → + Light + Heavy, ↓ + Power | 260 (17 %) | middle | 6 ticks | guard the first blow, escape |
| Spring tide | Parry, Light, → + Light + Heavy, Power + Heavy | 603 (40 %), ultimate | hard | 16 ticks | do not strike into guard |

### Feo

| Combo | Buttons | Damage (share of the health) | Level | Tightest button | Way out |
|---|---|---|---|---|---|
| On the beat | Light, Light, Light + Heavy | 147 (10 %) | easy | 12 ticks | guard the first blow, escape |
| Off the beat | → + Light, ← + Light + Heavy | 134 (9 %) | easy | 8 ticks | guard the first blow, escape |
| Needle drop | ↓ + Light, ↓ + Light + Heavy | 88 (6 %) | easy | 13 ticks | low guard, escape |
| Chorus | ↓ + Kick, Kick, ↑ + Kick, Light + Heavy | 174 (12 %) | middle | 14 ticks | low guard, escape |
| Freeze frame | → →, Light + Heavy, ↑, Light, Heavy | 182 (12 %) | hard | 12 ticks | escape before the lift |
| Syncopation | Light, Light, → + Heavy, ↑, Light + Heavy | 190 (13 %) | hard | 12 ticks | escape before the lift |
| Encore | Parry, Light, Light + Heavy, Power + Heavy | 597 (40 %), ultimate | hard | 18 ticks | do not strike into guard |

## The one who is struck

`Strike.mark` says where: head, belly, legs, turned, slammed. `fight-view.ts` picks the clip; a slam goes down fast and comes up once a combo (`RULES.slam`, `RULES.bounce`). The one who strikes leans by a few hundredths so that the limb meets the body (`stretched`, from `touch`, measured on the clip when it is baked); the rules do not know it.

## Blows of a character

Written in its cast module with their rule (`own(name, title, rule)`), baked as `rule` in the extras of the clip, read by `own.ts`, which believes nothing: a number out of bounds loses the blow, never the match. A character without them has the common moves.

## Walk, camera, entrance, end

- `motion/fight/going.py`: a stride made with the gait of the project, at the speed of the rules: planted feet do not slide. Each character has its own stance (`DUEL`), Feo's on 120 beats a minute.
- `fight-camera.ts`: the director, a function of the state. Entrances one after the other (from low and far to full), sign of an ultimate from near, strong blows that push in and lean, the last blow slow and from three quarters, then round the winner. It keeps to one side of the fight and never cuts while they fight. All of it is off in calm mode.
- An entrance can be passed: any button after the first ticks (`RULES.entrances`, `Match.skips`). A dash leaves dust (`puffOf`).
- An upright phone stands far back: the eye climbs with the distance (`CLIMBS`), or it is under the waves of the set.

## Chains (M.5)

- `commands.ts`: a table by what the fighter does (stands, in a string, in the air, dashes, hops back, on the floor, has parried, ducks). The first row that fits the button and the direction is given.
- A blow that touched, or was guarded, may become any blow of its row *Goes on to*. Each blow once in a chain, the second of a height only after its first, so no chain goes round: `every combo ends` still holds.
- Two buttons a moment apart are still both together (`otherOf`): the *other* one is waited for, so that Light pressed fast stays the plain string.
- `combos.ts` is the only list: training shows it, the computer plays it, `combos.test.ts` holds it to its word. `follow.ts` says which step is done (`Follow`) and plays one (`Performer`). When each button is pressed is found by the rules (`duel-combos.mjs --write`), never by hand: **after any change of a number of the rules, run it again**.

## The computer (M.6)

`temper.ts`: five ways of fighting (rush, counter, grapple, dance, patient): what it opens with by distance, what it is better or worse at. Chosen in the menu, or drawn at the start among what fits the character (`LEANS`). The level changes how late it sees, how often it finishes a combo and how hard the combos are, never what it knows of the buttons: it does not read them.

700 matches a level between equals (Ondin / Feo): easy 47.4 / 52.6 %, normal 48.9 / 51.1 %, hard 49.4 / 50.6 %. Every blow is given at every level, none makes over 30 % of the damage; a match lasts 36 to 47 s; the largest combo seen took 382 (25.5 %).

## What breaks (M.5)

The rules keep marks (`scars`: where, how strong, when; at most `RULES.scars.most`) and how many bodies the heap at each end of the stage took (`walls`); `fight-ruin.ts` draws them from their age alone: cracks under a body that falls, stones that fly, roll once and stay, a heap that is down after three bodies (rocks on the shore, flight cases on the stage). Being in the state, they are the same for both players on line and in a replay. They change nothing in the fight.

## A body is loose (M.3)

`fight-jolt.ts` turns each part a little over whatever clip is shown: the head after the chest, the forearm after the arm, dying down; limbs beaten by the air in a flight. From the state only. Without it one reaction clip looks the same each time.

## Training (M.7)

`MovesBook` lists blows and combos by level with their buttons and damage; `lesson.ts` shows one (a performer holds our side), then gives it to the player, counts each blow in its place and says when it is done (`done` is kept on the device). `LessonStrip` stays out of the faces: `frame.ts` has a screen for it.

## Calm mode (M.8)

`steady.ts` changes the state before it is drawn, not the drawing: no shake, no flash, no stones in flight (they lie there at once), no swing of the limbs, a camera that stays. With reduced motion.

## Proof (2026-12-31, phase M)

- Each of the 35 combos is played to its end by a test, by both characters; the tightest button leaves 5 ticks (83 ms).
- Each blow looked at picture by picture from the side, by both characters, in the real renderer. Found and cured last: a body thrown backwards stood upright for a tenth of a second when it was let go, and its hat went through the head of the thrower: it now passes over it.
- Line: two pages of one computer, 100 ms there and back, 2 % lost, 60 s: 0 corrections over 3 ticks, 0 % of waiting (`duel-line-check.mjs --two --blind`; without a graphics card drawing alone made the line late, so nothing was drawn).
- Work of the processor, slowed down six times, nothing drawn: 59.6 pictures a second, 0.4 % late; 23 draw calls and 109,000 triangles in the mean, 27 and 127,000 at most.
- A touch shorter than one picture is heard (`Hands.fresh`): on a slow phone it was lost.
- **Not measured**: a real phone with these moves (60 pictures a second were measured on one in phase B), a headset, two homes.

# Phase N: the whole public cast

## Lighter sets (`chibi-decor/light.py`)

A set is unlit: all its light is in the colours of its points and in two pictures. So what stands still can be one mesh, and a flat wall needs no more points than its colours do. Each piece is thinned to a distance told by how far it stands from the
fighters (0.4 % of it, never over 0.012 heights, 0.002 underfoot), colours counted as form; then all that does not move is joined into at most three meshes. Floor, beams, and what turns or floats stay apart. `extras.set.stands` tells where each joined piece
stood, for the tests of placement. The sets of Feo and Ondin had never been lightened: all 14 were done together. And a beam or a floor is drawn in one go (`chibi-set.ts`): three.js drew their two sides one after the other for the same picture.

Triangles and draw calls of the place in the view of a duel, before and now:

| Place | Before | Now | File (MB) |
|---|---|---|---|
| Ondin | 82,188 / 11 | 24,377 / 7 | 1.69 to 1.17 |
| Feo | 75,036 / 23 | 16,400 / 13 | 1.51 to 0.80 |
| Ravinala | 54,068 / 10 | 23,373 / 6 | 1.37 to 1.13 |
| Fanilo | 29,108 / 16 | 22,331 / 9 | 1.37 to 1.06 |
| Jiro | 55,446 / 15 | 25,578 / 6 | 1.56 to 1.32 |
| Lokanga | 63,718 / 20 | 36,001 / 6 | 2.16 to 1.93 |
| Rivotra | 64,588 / 16 | 31,358 / 14 | 1.87 to 1.59 |
| Voninafo | 53,428 / 14 | 24,172 / 6 | 1.53 to 1.31 |
| Vavahady | 64,494 / 17 | 23,071 / 11 | 1.88 to 1.25 |
| Sakamanga, Landy, Tany, Thor, Jack (moderators) | 47,468 to 76,644 | 11,375 to 50,637 | 2.94 to 2.01 for the largest |

Ten views each (`same.cjs`): 0.3 of 255 away in the mean (1.3 at worst), plainly different points at most 0.54 % (Landy 1.66 %).

## Light fighters of the cast

| | MB | Triangles at the worst moment | Body by level | Outline by level |
|---|---|---|---|---|
| Ravinala | 3.53 | 39,115 | 21,876 / 10,500 / 5,469 | 99.4 / 98.9 / 98.1 % |
| Fanilo | 3.88 | 38,267 | 21,859 / 10,491 / 4,370 | 99.1 / 98.2 / 96.2 % |
| Jiro | 3.81 | 39,363 | 21,897 / 10,509 / 4,379 | 99.1 / 98.8 / 97.3 % |
| Lokanga | 3.85 | 38,483 | 21,865 / 10,473 / 4,370 | 99.0 / 98.1 / 95.9 % |
| Rivotra | 3.83 | 39,026 | 21,858 / 10,489 / 4,369 | 99.0 / 98.3 / 96.7 % |
| Voninafo | 3.81 | 39,091 | 21,876 / 10,496 / 4,370 | 99.0 / 98.3 / 96.7 % |
| Vavahady | 3.94 | 33,347 | 21,904 / 10,508 / 5,465 | 99.2 / 98.5 / 97.5 % |

Made with `--picture 1792 --normals 896`; Vavahady, whose 357 effects weigh more, with `--picture 1536 --normals 768 --store 112000`.

- **A distance for each move** (`pool.py`): the finest that holds 17,500 triangles at the worst moment of that move, then the finest for which all the moves hold in `--store`. With one for all, the field lines of a power had corners because of the leaves of the ultimate.
  The size is the one of each effect, not of its mesh: the same ring is a bracelet here and a door there.
- **A long glowing thread is a line** (`lattice.LINE`): a glow counted for a quarter of its form everywhere, and a door of light was an octagon.
- **A ball of light keeps three rows** (`lattice.GLOW`): with its two poles alone the fireflies had gone.
- A level with more than 3 % of wrong colours is made again with a quarter more triangles (`FULLER`) in place of stopping.

The five others (Thor, Jack, Sakamanga, Landy, Tany) came after: § Phase O.

## Combos and balance

`combosOf` and `toldOf` take the whole sheet. What a character without a style changes in everybody's combos is only its **first power**: its entry of `combo-times.ts` is keyed by the instants at which the blows of that power fall (`rhythmOf`), holds only what
is not the water's, and `null` when the combo cannot be done: Lokanga's fourth blow falls too late for the two that end on it. `duel-combos.mjs --write` writes it.

`duel-balance.mjs`, 160 matches for each of the 36 pairs at the normal level, share of its matches each wins: Vavahady 55.6, Voninafo 55.4, Feo 51.7, Ravinala 51.3, Ondin 51.3, Fanilo 47.7, Rivotra 47.1, Lokanga 46.0, Jiro 43.9 %. Three are a little outside 45 to 55 %; the widest pair is
Vavahady against Rivotra, 65 to 35 (with the fourteen: § Phase O). The reach and the number of blows of the powers make it. Left to the owner (N.6): no rule was changed, so `RULES_VERSION` stays 3. Largest combo without the ultimate: 347 (23 %).

## The menu

`FighterPick`: portraits in rows of five, a radio group with arrows, used for both sides and in a room. `pairOf(all, mine, theirs, luck)` decides who stands on the stage; `luck` is drawn once a visit, again when chance is pressed and when a fight is left. `?at=` and `?show=1` take no luck: a measure is the same each time.

# Phase O: all fourteen

## What the store holds now (`motion/fight/solid.py`)

Two kinds beside light, matter, smoke and floor: **ink** (a drawn beast, a dragon, a paw: toon colours, a black line that is the skin turned inside out a little further away) and **stone** (Tany's: what hides, takes light and throws a shadow).

- They hide what is behind them, so they are drawn first, from a second skin of their own. An effect may bring bones: each bone of a cat is a joint of that skin, named `bone_<move>_<number>_<joint>`; the page finds the effect it belongs to (`effectOf`) and gives every bone the fade of the cat.
- **The line keeps the triangles of its skin** (`solid.lines`): thinned apart, black came through the white.
- **The skin under paint moves less** (`SKIN`), and the paint (an eye, a stripe) stands off it (`LIFT`): a stripe had gone under the fur.
- Stone is painted from the place it had before it moved (`gBone` in `chibi-stone.ts`): one picture for every stone, whatever the bone does.
- At most 10 primitives all the same: a fighter without stone has no mesh for it.

## What the builder learnt

- **A beard is drawn on the chin** (`body.beards`): hundreds of hairs that lie on a part. One skin over them, right for a head of curls, was a black patch on Jack's.
- **A large round thing keeps its circle** (`pool.circle`, `lattice.round_`): domes, rings, moons, smooth spirals; a lightning is not one.
- **Dust is thinned by number, not by form** (`pool.CROWD`, `MOTE`, `OF`): one spark in three, a little paler each.
- **The face takes from the coat** (`--face`): with a small picture the mouths of Tany and Landy were smeared and the noses in facets, from near. The head is told up to 2.4 times finer, in triangles and on the picture, for the same weight.
- **A brow drawn on a piece of skin** (`faces.DRAWN`): Jack's had faded, 90 triangles could not hold its colours.
- **`--store` before `--picture`**: effects cost about five bytes a triangle, a picture a tenth smaller gives 100 kB back and nobody sees it. Landy's dragons had lost legs, horns and spikes at 92,000; at 158,000 the one of each power is whole.

| | MB | Triangles at the worst moment | Body by level | Outline by level | Options |
|---|---|---|---|---|---|
| Thor | 3.83 | 39,872 | 21,995 / 10,557 / 4,398 | 99.4 / 99.0 / 97.8 % | `--picture 1344 --normals 672 --store 150000 --face 1.6` |
| Jack | 3.95 | 39,510 | 21,656 / 10,394 / 4,330 | 99.0 / 98.5 / 97.7 % | `--picture 1792 --normals 896 --effects 17400 --store 125000 --face 1.3` |
| Sakamanga | 3.92 | 39,327 | 21,926 / 10,524 / 4,383 | 98.7 / 97.5 / 94.2 % | `--picture 1280 --normals 640 --effects 17400 --store 95000 --face 2.4` |
| Landy | 3.86 | 39,238 | 17,946 / 8,602 / 4,466 | 98.6 / 97.8 / 96.5 % | `--picture 1408 --normals 704 --triangles 18000 --effects 20900 --store 158000 --face 2.2` |
| Tany | 3.89 | 37,065 | 22,874 / 10,979 / 4,570 | 98.5 / 97.8 / 95.7 % | `--picture 1472 --normals 704 --triangles 23000 --store 82000 --face 2.4` |

Seen beside the full models, from eight angles, at eight moments, and the faces from near. What still differs: in Landy's ultimate, where three dragons fly at once, they are simpler (whiskers, some spikes); some of Sakamanga's cats lose a few stripes; hair shines in larger patches; Thor's whirl has corners from very near;
in Jack's ultimate the flash covers the word for a moment, and the red middle of his clock is white.

## Open to the duel alone

`"cast": {"version": "anim", "portrait": "portrait.webp", "only": "duel", "name": "Thor"}` in the manifest (`DUEL_ONLY` in `build_gallery.py`). The API says `only`, gives no `model_url`, and answers 404 for the full model and the detail; the choice of a song (`useSongCast`) leaves them out. The entrance, the ultimate and the victory of these five are seen on the light version on every device (2.4).
To close one again: take `"cast"` out of its manifest and its line out of `DUEL_ONLY`.

## Combos and balance of the fourteen

All 21 combos of everybody hold for each of the five. 160 matches for each of the 55 new pairs at the normal level, with the 36 of phase N, share of its matches each wins: Tany 53.9, Jack 53.8, Thor 53.7, Feo 52.9, Voninafo 52.6, Landy 52.4, Vavahady 52.3, Sakamanga 50.9, Ravinala 49.5, Ondin 48.7, Fanilo 47.1, Rivotra 44.7, Lokanga 44.6, Jiro 43.2 %.
Three are a little under 45 %; the widest new pair is Thor against Ondin, 62 to 38. No rule was changed, `RULES_VERSION` stays 3. Largest combo without the ultimate in these matches: 370 (25 %).

## The screens of choice (O.7)

`TilePick` holds the rows of pictures, the arrows and the roving tab stop; `FighterPick` and `PlacePick` only say what is on a tile. The picture of a place is `apps/web/public/duel/places/<fighter id>.webp` (320 x 200, 3 to 13 kB): the real stage of the duel without its fighters, so what is chosen is what is seen; a test asks for one for every fighter.
`ComboTip` stands over the button that starts, so it is never scrolled away: `tipsOf` orders the combos of the sheet of our fighter, which is read from the files that are on the stage. While another fighter loads, the last tip stays. On a phone on its side only the name and the buttons are left.

## Seen without a browser

This session had none. The real viewer and the real stage of the duel were drawn by Node with a WebGL 2 library made for it, on the processor: right for form, colour and order of drawing, worthless for speed. **Not measured**: a real phone, a headset, the page itself in a browser with the new fighters.
