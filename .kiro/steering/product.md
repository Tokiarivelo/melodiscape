---
inclusion: always
---

# Product: Melodiscape

Melodiscape turns a song into a living 3D world. It runs in the browser and in Meta Quest (WebXR). The world is built
from the music's notes, chords, rhythm, lyrics and mood, following a **template** that anyone can publish in a
community store.

The full design document is `PROJECT.md` (French). This file is the English summary that guides every task.

## Target experience

1. Upload an audio file (MP3, WAV, FLAC; 25 MB; the first 5 minutes are analysed, a longer song plays whole with generic notes after that).
2. The backend analyses it: notes, chords, tempo, key, energy, sections, lyrics.
3. An LLM (Meta Muse Spark) reads a text summary of the analysis and proposes a world template.
4. The user picks that template, a store template, or the default Living City.
5. During playback, notes slide along a glowing musical staff, drop onto the terrain and build the world.
6. The user explores with the mouse, or in VR on a Meta Quest.

## Default look: the Living City (owner, 2026-12-29)

- The demo, and every song without a chosen world, open in the **Living City** (`living-city`, the same file as in the store). The old plate world (`neon-nocturne`,
  `assets/reference-image-original.png`) is no longer offered: it only serves the tests, and copies that people saved from it still open.
- **One sees a beautiful town at the first second**: the centre stands before the first note with all its streets, the music builds the districts round it.
- The walk begins at the best place of that very city (`engine/viewpoint.ts`): a pavement, the towers at the end of an open street, never under the metro.
- It is evening and the sky is clear; the weather of the music comes after some seconds. A choice made in the View panel goes first.
- Colours of the staff and its notes: primary `#b04cff`, accent `#ff4fd8`, secondary `#22d3ee`, staff `#e8f7ff`.

## MVP scope (Kiroween 2026, deadline 2026-12-04 14:00 PT)

In scope: audio upload and analysis (Python), lyrics via Muse Voice Transcribe, AI World Director (Muse Spark → template
JSON), deterministic world engine, default template, template store, VR mode (tabletop diorama), OVHcloud deployment.

Out of scope: live microphone input, video export, full-scale VR walking, self-hosted LLM, GPU inference.

## Product rules

- The world is always reproducible: same audio + same template + same seed = same world.
- Seeking anywhere in the song shows exactly the world at that time.
- A missing API key or a failing model must never break the demo: fall back to the deterministic mock and the default template.
- All user-facing text, README and demo materials are in **English** (hackathon rule).
- Demo audio must be royalty-free or self-composed.
- Forge objects (spec 18) are original: no third-party character, name, logo or emblem; reference images are a style
  reference only.
