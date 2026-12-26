# 010. Chibi cinema mode and films: our own camera and free, scriptable tools
**Date:** 2026-12-26 · **Status:** Accepted
## Context
The owner wants chibi renders with the light, detail and camera of the videos seen online, and sent the usual list of tools for them: Blender, an assistant,
a video generator, DaVinci Resolve. Everything must be free, reproducible by any agent without a screen, and must not send the figures to a third party.
## Decision
- **Light and grade in the viewer** (`apps/web/src/xr/chibi-cinema*.ts`, Three.js, no new dependency): the page, the arena and the films show the same picture.
- **Fine detail baked** from the full model by our own Python (`motion/detail.py`), as differences of normals and colours in a separate file, read only when the mode is on.
- **Camera in code** (`chibi-camera.ts`), driven by the marks the moves already carry, not by a video generator: it redraws faces, costs a subscription and receives the figures. Open
  generators (Wan 2.2, LTX) need a large graphics card; they stay possible for a background, never for the figure.
- **Films** picture by picture with Chromium and ffmpeg (`look/film.cjs`). DaVinci Resolve stays a good choice for a person who edits by hand: its Python scripting is in the paid Studio since 21.1
  (Puget Systems, 2026-09-10), so an agent cannot rely on it. Kdenlive or Blender's own editor are the open choices.
- No clip, frame or named technique of an existing game or animated film is copied: principles only, sources in the skill.
## Consequences
The mode is on by itself on a large screen with a mouse, off on a phone, and gives way when frames are late (`chibi-quality.ts`). Detail files add 7 to 9 MB a figure to the repository. A change of a figure's meshes
means baking again, for which the full model must be rebuilt (8 to 13 minutes). Films have no sound yet. Tested with software rendering only.
