"""Run one reconstruction engine (spec 19, req. 2.1). Stdlib only: each adapter runs in its own interpreter.

python pipeline/engines/run.py ENGINE OUT --view front=CUT.png [--view back=CUT.png …] [--approved]
                               [--decimate 200000] [-- adapter options]

ENGINE: triposr | hunyuan2mv-space. An engine that sends images off the machine refuses to run without `--approved`
(the owner's approval for this character). `--decimate N` writes `raw_<N>.glb` next to `raw.glb` with the bpy
environment (`BPY_PYTHON`, default ~/.venvs/bpy): Hunyuan returns ~1.8 M faces, too heavy for the CPU inspection.
Next steps: `ai/inspect_mesh.py OUT/raw_200000.glb INSPECT --ref FRONT_CUT`, then `ai/qa_views.py`.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from base import ENGINES, check_views, SKILL  # noqa: E402


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    extra = argv[argv.index("--") + 1:] if "--" in argv else []
    argv = argv[:argv.index("--")] if "--" in argv else argv
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("engine", choices=sorted(ENGINES))
    ap.add_argument("out")
    ap.add_argument("--view", action="append", default=[], help="VIEW=CUT.png")
    ap.add_argument("--approved", action="store_true", help="owner approved sending these images to the service")
    ap.add_argument("--decimate", type=int, default=0, help="also write raw_<N>.glb with about N faces")
    a = ap.parse_args(argv)
    spec = ENGINES[a.engine]
    try:
        views = dict(v.split("=", 1) for v in a.view)
    except ValueError:
        ap.error("--view takes VIEW=PATH")
    problems = check_views(spec, views)
    if problems:
        ap.error("; ".join(problems))
    if spec.sends_images and not a.approved:
        ap.error(f"{spec.name} sends the images to a third-party service: get the owner's approval, then --approved")
    py = spec.python()
    if not os.path.isfile(py):
        ap.error(f"{spec.name}: interpreter not found: {py} (set {spec.python_env})")
    cmd = [py, str(spec.script_path()), a.out] + [f"--view={k}={v}" for k, v in views.items()] + extra
    subprocess.run(cmd, check=True)
    raw = Path(a.out) / "raw.glb"
    if a.decimate:
        bpy_py = os.environ.get("BPY_PYTHON", os.path.expanduser("~/.venvs/bpy/bin/python"))
        subprocess.run([bpy_py, str(SKILL / "pipeline/engines/decimate.py"), str(raw),
                        str(raw.with_name(f"raw_{a.decimate}.glb")), str(a.decimate)], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
