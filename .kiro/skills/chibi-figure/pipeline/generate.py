"""Pipeline v2 in one command (spec 19): engine → decimate → orient → shape QA → paint → final QA → regression.

python pipeline/generate.py OUT --engine hunyuan2mv-space --approved \\
    --ref front_hi=CUT.png@-20 --ref rear=CUT.png@180 [--ref ID=CUT.png@REL_AZ …] \\
    --engine-view front=front_hi --engine-view back=rear [--scale-by top-width] \\
    --paint front_hi,rear [--prior PRIOR.ply@FRONT_AZ] --name doom [--head-share 0.42] \\
    [--baseline OLD/qa.json] [--only engine,inspect,qa_shape,paint,qa_paint] [--force] [--dry-run]

- `--ref ID=CUT@REL_AZ[@TOP]`: every reference view with its guessed azimuth relative to the figure's front (QA fits
  the exact camera). TOP marks a partial view (a sheet's head panel cut at the chest: the share of the figure height
  it starts from, e.g. 0.55): it is not scored by the QA (its frame cut is not a silhouette) but is painted, registered
  from its own azimuth at elevation 0.
- `--engine-raw MESH`: reuse a generator output already on disk (no engine call, nothing sent anywhere).
- `--engine-view VIEW=ID`: which references the engine receives, as front / left / back / right (orthogonal views
  only: a 3/4 render is not a profile).
- `--paint ID,…`: the references projected as colour (the sharpest ones; `paint_views.py`), at the cameras the shape
  QA fitted. `--prior`: a coloured full-turn mesh of the same figure (TripoSR's `oriented.ply`@its front azimuth)
  that names the parts no photo sees.
- The figure's front azimuth comes from the inspection: `ref_azimuth_deg` (camera of the first engine view's
  reference) minus that reference's relative azimuth.
- Every step writes its own folder under OUT and is skipped when its output exists (`--force` reruns it); `run.json`
  keeps the commands, timings and the main numbers. Stdlib only; each step runs in its own interpreter
  (`BPY_PYTHON`, default ~/.venvs/bpy; engines: see `pipeline/engines/run.py`).
"""

import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
STEPS = ("engine", "inspect", "qa_shape", "paint", "qa_paint")


def _is_number(text):
    try:
        float(text)
        return True
    except ValueError:
        return False


def parse_ref(text):
    """`ID=CUT@REL_AZ[@TOP]` → (id, path, rel_az, top); top 0 = a whole-figure view."""
    ident, rest = text.split("=", 1)
    parts = rest.rsplit("@", 2)
    if len(parts) == 3 and _is_number(parts[1]) and _is_number(parts[2]):
        return ident, parts[0], float(parts[1]), float(parts[2])
    path, az = rest.rsplit("@", 1)
    return ident, path, float(az), 0.0


def bpy_python():
    return os.environ.get("BPY_PYTHON", os.path.expanduser("~/.venvs/bpy/bin/python"))


def front_az_from(report, rel_az):
    """Figure front azimuth from the inspection's fitted reference camera and that reference's relative azimuth."""
    return round(float(report["ref_azimuth_deg"]) - rel_az, 1)


def paint_views_from(qa, refs, ids):
    """`ID=CUT@REL_AZ@EL[@TOP]` for paint_views.py: the cameras the shape QA fitted (qa.json); a partial view
    (TOP > 0) keeps its own azimuth at elevation 0 (registration searches around it)."""
    out = []
    for ident in ids:
        path, az, top = refs[ident][0], refs[ident][1], refs[ident][2] if len(refs[ident]) > 2 else 0.0
        if top > 0:
            out.append(f"{ident}={path}@{az:g}@0@{top:g}")
            continue
        v = qa["views"].get("ref_" + ident)
        if v is None:
            raise KeyError(f"reference '{ident}' is not in the shape QA (add it with --ref)")
        out.append(f"{ident}={refs[ident][0]}@{v['az']:g}@{v['el']:g}")
    return out


def plan(a, refs, front_az=None, qa=None):
    """Commands of every step, as lists (front_az / qa: known once inspect / qa_shape ran)."""
    out = Path(a.out)
    py = bpy_python()
    ev = dict(x.split("=", 1) for x in a.engine_view)
    first = next(iter(ev.values()))
    raw = out / "engine" / f"raw_{a.decimate}.glb"
    ref_args = [f"--ref={i}={r[0]}@{r[1]:g}" for i, r in refs.items() if not (len(r) > 2 and r[2] > 0)]
    # an existing output is copied as it is (re-exporting it could drop a generator's vertex colours)
    engine = ([sys.executable, "-c", "import os, shutil, sys; os.makedirs(os.path.dirname(sys.argv[2]), exist_ok=True); "
               "shutil.copyfile(sys.argv[1], sys.argv[2])", a.engine_raw, str(raw)] if a.engine_raw else None)
    steps = {
        "engine": engine or [sys.executable, str(SKILL / "pipeline/engines/run.py"), a.engine, str(out / "engine")]
        + [f"--view={k}={refs[i][0]}" for k, i in ev.items()]
        + (["--approved"] if a.approved else []) + ["--decimate", str(a.decimate)]
        + (["--", "--scale-by", a.scale_by] if a.scale_by else []),
        "inspect": [py, str(SKILL / "ai/inspect_mesh.py"), str(raw), str(out / "inspect"), "--ref", refs[first][0],
                    "--samples", "16", "--res", "400"],
    }
    if front_az is not None:
        steps["qa_shape"] = [py, str(SKILL / "ai/qa_views.py"), str(out / "inspect/oriented.ply"),
                             str(out / "qa_shape"), "--front-az", f"{front_az:g}", "--search", str(a.search),
                             "--head-share", str(a.head_share)] + ref_args
    if front_az is not None and qa is not None:
        steps["paint"] = [py, str(SKILL / "pipeline/modules/paint_views.py"), str(out / "inspect/oriented.ply"),
                          str(out / "paint"), "--front-az", f"{front_az:g}", "--name", a.name] \
            + [f"--view={v}" for v in paint_views_from(qa, refs, a.paint.split(","))] \
            + (["--prior", a.prior] if a.prior else []) + [f"--{o}" for o in a.paint_opt]
        steps["qa_paint"] = [py, str(SKILL / "ai/qa_views.py"), str(out / "paint" / f"{a.name}.glb"),
                             str(out / "qa_paint"), "--front-az", f"{front_az:g}", "--search", str(a.search),
                             "--head-share", str(a.head_share)] + ref_args
    return steps


DONE = {"engine": "engine/raw_{d}.glb", "inspect": "inspect/report.json", "qa_shape": "qa_shape/qa.json",
        "paint": "paint/paint.json", "qa_paint": "qa_paint/qa.json"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("out")
    ap.add_argument("--engine", default="hunyuan2mv-space")
    ap.add_argument("--approved", action="store_true", help="owner approved sending the images (cloud engines)")
    ap.add_argument("--ref", action="append", required=True, help="ID=CUT.png@REL_AZ")
    ap.add_argument("--engine-view", action="append", required=True, help="VIEW=ID (front, left, back, right)")
    ap.add_argument("--scale-by", default="", choices=("", "height", "top-width"))
    ap.add_argument("--decimate", type=int, default=200000)
    ap.add_argument("--engine-raw", default="", help="generator output already on disk (skips the engine call)")
    ap.add_argument("--paint", required=True, help="IDs of the references projected as colour, comma separated")
    ap.add_argument("--paint-opt", action="append", default=[],
                    help="extra paint_views.py option without its dashes, e.g. power=5 or winner=0.75 (repeatable)")
    ap.add_argument("--prior", default="", help="PRIOR.ply@FRONT_AZ (paint_views.py --prior)")
    ap.add_argument("--name", default="chibi")
    ap.add_argument("--search", type=int, default=40)
    ap.add_argument("--head-share", type=float, default=0.42)
    ap.add_argument("--baseline", default="", help="qa.json of the run to compare with (pipeline/regress.py)")
    ap.add_argument("--only", default=",".join(STEPS))
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    refs = {i: (p, az, top) for i, p, az, top in map(parse_ref, a.ref)}
    ev = dict(x.split("=", 1) for x in a.engine_view)
    missing = [i for i in list(ev.values()) + a.paint.split(",") if i not in refs]
    if missing:
        ap.error(f"unknown reference id(s): {', '.join(missing)} (declare them with --ref)")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    only = set(a.only.split(","))
    log_path = out / "run.json"
    log: dict = json.loads(log_path.read_text()) if log_path.exists() else {"steps": {}}
    log["args"] = vars(a)

    def front_az():
        rep = out / "inspect/report.json"
        if not rep.exists():
            return None
        first = next(iter(ev.values()))
        return front_az_from(json.loads(rep.read_text()), refs[first][1])

    def qa():
        q = out / "qa_shape/qa.json"
        return json.loads(q.read_text()) if q.exists() else None

    for step in STEPS:
        cmds = plan(a, refs, front_az(), qa())
        done = (out / DONE[step].format(d=a.decimate)).exists()
        if step not in only or (done and not a.force):
            print(f"[{step}] {'skipped' if step not in only else 'done already'}")
            continue
        if step not in cmds:
            sys.exit(f"[{step}] needs the earlier steps first")
        print(f"[{step}] {shlex.join(cmds[step])}", flush=True)
        if a.dry_run:
            continue
        t0 = time.time()
        with open(out / f"{step}.log", "w") as f:
            subprocess.run(cmds[step], check=True, stdout=f, stderr=subprocess.STDOUT)
        log["steps"][step] = {"cmd": cmds[step], "seconds": round(time.time() - t0, 1)}
        log_path.write_text(json.dumps(log, indent=1))

    if not a.dry_run:
        summary = {}
        for name in ("qa_shape", "qa_paint"):
            q = out / name / "qa.json"
            if q.exists():
                summary[name] = {k: {"iou": v.get("iou"), "dE": v.get("mean_dE")}
                                 for k, v in json.loads(q.read_text())["views"].items() if k.startswith("ref_")}
        log["front_az"] = front_az()
        log["summary"] = summary
        log_path.write_text(json.dumps(log, indent=1))
        print(json.dumps(summary, indent=1))
        if a.baseline and (out / "qa_paint/qa.json").exists():
            subprocess.run([sys.executable, str(SKILL / "pipeline/regress.py"), a.baseline,
                            str(out / "qa_paint/qa.json"), "--history", str(out / "history.jsonl"),
                            "--label", a.name])
    return 0


if __name__ == "__main__":
    sys.exit(main())
