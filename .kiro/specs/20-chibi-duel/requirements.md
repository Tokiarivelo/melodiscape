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

1.1 Each fighter has a fight version beside its full model. The full file, its detail and its wardrobe are not changed. Its set is made lighter in place (section 13): the same picture for the duel, the arena and `/chibi`.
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

4.1 Only characters of the public cast get a public fight version, and **the five the owner opened himself** (2027-01-01, asked who may pick them, their rights told one by one: "everybody, all 14"): Thor (a licensed character), Jack (the owner's own likeness),
    Sakamanga, Landy and Tany (looks taken from third-party pictures). They are open **to the duel alone**: light version, short moves, set and portrait. The full model, its detail and its wardrobe stay with the moderators, and none of the five can be given a song. No other likeness or licensed figure is opened without the owner's own word.
4.2 The files are served by the routes of the cast and of the gallery; no new way in.

# Phase B — the fight (owner's request, 2026-12-30: "more moves, guard, everything a fighting game can have, online too")

Where each rule comes from: `docs/fighting-game-research.md`. The numbers are first values: they live in one file and are tuned by playing.

## 5. Rules of the fight

5.1 The fight goes by **ticks, 60 a second**, whatever the pace of the pictures. Same inputs, same result, on every device: whole numbers only, no clock, no browser mathematics, and no chance at all (only the computer opponent draws lots, from a seed).
5.2 **Moving**: walk, dash and backdash (the direction twice), crouch, jump (straight, forward, back). Fighters cannot walk through each other; the stage has two ends.
5.3 **Blows**: light and heavy, standing, crouching and in the air; a launcher; a sweep; a string of three; two powers; an ultimate; a throw. Each has a sign, a time when it hurts, a recovery, a reach and a height.
5.4 **Heights**: high (passes over somebody who crouches), mid (crouching guard does not stop it), low (standing guard does not stop it), throw (guard does not stop it, crouching avoids it).
5.5 **Guard**: hold back, or the guard button. It stops the blow of its height, leaves a little damage of powers, pushes back, and empties the guard gauge; empty, guard breaks and the fighter stands dazed.
5.6 **Parry**: guard pressed just before the blow stops it at no cost and leaves the other one open. Missed, it is a plain guard.
5.7 **Throw**: broken by pressing throw in time.
5.8 **Escape**: struck, guard pressed at once leaves the combo and stands behind the other one. One charge, that fills again slowly.
5.9 **Counter**: a blow taken during one's own sign costs more and lasts longer; during one's own recovery, a little more.
5.10 **Combo**: each blow is worth less than the one before; a limit in the air and on the floor ends every combo.
5.11 **Power gauge**: fills with blows given, taken and guarded. A power costs one bar, the ultimate all three.
5.12 **Awakening**: once a match, under 30 % of the health: a short burst that pushes the other one back, then more damage and gauge that fills by itself, for ten seconds.
5.13 **Down**: rises at once, late, or rolling back; cannot be struck while rising.
5.14 A blow thrown against the end of the stage leaves the other one stuck there for a moment, once a combo.
5.15 A button pressed up to 8 ticks early counts. Holding the light button plays the string by itself, for beginners.
5.16 The end: knock-out, or the end of the song (0.2). Then victory, and a rematch in one press.

## 6. Playing

6.1 One small set of inputs for every device: four directions, light, heavy, power, guard, throw. Keyboard (two players on one), gamepad, touch; the headset in task B.10.
6.2 On a phone the buttons are at least 44 px, under the thumbs, and never cover the fighters.
6.3 Against the computer, at three levels: it reads the state as a player does, late by a human time, never the buttons of the other one.
6.4 Training: the other one stands, crouches, guards or repeats; gauges full; ticks of each blow told; reach drawn on demand.
6.5 On the screen: health with the part just lost, gauges, time, count of the combo and its damage, what just happened (counter, parry, guard broken). Read by a screen reader at the end only.
6.6 Pause at any time off line. Reduced motion: no shake, no flash.
6.7 A match is kept as its seed and its inputs, and can be seen again.
6.8 The camera comes near for an ultimate; there the full model is drawn on a device that can hold it (2.4, moved here from phase A: from the side of a fight nobody can tell them apart).

## 7. Proof

7.1 A recorded match gives the same final state in Chrome, Firefox and Safari's engine.
7.2 Saving, restoring and playing 8 ticks again takes less than 4 ms on the TCL.
7.3 The pace of § 3 still holds with the rules, the gauges and the controls on.

# Phase C — online

## 8. Two devices, one fight

8.1 Only inputs travel. The missing ones are guessed (the last ones go on); when a guess was wrong, the fight goes back and is played again before the next picture.
8.2 2 ticks of delay, up to 8 ticks back. Further than that the fight waits, and says so.
8.3 The device that is ahead slows down by one tick at a time, so that both take the same share of the corrections.
8.4 Every packet carries all inputs not yet acknowledged: a lost packet costs nothing.
8.5 Every second both compare a sum of the state. Different: the match stops, says so, and counts for nobody.
8.6 A knock-out, the victory and the ultimate's camera are shown only when their tick is certain.
8.7 A room by link first; both see the quality of the line (round trip, ticks taken back) before and during the fight. Rematch.
8.8 A player who leaves loses after ten seconds; one who comes back before that goes on.
8.9 Playable at 100 ms of round trip with 2 % of lost packets: fewer than one correction of more than 3 ticks a second.
8.10 The page never shows the address of a player to the other one without a word about it: a direct line tells it by nature, a relay does not.
8.11 No account, no cost, no outside service is opened without the owner's word. Two relays (owner, 2026-12-30): our own, coturn on the instance of the site, and Cloudflare's beside it, so that one stands in for the other when it is full; the player may also choose. Each stays off while its keys are empty.

# Phase M — many moves, and a film (owner's request, 2026-12-31)

Sources: `docs/combat-moves-research.md`. The owner's quantities: about 20 common moves, 6 for each character, 12 common combos and 6 for each character; 35 % and 45 to 55 % are his proposals and may change.

## 9. Moves

9.1 The nine buttons stay, and two are added: **Punch** and **Kick** (owner, 2026-12-31), with keys, buttons of a pad and buttons on the screen of their own. Each has a low, a level and a high blow (↓, nothing, ↑), and they go on into one another, each of the twelve once in a chain. New blows come from a direction, a dash, a hop back, a jump, the floor, a parry or a duck. No command that existed changes; light held plays the plain string.
9.2 The right hand holds something: blows are given with the left arm, the legs, the body and the head.
9.3 Every move has a weakness and an answer, written in the table of the design. None is the best everywhere.
9.4 About six moves belong to one character and come with its file: Ondin flows like water, Feo dances on the beat.
9.5 The one who is struck answers by the place: head, belly, legs, turned, slammed on the floor, end of the stage.
9.5b Somebody who is struck is never stiff (owner, 2026-12-31): the body is driven by the blow, head, belly and legs apart; joints swing after it, all the longer for a hard blow; falls are followed to the ground and back up.
9.6 `moves.glb` stays under 0.8 MB for a character.

## 10. Combos

10.1 Four easy ones at least, then middle and hard; on the ground, in the air, at the end of the stage, after a parry, after a counter, with a power, towards the ultimate.
10.2 None is endless; without the ultimate none takes more than 35 % of the health.
10.3 Each has a test: the buttons, played by the rules, touch to the end for the damage of the table.
10.4 Training lists moves and combos, shows them, and says when one is done; English, French, Malagasy, readable on a phone.

## 11. A film

11.1 Walking looks like walking: planted feet do not slide, weight passes from one to the other.
11.2 Entrances one after the other, each filmed; the second press of a button skips them off line.
11.3 The camera answers to blows, to combos, to the ultimate and to the last blow, and turns round the winner. One side of the fight; no cut while they fight; both heads always in the picture, upright phone included.
11.4 Calm mode: none of it.

## 11b. The ground answers (owner, 2026-12-31)

11b.1 Somebody who falls hard, is slammed or dives cracks the ground where the body meets it: dust, stones that fly and lie, a crack that stays. A light fall raises dust only.
11b.2 At each end of the stage stands a heap that belongs to the place (rocks, flight cases); each hard blow against the wall takes a part of it down.
11b.3 All of it follows from the state of the fight: the same on both devices, the same after going back, nothing of it changes the fight.
11b.4 Drawn in at most five calls; fewer stones on a weak device; calm mode shows the cracks and what lies, without flight or dust.

## 12. Fair

12.1 400 matches between equal computers: each character wins 45 to 55 %, every move serves, none makes more than 30 % of the damage.
12.2 The computer uses the new moves by its level, knows the combos of its level, sees that a blow touched and goes on, and has **ways of fighting** (charger, counter, wrestler, dancer, patient) that it changes during a match; the player may choose one. No way wins less than 38 % nor more than 62 % against the others at the same level.
12.3 Whole numbers, no chance, no clock; `RULES_VERSION` goes up.

# Phase N — the whole public cast (owner's request, 2027-01-01: "what was done for Feo and Ondin and their places, for the other chibis"; then "let them be chosen, and the opponent chosen or random")

## 13. Every character, every place

13.1 Every character of the public cast has `fight.glb` and `moves.glb` within the limits of section 1, and is offered in `/duel` and in a room. So do the five of rule 4.1 since phase O.
13.2 Every set of the gallery is made lighter: fewer triangles where nobody can tell, still pieces joined. From the views of a duel and from all round, no point of the picture in fifty differs plainly, nothing is missing.
13.3 A set is lightened when it is made (`chibi-decor/bake.py`): nobody has to think of it.
13.4 A character without blows of its own plays everybody's combos. Each of them is held to its word by a test; one that its first power makes impossible is not shown to it, in training or to the computer.
13.5 Menu: our fighter, then the opponent, each among portraits seen all at once; the opponent may be left to **chance**, which is the default. Chance never gives our own fighter, draws again each time it is pressed and after each fight, and says whom it drew. The same fighter on both sides may be asked for.

# Phase O — all fourteen (owner's request, 2027-01-01: "Thor, Jack, Sakamanga, Landy and Tany must be there to choose too, every character, made light, with their places")

## 14. The five others

14.1 Thor, Jack, Sakamanga, Landy and Tany have `fight.glb` and `moves.glb` within the limits of section 1, and are offered in `/duel`, to chance and in a room, to everybody, as rule 4.1 says.
14.2 What the store could not hold is held as the full model draws it: a beast or a dragon with bones of its own and a black line round it, stone that hides what is behind it and throws a shadow. Still at most 10 primitives.
14.3 What the API gives of them is what the duel needs: no address of the full model, 404 for the full model and the detail. The choice of a song does not show them.
14.4 Each of them holds the combos it is told to have; the balance of its pairs is measured and written down.
14.5 The place is chosen by pictures, all of them seen at once, in the menu and by the maker of a room; the guest of a room is told which one it is.
14.6 While one chooses, in the menu and in a room, a combo of our own fighter is told with its buttons: those never done first, the easy ones before the hard. Another one comes after a while or when it is asked for; it stops by itself once somebody reads it, and with reduced motion it only changes when asked.
