# Generation 14: Sakamanga, the elf in the cat onesie

**Not MIT.** The design (blue hair in two long tails, elf ears, cat onesie, paw boots) comes from an advertisement picture the owner sent (spec 19, task 2.63). The picture belongs to its maker: it is not in this repository, nor any
cut-out of it. The model, the moves and the powers were made here. Personal use and showing; ask before shipping it.

| Path | What |
|---|---|
| `morpho/model/sakamanga.glb`, `front.jpg` | the model, light file, and its front view |
| `morpho/comparison.jpg` | model (above) and TripoSR (below) at 0, 45, 90, 180 degrees; the drawing's column was cut away |
| `src/imagined/` | face, quarter, side, back of the model |
| `triposr/full.glb` | TripoSR's mesh, without its colours |
| `animated/` | `sakamanga.glb` (twelve moves), `moves.jpg`, `wear.glb` (hair, onesie top, onesie legs, paws for the wardrobe) |
| `src/photos/` | six free photographs of cats (CC BY 2.0, `CREDITS.md`), for the cats of the moon |
| `brief.json` | angle, pose, gaze |

| Against the picture, arms open as drawn, no base | Outline | Colour distance |
|---|---|---|
| Model | **0.902** | **16.5** |
| TripoSR | 0.861 | 17.9 |

Rebuild, from `ai/`: `$PY -m morpho.parallel gen14 OUT.blend --split "head,eye,lash,crease,brow,mouth,hair,hat!hair_tail|hair_tail|" --shots front,quarter,side,back`, `morpho.export`.
From `chibi-animate/`: `motion.lighten full.glb light.glb --ratio 0.022 --least 5000 --keep head=0.10,top_cloth=0.09,eye_l=0.3,eye_r=0.3`, `motion.check sakamanga`, `motion.build sakamanga`, `motion.wear sakamanga`.
Moves, "the moon of the cats": a crescent sets her down, on a runaway ball of wool, she falls and lands on her feet, out of a box; paw, paw and a curtain of hair; the paw of the moon; the runaway wool; the night of nine cats; the paw that calls luck.
The cats (task 2.66) are bodies with 41 joints, drawn as in Japanese animation: `motion/feline.py`; she runs on four paws with `motion/prowl.py`.
Guessed: profile and back. Different on purpose: her arms hang in the still pose, the picture has them straight out.
