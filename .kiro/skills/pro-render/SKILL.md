---
name: pro-render
description: Professional rendering for every picture of the project (worlds, objects, chibis, films, thumbnails) - light set like a photographer's, one linear pipeline and one film curve, true matters, shadows and contact, distance, framing, and a fixed way to judge a render and find the one fault that makes it look false. Holds the settings of each renderer used here (three.js in the app, headless Blender Cycles, ffmpeg), the commands, a table "what I see / why / cure", quality levels by machine, and the final checks before a picture is shown to anyone. Use whenever a render looks flat, plastic, washed out, burnt, too dark, noisy, grey or false, when a still, a film, a turntable or a thumbnail is made, or when "realistic", "professional", "cinematic" or "beautiful" rendering is asked for. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Rendering like a professional

The owner's order: **"a skill for the cinematic visuals and a skill for the professional rendering ... the right textures and the right light"**. The landscape
is `world-landscape`, the objects `realistic-objects`, a chibi's studio and camera `chibi-cinema`. This page is what they all share: **how light becomes a picture**.

## 1. Seven rules, in the order they pay

1. **Shape before surface.** A false outline is never saved by a texture. Look once in plain grey clay.
2. **One sun, one sky.** Two lights explain almost every outdoor picture: a warm hard sun, a cool soft sky. Sun : sky on the lit side about 4 : 1 at noon, 5 : 1 in the evening.
   No light without a source the viewer can believe.
3. **Linear light in, one film curve out.** Colours are light until the last line of the last shader. Exactly one curve is applied, once.
4. **Contact.** Whatever stands on something darkens it: traced hollows in the model, a shadow on the ground. Nothing looks more false than an object that floats.
5. **Nothing is one colour.** Every surface larger than a hand varies at three sizes (a tone across the piece, stains, grain) by 10 to 30 %.
6. **Nothing is perfect.** An edge catches light (bevel 2 to 5 mm), rows are not level, no two neighbours are twins.
7. **Distance is air.** Far things lose contrast first, then colour, and take the colour of the sky *behind them*.

## 2. The pipeline of the app

| Step | Where | Setting |
|---|---|---|
| Vertex colour, texture | sRGB file, linear in the shader | `SRGBColorSpace` on colour maps only, never on data |
| Sun lamp | `lightOfTheHour`, `apps/web/src/xr/systems/world-systems.ts` | power 4.2 noon, 3.8 evening, 0.6 moon |
| Sky lamp (hemisphere) | same | 1.35 / 1.05 / 0.45, ground colour under it |
| Mirror of the sky for metal and glass | `skyPanorama(time)` | `environmentIntensity` 0.6 |
| Shadows | `apps/web/src/xr/lighting/sun-shadow.ts` | one map, follows the sun **and the viewer** (55 m round a walker), never lower than 9 degrees; on the ground they multiply by `GROUND_SHADE` |
| Air on every object | `apps/web/src/xr/lighting/air-fog.ts` | colour of the sky behind the thing, a layer on the ground; `CLEAR_AIR_M`, `LAYER` by hour |
| Lens (`high`, open sky) | `apps/web/src/xr/post/lens.ts` | contact, shafts, `GRADES` by hour, corners −16 % |
| Matters | `apps/web/src/xr/shapes/matter-shading.ts` | roughness, metal, grain, pattern by surface |
| Film of lit objects | the renderer | AgX, exposure of the quality tier |
| Film of sky, water, mountains, land | `mwFilm` in `apps/web/src/xr/lighting/air.ts` | straight up to 0.72, then a soft shoulder; `toneMapped: false` |

AgX is kind to lamps and faces but turns a blue sky grey: that is why the landscape has its own curve. **Never both on one surface.**

## 3. Numbers of real matters

Albedo (linear, by eye from photographs; nothing under 0.02 nor over 0.85): fresh snow 0.8, white paint 0.7, concrete 0.3 to 0.4, dry sand 0.35, brick 0.2, grass 0.08 to 0.15, wet
earth 0.06, asphalt 0.05 to 0.1, coal 0.03. Roughness: mirror 0.02, window 0.05, car paint 0.25, vinyl 0.6, varnished wood 0.35, skin 0.45, plaster 0.9, cloth 0.95. Metal is 0 or 1, never
between (one exception: a figure in a white studio, 0.55, `chibi-figure`). Wet = a third darker **and** smooth.

## 4. What I see, why, cure

| What I see | Why | Cure |
|---|---|---|
| plastic toy | one colour, one roughness, sharp edges | grain at three sizes, bevels, roughness that varies by 0.1 to 0.2 |
| washed out, chalky | curve applied twice, or fill light too strong | one curve; halve the fill |
| flat, no depth | light from behind the camera, no hollows | sun 40 to 70 degrees off the view; traced hollows |
| burnt white | albedo above 0.85, or lamp too strong | cap the albedo first, then the lamp |
| black holes | metal with nothing to mirror, no sky lamp | give it a panorama; never pure black |
| shimmer when moving | pattern finer than a pixel | fade it to its **mean** by `fwidth`, never cut it |
| dark or pale outline round leaves | transparent pixels hold another colour | `scripts/blender/look/bleed.py` |
| leaves glow in front of the sun | flat card lit from behind | normals of a round crown, leaning to the viewer |
| garish houses | an effect paints the whole surface | mix coloured *light* (a quarter), never replace the matter |
| object floats | no contact shadow, base above the ground | base at 0, hollow round the foot |
| "it looks like a model" | wrong size of the pattern | 1 brick = 215 x 65 mm: check metres per unit |
| all of it is nice and it still looks false | everything equally sharp and clean | choose the subject; let the rest lose contrast |

## 5. Looking (never deliver unseen)

```bash
export WORK=/path/to/scratch/kit; . scripts/blender/tools/env.sh
timeout 115 node scripts/blender/look/look.cjs OUT.jpg --size 1300x730 --time sunset --columns 1 "@town=living-city:5,2.2,6.5,0,0.6,0:50"
timeout 115 node scripts/blender/look/look.cjs OUT.jpg --columns 3 NAME:front34 NAME:rear34 NAME:low      # an object with the app's own matters
```

1. **Three hours** (day, sunset, night) and **three distances** (hand, street, air).
2. Beside a photograph of the same thing. Name the largest difference in one sentence. Cure that one. Again. Two rounds at least; stop when the difference is taste.
3. In grey: does it read by values alone? At 200 pixels wide: is the subject clear?
4. Then in the real app (`xr-verify`), since software drawing says nothing about speed.

## 6. Offline stills and films (Blender, Cycles, on the processor)

`~/.venvs/bpy/bin/python`, no window. Samples 32 to look, 128 to 256 to deliver, denoiser on (OpenImageDenoise), 1 % light clamp against fireflies, `film_transparent` when the picture is
composed after. Lamps are **large** (softness = size / distance): key 45 degrees to the side and above, fill at a quarter, rim behind. Lens 50 to 85 mm for an object, 24 to 35 for a
place, eye height 1.6 m. Films: `chibi-cinema` (`look/film.cjs`), 24 pictures a second, `ffmpeg -crf 16 -pix_fmt yuv420p`; motion blur by drawing four times and averaging.

## 7. Levels by machine

Beauty is measured on `high`, but each world must hold on the headset: `apps/web/src/xr/quality-tier.ts`. What goes first when it is slow: shadows, then the fine model (levels of
detail), then the number of far trees. What never goes: sky, haze, light of the hour: they cost almost nothing and make most of the picture.

## 8. Before showing a picture

- [ ] seen at full size, corners too  - [ ] sun, shadows and mirror agree  - [ ] nothing floats, nothing sinks  - [ ] no twin next to a twin  - [ ] no real brand, no person's photograph
- [ ] horizon level  - [ ] one subject  - [ ] what is not done is said with the picture

## 9. Memory (add a line after each work)

- Words to ask for a precise change (contact shadow, height fog, rim light, grade…), what the app has of each and a ready prompt: `docs/game-dev-terms.md`.
- 2026-12-30: a first view that was judged good by numbers had a mast in it: whatever chooses a place must know every thin thing that stands near, and the first picture is still looked at by eye, at the start and near the end of the song.
- 2026-12-29: `discard` (or `alphaTest`) in the program of a wall doubles the time of a town: the card can no longer skip hidden pixels. Holes go in a material of their own (`splitCuts`), outline first (`depth-first.ts`).
- 2026-12-29: find what costs by taking it away: hide a kind of thing, replace a shader by a flat colour, divide the pixels by four. Three guesses out of four were wrong before measuring.
- 2026-12-29: the same material on meshes that differ (with and without instance colours) makes three.js look for its program at each picture: 25 ms of processor.
- 2026-12-29: look at every view (from above, on foot, aboard) and at a page whose textures have not come yet: a plain was white for whoever had a slow network.
- 2026-12-28: each term of the look is a switch (`lighting/look.ts`): `look-shots.mjs --each=contact,shadow` draws the same instant without each one and shows which is guilty. Do it before guessing.
- 2026-12-28: a white thing in a shadow looks lit beside black asphalt. Read the pixels before curing it (half an hour lost on a shadow that was right).
- 2026-12-28: a shadow is not a grey veil: multiply by the light that is left (blue at noon, violet in the evening), and keep half of that blue.
- 2026-12-28: 4 samples a pixel cost more on a small card than all the other terms together (+17 to +31 ms against 6): only where the machine has the time.
- 2026-12-26: the palette's violet "sun" (0xc9b8ff) lit every real world: greys looked dirty for months. Look at the lamps before blaming the textures.
- 2026-12-26: judge a wall's colour in the town at sunset too: a brick that is right at noon turned orange in the evening light (haunted town).
- 2026-12-26: windows lit at night looked white: AgX bleaches a pale orange that is bright. Give the lamp a deeper colour (1, .45, .13) and less power, `mwRoom` in `matter-glsl.ts`.
- 2026-12-26: unlit grounds ignored the hour (green lawns at midnight): `GROUND_LIGHT` multiplies them now.
