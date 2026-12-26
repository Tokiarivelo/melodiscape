---
id: gen4-doom-ai
name: The hooded villain by an image-to-3D engine
date: 2026-12-12
kind: licensed, fan art
input: one product render on a dark set
module: cast/gen1.py
moves: none
outline: 0.944
triposr: 0.952/-
colour: 25.8
start_from_it_when: the picture has a dark background, captions or a logo, or an engine must be compared
---

## Asked
The same villain as gen1 through TripoSR, to compare; later the bench against Hunyuan3D-2mv.

## Do it again
`references/gen4-doom-ai/run.sh`; engines and colouring: `METHOD.md`, `pipeline/generate.py`.

## What worked
- Silhouette, pose and pedestal in minutes.
- Colour of unseen surfaces from TripoSR's mesh after matching its colour distribution.

## What failed, and what fixed it
- The background remover lost the shaded cape: keep its cut OR distance from the background colour.
- Captions over the figure: paint them out first.
- Cloth ironing left 3 open edges: clean at the end.
- Colour spread over the mesh carried steel grey onto the cape: use a prior, not diffusion.

## Numbers to reuse
- Cloth window for a dull green: hue 136, tolerance 18, chroma 15.

## Left
- Dents on the hidden back, soft rivets. This path plateaus: the modeller replaced it.
