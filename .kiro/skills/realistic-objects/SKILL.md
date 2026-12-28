---
name: realistic-objects
description: Make or remake any 3D object of the worlds so that it looks real - trains, cable cars, houses, towers, castles, trees, cars, street furniture, adverts, animals, sea life, rides, vehicles seen from their seat (cockpits, cabins, a balloon basket) - at real size in headless Blender with the realism kits (`real_kit`, `arch_kit`, `town_kit`, `sculpt_kit`, `hamlet_kit`, `legend_kit`, `craft_kit`, `cabin_kit`), one matter for each surface (`_matter`), rooms behind the panes, leaf cards, traced hollows, levels of detail (`_lod`), then pack, look, wire and test it. Holds every command, every kit function, the photo source, the check list, the faults already met and their cure, and a memory card for each family already made. Use whenever an object, a building, a vehicle, a plant or an animal looks crude, like plastic, flat, blocky or like low-poly, when the owner asks for realism, when a new object is needed, or before touching scripts/blender/*_kit.py, build_*.py, matter-*.ts, lod-twins.ts or matter-swarm.ts. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Realistic objects

The owner's order: **"as realistic as possible, do not count the triangles, review them one by one"**. This skill is the way every object
since task 2.69 was made. It replaces the triangle budgets and the "detail in vertex colours" of `blender-3d-models`, which now only
holds for the models not yet remade.

| File | What it holds |
|---|---|
| `SKILL.md` | The order of work, the rules, the check list, the faults and their cure |
| `KITS.md` | Every function of the kits with its arguments (written by `tools/kit_index.py`, never by hand) |
| `MATTERS.md` | The 30 matters: what each looks like, on what to use it, what the shader does |
| `WIRING.md` | From the file to the world: catalogue, scale, variants, views, levels of detail, tests |
| `MEMORY.md` | One card for each family made: subject, sizes, what was seen, what failed, what cured it, what is left. **Read the closest card first, write yours after** |
| `scripts/blender/tools/` | `setup.sh`, `run.sh` (build), `ship.sh` (pack and copy), `dims.cjs`, `weigh.py`, `profile.sh`, `kit_index.py` |
| `scripts/blender/look/look.cjs` | Pictures with the app's own materials and light, no graphics card needed |

## 1. Order of work (never skip a step)

0. **Once per machine**: `scripts/blender/tools/setup.sh` (Blender as a python module, packer, bundler; about 4 minutes). Scratch files go
   to `$WORK` (default `/tmp/mw-models`), never in the repository. In every new shell: `. scripts/blender/tools/env.sh`.
1. **Look at what is there**: `node scripts/blender/look/look.cjs $WORK/before.jpg NAME NAME:side NAME:rear34`, open the picture, write
   down what is false (size, silhouette, openings painted on, one flat colour, no thickness). Read the closest card of `MEMORY.md`.
2. **Photographs of the real thing** (§ 2): at least the whole, the side, and one close view of how the parts join.
3. **Write the docstring first**: the real subject by its name, its length, width and height in metres, its parts, its materials. "A
   Dutch tower mill on a brick base, 9.4 m to the gallery, sails of 22 m", never "a windmill".
4. **Choose the kit** (§ 3) and write one function that returns `k.done(...)` or `k.finish(...)`. Copy the closest function already made: small prop
   `village_well`, house `village_cottage_oak`, tower `arch_twist`, old city `city_brownstone`, vehicle `car_city`, plant `tree_oak`,
   round or fantastic building `wizard_tower`, printed or lit things `ad_led_screen`.
5. **Build**: `scripts/blender/tools/run.sh build_hamlet village_well [more names]` (four at once, 110 s each at most; a model takes 5 to 60 s).
6. **Look** (§ 4), at least five pictures: front three quarters, back three quarters, at eye height near the door, one close-up at zoom 4 of
   the hardest part, one from above. **Open every picture.** Write the three worst faults, cure them, build and look again. **Two rounds at
   least**; stop when no fault can be named, not when time is short.
7. **Ship**: `scripts/blender/tools/ship.sh NAME ...` packs, copies into `apps/web/public/models` and makes the lighter lists for the distance (`NAME.lod`, commit both). It refuses more than 4 MiB: lighten (§ 6).
8. **Wire** (`WIRING.md`): catalogue, scale so that one metre is one metre, tests.
9. **Look in the world**: `look.cjs OUT.jpg "@town=rustic-village:6,2.2,8,0,0.2,0:50"` from above and
   `"@town=…:1.2,0.10,2.5,0.4,0.25,0:50"` at the height of a passer-by. Judge the size beside the houses, lamps and people, what overlaps, what floats.
10. **Test, note, commit**: tests of § 5 in `WIRING.md`; `apps/web/public/models/LICENSE.md` row; card in `MEMORY.md`; `kit_index.py` if a kit changed;
    `tasks.md`; one commit; send the pictures to the owner, each family as soon as it is good.

## 2. Photographs

`$PY .kiro/skills/chibi-figure/ai/photos.py lists DIR` once, then `find DIR "gondola|cable car" --most 40`, open `sheet0.jpg`, `keep DIR OUT 7=cabin`. Only CC BY 2.0
(Open Images: open from a cloud session; Wikimedia, Poly Haven and ambientCG are refused there). What to read in them, in this order:
proportions (count a known thing: a door is 2.1 m, a brick course 75 mm, a seat 45 cm high), how thick things are, what is set back and
what stands out, how two materials meet, where dirt and wear are, how many repeats in a row and how they differ.
Never commit a photograph of a person or a brand, nor a picture the owner sent: they are to be understood, never traced; every
design is our own, every name on a sign invented. Credits: title, author, licence, what was taken → `MEMORY.md` card.

## 3. The kits, from the smallest to the richest

Each contains all of the one before: `Kit` → `Arch` → `Town` → `Sculpt` → `Hamlet` → `Legend`. Take the last you need.

| Kit | For | Its best tools |
|---|---|---|
| `real_kit.Kit` | vehicles of sheet metal, machines, street iron | `skin` (a curved sheet with true holes), `window` (rubber joint, pane set back), `tube`, `lathe`, `plate`, `box`, `ranked`, `place`, `finish` |
| `arch_kit.Arch` | modern buildings, planting | `on` + `wall` (openings with reveals), `window` (rooms behind), `balcony`, `storeys` (glazed floors of any outline), `roof`, `tree`, `shrub`, `clump`, `bed` |
| `town_kit.Town` | brick and stone streets | `around`, `cornice`, `sash`, `arch`, `shop`, `fire_escape`, `tank`, `piers`, `text` |
| `sculpt_kit.Sculpt` | cars, aeroplanes, animals, statues | fields (`smin`, `smax`, `ell`, `cone`, `chain`, `outline`), `solid`, `cut`, `put`, `slab`, `gap`, `stand_in` |
| `hamlet_kit.Hamlet` | country houses | `tiles`, `gable_roof`, `thatch`, `frame_wall`, `casement`, `planks`, `climber`, `border`, `stack` |
| `beast_kit.Beast` (after `Legend`) | living bodies: beasts, fish, corals | `barrel`, `limb`, `within`, `cells`, `fbm`, `body` (near and far mesh, finer head), `eye_on`, `ear`, `locks`, `fin` |
| `deck_kit.Deck` (after `Cabin`) | posts of pilots, bridges of airships | `flight_deck`, `bridge`, `chart_table` |
| people (`scripts/blender/people_kit.py`, after `Deck`) | dressed people sitting in a cabin (kept, switched off: the traveller is alone aboard) | `person` |
| `legend_kit.Legend` | castles, towers, manors, tales | `round_tower`, `drum`, `dress` (blocks), `laid_stones`, `spun_tiles`, `hip_roof`, `clapboards`, `mound`, `cresting`, `bend` |

Frame: **metres, Z up, ground at z = 0**. Buildings and street furniture look at **-Y**; vehicles and animals have their nose at **+X**.
A façade is drawn flat: `k.on(x, y, turn, lambda: (k.wall(...), k.window(...)))` stands it up; along its X from 0 to its length, seen from -Y.

```python
def garden_shed():
    """Garden shed of boards, 3.0 x 2.4 m, 2.6 m to the ridge, on brick piers: a door on the gable, one window, felt roof."""
    k = Hamlet(7)                                     # the seed: the same file at every build
    door, light = (0.4, 1.3, 0.15, 2.0), (1.8, 2.6, 1.0, 1.8)   # x0, x1, z0, z1 of the openings
    k.on(-1.5, -1.2, 0, lambda: (k.wall(3.0, 0.15, 2.1, [door, light], "#8a7a62", "board", 0.08, ("#6d5f4c", "wood")),
                                 k.planks(*door), k.casement(light, 0.05)))
    ...
    k.gable_roof(-1.5, 1.5, -1.2, 1.2, 2.1, 2.6)
    return k.done("garden_shed", 0.8)                 # reach of the hollows' shade: about a third of the height, 3 at most
MODELS = {"garden_shed": garden_shed}
if __name__ == "__main__":
    raise SystemExit(build_architecture.run(MODELS))  # gives --out and --only
```

## 4. What makes it look real (the rules, in order of effect)

1. **True size.** Everything in metres from a real example. A wrong size is seen before anything else; the look of the town proves it.
2. **Openings are holes.** A window is cut in the wall, its frame set back 10 to 30 cm, its pane behind the frame, a sill standing out 4 cm. Never a dark rectangle.
3. **Glass shows something**: `room` panes (`window`, `sash`, `casement`) draw a furnished room in the shader; a vehicle has real seats, floor and bars inside.
4. **Thickness**: every sheet, board, tile and leaf of a door has an edge. No plane ends in nothing.
5. **Joints**: gaps of 6 mm between panels, rubber round panes, bolts, hinges, brackets, gutters, the foot of a post in its shoe. What holds each part? Model it.
6. **Real repetition, never identical**: `rnd.uniform(0.84, 1.12)` on the colour of each stone, tile or board, ±2 % on size, ±1° on angle; a few missing, mossy or newer.
7. **One matter per surface** (`MATTERS.md`), two or three honest ones side by side. Colours are what you want to see (hex in sRGB); real things are **duller and
   darker** than one thinks: walls 45 to 80 % light, nothing pure white or black, saturation low except paint, flowers and signs.
8. **Light**: normals carried by `box` (chamfer shades round) and by `solid` (from the field); hollows darkened by rays in `finish(reach=...)`.
   Never paint a shadow.
9. **Feet on the ground**: a plinth, kerb, grass, plants, stones at the foot. An object without its foot floats.
10. **Life**: a bicycle, flower boxes, lamps on, a chair, laundry, smoke pots: three or four, never everywhere.
11. **Detail that stays sharp**: bricks, tiles, boards seen in hundreds are drawn by the shader (matter); those near the eye (roof edge, path,
    quoins) are geometry. Small geometry far away is noise: `_lod` removes it by its width; give a `rank` where it guesses wrong.

**Check list before shipping** (from the pictures, one by one): size right beside a 1.75 m person · silhouette named at a glance · every opening has
depth · nothing floats, nothing crosses, no hole through a roof · back and top as finished as the front · no surface of one flat colour ·
no part inside out (looks black or see-through) · text the right way round · at 150 m it is the same object, not a skeleton · night: lamps and windows lit, no
white glare.

## 5. Looking

```
node scripts/blender/look/look.cjs OUT.jpg [--models $WORK/out] [--size 900x640] [--time day|sunset|night] [--livery '#hex'] [--columns N] NAME[:VIEW[:ZOOM[:AIM]]] ...
```
VIEW is `front34 side rear34 top low front rear under` (for a nose at +X) or a direction `x,y,z` with y up. **For a building that looks at -Y the
front is `-0.4,0.1,1`**, its back `0.6,0.3,-1`. AIM in shares of the size from the middle of the foot: `0,0.5,0` is the middle; `ZOOM` 4 with an AIM shows the
door. Without `--models` it shows what is shipped in the app; **after a build without shipping, give `--models $WORK/out`** (a missing name stops the tool).
Worlds: `@town=living-city|rustic-village|enchanted-realm|haunted-hollow|new-york-skyline:X,Y,Z,AX,AY,AZ[:SECONDS]` in units of the plate (0.04 = 1 m).
A model takes 5 to 15 s, a town 20 to 40 s: pictures without a dependency go in several calls at once, never more than three (4 cores, 15 GB).
Colours that shimmer magenta or cyan on some houses are the touch effect of the music, not a fault.

## 6. Weight

`asset-budget.test.ts` allows a model with matters 420 000 triangles and **4 MiB packed**. `dims.cjs` counts triangles by matter, `weigh.py build_x name` by line of the
script. What gives the most back without a visible loss: boxes with `bevel=0` where the edge is under 3 cm on screen (12 triangles for 44); roof tiles of 45 to 55 cm on a building
of 60 m (15 to 25 cm on a cottage); fewer sides on twigs; terrain grids; fewer small trees. Never by dropping an opening, the back, or the variety of colours.
`pack.mjs` writes each normal on two numbers (`normals.mjs`): an eighth less for the same picture (0.24° at most). About 200 files were packed before it: pack them again with `node scripts/blender/pack/normals.mjs` when room is short (11 MB).
**Never raise the limit**: the castle went from 7.0 to 4.2 MB and nobody sees it.

## 7. Faults already met, and their cure

| What you see | Why | Cure |
|---|---|---|
| Black or missing turned part | profile of `lathe` given from the wrong end | outer surface: profile from low to high along the axis; `inside=True` for a bowl |
| Wall 1 to 4 m too long | wrong axis in a split into runs | read the size printed by the build against the docstring, every time |
| Stones stretched on a round wall | the shader reads a flat place on the wall | `drum` (matter `ashlar`, carries its own place) or `laid_stones` |
| Boards upright where they should lie | matters `board` and `batten` are upright | `clapboards` for weatherboards |
| Tiles vanish, "NaN" in the log | a row begins under the eave | fixed in `tiles`; keep `gauge` smaller than the slope |
| Hill or path buried | ramp drawn inside the mound | draw the level part first, then the slope outside the rock |
| Cap, bowl or cloth like plastic | one half ellipsoid | profile of 6 to 9 points, folds of three sizes, two colours |
| Folds of a robe jagged | crease narrower than two cells of the mesh | wider fillet `k` in `smin`, or a finer `step` |
| Tree bald from afar | the far level kept few leaves | large cards inside with rank 0 (`tree` does), portrait cards after `build_trees.py`: `look.cjs --cards` |
| Two buildings in one | two notes took one lot | solved in `spawn-plan.ts` (`owners`); a test holds it |
| Object twice too large in the world | `scale` kept from the old model | `WIRING.md` § 2 |
| Everything one grey tone | colours too close, no `shade` | vary each piece, add a second material, dirt at the foot |
| Black strips at the corners of a house | the dark sheet behind the openings is wider than the wall | dark only round each opening (`hollow` in `build_hollow.py`) |
| Brick loud red from afar | the shader fades to the mean colour, brighter than the wall seen near | duller, browner hex; judge it at 150 m |
| A blind flank like a slab | no window, one colour | patches, soot, damp, iron ties, an old advert (`blind` in `build_hollow.py`) |
| The same sign or advert at every corner | a house one notices is dealt like the others | a landmark: `at` in `TOWN_HOUSES`, few places |
| `look.cjs` stops | file not in the folder looked at | ship it, or `--models $WORK/out` |
| `sed` over a build script changed another model | same text twice | limit the change to the function; build and look at the others you touched |

## 8. Asking an image or text model for help

Any prompt that describes an object to be built must hold, in this order: subject with its proper name and era; three sizes in metres; list of parts from the ground up; one
material with its age for each part; how parts join; what is seen through the openings; what differs between repeats; light (one sun, soft sky);
what must not be there (no text, no brand, no person, no toy look, no perfect symmetry). Then ask for the list of sizes, not only for a picture. It is
the same list as the docstring of step 3: if a line cannot be filled, a photograph is missing.
