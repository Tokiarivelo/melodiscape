"""TripoSR adapter (baseline, MIT, local). Runs in the TripoSR environment (`TSR_PYTHON`, default ~/.venvs/tsr).

python triposr.py OUT --view front=CUT.png [--res 256] [--device auto]

TripoSR frames the figure itself (`ai/run_tripo.py`), so the front cut-out is passed as it is; `views/front.png` is
a copy of what was given. Writes `raw.glb` and `engine.json` (the contract in `pipeline/engines/__init__.py`).
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--view", action="append", default=[], help="front=CUT.png (only the front is used)")
    ap.add_argument("--res", type=int, default=256)
    ap.add_argument("--device", default="auto")
    a = ap.parse_args()
    views = dict(v.split("=", 1) for v in a.view)
    if set(views) != {"front"}:
        sys.exit("triposr takes exactly one view: front=CUT.png")
    out = Path(a.out)
    (out / "views").mkdir(parents=True, exist_ok=True)
    shutil.copy(views["front"], out / "views/front.png")
    gen = out / "tripo"
    t0 = time.time()
    subprocess.run([sys.executable, str(SKILL / "ai/run_tripo.py"), views["front"], str(gen), "--res", str(a.res),
                    "--device", a.device], check=True)
    shutil.copy(gen / "raw.glb", out / "raw.glb")
    meta = {"engine": "triposr", "model": "stabilityai/TripoSR", "views": {"front": os.path.abspath(views["front"])},
            "params": {"res": a.res, "device": a.device}, "seconds": round(time.time() - t0, 1)}
    (out / "engine.json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
