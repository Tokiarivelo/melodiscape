"""Every generation has its card, and the check sees when one is missing or empty."""
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "ai"))
import memory  # noqa: E402


class Memory(unittest.TestCase):
    def test_the_repository_remembers_every_generation(self):
        self.assertEqual(memory.problems(), [], "write the card (ai/memory.py new GEN), then ai/memory.py index")

    def test_the_recipe_is_linked_and_names_only_what_exists(self):
        text = (SKILL / "memory/RECIPE.md").read_text()
        for page in (SKILL / "SKILL.md", SKILL / "memory/README.md", SKILL.parent / "chibi-animate/SKILL.md", SKILL.parents[1] / "steering/rules.md"):
            self.assertIn("RECIPE.md", page.read_text(), page.name + " does not send to the recipe")
        for module in set(re.findall(r"-m (morpho|motion)\.([\w.]+)", text)):
            home = SKILL / "ai/morpho" if module[0] == "morpho" else SKILL.parent / "chibi-animate/motion"
            place = home / module[1].replace(".", "/")  # a module, or a package that runs
            self.assertTrue(place.with_suffix(".py").is_file() or (place / "__main__.py").is_file(), ".".join(module))
        for script in set(re.findall(r"\$AI/([\w/]+\.py)", text)):
            self.assertTrue((SKILL / "ai" / script).is_file(), script)
        for script in set(re.findall(r"(?:node|python3) ((?:look|arena)/[\w.]+)", text)):
            self.assertTrue((SKILL.parent / "chibi-animate" / script).is_file(), script)
        for path in set(re.findall(r"references/gen[\w./-]+", text)):
            if "photos" not in path:
                self.assertTrue((SKILL / path).exists(), path)

    def test_a_missing_card_an_empty_part_and_an_old_index_are_seen(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp)
            (skill / "references/gen99-new").mkdir(parents=True)
            (skill / "memory").mkdir()
            self.assertIn("references/gen99-new has no card", memory.problems(skill)[0])
            memory.new("gen99-new", skill)
            told = "\n".join(memory.problems(skill))
            self.assertIn("field `name` is empty", told)
            self.assertIn("`## Left` is empty", told)
            shutil.copy(SKILL / "memory/gen6-toddler.md", skill / "memory/gen99-new.md")
            self.assertIn("INDEX.md is out of date", memory.problems(skill)[0])
            (skill / "memory/INDEX.md").write_text(memory.index(skill))
            self.assertEqual(memory.problems(skill), [])

    def test_a_symptom_leads_to_its_cure(self):
        self.assertTrue(any("gen13-vavahady.md" in h for h in memory.find(["cheek", "arc"])))


if __name__ == "__main__":
    unittest.main()
