# Requirements — 20 chibi duel

Two chibis fight one against one, on a computer, a phone and a headset. Source plan: `docs/multiplayer-plan.md`. This spec holds phase A (light fighters); each later
phase (B local duel, C online, D accounts and clans, E teams) adds its own section here before it starts.

## 0. Decided by the owner (2026-12-30)

0.1 The fight is on a **line**, as in Tekken: two fighters face each other and are seen from the side.
0.2 The music is the setting **and the clock**: a match lasts one song, whoever leads when it ends wins. Blows do not depend on the beat.
    "Leads" is the larger share of health left; equal shares are a draw; a knock-out wins at once. The length of a match is a number of ticks read before the fight.
0.3 The first two fighters are **Ondin** (generation 9) and **Feo** (generation 11): public, original characters.
0.4 Phase A comes first, then the other phases follow at once, without waiting for the PICO submission of 2027-02-01.
0.5 Each light fighter is shown beside its full model, from several angles, **before the work goes on**.

## 1. A light fighter

1.1 Each fighter has a fight version beside its full model. The full file, its detail, its wardrobe and its set are not changed.
1.2 What is drawn of the body at the finest level has **15,000 to 40,000 triangles**. Body and effects together stay under 40,000 at the worst moment of every move.
1.3 The file has **5 to 10 primitives**, all levels and all effects included.
1.4 The file weighs **2 to 4 MB** as it is stored, textures included.
1.5 It has the same 12 clips as the full model: same names, lengths, and marks (title, kind, events, start-up, active windows, recovery, opponent, lamps, dark).
1.6 At most 45 bones carry the body, with the joint names of the shared skeleton.
1.7 At the size it has on the screen in a fight, the figure is recognised as the same one: same outline, colours, face, matters. The outline is measured against the full model
    from eight angles and in the moves; a gap larger than the tolerance of `design.md` is a fault.
1.8 Lids, mouth and brows still move.

## 2. Drawing on every device

2.1 Two or three levels of detail share one set of points, one skeleton and one set of pictures. The first level is chosen by the device grade (`xr/device-grade.ts`).
2.2 Effects come from a store prepared while loading. Nothing is created, compiled or sent to the graphics card during a blow.
2.3 The picture follows the state and the time only: the same move at the same time gives the same picture.
2.4 The full model stays for the entrances, the ultimate and the victory, on devices that can hold it; a device that cannot sees the light one all along.
2.5 Everything is given back when the page is left (geometry, pictures, materials, bone tables).

## 3. Pace

3.1 On the TCL T702W, cold, two fighters and their set hold **60 pictures a second for three minutes**: median at 60, no more than one picture in a hundred later than 25 ms.
3.2 On a Quest 3, 72 pictures a second (human check).
3.3 The measure is one command over USB, prints the heat of the phone before and after, and is run again after any change of the fighters or of their stage.

## 4. Rights and safety

4.1 Only characters of the public cast get a public fight version. Private likenesses never do.
4.2 The files are served by the routes of the cast and of the gallery; no new way in.
