"""Fewer triangles over the same points: `meshoptimizer` picks the points that stay, none is moved, so weights, colours and lips of a seam stay exact."""
import json
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def modules():
    """The node_modules folder of `scripts/blender/tools/setup.sh`: PACK_MODULES, or the one in its scratch folder WORK."""
    m = Path(os.environ.get("PACK_MODULES") or Path(os.environ.get("WORK", "/tmp/mw-models")) / "node/node_modules")
    if not (m / "meshoptimizer").exists():
        raise SystemExit("meshoptimizer is not in %s: run scripts/blender/tools/setup.sh (same WORK)" % m)
    return str(m)


def thin(jobs):
    """jobs: (faces, points (N, 3), extra (N, k), weight of each extra, triangles wanted, error allowed as a share of the size, flags). Returns [(faces, error)]."""
    if not jobs:
        return []
    with tempfile.TemporaryDirectory() as d:
        rows, at = [], dict(index=0, points=0, extra=0)
        with open(os.path.join(d, "index"), "wb") as index, open(os.path.join(d, "points"), "wb") as points, open(os.path.join(d, "extra"), "wb") as extra:
            for f, v, x, w, n, error, flags in jobs:
                rows.append(dict(index=[at["index"], f.size], points=[at["points"], v.size], extra=[at["extra"], x.size], weights=[float(k) for k in w], triangles=int(n), error=error, flags=list(flags)))
                for table, kind, name, file in ((f, "<u4", "index", index), (v, "<f4", "points", points), (x, "<f4", "extra", extra)):
                    np.ascontiguousarray(table, kind).tofile(file)
                    at[name] += table.size
        with open(os.path.join(d, "jobs.json"), "w") as o:
            json.dump(rows, o)
        r = subprocess.run(["node", str(HERE / "thin.mjs"), modules(), d], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr[-2000:])
        told, out = json.loads(r.stdout), np.fromfile(os.path.join(d, "out"), "<u4").astype(np.int64)
        ends = np.cumsum([n for n, _ in told])
        return [(q.reshape(-1, 3), e) for q, (_, e) in zip(np.split(out, ends[:-1]), told)]


def ordered(groups):
    """groups of faces over one table of points. Returns (the same faces, neighbours together, in the new numbers of the points; the old number of each new point: those no face uses are left out)."""
    with tempfile.TemporaryDirectory() as d:
        np.ascontiguousarray(np.concatenate(groups), "<u4").tofile(os.path.join(d, "index"))
        with open(os.path.join(d, "groups.json"), "w") as o:
            json.dump([int(g.size) for g in groups], o)
        r = subprocess.run(["node", str(HERE / "order.mjs"), modules(), d], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr[-2000:])
        flat = np.fromfile(os.path.join(d, "out"), "<u4").astype(np.int64)
    old, first = np.unique(flat, return_index=True)
    old = old[np.argsort(first)]
    new = np.zeros(old.max() + 1, np.int64)
    new[old] = np.arange(len(old))
    return [q.reshape(-1, 3) for q in np.split(new[flat], np.cumsum([g.size for g in groups])[:-1])], old
