"""Gathers what lives in the cabins (dials, horizons, who sits where) for the app: `OUT/NAME.life.json` of the builds -> `apps/web/src/engine/cabin-life.json`.

    $PY scripts/blender/tools/life.py [OUT]          default $WORK/out; a model that was not built again keeps its lines"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[3] / "apps/web/src/engine/cabin-life.json"
out = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("WORK", "/tmp/mw-models") + "/out")
all_ = json.loads(HERE.read_text()) if HERE.exists() else {}
for p in sorted(out.glob("*.life.json")):
    all_[p.name.removesuffix(".life.json")] = json.loads(p.read_text())
line = lambda v: json.dumps(v, separators=(",", ":"))
rows = []
for name in sorted(all_):
    parts = [f'    "{k}": ' + (line(v) if k in ("mid", "neck") or not v else "[\n" + ",\n".join("      " + line(r) for r in v) + "\n    ]") for k, v in all_[name].items()]
    rows.append(f'  "{name}": {{\n' + ",\n".join(parts) + "\n  }")
HERE.write_text("{\n" + ",\n".join(rows) + "\n}\n")
print(f"{len(all_)} models, {sum(len(v.get('dials', [])) for v in all_.values())} dials, {sum(len(v.get('seats', [])) for v in all_.values())} seats")
