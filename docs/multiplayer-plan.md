# Multiplayer plan: chibi duels, then teams and clans

> **Date:** 2026-12-30 · **Status:** accepted by the owner (§ 8). Phases A and B are done (`/duel`, spec `20-chibi-duel`), and the heart of phase C (rollback, task C.1). Next: rooms and the direct line (C.2 to C.4).
> Terms: `docs/game-dev-terms.md` § 10. Each phase becomes a spec under `.kiro/specs/`.

## 1. What the owner wants

1. The smoothness of a good online game, on every device.
2. A one-against-one chibi fight in the spirit of Tekken, where players on a computer, a phone and a headset meet each other.
3. Later, an online game with teams and clans.

## 2. How online games are made

- **The network never carries 3D.** Each player already has the models. Only button presses or positions travel: a few bytes, many times a second.
  Smoothness depends mostly on what each device has to draw.
- **The game is cut in two.** The *simulation* knows positions, blows and health, and moves in fixed steps (60 a second), without any 3D. The *view*
  draws that state at the pace of the device: 30, 60 or 90 pictures a second. `worldStateAt(plan, t)` already follows this idea for the music.
- **The network method depends on the kind of game.**

| | Duel | Teams |
|---|---|---|
| Method | Rollback: guess the other player's input, go back and correct when the guess was wrong | Authoritative server: it decides, clients predict their own player and smooth the others |
| What travels | Inputs of both players | Inputs up, state of nearby players down |
| Transport | WebRTC data channel (unordered, no resend), with a TURN relay when a direct link fails | WebSocket first; a faster transport only if measures ask for it |
| Main risk | Two devices that do not compute the same thing | Cost of the server, and cheating |

## 3. Where the project stands (measured on 2026-12-30, `main` 4f7d1529)

| | Ondin | Feo | Proposed target for a fight |
|---|---|---|---|
| Triangles | 672,691 | 809,603 | 15,000 to 40,000 |
| Primitives (draw calls before shadows) | 145 | 172 | 5 to 10 |
| Bones | 37 | 42 | one shared skeleton, at most 45 |
| File, before compression on the wire | 15.6 MB | 18.2 MB | 2 to 4 MB |

- In Ondin, the skinned body holds 486,040 triangles and the unlit effects 172,760. A duel can reach 1.5 million triangles without the set or the shadows.
- Every figure already has the same 12 clips: `idle`, four entrances, `combo`, two powers, `ultimate`, `hit`, `down`, `victory`.
- `apps/web/src/xr/chibi-duel.ts` places an opponent and makes them react, but the blows are written in the clips. There is no player input, hit test, guard or health.
- 9 characters are public. Sakamanga, Landy and Tany are private (rights on their pictures) and cannot join a public roster as they are.

## 4. Rules that hold from the first line of code

1. **The fight simulation is pure and deterministic**: same inputs, same state, on every device. It lives in `apps/web/src/engine/`, without Three.js.
2. **Whole numbers for positions, speeds and time.** No `Math.random`, no clock, no `Math.sin` in the simulation: browsers may round these functions differently. Use a seeded generator and tables.
3. **Hit and hurt boxes are data**, baked from the clips into tables per tick. The simulation never reads a bone of the 3D model.
4. **The state is small and can be copied**, so that it can be saved every tick and restored.
5. **The view never changes the result.** Light, camera, particles and sound follow the state; a slow device draws less, it does not play slower.
6. **Never trust a client** for a ranking, a reward or a clan.

Rollback cannot be added cheaply at the end: a simulation that breaks rules 1 to 4 has to be written again.

## 5. Phases

### Phase A: light fighters

- A fight version of each figure beside the full one: simplified mesh, fine detail baked into a normal map, one texture atlas, few materials.
- Two or three levels of detail, chosen by the existing device grade (`xr/device-grade.ts`).
- Effects taken from a pool prepared while loading, never created during a blow.
- The full model stays for the entrance, the ultimate and the victory, on devices that can hold it.
- **Done when** two fighters and their set hold 60 pictures a second on the TCL T702W, cold, for three minutes, and 72 on a Quest 3. Start with Ondin and Feo.

### Phase B: local duel

- Simulation: moves, start-up / active / recovery ticks, guard, stun, push, health, and the length of the song as the time limit (§ 8).
- Controls: keyboard, gamepad, touch, headset controllers, all turned into the same small set of inputs.
- Two players on one machine, and a simple opponent played by the computer.
- **Done when** a recorded match replayed from its inputs gives the same final state in Chrome, Firefox and Safari, and saving, restoring and replaying 8 ticks fits in one frame on the phone.

### Phase C: online duel

- Rollback of up to 8 ticks, with about 2 ticks of input delay (both to be tuned by playing).
- A small real-time service for rooms and signalling, beside the FastAPI API; a TURN relay for closed networks.
- Private room by link first, then matchmaking by region and level.
- A checksum of the state exchanged regularly, to detect two games that drift apart.
- Ranked matches: the server replays the inputs with the same simulation and keeps its own result.
- **Done when** a match between a computer and a phone stays playable with 100 ms of round trip and 2 % of lost packets.

### Phase D: accounts, friends, clans

- Mostly database work: the FastAPI API and Postgres are enough. Redis for presence.
- Clan: name, tag, roles (chief, officer, member), invitations, limit of members, history, ranking by season.
- Needed from the first day: reports, blocking, moderation of names, rules for minors, deletion of an account.

### Phase E: teams online

- Authoritative server that runs the simulation, 2 against 2 first, then more.
- Prediction of one's own player, smoothing of the others, and only nearby players sent.
- **Done when** the cost of one match on the server has been measured. The number of players follows from it.

## 6. One game on every platform

| Point | Choice proposed |
|---|---|
| Computer, phone, PICO, Quest | One web code; PICO keeps its Android host |
| Fairness | Same simulation for all; simple inputs, so that touch is not a handicap; an option to meet only players with the same kind of controls |
| Headset | The fight is watched as a small stage in front of the player, not from the eyes of the fighter: fast camera moves make people ill |
| Music | The song may light the arena, but must not decide a blow until both devices are proved to hear the same instant |

## 7. Risks

| Risk | Answer |
|---|---|
| The light fighters lose the charm of the chibis | Compare at the size they have on screen, not in close-up; the full model stays for the strong moments |
| Two browsers compute differently | Rules of § 4, replay test in three browsers in phase B |
| The server of today (one OVHcloud instance) carries the site and the games | Real-time service in its own container, measured, moved to its own machine when needed |
| Too much at once | Each phase can be played and shown alone; stop after any of them |

## 8. Decided by the owner (2026-12-30)

1. The fight is on a **line**, as in Tekken.
2. The music is the setting **and the clock**: a match lasts one song, and whoever leads when the song ends wins. Blows do not depend on the beat.
3. The first two characters are **Ondin and Feo**.
4. Phase A (light fighters) comes first, then the other phases follow at once, without waiting for the PICO submission of 2027-02-01.

What follows from the second point, applied until the owner says otherwise:

- "Leads" means more health left, in share of the full bar; equal health is a draw.
- A knock-out before the end of the song wins at once.
- The length of the match is a number of ticks read from the song **before** the fight and shared by both players. The simulation counts its own ticks and never reads the audio clock:
  a phone whose sound stops for a moment must not change the result. The sound follows the match, not the other way round.
- Both players need the same song: only a song of the catalogue, or one whose owner shares it, can be played online. Very long songs need a limit (proposed: the first three minutes).

## 9. Further reading

- Fixed steps: https://gafferongames.com/post/fix_your_timestep/
- Why floating point breaks determinism: https://gafferongames.com/post/floating_point_determinism/
- Client, server, prediction, smoothing: https://www.gabrielgambetta.com/client-server-game-architecture.html
- Rollback, reference library: https://github.com/pond3r/ggpo
- WebRTC data channel: https://developer.mozilla.org/en-US/docs/Web/API/RTCDataChannel
- Mesh simplification and compression: https://meshoptimizer.org/
