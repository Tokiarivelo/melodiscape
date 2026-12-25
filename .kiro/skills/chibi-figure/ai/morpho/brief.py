"""The brief of a generation: nothing is modelled before it is complete (owner's rule).

$PY -m morpho.brief references/<gen>/brief.json     (paths inside are relative to the file; exit 1 and a list when something is missing)
{"triposr": ["mesh", ...], "views": {"name": {"image": "..", "drawn_at": degrees}},
 "imagined": {"face": "..", "quarter": "..", "side": "..", "back": ".."},            what no drawing shows straight
 "pose": {"head": {"turn": 0, "tilt": 0, "lean": 0}, "gaze": {"right_eye": [u, w], "left_eye": [u, w]},     iris off its opening's middle, in half openings
          "body": {"turn": 0, "shoulders": "..", "hips": "..", "weight": ".."}, "arms": {"right": "..", "left": ".."}, "feet": {"right": deg, "left": deg}}}
"""
import json
import os
import sys

STRAIGHT = {"face": 0, "quarter": 45, "side": 90, "back": 180}
POSE = {"head": ("turn", "tilt", "lean"), "gaze": ("right_eye", "left_eye"), "body": ("turn", "shoulders", "hips", "weight"), "arms": ("right", "left"), "feet": ("right", "left")}


def missing(b, root="."):
    """What the brief still lacks, one sentence each."""
    out = []
    there = lambda p: bool(p) and os.path.exists(os.path.join(root, p))
    if not b.get("triposr"):
        out.append("triposr: no mesh; every generation goes through TripoSR")
    out += ["triposr: %s does not exist" % p for p in b.get("triposr", []) if not there(p)]
    views = b.get("views", {})
    if not views:
        out.append("views: no drawing")
    for k, v in views.items():
        if not there(v.get("image")):
            out.append("views.%s: no image" % k)
        if not isinstance(v.get("drawn_at"), (int, float)):
            out.append("views.%s: the angle it is drawn at is not measured" % k)
    at = [abs(v["drawn_at"]) for v in views.values() if isinstance(v.get("drawn_at"), (int, float))]
    for k, a in STRAIGHT.items():
        if not any(abs(x - a) <= 5 for x in at) and not there(b.get("imagined", {}).get(k)):
            out.append("imagined.%s: no drawing within 5 degrees of %d and no imagined image" % (k, a))
    for k, names in POSE.items():
        out += ["pose.%s.%s: not read" % (k, n) for n in names if b.get("pose", {}).get(k, {}).get(n) in (None, "", [])]
    return out


def main():
    p = sys.argv[1]
    m = missing(json.load(open(p)), os.path.dirname(os.path.abspath(p)))
    print("\n".join(["MISSING  " + x for x in m]) or "The brief is complete.")
    sys.exit(bool(m))


if __name__ == "__main__":
    main()
