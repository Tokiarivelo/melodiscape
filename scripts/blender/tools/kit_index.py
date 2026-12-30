"""Writes KITS.md of the skill `realistic-objects` from the kits themselves (no Blender needed):   python3 scripts/blender/tools/kit_index.py [--check]"""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / ".kiro/skills/realistic-objects/KITS.md"
KITS = ("real_kit", "arch_kit", "town_kit", "sculpt_kit", "hamlet_kit", "legend_kit", "quarter_kit", "craft_kit", "cabin_kit", "deck_kit", "people_kit", "beast_kit", "mech_kit", "bones_kit", "power_kit")


def line(n, mark):
    said = " ".join((ast.get_docstring(n) or "").split())
    args = ast.unparse(n.args).removeprefix("self, ").removeprefix("self")
    return f"- `{mark}{n.name}({args})`" + (f": {said}" if said else "")


def text():
    out = ["# Every function of the kits", "", "Written by `python3 scripts/blender/tools/kit_index.py` from `scripts/blender/*_kit.py`: change the docstring there, then run it again.",
           "Each class holds all of the one before: Kit, Arch, Town, Sculpt, Hamlet, Legend; Quarter follows Hamlet, `craft_kit` follows Sculpt, `cabin_kit` follows `craft_kit`, `deck_kit` follows it, `beast_kit` follows Legend; `mech_kit`, `bones_kit` and `power_kit` stand apart: they write the insides a song puts together. Names in `_` are for the kit only.", ""]
    for name in KITS:
        tree = ast.parse((ROOT / f"scripts/blender/{name}.py").read_text(encoding="utf-8"))
        out += [f"## `{name}.py`", "", (ast.get_docstring(tree) or "").strip(), ""]
        consts = [f"`{t.id}`" for n in tree.body if isinstance(n, ast.Assign) for x in n.targets for t in (x.elts if isinstance(x, ast.Tuple) else [x]) if isinstance(t, ast.Name) and t.id.isupper()]
        if consts:
            out += ["Constants: " + ", ".join(consts), ""]
        out += [line(n, "") for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]
        for c in (n for n in tree.body if isinstance(n, ast.ClassDef)):
            out += ["", f"### `{c.name}`" + (f" (all of `{ast.unparse(c.bases[0])}`, and)" if c.bases else ""), ""]
            out += [line(n, ".") for n in c.body if isinstance(n, ast.FunctionDef) and (n.name == "__init__" or not n.name.startswith("_"))]
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if OUT.exists() and OUT.read_text(encoding="utf-8") == text() else "KITS.md is behind the kits: run scripts/blender/tools/kit_index.py")
    OUT.write_text(text(), encoding="utf-8")
    print(OUT)
