---
name: world-landscape
description: The cinematic landscape of every world - a real sky (air, sun, moon, stars, clouds marched through their volume), sunset, great mountains with rock, woods, meadows and snow, water that mirrors all of it (sea, lake, river), beaches, fields, forests far away, stone ramparts, and the light and the haze that tie them together. Holds the recipe step by step, the files, the commands that bake and show each part, the numbers that look right, the faults met with their cure, and how to give a new template its landscape. Use whenever a sky, a sunset, a sun, clouds, a lake, a river, a sea, a beach, mountains, hills, a forest or a horizon is asked for or looks poor, when a world shows a flat gradient or a grey ground, or when a world must look like a film. Invoke automatically when this applies, without being asked, whatever the agent.
---

# The landscape of a world, as in a film

The owner's order: **"the most beautiful view possible for the renders, the sun, the sunset, the lakes, the rivers, the sea, the beaches and the
mountains, and do again the renders that are not good"**. Objects are made with `realistic-objects`, towns with `city-plan`, light and film with
`pro-render`. This one makes everything that lies **around and above** them.

## 1. The one idea: a single air for everything

Before, the sky was a photograph, the water had its own blue, the fog another grey, the mountains a palette colour: nothing belonged together. Now one
module owns the hour, `apps/web/src/xr/lighting/air.ts`, and **every** landscape shader asks it:

| Who asks | What it takes | File |
|---|---|---|
| Sky dome | air, disc, halo, stars, milky way, moon, clouds | `apps/web/src/xr/views/weather-view.ts` (`sky:dome`) |
| Water | the mirror of the same air **and** the same clouds, the sun's road | `apps/web/src/xr/shapes/water-material.ts` |
| Mountains | light of sun and sky, the haze with the distance | `apps/web/src/xr/shapes/great-range.ts` |
| Land beyond the town | light, fields, haze | `apps/web/src/xr/shapes/open-ground.ts` |
| Ground of the town (unlit) | `GROUND_LIGHT` | `apps/web/src/xr/shapes/reveal-material.ts` |
| Every lit object | direction, colour and power of the sun lamp, colour of the sky lamp, shadows | `lightOfTheHour` in `apps/web/src/xr/systems/world-systems.ts` |
| Fog | `film(AIR.haze)` | `apps/web/src/xr/views/environment-view.ts` |

`setAir(time, sunDir, cover, storm, flash, drift, tint, tinted)` is called once a frame by the weather view; the rest only reads `AIR`. **Never give a
landscape shader a colour of its own for the sky, the haze or the sun.** `underOpenSky(template)` says which worlds take part: polished worlds and towns on
land; the sea floor and the plate of the reference picture keep their own look.

## 2. The order of work

1. **Look at photographs first** (`chibi-figure/ai/photos.py`, free licence, never committed): a noon, a sunset over water, alps from a valley, a beach.
   Write down where the light is, what is darker than the sky, how fast the distance pales.
2. **The air** (`AIR_LOOKS`): five colours an hour, in *linear light*: zenith, horizon, glow on the sun's side, far side (the pink belt), disc. Noon: zenith
   ten times bluer than red. Sunset: the glow is `1.0, 0.42, 0.11` and the opposite side is **violet-pink, not orange**: that contrast makes the picture.
3. **The clouds**, baked once (nobody can march a volume in a headset): § 3.
4. **The water**, which is only as good as what it mirrors: § 4.
5. **The mountains**: § 5. 6. **The land and the forests** between them and the town: § 6.
7. **Look at each hour** with § 7, note three faults, cure the largest, look again. At least two rounds. Then all the worlds, not one.

## 3. Clouds

```bash
S=/path/to/scratch/sky; mkdir -p $S
python3 scripts/sky/noise.py $S/noise.raw                 # 128^3 tile of four noises, 11 s
export NODE_PATH=$(npm root -g)
node scripts/sky/clouds.cjs $S 1024 fair-high             # a try: 5 s
node scripts/sky/clouds.cjs $S 4096 fair-high fair-low & node scripts/sky/clouds.cjs $S 4096 broken-high & wait   # for good: 45 to 150 s each
cp $S/clouds-*.webp apps/web/public/sky/
```

- `scripts/sky/clouds.glsl` marches a ray through the noise and, from each step, another toward the sun: that second march gives the **dark bellies and lit
  tops** no painted sky has. A thin veil of ice clouds lies above.
- The file holds **light, not colour**: red = light of the sun (square root of a 2.5th), green = light of the sky, blue = what they hide. The hour colours them,
  so one file serves dawn, noon and moon. Columns = azimuth, the sun at three quarters of the width; rows = height^0.6 (more pixels at the horizon, where
  clouds are far and small). The shader turns the picture so that its sun stands under the real one.
- `SKIES`: `cover` 0.45 fair, 0.57 broken, 1.35 closed; `thick` in km; `veil` 0.2 by day, 0.6 in the evening (streaks catch the last light).
- `cloudPair` picks two pictures by the weather and mixes them; no jump at the change (test).

| Fault | Cure |
|---|---|
| cotton balls, all of one size | larger scale of the base noise, erosion only at the edge (`eat`) |
| grey, chalky sky | the film of the game engine washes it: `toneMapped: false` and our own `mwFilm` |
| dark outline round the clouds | where nothing is hidden, still store the light a cloud would have there |
| bands in the gradient | noise of half a step at the end of the shader |
| a whole sky of streaks at noon | `veil` too high: 0.22 |

## 4. Water: sea, lake, river

One material for all, `waterMaterial()`; `syncWater` (before the draw) and `setWaterAir(open)`.

- **Six wind waves** of falling size (`WAVES_GLSL`), driven by the song's clock. They only lean the normal; far away each fades before it is finer than a
  pixel, and its lean becomes *roughness* of the mirror, else the sea shimmers.
- The mirror is computed, not painted: the look is thrown up off the wave and the air **and clouds** are read there. Fresnel: 2 % straight down, all of it at a
  grazing angle. Under it the body: green-blue in the shallows, dark in the deep.
- **The road of the sun** comes by itself from the disc in the mirror of rough water; never draw it.
- River banks: sand, then a wet darker band, stones, grass. A lake needs something to mirror: put it in front of the mountains.

## 5. Mountains

`rangeGeometry(seed, { height, sharp, inner, outer })`: a ring 720 x 84, one mesh, one draw call. Every world has its own range (seed = song + template).

- `rangeHeight`: masses first (where are the alps, where does the eye run on to the sky), then folded noise in six sizes, the fine ridges **only on the crests**.
  Foothills in front, a step of haze between each plan: three plans at least, or it is a wall.
- `settle`: rock falls until no slope is steeper than it holds. Without it: needles and organ pipes.
- `mountainMaterial(paint)`: rock in tilted beds, scree under the walls, woods up to an uneven tree line, meadows, snow **where it can lie** (flat enough,
  high enough, more on the shaded side). Light from `syncAirLight()`; hollows from `aHollow`.
- `RANGES` in the environment view gives each landscape its numbers: height 34 for alps, 14 round a city, 17 and `sharp` 0.55 for dunes; snow line 15 (900 = none).
- The hills just behind the town (`territory-geometry.ts`) are **low and wooded** (height ≤ 0.42 of their radius): the great range stands over them.

## 6. Land, forests, shore, ramparts

- `openGroundMaterial(farmed)`: fields as leaning strips with hedges and rows, they begin 90 m out; grass with worn and dry patches at three sizes (61, 19, 5 m).
  Any flat colour larger than a house is a fault.
- Forests far away: `forestMeshes` draws a tree with six triangles (`tree-cards.ts`), 420 trees a hill, 14 to 28 m tall. After any change of a tree:
  `node scripts/blender/look/look.cjs --cards apps/web/public/textures/tree-cards.webp` **then** `python scripts/blender/look/bleed.py` on the file (needs Pillow).
  A far crown shows the half that faces the viewer: its normal leans to the camera, else a wood in front of the sun glows at its edges.
- Ramparts of the walled plans: `rampart-geometry.ts` (leaning foot, rubble, corbels, merlons, arrow slits, round towers under slates, an arch over each street).
  A face is seen from the side its corners turn counter-clockwise on: if merlons look hollow, the winding is wrong.
- Lamp pools on the road follow the night squared: none on a sunny road.

### An island in the open sea (template `coral-bay`, plan `coast`)

| File | Holds |
|---|---|
| `engine/coast.ts` | `buildCoast(seed, half, scale)`: in 720 directions, the edge of the town, the back of the beach and the shore; bays (wide sand), one harbour, the mountain side; `coastHeight`, `coastRoad`, `breakwater` |
| `engine/beach.ts` | What stands on the shore, all pure in the seed |
| `xr/shapes/coast-geometry.ts` | `buildIsland`: land, dunes, breakwaters, mountain, islets and far islands; `buildSea`: rings that follow the shore, then circles as far as 5 km |
| `xr/shapes/water-material.ts` | `surf`: rollers that rise with the bottom, foam that runs up the sand, clear shallows, all from `aShore` (distance to the shore) |
| `xr/views/shore-view.ts` | One swarm a file; one thing in three on a weak device |

What makes it an island and not a disc: the shore is **never a circle** (longest radius at least 1.4 x the shortest), the beach is wide in the bays and none under the cliffs, the
mountain stands on one side only, other islands sit pale on the horizon, and the sea goes on until the air hides its end. Land falls under the water without a step; the
sand is dark and wet where the waves come. Look at it from the air, from the sand at 1.7 m, along the shore at sunset, and from the sea to the harbour.

## 7. Look

```bash
export WORK=/path/to/scratch/kit; . scripts/blender/tools/env.sh
L="timeout 115 node scripts/blender/look/look.cjs"
$L sky.jpg  --size 1300x730 --time sunset --columns 1 "@sky=0.35:-60,4,70"                         # sky, lake, range alone: cover, azimuth, height, field
$L town.jpg --size 1300x730 --time sunset --columns 1 "@town=living-city:5,2.2,6.5,0,0.6,0:50"     # a whole world from the air
$L walk.jpg --size 1300x730 --time day --columns 1 "@town=living-city:2.0,0.10,4.8,2.0,0.22,0:50"  # at eye height
```

Two or three runs at a time, no more (software drawing). Judge in this order:

1. **Squint**: are there three values, light sky, middle distance, dark foreground? 2. Is the sun where the shadows say it is? 3. Does the far wood pale toward
the sky's colour *on its own side*? 4. Does the water hold the sky above it? 5. Any flat plane, any straight edge, any repeated shape? 6. Any glow with no source?

Views that sell a world: the sun 20 to 40 degrees off the axis at sunset; the town in the lower half, crests at two thirds; a shore or a road leading in; eye height for
size. Never the sun behind the viewer at noon (flat).

## 8. A new template

`fx.material: "polished"`, `fx.environment: "land"` and it has all of this. For a tale, add its share of palette to `TINTED_SKIES` (0.15 to 0.4, more turns the sky into
paint). A new kind of land: a row in `RANGES` and in `engine/landscapes.ts`.

## 9. Tests

`pnpm -C apps/web exec vitest run src/xr/lighting/air.test.ts src/xr/views/weather-view.test.ts src/xr/views/environment-view.test.ts src/xr/shapes/territory-geometry.test.ts
src/xr/shapes/wall-geometry.test.ts` and `python3 -m unittest discover .kiro/skills/world-landscape/tests`.

## 10. Memory (add a line after each work)

- 2026-12-28: the lower half of a Walk picture is ground: real blades round the walker (`shapes/grass.ts`) did more than any pass. They read the green and the height from the ground itself (`lawn-map.ts`),
  take its light and its shadow, and grow from nothing at the end of their ring: a lawn made of two things that agree. Roots at 0.66 of the light, tips at 1.16; darker roots look like black ticks.
- 2026-12-26: the small clouds among the towers (kind `cloud`) are marched too: `clouds.cjs OUT 2048 cumulus` (10 s), drawn by `cloud-card.ts` in the light of `AIR`.
- 2026-12-26: the mountain near the eye (cable car, helicopter): `crown()` in `great-range.ts` draws the wood from above (two sizes of crowns, each its own green, dark between them), stones in three sizes, cracks; `foot` in
  `MountainPaint` ends the wood in clearings on the lawn: without it the edge of the mesh is a line. The heights live in `engine/relief.ts` (`islandGround`): ask it before a camera, a tower or a craft goes near the mountain.
- 2026-12-26: the island. Traps: a mountain painted for the great range (3 km away) turns grey and pale when it stands at 200 m: give it its own `air` and `forest`; models stay at their far
  level while the song is paused if the view returns before `cityView.update`; huts placed by a share of the sand end up on the pavement where the beach is narrow: keep a distance in metres.
- 2026-12-26: whole landscape made again: nine sky photographs replaced by five baked skies of our own (1.8 MB), one air for all, range, water, fields, ramparts. Worst
  traps: the dome of the look tool (500 m) hid the mountains (3,000 now); ring triangles wound downward are invisible; a shader variable named like one of
  another patch (`mwR`) breaks only where both are used. Not seen on a real headset: the dome reads two pictures of 4096 x 1024, measure it there.
