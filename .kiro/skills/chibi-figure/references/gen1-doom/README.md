# Generation 1 reference — hooded armoured villain chibi (Doom)

Reference output of the `chibi-figure` skill, kept so later generations can reuse the build, the renders and the
models. See `../../SKILL.md` § 7 for the generation log (what was tried, what failed, what fixed it).

**Licence:** this folder is **not** covered by the repository's MIT licence. The character is the property of its
rights holders; this is non-commercial fan art kept only as a modelling reference. Do not ship it in the app, sell it
or reuse the character design. The generic tools in `../../` (`chibi_kit.py`, `template_chibi.py`, `compare.py`)
remain MIT.

## Contents

| Path | What |
|---|---|
| `build.py` | Final (V3) character script: run with the bpy venv, see SKILL.md § 1 |
| `model/chibi.glb` | V3 model, 667 k faces, materials as named glTF materials |
| `model/chibi.blend` | V3 Blender scene (studio, lights, cameras) |
| `model/chibi.stl.zip` | V3 printable STL (unzip, 67 MB) |
| `renders/` | V3 Cycles renders: front, fl, face, legs, back, bl, br + `comparison.png` against the references |
| `history/v1`, `history/v2` | Renders, comparison sheet and build script of passes 1 and 2 |
| `history/build_v*.py` | Intermediate build scripts, in order |
| `scripts/` | Helpers used during the generation: crop/compare, debug dump, decimation for the web, part rewrites |
| `showcase/` | Static showcase page: three.js viewer of a decimated model (`chibi.json`, embedded glTF), render gallery |

## Rebuild

```bash
~/.venvs/bpy/bin/python build.py --out out --views front,fl,face,legs,back,bl,br --samples 128 --res 1000 --export
```

The scripts in `scripts/` and `history/` still carry the scratch paths of the original session; adjust them before use.
