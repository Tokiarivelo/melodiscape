---
name: chibi-cinema
description: The cinema mode of the chibi viewer (`/chibi`, arena, films) - a picture developed like a photograph (large soft lamps, dark hollows, glow, tone curve, skin, cloth and wet eyes that answer the light), the fine detail of the full model baked on the light one, a camera that films each move by the rules of fighting games and Japanese animation (close shot on the sign, wide shot on the blow, hit stop, ink frames, speed lines, slow motion, drawings on twos, black bars), and films recorded picture by picture with free tools. Use when a chibi, a power or a page must look like a trailer, a console game or an anime; when a render looks flat, grey, plastic, blurred or too dark; when a camera move, a cut, an impact, a speed line or a slow motion is asked for; when a video of a figure is wanted; before touching apps/web/src/xr/chibi-cinema*.ts or chibi-camera.ts. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Cinema mode: light, detail, camera, film

The mode adds nothing to a figure's file: every animated chibi has it at once, from the marks its moves already carry. It is off in the plain view, off by default on phones, and the camera part is off in reduced motion.

| File | What it holds |
|---|---|
| `apps/web/src/xr/chibi-cinema.ts` | The passes: hollows, scene in light, glow, development (tone, grain, bars, strokes, ink) |
| `.../chibi-cinema-look.ts` | The studio (panels), the backdrop, the lines given to each material (`MATTERS`), taken back when the mode is left |
| `.../chibi-cinema-detail.ts` | Reads `detail.glb`, cuts the parts along its seams, puts it on and takes it off |
| `.../chibi-camera.ts` | The director: `shotsOf`, `framingAt`, `filmAt`, `inkBlows`. Numbers in, numbers out, tested |
| `.../chibi-viewer.ts` | `setCinema`, `setTwos`, `advance`, `detailed`; lamps (`CINEMA_STUDIO`), who holds the camera (`direct`, `takeOver`) |
| `chibi-animate/motion/detail.py` | Bakes `detail.glb` from the full model |
| `chibi-animate/look/look.cjs`, `film.cjs` | Pictures (`--cinema 1 --detail FILE`), storyboards and films |

## 1. Order of work

1. Move done and checked first (skill `chibi-animate`): a camera does not save a weak pose.
2. `detail.glb` for the figure (§ 4), next to its animated file.
3. Bundle, then look at the still: `node look/look.cjs shot FIG.glb out.png --size 1500 --cinema 1 --detail D.glb --clip 0.3,0.2,0.4 idle:0`. Same crop with `--cinema 0` left out: before and after side by side.
4. Storyboard: `node look/film.cjs board.jpg FIG.glb --rival FOE.glb --play ultimate --frame 480x270 --every 9` (one picture in nine, about a minute). Again with `--frame 270x480`: a phone. Look at every picture: who is on, is the head in, is the blow seen.
5. Only then the film (§ 7). Tests: `npx vitest run src/xr/chibi` from `apps/web`.

## 2. The light, in the order it was found to matter

1. **Large soft lamps.** Sharp highlights and hard shadows say "computer". The environment is a dark room with five bright panels (`PANELS`); the key lamp is three lamps close together (`KEY_SPREAD`), so a shadow is sharp at the foot and soft far away.
2. **Hollows.** What sees little of the room is dark: between locks, under the chin, in folds. 18 taps in a spiral on depth and normals, two blurs that stop at edges. It dims the room's light fully and the lamps by 45 %, and **keeps the colour** of the matter (a hollow of skin is red).
3. **Light, not colours, until the end.** The scene is drawn in half floats; only `DEVELOP` makes screen colours (Khronos Neutral curve: hues stay, unlike ACES which turned the blue hair grey).
4. **Glow** from what is brighter than white only (threshold 0.85 to 1.1), six halvings, strength 0.5. Effects give their hot core more than white (`uFilm` in `chibi-effects.ts`).
5. **Matters.** By the first word of the material's name: skin lets red light through and has down on its outline; cloth has a weave drawn by the shader (finer than any picture, gone before it is smaller than a pixel); eyes are lacquer with 70 % of the reflection taken away (`veil`), or a grey square lies on the iris. New material name: add a row to `MATTERS`, nothing else.
6. Contrast 0.16, saturation 1.06, corners 0.42; last, on the finished picture, outlines smoothed and grain 0.014 (it also hides the steps of the dark backdrop).

Levels are in `CINEMA_STUDIO`: `room` 0.95, `key` 2.5, `rim` 1.6, `back` 0.9; `darkest` 0.5 is what is left when a move asks for the dark.

## 3. Values that were wrong first

| Seen | Cause | Cure |
|---|---|---|
| Milky suit, orange floor | panels too bright, floor that reflects | softer panels, floor roughness 1 |
| White dots along locks and sleeves | at an outline the pixel of the hollows belongs to what is behind | the shader asks the 8 neighbours for the one at its own depth |
| Tiny lights that glow | a highlight smaller than a pixel | direct highlight capped at 1.6 and faded at grazing angles |
| Stairs along light outlines on dark hair, with four samples a pixel | half skin and half black, mixed as light, is nearly as bright as skin | outlines smoothed again on the finished picture (`PRINT`) |
| Blocky weave | the slope was read on blocks of two pixels | the weave is asked again one pixel further |
| Moon or flame with a dirty halo | screen-blended edge in linear light | alpha to the power 1.75 when `uFilm` is 1 |
| Everything explodes into spikes with the detail on | a `detail.glb` of an older format or another version of the figure | bake again; a part whose number of points differs is refused by the reader |

## 4. The full model's detail on the light one

The full model has 13 million triangles (300 MB), the animated one 0.4. What was lost is kept as two pictures: how the normal differs, how the colour differs.

```
cd .kiro/skills/chibi-animate
$PY -m motion.detail ANIMATED.glb FULL.glb OUT/animated/detail.glb        20 to 40 s, 7 to 9 MB
```
- FULL is what `morpho.export` wrote **before** `motion.lighten`, with the same part names. Not kept in git: build it again with the line "Rebuild" of the figure's README (`morpho.cast.genN`, 8 to 11 minutes a figure on 4 cores, two at a time).
- Bake again whenever the animated file's meshes change (a new move does not change them; `motion.lighten` does).
- How: faces that look the same of six ways make patches, each turned along its length, laid on shelves; for each texel the ten nearest points of the full model that look the same way are averaged (one alone shows the steps of the voxels). The face gets 1.7 times more.
- Differences, not values: a dyed cloth keeps its threads, a hole in the picture is plain grey and changes nothing. Normals are at rest, the shader turns them with the bones.
- `scripts/chibi/build_gallery.py` copies `detail.glb` beside the figure; the API gives `detailUrl`; the viewer reads it only when the mode is on.

## 5. The camera: shots of games and animation

Rules, then numbers (`shotsOf`; lengths in heights of the figure).

1. **The sign close, the blow wide.** A close shot says who and what; the blow needs both bodies and the ground.
2. **Never a cut inside a combo**, never within 0.3 s of a blow: the eye needs that long to find itself again. One shot that leans in.
3. **One side of the fight.** The camera stays on the house's side (180 degree rule): hero left, opponent right, always.
4. **A shot moves or it is dead**: 10 to 40 degrees, 10 to 25 % nearer, slow in and out. A cut is sharp; a melt (0.6 to 0.8 s) only to come back.
5. **Lens tells size.** 20 to 27 degrees for a face (flat, noble), 46 to 50 from the floor for power (large, near).
6. In a close shot the opponent is taken out of the picture: they stand where the lens is. In an entrance and a victory too.
7. A jump stays in: the frame follows the top of the head.

| Move | Shots |
|---|---|
| Entrance | one: low and far (2.05) to full (1.32), 34 degrees round |
| Combo | one: 1.72 to 1.48, tilting 2.5 degrees on the last blow, then back |
| Power (sign of 0.7 s or more) | face 1.05 to 0.8, cut 0.12 s before the blow, both at 1.8 to 1.62, melt |
| Ultimate | face 0.74 to 0.55 until the sign has burst; from the floor with a wide lens, turning, while the power grows; both, far; face again if a second sign is marked (`freeze`); both for the last blow |
| Victory | one: 30 to -12 degrees, 1.75 to 1.25 |

Nothing to write for a new character: marks `startup`, `active`, `recovery`, `events` (with `kind: "freeze"` on a sign) are enough. **A power that looks badly filmed has bad marks**: correct them in the cast file first.
A drag takes the camera back until the next move; after a move the user finds their own view again (0.8 s).

## 6. Frames: the time of a blow

| Kind of frame | In games and animation | Here |
|---|---|---|
| Anticipation, active, recovery | every move of a fighting game is counted in these three | `startup`, `active`, `recovery` in the file |
| Hit stop | both bodies freeze on contact, a couple of frames for a jab, around ten for a heavy blow | 0.04 s + 0.12 s x power, 0.06 s after the contact, when the burst is widest; the stage shakes (`chibi-player.ts`) |
| Impact frame | one to three drawings in black and white or turned colours | two inks for 0.085 s on blows of power 0.88 or more (`uInk`) |
| Speed lines | strokes aimed at the point of contact, drawn anew each time | from 0.3 s before to 0.35 s after, 12 drawings a second (`strokes`) |
| Smear | one or two stretched drawings between two poses | made in the move itself: trails and `Clip` channels (skill `chibi-animate`) |
| On twos | 12 drawings for 24 pictures a second; games that imitate animation hold poses | `setTwos(true)`, "Rythme anime"; the blow always has its own drawing, effects and camera stay smooth |
| Slow motion | the last blow of a super | speed 0.28 for 0.16 s of the move, back in 0.2 s; last blow of a power only |
| Bars | a wide screen for what is told | entrance, power, ultimate, victory; at most 8.5 % each side |

**Flashes**: ink frames are at least 1.2 s apart (`INK_APART_S`), mostly dark, and never in reduced motion. Do not lower this: fast alternation of light and dark can start a seizure (WCAG 2.3.1: never more than three flashes in a second).

**Seven free animations, drawing by drawing**: `references/frames.jpg` (authors and licence in `references/CREDITS.md`). Open it before drawing an effect or a pose. What they show:
- A burst is **widest on its first or second drawing** (0.04 to 0.08 s), in pieces on the third, gone after five to seven (0.2 to 0.28 s). An effect that grows slowly reads as a balloon. Ours opened 0.08 s after the contact while the stop held the picture of the contact itself, still empty: the stop now waits for it.
- A slash is an arc that turns: thick in front, thin behind, six drawings, the last one half faded.
- A kick is three drawings of preparation, then the leg **longest and blurred on the drawing of the contact**, then that pose held.
- A knock-out keeps the hit face for three or four drawings standing, falls in three, lies still for the rest: the fall is the short part.

Study principles, write our own: no clip, frame, pose sequence or named technique of an existing game or anime goes in the repository. Free-licence files only, credited (OpenGameArt with the CC0 filter is the best source; read the licence on each page).

## 7. A film, with free tools

Always with a place around the figure (`--place SET.glb`, skill `chibi-decor`): in the plain studio a film looks unfinished.

`node look/film.cjs OUT.mp4 FIG.glb --rival FOE.glb --detail D.glb --place SET.glb --play entrance,combo,ultimate --frame 1280x720 --jobs 2 --keep PARTS` stops the page's clock and draws each picture (`viewer.advance(1/24)`): the same film on a slow machine as on a fast one. 1 to 3 s a picture without a graphics card; `--dense 2` for the last version (clean outlines, about 6 s a picture: in the background).

The edit, with ffmpeg (it does what an editing suite would: cut, dissolve, colour, titles, sound):
```
ffmpeg -i PARTS/00-entrance.mp4 -i PARTS/01-combo.mp4 -filter_complex "xfade=transition=fade:duration=0.4:offset=LENGTH_OF_FIRST-0.4" two.mp4
ffmpeg -i film.mp4 -i music.wav -c:v copy -c:a aac -shortest with_sound.mp4                     only music we own or may use
```

The usual list for such videos is Blender, an assistant, a paid video generator and DaVinci Resolve. What was chosen here and why (looked up 2026-12-26):

| Need | Usual tool | Here | Why |
|---|---|---|---|
| Model, bones, moves | Blender | Blender (`bpy`, no window) | free, all by script, already the pipeline |
| Camera moves, drama | Higgsfield and the like | `chibi-camera.ts` | a generator redraws the face at each picture, costs a subscription and receives the figures; ours is exact, free, live on the page |
| The same, open | Wan 2.2 (Fun Camera), LTX | not used | free to download but needs a large graphics card; worth a try for a backdrop or a background film, never for the figure |
| Edit and colour | DaVinci Resolve | `DEVELOP` + ffmpeg | Resolve is free for a person at a screen, but since 21.1 its Python scripting is in the paid Studio only: an agent cannot drive it. The parts (`--keep`) open in it for anybody who wants to edit by hand |
| Edit by hand, open | Kdenlive, Blender's video editor | same parts | free and scriptable (MLT files) |

## 8. Checks before saying done

- Still before and after at the same crop; storyboard wide and tall; the frame of the last blow and the two after it.
- Leave the mode and come back: the plain picture is the same as before (every material is given back: test in `chibi-cinema.test.ts`).
- Clothes changed while the mode is on, an opponent called and sent away, a figure without moves.
- `chibi-quality.ts`: a slow device first loses pixels, then the mode (`onCinemaLost`, the page says so), then shadows.
- Measured only without a graphics card so far: say it, and ask for a look on a real phone and computer.

## 9. Read for this skill

[Guilty Gear Xrd's art, GDC 2015](https://gdcvault.com/play/1022031/GuiltyGearXrd-s-Art-Style-The) (poses held, no in-between, lights per character), [the same told by Game Developer](https://gamedeveloper.com/art/see-i-guilty-gear-xrd-i-s-striking-2d-3d-art-deconstructed-at-gdc-2015), [hit pause and weight in God of War](https://www.gamedeveloper.com/game-platforms/combat-canceled-i-god-of-war-i-action-game-design),
[Finish Zoom](https://www.ssbwiki.com/Finish_Zoom), [smear frames](https://en.wikipedia.org/wiki/Smear_frame), [hit stop](https://gamejuice.pages.dev/articles/hit-stop-frame-trick), [Resolve 21.1 and scripting](https://www.pugetsystems.com/blog/2026/09/10/how-davinci-resolve-free-v21-1-scripting-changes-affect-puget-bench/), [Wan 2.2 camera control](https://docs.comfy.org/tutorials/video/wan/wan2-2-fun-camera).
The frame counts of § 6 come from articles, not from the makers; ours were then set by eye.
