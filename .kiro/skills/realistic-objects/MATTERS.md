# The matters

`k.add/box/tube/...(…, color, matter)`; stored in the vertex attribute `_matter` as a number; drawn by `apps/web/src/xr/shapes/matter-shading.ts` (roughness,
metalness, grain, light) and `matter-glsl.ts` (patterns, rooms, films). The number must be the same in `real_kit.py` `MATTER` and in `matter-shading.ts` `MATTER` (a test holds it).

| No | Matter | Use it for | What the shader adds |
|---|---|---|---|
| 0 | plain | anything without a character: dark insides, plastic | light grain |
| 1 | paint | lacquered metal, render, painted wood | satin, a little dust |
| 2 | glass | true panes (one sees through): vehicles, shelters, balcony guards | transparent, mirrors the sky |
| 3 | steel | brushed or galvanised metal | grain along the length, stretched sky |
| 4 | chrome | bumpers, rings, taps | mirror |
| 5 | rubber | joints, tyres, cables | drinks the light |
| 6 | lamp | bulbs, tubes, lit lenses | shines, more at night |
| 7 | cast | cast iron, bogies, old iron | rust and brake dust in patches |
| 8 | cloth | seats, awnings, ropes, flags | fine weave |
| 9 | wood | sawn or varnished wood | grain along X |
| 10 | stone | stone, plaster, concrete, slates laid one by one | broad weather |
| 11 | leaf | thick leaves, moss, grass blades | matt |
| 12 | screen | small lit displays, signs | steady light |
| 13 | livery | what takes the colour of the line, the car, the instance: **paint it white** | the instance colour |
| 14 | room | a pane with a room behind; set by `window`, `sash`, `casement`; the vertex colour is what the glass mirrors | room, furniture, curtains, lamps at night; needs `_room` |
| 15 | sprig | cards of leaves; set by `twig`, `clump`, `tree` | drawing of a twig cut out; moves in the wind; needs `_room` |
| 16 | bark | trunks and limbs | furrows |
| 17 | brick | walls of brick, 215 x 65 mm | courses, mortar, each brick its tone |
| 18 | batten | slatted wood, upright, 9 cm and a gap of 3 | true shade between the slats |
| 19 | rubble | flat walls of field stones | stones of 15 to 45 cm; **flat walls only** |
| 20 | water | basins, pools | small waves |
| 21 | tile | roofs seen from afar, slate hung walls | courses of 22 cm |
| 22 | board | flush boards, **upright**, 18 cm | each board another tree |
| 23 | advert | the large animated screens | a film; needs `_room` = place on the screen |
| 24 | holo | holograms | scan lines, turns |
| 25 | skin | bare skin of animals, mushrooms, soft bodies | folds and pores |
| 26 | fur | hair, lying from nose to tail | strands |
| 27 | scale | fish, reptiles | wet shine |
| 28 | glow | what gives its own soft light: crystals, jellyfish, embers | light by day, more at night |
| 29 | ashlar | dressed stone in courses of 46 cm; set by `drum` and `dress` | blocks that run round a tower; needs `_room` in metres |
| 30 | leather | seats, rims, trimmed panels | grain of pores and creases, satin that turns with the light |
| 31 | crystal | quartz, gems, ice: solid, not see-through | clouds and veils inside that slide as one walks past, light through the edges |

**A new matter**: add its name and number at the end of both lists, its line in `LOOK` (roughness, metalness, grain), its pattern in `matter-glsl.ts` if it has one
(fade it out with `fwidth` before it is finer than two pixels; measure `fwidth` **before** shifting courses), raise the number in `customProgramCacheKey` (`mw-matter-vN`), add its row here.
