# Memory of the objects already made

One card for each family. Read the closest one before you begin; write or correct yours before you commit. A card says: script and models, subject and sizes, what
the photographs taught, what failed and what cured it, what is still not right. Sizes of any model: `node scripts/blender/tools/dims.cjs apps/web/public/models/NAME.glb`.

## 2.69 Trains, viaduct, cable car: `build_transit.py`, `real_kit.py`
- **Models**: `metro_car`, `metro_head` (12.00 m over the couplers, 2.92 wide, 3.80 high, floor 1.36 above the rails, windows 2.04 to 2.82), `cable_cabin` (2.40 long, 2.06 high, 3.04 with its carriage). Tracks, stations and pylons are code: `transit-structure.ts`.
- **Seen in photographs**: corrugated lower panels of stainless cars; panes set back in black rubber; a black glass mask in a steel rim for the face; bogies full of things (frame, springs, brake discs, boxes, hoses); a cabin leans in from the waist, its hanger is bent, its grip has wheels on the rope; the rope sags.
- **Made it true**: `skin` with true holes; seats, bars and floor seen through the glass; the livery as a matter (`livery`, white) so that each line has its colour; one round bellows between cars.
- **Failed first**: windows as dark plates; bevels made of real rounds (44 triangles with carried normals look the same); all details drawn at any distance (shimmer) → `_lod`.
- **Left**: turned parts were made before the cure of `lathe` (surfaces facing inward): build again, look at wheels and discs.

## 2.70 Contemporary buildings and villas: `build_architecture.py`, `arch_kit.py`
- **Models**: 17 (`arch_*`, `villa_*`), 14 to 34 m wide, 8 to 176 m high. Inspired by 18 pictures sent by the owner (architects' renders): read, never copied, never committed.
- **What such pictures have**: volumes that slide over one another and throw deep shade; two or three honest materials side by side; large panes in thin black frames with a lived-in room behind; balconies with glass; planting at the foot; warm light inside at dusk.
- **Made it true**: rooms in the shader (`room`, `_room`): a hundred flats, no triangle; each pane leans a hair (`split`) so reflections break; floors from `storeys(loop_at, levels)` for any outline, twisted or swollen; planted terraces; pool and loungers of the villas.
- **Failed first**: curtain walls too even (add `per_room`, blinds, a floor for machines); a white shell flat until its joints were drawn; towers stretched to the lot → `AUTHORED_BUILDING_SIZE` holds the true shape, wide lots in `engine/city.ts`.

## 2.71 The classic city: `build_town.py`, `build_towers.py`, `town_kit.py`
- **Models**: 25 (`city_*`), under the names of the older ones. About 14 to 16 m wide for a lot of 16 m, towers to 196 m.
- **Made it true**: brick as a matter with real arches, sills and lintels as geometry; `cornice` with brackets; shop fronts with sign, awning, riser and door set back; fire escapes, water tanks, vents, bulkheads on roofs; `piers` floor over floor for the towers of the thirties.
- **Failed first**: bricks shifting their `fwidth` at each course (grey lines) → measure before the shift; backs left bare → `_rear`.

## 2.72 Trees, woods, mountains, grounds: `build_trees.py`, `tree-cards.ts`, `forest-cards.ts`, `ground-glsl.ts`
- **Models**: ten species, 9 to 21 m, plus `bush`. Grown by space colonisation: points of light in the outline of the species, branches reach for them, each branch as thick as the twigs it carries. Leaves are cards with the drawing of a twig (`sprig-texture.ts`).
- **Failed first**: balls of leaves (toy); all cards of one size (bald from afar) → large ones deep inside at rank 0, small ones on the skin; leaves lit like flat paper → normals from the middle of the crown.
- After any change: `look.cjs --cards apps/web/public/textures/tree-cards.webp`.
- **Left**: mountains a little like needles.

## 2.73 Street furniture, adverts, cars: `build_street.py`, `build_adverts.py`, `build_motor.py`, `sculpt_kit.py`
- **Street**: 18 models at true size: lamp 4.8 m, mast 7.2, signal 3.9, signs 2.6 to 3.6, bench 1.9 x 0.9, hedge, walls and fences 4.9 long, stall, fountain 6 m.
- **Adverts**: a poster is a picture **painted by numbers** in the colours of a fine sheet (sharp, no texture); the lit screen is the matter `advert`, the kiosk `holo`. Invented brands only.
- **Cars**: four of our own design, 3.60 to 4.68 m. The body is a field: side view crossed with plan and section (`smax`), cabin joined with a fillet (`smin`), swollen round the wheels; then the knife: windows, arches, lamps with depth, gaps of 6 mm. `step` 0.018. Seats, wheel, mirrors, plates. `livery` body.
- **Failed first**: car bodies as smoothed boxes (soap) → fields; no far level (heavy) → `stand_in`; lamps painted on → pockets with a lens and a reflector.

## 2.74 The village: `build_hamlet.py`, `hamlet_kit.py`
- **Models**: `village_cottage_oak` (Sussex oak frame, clay tiles), `_thatch` (Devon cob), `_stone` (Cotswolds), `village_tavern` (jettied inn), `village_chapel` (Norman, broach spire), `village_windmill` (Dutch tower mill, sails turn), `village_well`.
- **Made it true**: tiles laid one by one with colours of five clays and moss; roofs that sag 5 cm; hewn beams never straight, with pegs; leaded casements with flower boxes; climbing roses; borders of hollyhocks; stepping stones, barrels, benches.
- **Failed first**: thatch as a straight prism → one combed skin with brows over the windows; the mill turned about the wrong point → hub height and plane of the sails in `SWIM_BODY.spin`; two houses in one lot → `owners` in `spawn-plan.ts`; the object editor lost its parts → `parts`.

## 2.75 Buildings out of tales: `build_legends.py`, `legend_kit.py`
- **Models**: `haunted_manor` (17.6 x 18.4 x 20.9 m: Second Empire, mansard, tower, broken shutters, boards over a window), `castle` (67 x 74 x 62.5, on its rock), `wizard_tower` (12.7 x 32.8: laid stones, spiral stair, timbered room, bent hat), `mushroom_house` (9.3 x 8.4), `statue_of_liberty` (92.9 with its base).
- **Made it true**: `laid_stones` and `ashlar` for round walls; `clapboards` as geometry; `bend` for the hat; the statue is a field with folds, copper green running darker in the hollows; a causeway, trees and rocks at the foot of the castle.
- **Failed first**: boards past the wall (22 m wide; wrong axis); rubble shader stretched round towers → `ashlar` with its own place; ramp buried in the rock; cap like a bowler hat → elliptic profile; folds like saw teeth → wider fillet; 7 MB → bevels off where nobody sees them, larger slates, fewer trees: 4.2 MB.
- **Left**: the tip of the wizard's hat is flat.

## 2.77 A haunted town: `build_haunted.py`
- **Models**: `jack_o_lantern` (4 m: straw bales, a carved giant of 1.2 m, eight more pumpkins, maize, raven), `gothic_tombstone` (5 x 3.8 m plot: Celtic cross under ivy, leaning stones, ledger cracked across, railing), `witch_cauldron` (3.4 x 2.9 m), `candle_cluster` (altar, 3.2 m, fifty candles), `iron_gate` (9 m with its walls, 5.2 high), `halloween_ghost` (2.8 m), `halloween_monster` (gargoyle, 5.2 m with its pedestal).
- **Idea that made it**: a small thing alone is lost in a town and gets blown up to a wrong size. Show it as **the group one meets in the street** (a stall, a plot, an altar): true size, and it can be seen.
- **Made it true**: ribs from `sin(a * ribs / 2)` under a root, softened (`sqrt(sin^2 + .012)`: `abs` leaves a saw of dark triangles in the groove); hollow pumpkins with thick pale flesh at the cuts and a glowing wall inside; wax that runs from the rim and hangs from the steps; stone streaked by the rain (dark where the normal looks down, lichen where it looks up, moss at the foot); wing membranes hung in curves between the fingers.
- **Failed first**: a shell cut under a height (`where(z < h)`) opens a slit all round → let the wall grow thicker with height instead; walls thinner than 3 steps of the mesh tear; a light inside the ghost read as a blue lozenge → removed; flames nearly white → orange body, yellow only for candles; ivy so thick that it hid the cross.
- **Left**: nothing; the one manor repeated everywhere was cured by task 2.88.

## 2.78 A whole town of shops, public buildings and homes: `quarter_kit.py`, `build_shops.py`, `build_civic.py`, `build_homes.py`
- **Models** (31, each with its forecourt; sizes in `building-types.ts`): burger house, petrol station, supermarket, corner shop, cinema, car showroom, bookshop, market hall · school, hospital, fire and police stations, museum, railway station, stadium, town hall · Paris block, canal houses, half-timbered row, Kyoto townhouse, house of Japanese animation, gallery flats, white villa, bungalow, clapboard house, flats with loggias, red mansion block, courtyard house · warehouse, factory, nursery.
- **Recipe that takes ten minutes a building**: docstring with place and year → `k.around(x0, x1, y0, y1, f)` calls `f(length, side)` for the four walls → `k.rows(length, z0, floors, storey, bays, w, h, color, matter, sill, deep, win)` makes the wall and calls `win(q, i, j)` for each window: frame, lintel, shutters, balcony → `band` and `cornice` → roof (`slopes`, `mansard`, `flat_roof`, `sawtooth`) with `gable_end` → forecourt (`yard`, `paving`, `lawn`, `bays`, `car`, `hedge`, `tree`) → two or three things people left there (bicycle, washing, crates).
- **What gives the character**: the roof first, then the rhythm of the windows, then one thing found nowhere else (hoisting beam, noren, basketball hoop, quilts on the balconies).
- **Failed first**: `Hamlet.gable_roof` lays every tile (250 000 triangles for a school) → `slopes`, tiles drawn by the matter; geraniums at 70 leaves a metre (80 000 triangles for a row) → `Quarter.window_box`; matter `board` is made of upright planks → `lap` for weatherboards; two layers at the same height made dark stripes on the yards → `yard` has no lid; letters behind pillars → a stone panel in front of them; a beam or a band higher than the eave comes through the roof as a white line → keep it 0.1 under; blind side walls → windows there too, one sees them from the crossing.
- `rail` takes points `(x, y)`, not `(x, y, z)`. A flat sky picture of the whole family: `look.cjs OUT.jpg --models $WORK/out --size 760x560 --columns 3 NAMES`.
- **Left**: plant box of the hospital plain; cars of the forecourts simpler than those of `build_motor.py`.
- **References**: written from knowledge of the real types and the spirit of the owner's 18 pictures (not in the repository); no photograph was copied. Next time, photographs first.

## 2.80 Fleet: `build_fleet.py`, `build_boats.py`, `build_aircraft.py`, `craft_kit.py`
- **Models**: `cab_taxi`, `car_police`, `van_delivery`, `van_ambulance`, `bus_city`, `bus_double`, `lorry_box`, `fire_engine` · `boat_sail`, `boat_fishing`, `boat_ferry`, `boat_tug`, `boat_cargo`, `boat_speed`, `sea_lighthouse`, `sea_buoy`, `sea_pontoon` · `plane_airliner`, `plane_light`, `plane_sea`, `heli_city`, `balloon_hot`, `airship`.
- **Recipe of a vehicle**: side view x plan x section, crossed with round edges → hollowed → windows, doors, arches and lamps cut out → colours cut too (`bands`), so a stripe has a sharp edge. The one colour the app may change is the matter `livery`; every other keeps its own.
- **Recipe of a boat or a craft**: `craft_kit`: hull through rows of points with its bands of paint, deckhouse with real windows, rails, rigging, wings, engines. A boat floats at z = 0 and has at most `UNDER` metres below.
- **Levels**: what carries something (mast, post, leg, pole) is `k.ranked(0, ...)`: ranked by its width it vanishes far away and the thing it carries floats in the air. The body of a vehicle far away is `k.stand_in`.
- **Letters** on a curved skin: `decal` and `split_long` (cut into short pieces that follow the skin), else they sink into it. **Names are invented**, never a real make.
- **Who moves them**: `engine/fleet.ts` (lanes at sea, laps in the air, moorings: pure in the time), `engine/traffic.ts` (kinds on the road), drawn by `views/fleet-view.ts`; a new file goes in `FLEET_FILES`.
- **Failed first**: `Kit.lathe` turned inside out (fixed in the kit: any older turned part must be built again); cars all white because the paint was not `livery`; rotor blades drawn once and frozen → they spin in the shader.
- **Left**: far taxi with rough dark patches.

## 2.81 Beach and sea shore: `build_beach.py`
- **Models** (14): `palm_coconut` 11 m, `palm_royal` 12 m, `palm_young` 3 m · `beach_set` (parasol, two loungers, table) and `_blue`, `_sun` · `beach_huts`, `beach_tower`, `beach_bar`, `beach_boards`, `beach_towels`, `beach_net` · `sea_rock`, `sea_boulder`. Placed by `engine/beach.ts` (`SHORE_FILES`), drawn by `views/shore-view.ts`.
- **A palm**: the trunk leans then straightens, rings of old scars, slightly thicker foot; 24 fronds in three storeys (young ones upright, old ones hanging and yellow); each frond is a rib that bends under its weight with leaflets **cut** in pairs that hang more and more toward the tip. A flat leaf with a drawn outline looks like plastic.
- **Weatherboards**: tilted boards in matter `paint`, one above the next. The matter `batten` draws upright grooves: wrong here. **Thatch**: three courses of straw, ragged edge, single straws out of line.
- **Rock**: layers, then the wet dark band and weed at the foot: without that band it stands *on* the water, not in it.
- **Placing**: sets in rows of one colour (a let), towels alone near the water, huts and bar against the promenade, towers every 54 m, royal palms in one line along the road, coconut palms in groves. Same spacing everywhere looks false.
- **Photographs looked at** (Open Images, CC BY 2.0, not in the repository): palms (alisonpavlos, 2590898226; Damien McMahon, 3901636796; thefuturistics, 477909580) · beach huts (Wapster, 3000564298; Akuppa John Wigham) · rock (kangotraveler, 2216403415) · beach chairs (Nico Kaiser, 17825807520).

## 2.84 Machines made of separate pieces: `build_making.py`, `making_kit.py`
- **Models**: `making_movement` (open clock movement that carries the thing) and `making_clock` (skeleton clock, 61 pieces). Every piece is its own mesh with its place, its way in and its order; the whole recipe is in the skill `making-stage`.
- **Rule**: wheels that mesh have the same tooth size and turn at the inverse ratio of their teeth, else the eye sees the lie at once.

## 2.86 People on bicycles: `build_cycles.py`
- **Models**: `bicycle` (straight frame, satchel, jacket, helmet; 68 000 triangles, 630 KB) and `bicycle_basket` (Dutch roadster one steps through, chain case, wicker basket with bread and flowers, long coat, scarf; 75 000, 760 KB).
- **A town is false without people**: a bicycle rolling alone reads as a bug. The rider is drawn with it, one mesh, one matter for each thing (skin, cloth, leather).
- **Order**: wheels at their true size (0.70 m, 1.10 m between axles) → frame on five points (axles, crank, seat, head) → saddle and grips → *then* the rider between what they touch: hip on the saddle, foot on the pedal, hand on the grip. The knee is worked out from hip and ankle (`knee`: two bones of 43.5 cm), never placed by eye.
- **Clothes** are volumes a little larger than the body with long faint waves (3 mm) for folds; a coat is cut by a plane across each thigh (`(P - a) @ u - 0.265`), so it has a hem; zip, buttons and collar are found on the cloth (`chest_at`).
- **Head** at 6 mm: skull, jaw, nose, lips, chin, hollows of the eyes, ears, then hair as a shell with strands and a hairline. Nobody's face; no make.
- **Failed first**: rear lamp and basket floating (hang everything on the rack or on two stays); soles drawn as a wide plate (follow the outline of the shoe); every frame white (`structure-view.ts` kept `livery` colours for `car` only: a new painted kind must be named there; `CYCLE_PAINTS`).
- **Look at it in its street**: `look.cjs '@town=living-city/bicycle-0/follow:3,1.6,3:30'` (`car-N`, `bicycle-N`; metres ahead, up, aside).
- **Left**: legs do not turn; two riders only; hands without knuckle lines.

## 2.87 Living things of the enchanted realm: `build_enchanted.py`
Seven models at true size: `giant_mushroom` (plum boletes with golden flakes), `giant_mushroom_parasol`, `crystal_cluster` (amethyst on its rock), `magic_tree` (lilac, five stems wound round each other), `magic_tree_rose` (cherry), `glow_flower` (foxgloves over bluebells), `dragon` (14.6 m long, 17.6 m of span). Class `Fay` = `Tree` + `Legend`.
- **Dragon**: one spine (`SPINE`: place, height, width of each section), a skin function `skin(u, a)` that raises every scale and the plates of the belly by the *geometry*, spines along the back, wings as thin sheets hung between finger bones with veins, a head modelled apart (jaw, nostrils, brow, horns). References: photos of an iguana (scales, crest) and a crocodile (plates, eye), never a dragon of a film.
- **Crystal**: matter `crystal` (31): clouds and veils that slide with the eye, light through the thin edges. A glass shell round a core only mirrors a grey sky: do not use one.
- **Blossom trees**: stems go on as limbs into the crown (a stem that stops is a stub); small core and small fillet, else the grooves between the stems fill up.
- **Foxglove**: open bells turned outward, spots as small discs (vertex colours smear them), sepals never in the throat.
- **Far version**: `twins(build)` builds twice from the same dice, rank 2 in full, rank 3 with `self.coarse`. The horizon plants hundreds of them: without it the world drew 117 M triangles. Same cure for one solid: two `put(..., rank=2)` and `rank=3` with a larger `step` (the ghost of `build_haunted.py`: 50,000 → 6,600).

| Seen | Why | Cure |
|---|---|---|
| Black dots on bark, rock, cloth | `put` takes a face a little off the field for a cut (`#141517` rubber) | `cut=(same colour, same matter)` |
| A seam down a mushroom's cap | noise of the angle does not close | `round_noise` |
| No dragon in the demo | it asked for a voice louder than any note of the song | threshold of the mapping under the loudest notes (0.72). Never in `scenery`: only plants and clouds stand before the first note (`notes-build-world.test.ts`) |
| Dragons sitting among the far trees | the horizon plants every kind of the scenery | `FLYERS` left out in `horizon-view.ts` |
| Asphalt, zebras, traffic lights in a fairy tale | every town had modern streets | `oldStreets` (skill `city-plan` § 7c) |

Look at one of them where it stands or flies: `@town=enchanted-realm/dragon-0/follow:16,2,20:110`, `magic_tree-2`, `glow_flower-6` (the n-th object of that name alive at that second).

## 2.88 Houses of a haunted town: `build_hollow.py`
- **Models** (metres: across x deep x high): `haunted_cottage` (16.0 x 14.7 x 9.1 with its yard: grey weatherboards, sagging roof with a hole, porch, lean-to of rusty iron), `haunted_gothic` (16.3 x 15.5 x 13.1: boards and battens, steep cross gable, lace bargeboards, lancets), `haunted_stockhouse` (8.3 x 15.7 x 16.1) and `haunted_townhouse` (10.6 x 14.0 x 16.1): narrow brick houses, oriel, blind flanks, a ghost advert and the scar of the house pulled down next door; `haunted_terrace` (18.5 x 15.7 x 14.7: three fronts, three roofs), `haunted_inn` (16.5 x 13.6 x 14.5: stone, jettied timber frame, hanging sign), `haunted_chapel` (15.9 x 20.0 x 14.9: roofless, bell turret, tracery), `haunted_greenhouse` (15.6 x 12.9 x 11.5: curved iron, broken panes, a tree through the roof), `haunted_watchtower` (13.1 x 11.7 x 20.7: laid stones, timber lookout, outside stair). 25 to 114 thousand triangles, 0.5 to 2.4 MB (the manor 3.6).
- **Seen in photographs**: abandoned houses are grey and brown, never black; paint is left under the eaves only; roofs sag between the rafters before they break; a ruin keeps its dressed stones (arches, quoins) when the rubble has gone; panes break from the corners and leave teeth; the flank of a town house has no window, but patches, soot, iron ties and old adverts.
- **Made it true**: `old_roof` (sag, holes with rafters behind, moss); `hollow` darkness only 0.4 m round a hole; `narrow(...)` gives any narrow front (roof, bays, state of each window) for the row and the single houses; `blind` dresses a blind flank; the kit's `twins` (now in `Legend`) for the boards, tiles at rank 2.
- **Around the houses** (task 2.89): no toy `cloud` in the scenery (it took the green of the palette; the sky draws its own clouds), parks of dry grass (`wildParks`, `WILD_PARK`), lamps of the rooms deep orange in the shader so that they stay warm on the picture.
- **Wired** as one recipe with ten houses: `TOWN_HOUSES` (`WIRING.md` § 1b). The manor stands twice in a town of 180 to 190 houses, nearest twin 39 to 47 m over five seeds (before: 190 manors).
- **Failed first**: black strips at the corners (the dark sheet behind the openings was wider than the wall); the plinth barred the chapel's door; the inn's roof ran through the window of its cross gable; orange chimney pots, yellow weeds, a red brick loud from afar; plaster patches biting the windows; double fences (the model's and the lot's: `fenced`); a blind flank like a slab; a painted advert read 34 times in one town → a landmark, six places.
- **Left**: the far version is made of ranks and widths, not of a hand-made low model; the woods on the horizon stay too green at night; not seen on a headset (about 75 to 83 million triangles in the look tool, 95 to 114 before).
- **Photographs** (Open Images, CC BY 2.0, none in the repository): Abandoned greenhouse (Liza, lizadaly) · Abandoned shacks (Brian Giesen) · Victorian Home (Rennett Stowe) · McPike Mansion (Black.Doll) · EJ Roberts Mansion (Tracy Hunter) · Old Barn, Worried Cows (LeeAnne Adams) · Middletown-Sorg Mansion (Ohio Redevelopment Projects) · Ghost Town Buildings From Rush (Doug Wertman) · Old House (Singh) · Top Farm (debs-eye) · Historic house in Werdenberg (Thomas, boretom) · The Ruins, Silay (Yvette Tan) · clock tower (Shehal Joseph) · greenhouses (crabchick) · the greenhouse effect (dee & tula monstah) · Sir Ralph Abercromby Inn (Firing up the quattro) · WWII watchtower, Delaware (Austin Kirk) · Holyrood abbey church (Edinburgh Blog) · San Galgano (Michela Simoncini) · Alvastra (Pelle Sten) · Reflections on an Abbey (Martin F.)

## 2.90 Small clouds over the towns: `scripts/sky/cumulus.glsl`, `cloud-card.ts`
- **Subject**: cumulus of a fair day, 80 m across, flat base, uneven towers. Four clouds, each marched twice (sun behind the viewer, sun behind the cloud), 40 KB in all.
- **Failed first**: a cloud as a solid (fields, a soft rim in the shader): a heap of rubble, sky through its creases. **A cloud is a volume: never model it.** A picture of a marched volume on a card that faces the viewer, coloured by `AIR`, is right at once.
- **Made it true**: noise in the wall of the heap at three sizes (0.43, 1.15, 3.1) with a strong bite (0.62); the card is mirrored when the sun is on the other side; 2.7 times the old size; no shadow on the ground.
- **Left**: the old `cloud.glb` stays for the object editor and for worlds without a real sky.

## 2.91 The zoo: `build_savanna.py`, `beast_kit.py`
- **Models** (metres: nose to tail x across x high): `zoo_gate` (13.1 x 4.0 x 7.7), `savanna_elephant` (6.4 x 2.6 x 3.5, tusks and trunk included), `giraffe` (3.4 x 0.9 x 4.9), `zebra` (2.4 x 0.7 x 1.9), `lion` (2.8 with its tail x 0.9 x 1.4). 0.6 to 3.8 MB, 42 to 278 thousand triangles. `elephant.glb` stays for the object editor (named parts).
- **How a beast is made**: `barrel` (trunk by sections: back, belly, half width), `limb` (four legs, each with its own step), a head drawn in its own frame (`turned`, `back_to`), all joined by `smin`; eyes with `eye_on`, ears with `ear`, hair with `locks`. Coat = a function of the place (`tone`), so no seam.
- **Made it true**: finer mesh for the head alone (`body(head=(axis, place, step))`): stripes of 15 mm need 6 mm; stripes of zebra: count along the trunk, a fan round the flank, down the legs; giraffe: `cells` with a warped place, smaller on the legs, none on the shins; lion: 8,000 strands, gold at the face, near black at the chest, the skin under them dark too.
- **Failed first**: two flows of stripes joined by blending their *count* give a fringe of hair lines: blend the stripes (they then cut each other in triangles, as on the animal). `limb` as a chain of cones showed rings on thighs: the nearest ball of a limb that thins stands back toward its thick end. Fields worked out everywhere: 110 s, with `within` (boxes) 30 to 60 s. Folds of an elephant as sine lines looked sewn: broken by a second wave and 4 mm deep only. Tusks inside out look blue.
- **Silhouettes on the gate** are the outlines of our own fields (`shadow_of`): no drawing to trace.
- **Wired**: `ZooView` draws with `MatterSwarm` (matters, levels of detail, sync while the song is paused); real sizes in `engine/zoo.ts`; two to three animals a pen; a hop of 0.45 m in place of 1.5 m. Look: `@town=rustic-village/zoo/estate:-5,1.8,-9,1,2.5,8:55`.
- **Left**: they stand still but for their hop (no walk, no ears or tails that move); not seen on a headset.
- **Photographs** (Open Images, CC BY 2.0, none in the repository): elephant (flickrfavorites, 3580809173; Christopher Michel, 9637310262; Katherine Johnson, 44202083; jbraine, 2882426518; Glenn Beltz, 14024870691; Keith Roper, 11392240435; Daniel Ramirez, 9163034333; jagermo, 11067011353) · giraffe (Bryce Edwards, 2582950630; David Hill, 8698124548; Kurt Thomas Hunt, 727508481; DeusXFlorida (9,099,774 views) - thanks guys!, 3784332546; Alexander Lindeskär, 9592120458; Amy, 5094162735) · zebra (Spencer Wright, 6112568367; rjones0856, 4869240020; John5199, 8679981887; Joseph Jude, 2911957108; Juliane, 19386843331; Brad Greenlee, 8603855827) · lion (Graham Holtshausen, 6587455091; Rachel Hofton, 3877134571; Mark Kerr, 13537886714; tkcrash123, 2635776219; John5199, 10703721713; David Rosen, 14524354600; Steve Collis, 19816461742).

## Photographs used (Open Images, CC BY 2.0; looked at for shape and colour, not in the repository)
Gargoyle (macinate, 2017973242) · bronze grotesque, Manchester (Tim Green, 3285919920) · cemetery rows (Sharon Mollerus, 3531285410) · Highgate cross with ivy (spiraltri3e, 4875447394) · Norse gravestone (silkeybeto, 5207809944) · tombstone, Tattershall (sammydavisdog, 4337173570) · cemetery gate, West Bowdoin (Mike Mozart) · carved pumpkins (apasciuto, 5133837574; Alexander, 1964576196; ShellVacationsHospitality, 5120971844) · amethyst (David Björn, 11634040034) · quartz (Jennifer Murawski, 2147213477) · mushrooms (Dave Shafer, 3011853398; Kristine Paulus, 4724823642; Hüseyin Kici, 9892539643)

Red cabin (J Aaron Farr, 3749374046) · two blue cabins (Gerben Jacobs, 6791904344) · lattice pylon at Gulmarg (Basharat Alam Shah, 2769525434) · dark cabin with a bent arm (Kyle Taylor, 264125986) · large cabin of the Schilthorn (edwin.11, 2521121591) · light metro of Madrid (Ricardo Ricote Rodríguez, 4779707876) · airport metro of Detroit (246-You, 5326417315) · metro of Houston (Roy Luck, 15736328234) · door window (Luca Biada, 6300030305) · Chicago L (Marlin Keesler, 16334528614) · face of a JR train (Curt Smith, 2636860213) · seats of a Belgian IC (R/DV/RS, 977201173) · Skytrain viaduct (Alan Bruce, 131966067) · fast train in China (DaiLuo, 7676260538). The numbers are those of the pages on Flickr.

## Still made the old way (to do next, in this order)
funfair (`build_funfair.py`) · tour craft (`build_tour.py`) · aeroplane, ride car · sea life (`build_ocean.py`, 23). Bodies: fields of `sculpt_kit` + `skin`, `fur` or `scale` + `stand_in`; keep the axis (+X nose) and the length, the shader bends them.

## 2.82 Vehicles from inside: `build_cabins.py`, `cabin_kit.py`
- **Models** (9 files, 5 KB to 4.1 MB, 21 to 337 thousand triangles): `ride_car` and `ride_wheel` (open roadster of the sixties, whole, seen from outside too), `ride_train` (driving end and saloon of a metro), `ride_cable` (cabin), `ride_balloon` (basket, burner, envelope from inside), `ride_heli`, `ride_plane` and `ride_propeller` (high wing), `ride_boat` (mahogany runabout, whole).
- **Order of work**: photographs of eight real interiors of the kind → list what the hand touches (wheel, levers, switches, straps) and what the eye rests on (dials, edge of the window) → model from the eye outward: what is within 1 m in full detail (figures on dials, stitches, screws), what is behind the head plainly → look from the seat at 3 angles, by day and at sunset, → then in a true town.
- **`nacelle`**: the hollow nose of an aircraft. The panes are cut by a **volume** `glass(P)` (negative where the wall is a pane), never by a drawing thrown on the side: thrown drawings gave ragged slits where the wall turns. The rubber is a round cord along the cut (`hypot(distance to the edge, depth in the wall) - radius`). A pane is **one** sheet: two faces some millimetres apart cross each other in black triangles.
- **Panels**: draw everything in the frame of the panel (`k.on(place, towards)`: x to the right as the traveller sees it). Dials: bezel, black face, figures, one needle, glass. Screens: matter `screen`.
- **What makes it beautiful**: two or three materials only (cognac leather, walnut, black crackle), a light edge on every form (piping, chrome line, stitches), a dark cap on the panel so the eye goes to the window, sun that moves over it.
- **Failed first**: windscreen at the end of a tunnel (the room must run forward above the panel); ceiling narrower than the walls (sky in the gap); needles drawn twice; upholstery flutes that did not follow the deck; car's rim with visible facets (145 segments now); eye where a real driver sits in a train (nothing but desk): he stands in the aisle behind it.
- **Names are invented** (Cantilena, Basso, Melody Lines): no badge of a real make.
- **The mountain of the island** seen from the cable car: at 20 m a painted slope looks like plastic. `great-range.ts` now draws crowns of trees, bushes, stones and cracks near the eye, gone before they are finer than a pixel. The line itself: `engine/coast-cable.ts` (towers where the rope would touch, trees cut under it).
- **Left**: no hands nor passengers; mirrors show a flat sky; needles do not follow the speed; not seen on a headset.
- **Photographs looked at** (Open Images, CC BY 2.0, none in the repository, none copied): cars (Yahya S., 15129746643; Supermac1961; Spanish Coches, 4636289718; Jamiecat *, 12483471284; Katherine Tompkins, 7420112404; J Cornelius, 4161237159; Jay Clark, 4275628606; Michael Sheehan, 8381066234) · trains (hitachiota, 3839148360; Eliazar Parra Cardenas, 3147193009; Steven Vance, 10060674555; Aubrey Morandarte, 18168212338; IrishFireside, 5740174432; South Africa The Good News, 3250655546; Mikey, 9680836949; Ed Webster, 7933151968) · balloons (Anthony Quintano, 2388313379; mnchilemom, 6133764775; daveynin, 526528102; Amila Tennakoon, 7023077305) · cable cars (Derek Morrison, 4352412378; Mihai-Florin Apostu Oota, 411317201; Shearings Holidays, 14348013481) · cab (Kecko, 13488806493) · aircraft (flightlog, 6952911655, 8083581996, 6953116490; jay-jerry, 5707698463; Jelle Vandebeeck, 3413400039; Greg, 2096410630; Walter Schärer, 17216473016; shankar s., 7782393468).
