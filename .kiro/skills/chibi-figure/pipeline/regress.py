"""Regression check between two QA runs (spec 19, requirements 4.3-4.4).

python pipeline/regress.py <before/qa.json> <after/qa.json> [--history history.jsonl] [--label "v2 curls"]
Compares every reference view present in both runs. A view regresses when its IoU drops by more than TOL["iou"],
its mean dE rises by more than TOL["dE"], or one height band changes width by more than TOL["band"] points away from
the reference. Exit 1 on any regression. Automatic metrics only: the owner's verdict is recorded apart (`verdict`).
Tolerances are first guesses (design.md), to be calibrated on the bench.
"""
import argparse
import datetime
import json
import sys

TOL = {"iou": 0.01, "dE": 2.0, "band": 3.0}


def compare(before, after, tol=None):
    """{'views': {name: {...deltas, 'status'}}, 'regressions': [...], 'improved': [...]}"""
    tol = dict(TOL, **(tol or {}))
    out = {"views": {}, "regressions": [], "improved": []}
    for name, b in before["views"].items():
        c = after["views"].get(name)
        if b.get("kind") != "reference" or not c or "iou" not in b or "iou" not in c:
            continue
        d = {"iou": round(c["iou"] - b["iou"], 4)}
        if b.get("mean_dE") is not None and c.get("mean_dE") is not None:
            d["dE"] = round(c["mean_dE"] - b["mean_dE"], 1)
        bands = []
        for i, (x, y) in enumerate(zip(b.get("bands", []), c.get("bands", []))):
            worse = abs(y) - abs(x)          # band diffs are render - reference: closer to 0 is better
            if worse > tol["band"]:
                bands.append({"band": i, "before": x, "after": y})
        d["bands_worse"] = bands
        reasons = []
        if d["iou"] < -tol["iou"]:
            reasons.append("iou %+.3f" % d["iou"])
        if d.get("dE", 0) > tol["dE"]:
            reasons.append("dE %+.1f" % d["dE"])
        if bands:
            reasons.append("%d band(s) wider off" % len(bands))
        d["status"] = "regressed" if reasons else ("improved" if d["iou"] > tol["iou"] or d.get("dE", 0) < -tol["dE"] else "same")
        d["reasons"] = reasons
        out["views"][name] = d
        if reasons:
            out["regressions"].append(name)
        elif d["status"] == "improved":
            out["improved"].append(name)
    return out


def record(history_path, after, result, label="", verdict=None):
    """Append one line to the history: metrics of the run, the comparison, and the human verdict kept apart."""
    line = {"at": datetime.datetime.now().isoformat(timespec="seconds"), "label": label, "model": after["model"],
            "metrics": {n: {k: v.get(k) for k in ("az", "iou", "mean_dE")} for n, v in after["views"].items()
                        if v.get("kind") == "reference"},
            "auto": {"regressions": result["regressions"], "improved": result["improved"]},
            "human_verdict": verdict}
    with open(history_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(line) + "\n")
    return line


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--history")
    ap.add_argument("--label", default="")
    ap.add_argument("--verdict", default=None, help="the owner's verdict, if given (never a metric)")
    a = ap.parse_args(argv)
    with open(a.before) as f:
        before = json.load(f)
    with open(a.after) as f:
        after = json.load(f)
    res = compare(before, after)
    for n, d in res["views"].items():
        print("%-18s %-9s iou %+.4f dE %s %s" % (n, d["status"], d["iou"], d.get("dE"), ", ".join(d["reasons"])))
    if a.history:
        record(a.history, after, res, a.label, a.verdict)
    return 1 if res["regressions"] else 0


if __name__ == "__main__":
    sys.exit(main())
