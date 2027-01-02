---
name: making-stage
description: The song that makes one thing in front of the listener in place of a city - a chibi sculpted from an empty wire (armature, clay, modelling, details, paint thrown and running, varnish) that then plays its entrance, combos and ultimate on the beats, or an object put together piece by piece (a skeleton clock, a car from its chassis, a house from its foundations) on the open movement of a great clock, with a camera that never stops turning. Holds the order of work, every file, the numbers, how to model a machine of separate pieces, how any model of the worlds is taken to pieces, the choice City / Chibi / Object of the player, the page "L'atelier", the looks and the faults already met. Use before touching apps/web/src/engine/making, src/xr/making, src/xr/machine-viewer.ts, src/features/making, scripts/blender/making_kit.py or build_making.py; to add an object, a machine or a character to the choice; whenever a making looks flat, badly framed, out of time or too slow. Invoke automatically when this applies, without being asked, whatever the agent.
---

# A song makes one thing

Asked by the owner (spec 19, task 2.84): while the music plays, choose between a city, a chibi or one object. The first part of the song makes it, the rest of the song shows it alive.
Everything shown is a **pure function of the time of the song**: any moment can be asked for in any order, seeking is exact, nothing is remembered between two pictures. Keep that rule: it is what makes the tests, the seek bar and the films work.

## 1. Where things are

| File | What it holds |
|---|---|
| `apps/web/src/engine/making/plan.ts` | Chapters of a chibi (`CHIBI_STAGES`), how much of the song the making takes (`CHIBI_LENGTH` 45 %, 24-84 s; `OBJECT_LENGTH` 72 %, 28-170 s), `madeAt` (goes to the start of a section when one is near), beats and ticks |
| `.../calendar.ts` | When each point of a figure gets its clay, its shape, its detail, its paint; order of the kinds of parts (`PAINT_ORDER`: eyes last), turns of the tool |
| `.../programme.ts` | What the chibi does once made: entrance, chained combos in loud parts, ultimate where a loud part ends, victory at the end; each first blow on a beat |
| `.../assembly.ts` | Chapters of a building and of a vehicle, chapter of a piece from its matter and place (`chapterOf`), its flight home (`flightAt`), the moments the finished thing opens like the drawing of a manual (`openingsOf`) |
| `.../mechanics.ts` | A road vehicle from its engine to its lamps: chapters (`ROAD_CHAPTERS`), which running gear goes with which model (`ROAD_VEHICLES`), what a piece's number says (`stepOf`), where a panel is (`placeOf`), the opened view (`apartOf`), the side the camera looks from (`roundAt`) |
| `.../train.ts` | The movement on the stage: wheels that really mesh (one pitch, right distances, teeth in the gaps) |
| `.../camera.ts` | Shots (`SHOTS`), cut on beats every 3.2-6.5 s, 13 degrees a second round the work, never still |
| `.../objects.ts` | **The list of objects offered to the listener** |
| `apps/web/src/xr/making/` | `clockwork` (the stage), `metals`, `armature` (wire), `genesis` + `matter` (chibi: shader and its attributes), `sprays` (paint, chips, sparks), `assembly` (machine of separate pieces), `cut` (any model taken to pieces) |
| `apps/web/src/xr/chibi-viewer.ts` | `perform(song)`, `at(t)`, `performing()` |
| `apps/web/src/xr/machine-viewer.ts` | `show(object, song)`, `at(t)`, `performing()` |
| `apps/web/src/features/making/` | The choice in the pages: `MakeSwitch` (City, Chibi, Object), `MakeChoices` (cards), `MakingStage` (in place of `WorldView`), `useMaking`, `?make=chibi:<generation>` or `?make=object:<model>` |
| `scripts/blender/making_kit.py`, `build_making.py` | Machines of separate pieces: `making_clock.glb` |
| `.../machines.ts` | The trades (`Trade`): road, ship, plane, helicopter, metro, cable car, airship, balloon; `INSIDES` says which inside and which trade go with which model |
| `scripts/blender/bones_kit.py`, `power_kit.py`, `build_machines.py` | Insides of what floats, flies, rolls on rails or hangs: bones cut to the shape of the model, engines, screws, rotors; fourteen files `mech_*.glb` |
| `scripts/blender/mech_kit.py`, `build_mechanics.py`, `tools/ship_mechanics.sh` | Running gear of the road vehicles: nine files `apps/web/public/making/mech_*.glb` |
| `apps/api/music_world/chibi_gallery/` | `GET /api/chibi/cast`: the only characters everyone may load |
| `look/` | Pictures at chosen moments; `atelier/`: the stand-alone page |

## 2. Order of work for any change

1. Change the numbers in `engine/making` first, with a test; the drawing in `xr/making` after.
2. `cd .kiro/skills/making-stage/look && ESBUILD=... node look.cjs bundle` (again after ANY change of `xr/` or `engine/making`), then look at **nine moments of the song**, not one:
   `node look.cjs shot machine:apps/web/public/models/making_clock.glb out.png 2 12 24 36 48 60 70 80 94`, `shot building:castle ...`, `shot vehicle:car_sedan ...`, `shot FIGURE.glb ... --place set.glb --detail detail.glb`. The song of the tool lasts 96 s; a chibi is made at 42 s, an object at about 69 s. Add `--size 390x844` for a phone.
3. Judge each picture: is the thing whole in the picture once made; is the work in the middle while it is done; is there one light and one dark side; does something move on the beat; can you tell which chapter it is with the caption hidden.
4. In the app: `npx next dev -p 3125` in `apps/web`, then `node apps/web/scripts/make-check.mjs OUT desktop|phone world chibi object:castle` (the cast is served from the gallery folder, no API needed). Look at the page before Play and after.
5. Tests from `apps/web`: `npx vitest run src/engine/making src/xr/making src/features/making src/features/player`.
6. Write here what went wrong and what cured it.

## 3. How a chibi is made

| Chapter | Share | What is seen | Driven by |
|---|---|---|---|
| armature | 0.11 | two twisted wires grow along the bones, a cage for the head | light notes |
| clay | 0.24 | balls of clay fly in, hit, are pressed; from the feet up, hair after the skull, what is held after the hands | light notes |
| shape | 0.21 | a tool spirals round (6 turns), fast at the start of a beat, slow before the next; chips fly | heavy notes |
| detail | 0.13 | small pieces set one by one | fine notes |
| paint | 0.23 | jets hit, the paint spreads from the hit and runs down faster than up; body, props, skin, hair, eyes last | fine notes |
| varnish | 0.08 | a line of light goes over it, the eyes open | bars |

- Every point carries its four times (`aWhen`), its lump (`aLump`) and its place at rest (`aRest`); the shader does the rest. The figure must be **in the pose it was modelled in** when those are computed (`player.freeze()` first).
- The fine detail (`detail.glb`) is taken off during the making and put back when it is done.
- **The plinth exists only while the figure is made** (owner rule): once it moves, `xr/chibi-ground.ts` hides it and lowers the figure to the floor.
- The programme needs real durations: hit stops and slow motion make a move longer than its clip (`run-time.ts`).

## 4. How an object is made

**A model of the worlds** (`building`, `vehicle`): one mesh; `cut.ts` finds its solids again by shared points, `chapterOf` gives each a chapter from its matter (glass goes to `openings` or `windows`, lamps to `lights`, stone at the bottom to `foundations`) and the graphics card flies them. Nothing to prepare in Blender. A file without an index is welded first (`mergeVertices`).

**A road vehicle** (`vehicle` with a line in `ROAD_VEHICLES`): the way a workshop builds it. Engine on its stand, gearbox, frame on yellow stands, axles with brakes, springs and dampers, wheels, cabin,
body panel by panel, glass, lamps. Two files in one frame: its running gear (`mech_*.glb`, `_step` on every point = chapter, order, where it comes from, screw, what turns) and the model of the worlds, whose solids are
told apart by matter and place. Its body must really be in panels: `panels()` of `build_motor.py` cuts right through the sheet, and `skin_of` paints each side.
To add one: (1) `build_mechanics.py`: a line with the length, the axles and the wheels **of the model** (`tools/dims.cjs`), then `tools/run.sh build_mechanics mech_X` and `tools/ship_mechanics.sh mech_X`; (2) a line in
`ROAD_VEHICLES`; (3) look at every chapter, then at the finished thing from below, behind and the sides: nothing of the running gear may come through the body; (4) the steps of section 5.

**The other machines** (`machines.ts`): the same two files, one trade each. A **trade** holds its chapters, the ones seen from near (`near`), when stands go (`leaves`) and engines turn (`starts`), where a piece of the model belongs (`place`), how it comes
(`way`), the opened view (`apart`) and the camera (`round`).

| Trade | Order of work |
|---|---|
| Ship | engine on a trestle, keel, frames from the stern, shaft with screw and rudder, hull strake by strake, deck, cabins, rig or containers, lights |
| Plane | engine (its propeller turns once the structure is there), frames and stringers, ribs and spars, cables and landing gear or floats, seats, skin, glass |
| Helicopter | turbine, gearbox and mast, frames, seats, skin, rotors, glass |
| Metro | wheelsets, motors, bogies, sills, joists and posts, air and electricity, seats, body, glass |
| Cable car | grip on a real rope between two trestles, hanger and dampers, frame, door gear, benches, panels |
| Airship, balloon | rings and girders, gas cells, engines, gondola, envelope; burner, basket, bottles, hoses, envelope gore by gore |

To add one: (1) in `build_machines.py`, `Hull(builder, depth)` or `caught(build_aircraft, "cabin_shell", builder)` reads the drawing of the model, so nothing is measured twice; `skeleton`, `fuselage_bones`, `wing_bones`, then an engine of `power_kit.py`
through `k.sized`; `trestle` under it (it leaves by itself); (2) a line in `INSIDES`, with `sheet` when the model has a skin longer than about 1.6 times that many metres: it comes in sheets, from its own side; (3) look at
twelve moments and at the opened view (88 s in the tool's song); (4) names of new chapters in the three catalogues, `making.consts.ts` and `atelier/index.html`. `machines.test.ts` fails for a vehicle without an inside or a chapter without a name.

**A machine of separate pieces** (`machine`): for things whose inside matters (a clock, an engine).
1. Work out the trains on paper: teeth, module, distances. Two wheels mesh when the distance is `module * (n1 + n2) / 2` and one is turned half a tooth. A clock's hands must turn 12 to 1.
2. In `build_making.py`, `Machine(name, chapters, height)`, then `add(name, object, chapter, at, turn, come, spin, axis, ...)`: `come` is the way it flies in from, `spin` turns while it goes in (screws), then the kind of run (a wheel's ratio, a balance, a hand).
3. Tools of `making_kit.py`: `wheel`, `escape_wheel`, `spiral`, `screw`, `jewel`, `lathe`, `tube`, `outline` (plates with holes), `text`, `box`. Matters by name: brass, rose, steel, blued, ruby, enamel, glass, wood.
4. `~/.venvs/bpy/bin/python -W ignore scripts/blender/build_making.py OUT clock` (5 s; the same file each time). **`import bpy` before `import bmesh`**, whatever an import sorter says.
5. Copy to `apps/web/public/models`, add the row in its `LICENSE.md`.

**Stage**: a great clock's open movement; its wheels go one tooth a beat with a small rebound, a blued hand goes round once while the thing is made. The thing stands on the great wheel's plate, so it turns with it.

**Light of the room** (owner: "the room is very dark, the car cannot be seen"): `WORKSHOP` in `chibi-cinema-look.ts` (walls 5 times those of a figure's studio, paper [11, 4.2]), used by both viewers while something is made; a
chibi's room goes down with the varnish to its own studio. In `machine-viewer.ts` a soft lamp follows the camera, lamps and shadows follow the work (`focus`), and pale coachwork gets less light (`glare`). Judge any new
light on a black, a white and a red object.

## 5. Add something to the choice

- **An object**: one line in `engine/making/objects.ts`; its picture `apps/web/public/making/<id>.webp` (320 x 240); `object.<id>` in `i18n/messages/{en,fr,mg}/making.json`. `objects.test.ts` fails until all three exist. The picture comes from the atelier: add the object to `atelier/catalogue.json`, build, `node check.cjs OUT thumbs <id>`, then convert to webp. Quicker, and the same light: `node look.cjs shot vehicle:<id> <id>.png --paint '#...' --size 640x480 --bare 1 66`. After a change of light, make them all again (44 in two minutes, four at a time).
- **A chapter of a new machine**: `chapter.<id>` in the three catalogues and in `CHAPTERS` of `making.consts.ts`.
- **A character**: only an **original** one, never a licensed one, never the likeness of a real person. Add it to `CAST` in `scripts/chibi/build_gallery.py` (writes `"cast": {"version": "anim", "portrait": "portrait.webp"}` in its manifest) and put `portrait.webp` in its `anim/` folder. Nothing else opens a generation to the public: the rest of the gallery stays behind the moderators' door. Figures marked `"only": "duel"` are public for the duel and never offered here (`useSongCast`).

## 6. The page "L'atelier" (`atelier/`)

A page that stands alone: the making of 9 characters and 44 objects on an original tune, or on the visitor's own file (listened to in the page, never sent), and pictures of the worlds.
`python3 atelier/build.py OUT ESBUILD VIEWS_DIR` packs it; `node atelier/check.cjs OUT thumbs` makes the pictures of the cards (build again after it); `node atelier/check.cjs OUT page PREFIX making-clock` and `... ondin` try it on a desktop and on a phone (one name a run, each takes about a minute).
`--owner` adds the characters of the list `owner` of the catalogue (rights not settled: Tany). Only for the owner's page while nobody else can open it; build without it, and remove their files, before the page is shared.
One character more in a page already online: its three files, `index.html`, `vignettes.js` and `atelier.js` are enough; read the live files first, another session may have published.
`tune.ts` is the tune as numbers (notes, beats, sections), `sound.ts` plays it to a file, `listen.ts` finds beats and sections of any song. The page weighs about 190 MB: put the files online in several goes of 64 MB at most.

## 7. Faults met, and their cures

| Seen | Cause | Cure |
|---|---|---|
| Clock tiny or out of the picture | its size measured before its parent's matrix was up to date | `group.updateMatrixWorld(true)` on the outer group, then measure |
| Tall or wide thing cut by the edge once made | shots framed on the place of work | `WHOLE` in `machine-viewer.ts`: once made, height and width both fit, more when it opens |
| Metal burnt white | lamps on top of the environment | metals take most of their light from the environment; lamps low |
| Turned parts inside out | outline of a lathe given from top to bottom | give it from the bottom up |
| "Not read" for the metro and the cable car | file without an index | `mergeVertices` before cutting |
| The chibi stands there already painted while the clay flies in | its fine detail was laid on before the song began, and was taken off after the making had read its shapes and matters | `bare()` in `chibi-viewer.ts` takes it off at once, before `ChibiGenesis` is made; look at it with `--place` **and** `--detail` |
| Page silent for a minute | tune synthesised in the page | synthesised once at build time, played as a file |
| Lower part hidden in the player | dock and cards over the stage | stage raised by half the dock; cards fold when the song plays |
| Song gone before the figure is there | 20 MB to read, the player waited 6 s | `MAKING_WAIT_MS` |
| A click in the player does nothing in a test | controls faded (cinema mode after 3 s idle) | move the mouse first, or `dispatchEvent('click')` |
| Doors, wings and roof come as one piece | the line of a panel did not go right through the sheet, or passed over the roof beyond the reach of the knife | knives pushed through to 20 cm from the middle (`door`, `wall`), count the solids after each change |
| A panel sorted with the wrong matter | matter read on its first triangle | the matter most of its triangles have |
| The whole body there in three seconds, then ten seconds of small joints | joints and bars counted as panels because they are long | a panel is long **and** wide (`isLarge` in `cut.ts`); panels take 72 % of the chapter |
| A shaft or a cross member seen under the bumper | running gear longer than the body | shorter by 17 to 24 cm than the body behind |
| Gear asked for as `mech_x.glb.glb` | the loader adds the ending | names without it |
| White van or plane burnt | the same lamps for all colours | `bearing` and `glare` in `cut.ts` |
| Frame and axles seen from the front only | the camera went on turning whatever the work | `roundAt`: three-quarter and side views for these chapters |
| Dotted bright lines on a hull, a sail, a fuselage | two sheets that share an edge, each moved by its own sum: the last bit differs and the light comes through | a piece that is home is drawn exactly where the file says (`cutStill` in `cut.ts`) |
| Engine of a boat hidden behind its frames | the order of a shipyard, keel first | engine first, on its trestle, then the ship round it |
| Mast or sails out of the picture | camera on the hull alone | `tall`: from that chapter on, all of it is seen |
| Two engines, both tiny | long shafts, funnels or cables in the chapter seen from near | they go to a later chapter |
| Screw that wobbles | turned round the middle of its box: three blades are not as wide on both sides | `heartOf`: the middle of its surface |
| A sheet of the hull arriving with the cabins | its fenders and its name are more steel than paint | a sheet is told by its size and its side too |
| Page online: "Failed to fetch" for every model | the host forbids `fetch('blob:...')`, and three reads the pictures of a model that way | the small `fetch` at the top of `atelier/index.html` answers for `blob:` |
| Backtick in a shader string | ends the template string | none in GLSL, not even in a comment |

Not verified: speed on a real graphics card, a phone or a headset (only software rendering here); the sound of the tune was measured, not listened to.
