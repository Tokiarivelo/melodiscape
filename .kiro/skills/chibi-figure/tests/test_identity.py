"""Spec 19 requirement 1: identity schema and extra checks. ~/.venvs/bpy/bin/python -m unittest discover tests"""
import copy
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.abspath(os.path.join(ROOT, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
import identity  # noqa: E402

DOOM = os.path.join(ROOT, "references", "gen4-doom-ai", "character_identity.json")


def doom():
    with open(DOOM, encoding="utf-8") as f:
        return json.load(f)


class IdentityTest(unittest.TestCase):
    def test_doom_is_valid_and_files_exist(self):
        self.assertEqual(identity.problems(doom(), root=REPO), [])

    def test_unknown_source_is_rejected(self):
        d = doom()
        d["face"]["source"] = ["a_view_nobody_declared"]
        self.assertTrue(any("face.source" in p for p in identity.problems(d)))

    def test_guessed_field_without_source_fails_schema(self):
        d = doom()
        del d["proportions"]["source"]
        self.assertTrue(identity.problems(d))

    def test_personal_likeness_never_committable(self):
        d = doom()
        d["rights"] = {"kind": "personal", "commit_allowed": True}
        self.assertIn("rights: a personal likeness is never committed", identity.problems(d))

    def test_lock_needs_a_person(self):
        d = doom()
        d["parts"][0]["state"] = "locked"
        self.assertTrue(any("verdict_by" in p for p in identity.problems(d)))
        d["parts"][0]["verdict_by"] = "owner"
        self.assertEqual(identity.problems(d), [])
        self.assertEqual(identity.locked_parts(d), ["face"])

    def test_bad_colour_and_duplicate_reference(self):
        d = doom()
        d["colours"]["steel"]["hex"] = "grey"
        self.assertTrue(identity.problems(d))
        d = doom()
        d["references"].append(copy.deepcopy(d["references"][0]))
        self.assertIn("references: duplicate id", identity.problems(d))


if __name__ == "__main__":
    unittest.main()
