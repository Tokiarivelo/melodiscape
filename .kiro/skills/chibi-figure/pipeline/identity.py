"""Character identity lock (spec 19, requirement 1): load and validate character_identity.json.

python pipeline/identity.py <character_identity.json> [--root <repository root: reference files are relative to it>]
Exit 0 when valid; prints every problem otherwise. Beyond the JSON Schema it checks that every 'source' names a
declared reference (or 'measured:<what>'), that reference ids and part names are unique, and that a personal likeness
is never marked as committable.
"""
import argparse
import json
import os
import sys

import jsonschema

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_PATH = os.path.join(HERE, "identity.schema.json")
LOCKED = ("validated", "locked")


def load_schema():
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        return json.load(f)


def _sources(node, path="$"):
    """Yield (json path, source list) for every 'source' in the document."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "source" and isinstance(v, list):
                yield path, v
            else:
                yield from _sources(v, "%s.%s" % (path, k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _sources(v, "%s[%d]" % (path, i))


def problems(doc, root=None):
    """Every problem in doc, as strings; empty when valid."""
    out = ["%s: %s" % ("/".join(str(p) for p in e.absolute_path) or "$", e.message)
           for e in sorted(jsonschema.Draft202012Validator(load_schema()).iter_errors(doc), key=str)]
    if out:
        return out
    ids = [r["id"] for r in doc["references"]]
    if len(set(ids)) != len(ids):
        out.append("references: duplicate id")
    names = [p["name"] for p in doc["parts"]]
    if len(set(names)) != len(names):
        out.append("parts: duplicate name")
    for path, src in _sources(doc):
        for s in src:
            if not (s in ids or s.startswith("measured:")):
                out.append("%s.source: %r is neither a reference id nor 'measured:<what>'" % (path, s))
    if doc["rights"]["kind"] == "personal" and doc["rights"]["commit_allowed"]:
        out.append("rights: a personal likeness is never committed")
    for p in doc["parts"]:
        if p["state"] in LOCKED and not p.get("verdict_by"):
            out.append("parts.%s: state %s needs verdict_by (a person, not a metric)" % (p["name"], p["state"]))
    if root:
        for r in doc["references"]:
            if r["in_repo"] and not os.path.exists(os.path.join(root, r["file"])):
                out.append("references.%s: file not found: %s" % (r["id"], r["file"]))
    return out


def locked_parts(doc):
    """Names of the parts a correction must not touch without the owner's approval."""
    return [p["name"] for p in doc["parts"] if p["state"] in LOCKED]


def load(path, root=None):
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    errs = problems(doc, root)
    if errs:
        raise ValueError("invalid identity %s:\n  %s" % (path, "\n  ".join(errs)))
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("identity")
    ap.add_argument("--root", default=None)
    a = ap.parse_args(argv)
    with open(a.identity, encoding="utf-8") as f:
        errs = problems(json.load(f), a.root)
    for e in errs:
        print(e)
    print("valid" if not errs else "%d problem(s)" % len(errs))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
