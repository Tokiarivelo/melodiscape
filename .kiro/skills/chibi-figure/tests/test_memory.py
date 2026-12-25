"""Every generation has its card, and the check sees when one is missing or empty."""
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
