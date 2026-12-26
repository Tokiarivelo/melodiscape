# I51 — Realistic objects

**Asked by the owner (2026-12-25)**: every 3D object as realistic as possible, triangles do not count, reviewed one by one; houses, buildings and trees in the
manner of architects' pictures.

**What changed**: a second generation of models at true size, made by kits in headless Blender (`scripts/blender/*_kit.py`), each surface with its matter, drawn by one shader
(`matter-shading.ts`, `matter-glsl.ts`), three or four levels of detail (`lod-twins.ts`), files packed with meshopt (about a fifth). How to do it, what failed, photo credits:
skill `realistic-objects` (`.kiro/skills/realistic-objects/`), which every agent loads by itself.

| Task | Objects | Verdict |
|---|---|---|
| 2.69 | metro (2), cable cabin, viaduct, stations, pylons | done; turned parts to build again |
| 2.70 | 17 contemporary buildings and villas | done |
| 2.71 | 25 classic city buildings | done |
| 2.72 | 10 trees, bush, woods, mountains, grounds | done; mountains a little sharp |
| 2.73 | 18 street objects, 6 adverts, 4 cars | done |
| 2.74 | 7 village buildings | done |
| 2.75 | manor, castle, wizard's tower, mushroom house, Statue of Liberty | done |
| 2.77 | 7 props of the haunted town | done |
| next | fantasy props, zoo, funfair, tour craft, bicycle, aeroplane, sea life, cloud | older models |

**Limits**: looked at with a software renderer only: no graphics card, no phone, no headset. The heavier worlds have not been measured on a Quest 3 (`xr-verify`).
