# Requirements — 18 music forge

A song makes one 3D object in front of the listener: a living figure is **sculpted** out of a block, a building is
**built** element by element (walls, rooms, furniture), a machine is **assembled** part by part. Full plan and
rationale: `docs/improvements/i47-music-forge.md`.

## 1. Making driven by the music

1.1 The making is split into stages (sculpt: Block, Rough, Refine, Detail, Paint, Light, Reveal); each stage takes a
span of the song from its sections, at least 6 % of the song and 4 s.
1.2 Every visible step starts on a musical event: kick and bass onsets for big steps, drum hits for small steps, melody
notes for detail; beats when a stage has no onset, a regular grid when the song has no beat.
1.3 A step lands on its onset with a short ease (60–180 ms); quiet passages slow the work, dense ones speed it up.
1.4 The object is finished at the end of the song, whatever its length.
1.5 `forgeStateAt(timeline, t)` is pure: seek, pause and scrub show the exact state at `t`; same song, object and seed
give the same making on every device.

## 2. Sculpt family

2.1 A raw block drops on a pedestal on the first downbeat of the Block stage.
2.2 Rough: the silhouette appears from big cuts; Refine and Detail: the final surface appears region by region.
2.3 Matter is removed, never morphed: the block's flat faces stay where they are not yet cut.
2.4 Chips fly from the region cut by each step and a chisel hits it on the onset.
2.5 At the end of Detail the carved surface matches the authored model (within one voxel).
2.6 Two render paths with the same look: ray-marched field (tier `high`), meshed field in a worker (tier `low`).

## 3. Page

3.1 `/forge` plays a song and an object with the player's transport; a stage bar shows the stages, a click seeks to a
stage start, scrubbing replays the making.
3.2 Text in en, fr and mg; responsive down to a 360 px phone.

## 4. Content and rights

4.1 Only original characters and objects ship. No third-party character, name, logo or emblem (Marvel / Avengers and
others) in models, data, prompts or docs. Reference images are a style reference only.
4.2 Generated assets (`apps/web/public/forge/**`) are produced by scripts and never edited by hand.

## 5. Performance

5.1 Tier `high`: 60 fps on desktop with the forge stage; tier `low`: meshing ≤ 8 ms per remesh in a worker, at most 10
remeshes a second; 72 fps target in XR (`xr-verify`).
