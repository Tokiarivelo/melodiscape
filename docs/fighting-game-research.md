# Fighting games: what they do, what we keep

> **Date:** 2026-12-30 · Asked by the owner: "all the features a fighting game can have, online too, and how online games are made fast". Rules that follow from it: spec `20-chibi-duel`, phases B and C. Bodies and techniques: `combat-moves-research.md`.
> Mechanics are learnt here, never art: no character, move animation, sound, stage or interface of another game enters this repository (it is public, and these belong to their owners).

## 1. Mechanics

| Mechanic | Seen in | What we do |
|---|---|---|
| Heights: high, mid, low, throw | Tekken | Kept. Standing guard stops high and mid; crouching guard stops low; a high passes over somebody who crouches |
| Sign, blow, recovery, told in ticks | all | Kept. Read from the marks of our own clips |
| Throw that goes through guard, broken by a button. Tekken 8: 12 to 14 frames of sign, 35 damage, 20 frames to break it, 14 on a counter [1] | Tekken | Kept, with one button to break, for a thumb on glass |
| Input remembered for 8 frames [2] | Tekken | Kept: 8 ticks |
| Backdash that can guard, dash forward [3] | Tekken | Kept |
| Heat: a strong state once a round, 900 frames, chip damage through guard, part of the damage can be won back [4] | Tekken 8 | Our **awakening**, once a match, when health is low |
| Rage: under a quarter of the health about 10 % more damage, one last great blow [5] | Tekken 8 | Same idea: part of the awakening |
| Gauge of six bars spent on parry, armoured blow and rush; empty, the fighter is weak for a while [6] | Street Fighter 6 | Our **guard gauge**: guarding empties it, empty it breaks |
| Parry; perfect at the right instant [6] | Street Fighter 6 | Kept: guard pressed just before the blow |
| Chakra dash, substitution to escape a combo, guard break [7][8] | Naruto Storm 4 | Our **escape**: struck, press guard at once, one charge that fills again. Our own look (water for Ondin, a beat for Feo) |
| Support characters | Naruto Storm 4 | Later (phase E, teams) |
| Combo worth less at each blow, limit in the air | all | Kept, own numbers |
| One button for a combo, one for a power | mobile fighters, "modern" controls | Kept as the only controls, so that a phone and a keyboard are equal |
| Training, against the computer, two on one machine, replay, rematch | all | Kept |

Not found, so our own numbers are used: combo scaling, parry windows, wall blows, "modern" controls (the wiki of Street Fighter 6 refuses automated reading).

## 2. Online

| Practice | Source | What we do |
|---|---|---|
| Send buttons, never positions; the missing ones are guessed by repeating the last ones | [9] | Kept |
| A short fixed delay (3 frames in Killer Instinct and Injustice 2), the rest is corrected by going back | [9] | 2 ticks, up to 8 ticks back |
| Two clocks drift: the one ahead takes all the corrections. It waits one or two frames | [10] | Kept |
| Everything that decides the result is in one state that can be copied, the seed of the random numbers too; no clock, no picture, no sound in it | [11] | Kept, already the shape of `DuelState` |
| A test that goes back one frame at every frame and compares | [11] | Kept, run in the tests |
| Sounds and flashes of a guess: held back, or cut | [9][11] | A blow is heard at once; a knock-out and the ultimate's camera wait until the tick is certain |
| Channel without order nor resend (`ordered: false`, `maxRetransmits: 0`), a relay (TURN) when no direct way exists | [12] | Kept; every packet carries the last inputs again, so a lost one costs nothing |
| TURN of Cloudflare: 0.05 $ a GB, first packets by UDP, else TCP or TLS on 443 | [13] | Candidate. The owner decides before any account or cost |
| Rematch asked for from the first day (its absence was the reproach made to Guilty Gear Strive) | [14] | Kept |

Weight: 120 bytes, 60 times a second, both ways, are about 0.9 MB a minute; a match of three minutes through the relay is under 3 MB.

Ready-made libraries: NetplayJS (ISC, rollback in TypeScript, reliable channel only), GGPO (MIT, C++). The session we need is about 300 lines on a state we already own; we write it, with their rules.

## 3. Free resources

| Source | Licence, as read | Use |
|---|---|---|
| Quaternius, Universal Animation Library 1 and 2 [15][16] | CC0; 120+ and 130+ animations, combos cut blow by blow; only a part is free | A reference for timing. Our figures have their own skeleton and proportions (a head of a third of the height), and moves written as numbers fit them better |
| Kenney (impact and interface sounds) | page refused, licence **not checked** | Not used until the licence is read |
| Mixamo | page refused; forum posts say files may not be given again | Not used: this repository is public |
| Films and pictures of fights, to learn a pose | - | Looked at, never copied |

## Sources

[1] https://wavu.wiki/t/Throw · [2] https://wavu.wiki/t/Input_buffer · [3] https://wavu.wiki/t/Movement · [4] https://wavu.wiki/t/Heat · [5] https://wavu.wiki/t/Rage ·
[6] https://www.redbull.com/int-en/street-fighter-6-drive-tips, https://www.hotspawn.com/street-fighter/guide/street-fighter-6-drive-system ·
[7] https://www.gameskinny.com/tips/naruto-shippuden-ultimate-ninja-storm-4-battle-and-online-tips/ · [8] https://www.player.one/naruto-shippuden-ultimate-ninja-storm-4-battle-guide-secret-techniques-substitution-511035 ·
[9] https://words.infil.net/w02-netcode-p4.html · [10] https://words.infil.net/w02-netcode-p5.html · [11] https://github.com/pond3r/ggpo/blob/master/doc/DeveloperGuide.md ·
[12] https://web.dev/articles/webrtc-datachannels · [13] https://developers.cloudflare.com/realtime/turn/ · [14] https://www.gematsu.com/2021/06/guilty-gear-strive-developers-backyard-volume-six ·
[15] https://quaternius.com/packs/universalanimationlibrary.html · [16] https://quaternius.com/packs/universalanimationlibrary2.html
