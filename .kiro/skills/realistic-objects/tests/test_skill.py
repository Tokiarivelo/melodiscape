"""The guide tells the truth: what it names exists, and the numbers of the matters agree everywhere."""
import ast
import re
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
BLENDER = ROOT / "scripts/blender"
SHAPES = ROOT / "apps/web/src/xr/shapes"


def matters_python():
    for n in ast.parse((BLENDER / "real_kit.py").read_text(encoding="utf-8")).body:
        if isinstance(n, ast.Assign) and n.targets[0].id == "MATTER":
            return ast.literal_eval(n.value)


class TestSkill(unittest.TestCase):
    def test_matters_agree(self):
        found = re.search(r"export const MATTER = \{(.*?)\}", (SHAPES / "matter-shading.ts").read_text(encoding="utf-8")).group(1)
        app = {k: int(v) for k, v in re.findall(r"(\w+): (\d+)", found)}
        guide = {k: int(n) for n, k in re.findall(r"^\| (\d+) \| (\w+) \|", (HERE / "MATTERS.md").read_text(encoding="utf-8"), re.M)}
        tool = re.search(r"NAMES = '([^']+)'", (BLENDER / "tools/dims.cjs").read_text(encoding="utf-8")).group(1).split()
        self.assertEqual(matters_python(), app)
        self.assertEqual(guide, app)
        self.assertEqual({k: i for i, k in enumerate(tool)}, app)

    def test_kits_listed(self):
        done = subprocess.run([sys.executable, BLENDER / "tools/kit_index.py", "--check"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_functions_named_exist(self):
        kits = "\n".join(p.read_text(encoding="utf-8") for p in BLENDER.glob("*_kit.py"))
        table = (HERE / "SKILL.md").read_text(encoding="utf-8").split("## 3.")[1].split("Frame:")[0]
        for name in re.findall(r"`([a-z_]+)`", table):
            self.assertRegex(kits, rf"def {name}\(", name)

    def test_files_named_exist(self):
        for page in HERE.glob("*.md"):
            for name in set(re.findall(r"`((?:build_\w+|\w+_kit)\.py|[\w-]+\.(?:ts|sh|cjs))`", page.read_text(encoding="utf-8"))):
                where = [p for d in (BLENDER, ROOT / "apps/web/src") for p in d.rglob(name)]
                self.assertTrue(where, f"{page.name}: {name}")

    def test_every_realistic_script_has_a_card(self):
        memory = (HERE / "MEMORY.md").read_text(encoding="utf-8")
        for script in BLENDER.glob("build_*.py"):
            if re.search(r"^(?:from|import) (?:\w+_kit|build_(?:architecture|street))\b", script.read_text(encoding="utf-8"), re.M):
                self.assertIn(script.name, memory)


if __name__ == "__main__":
    unittest.main()
