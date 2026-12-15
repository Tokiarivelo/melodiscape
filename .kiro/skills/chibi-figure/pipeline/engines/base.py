"""Engine registry and the contract every adapter follows (stdlib only)."""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

VIEWS = ("front", "left", "back", "right")
SKILL = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class EngineSpec:
    name: str
    views: tuple[str, ...]          # views the engine accepts
    required: tuple[str, ...]       # views it cannot run without
    python_env: str                 # environment variable naming its interpreter
    python_default: str             # interpreter used when the variable is unset
    script: str                     # adapter script, relative to the skill folder
    sends_images: bool              # True: images leave the machine (owner approval first)
    licence: str
    notes: str = ""
    defaults: dict = field(default_factory=dict)

    def python(self) -> str:
        return os.environ.get(self.python_env, os.path.expanduser(self.python_default))

    def script_path(self) -> Path:
        return SKILL / self.script


ENGINES = {
    "triposr": EngineSpec(
        name="triposr", views=("front",), required=("front",), python_env="TSR_PYTHON",
        python_default="~/.venvs/tsr/bin/python", script="pipeline/engines/triposr.py", sends_images=False,
        licence="MIT", notes="Single view, 256³ grid, runs on CPU. Baseline.",
        defaults={"res": 256},
    ),
    "hunyuan2mv-space": EngineSpec(
        name="hunyuan2mv-space", views=VIEWS, required=("front",), python_env="HF_PYTHON",
        python_default="~/.venvs/hf/bin/python", script="pipeline/engines/hunyuan_space.py", sends_images=True,
        licence="Tencent Hunyuan 3D 2.0 Community (excludes EU, UK, South Korea)",
        notes="Official tencent/Hunyuan3D-2mv Space on free ZeroGPU, anonymous quota. Shape only: its textured "
              "endpoint failed on 2026-12-15 ('Unknown format for load: ply').",
        defaults={"steps": 5, "octree": 384, "seed": 1234},
    ),
}


def check_views(spec: EngineSpec, views: dict[str, str]) -> list[str]:
    """Problems with a view set for this engine (empty = fine)."""
    out = [f"view '{v}' unknown (known: {', '.join(VIEWS)})" for v in views if v not in VIEWS]
    out += [f"{spec.name} does not take the '{v}' view" for v in views if v in VIEWS and v not in spec.views]
    out += [f"{spec.name} needs the '{v}' view" for v in spec.required if v not in views]
    out += [f"view '{v}': file not found: {p}" for v, p in views.items() if not Path(p).is_file()]
    return out


def write_meta(out: Path, meta: dict) -> Path:
    path = Path(out) / "engine.json"
    path.write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return path


def read_meta(out: Path) -> dict:
    return json.loads((Path(out) / "engine.json").read_text(encoding="utf-8"))
