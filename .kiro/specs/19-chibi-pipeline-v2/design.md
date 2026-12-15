# Design — 19 chibi pipeline v2

## Layout (inside the existing skill, no new top-level tree)

```text
.kiro/skills/chibi-figure/
  ai/                      existing scripts (cutout, inspect, correct, board, score…), kept working
  ai/qa_views.py           8 standard views + every reference view at its fitted camera → qa.json, sheet (req. 4.1–4.2)
  pipeline/
    identity.schema.json   JSON Schema of character_identity.json (req. 1)
    identity.py            load + validate (jsonschema), CLI
    regress.py             compare two qa.json, flag regressions, append history.jsonl (req. 4.3–4.4)
    engines/               one adapter per engine (req. 2): base.py (registry, view check), run.py (stdlib
                           orchestrator, approval gate), prep.py (views at one scale), decimate.py, triposr.py,
                           hunyuan_space.py; each adapter runs in its own venv and writes views/, raw.glb, engine.json
    generate.py            one command: engine → decimate → orient → shape QA → paint → final QA → regression
    modules/               Blender modules: paint_views.py (colour from the photos, phase G3); correction modules
                           with region masks (req. 3), phase G4
  METHOD.md                step-by-step method guide (setup, commands, checks, numbers, what failed)
  tests/                   unittest, run with ~/.venvs/bpy/bin/python -m unittest
  references/<gen>/character_identity.json
```

## Flow

identity → reference cut-outs (`ai/cutout.py`) → engine adapter (cloud or local) → `ai/inspect_mesh.py` (orient) →
`ai/qa_views.py` (shape, fits each reference camera) → `paint_views.py` (colour at those cameras, TripoSR prior for
unseen surfaces) → modules → `ai/qa_views.py` → `pipeline/regress.py` against the previous run → owner verdict per
part → lock. `pipeline/generate.py` chains the steps up to the regression.

## Engines (decision 009)

| Engine | Multi-view | Licence | Where it runs |
|---|---|---|---|
| TripoSR | no | MIT | local CPU (baseline) |
| Hunyuan3D-2mv | yes (front, left, back, right) | Tencent Hunyuan 3D 2.0 Community (excludes EU, UK, South Korea) | GPU ≥ 6 GB for shape; not this laptop (2 GB GPU, 6 GB free disk); official HF Space (ZeroGPU), shape only |
| TRELLIS image-large | yes (`run_multi_image`) | MIT | CUDA GPU (16 GB+) |
| Tripo multiview API | yes (2–4 views, front required) | commercial service | cloud, owner's key |

## QA

`qa.json`: `{mesh, front_az, views: {name: {az, el, iou, mean_dE, missing_pct, extra_pct, bands}}}`. A regression is
an IoU drop > 0.01 or a ΔE rise > 2 on any view, or a band width change > 3 points. Tolerances are first guesses, to
be calibrated on the bench (req. 4.3).
