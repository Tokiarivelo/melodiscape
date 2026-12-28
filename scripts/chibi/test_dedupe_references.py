"""One copy of each heavy chibi file (`python3 -m unittest scripts/chibi/test_dedupe_references.py`)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dedupe_references as D  # noqa: E402

BIG = b"m" * D.SMALLEST


class Dedupe(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.refs, self.gallery = Path(tmp.name) / "a/refs", Path(tmp.name) / "b/gallery"

    def put(self, folder, name, data):
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_a_source_becomes_a_link_to_the_gallery_and_still_opens(self):
        kept = self.put(self.gallery, "g/v1/00-m.glb", BIG)
        one, two = self.put(self.refs, "g/model/m.glb", BIG), self.put(self.refs, "g/gen/m.glb", BIG)
        found = D.copies(self.refs, self.gallery)
        self.assertEqual(found, [(two, kept), (one, kept)])
        for pair in found:
            D.link(*pair)
        self.assertTrue(one.is_symlink() and not one.readlink().is_absolute())
        self.assertEqual((one.read_bytes(), two.read_bytes()), (BIG, BIG))
        self.assertFalse(kept.is_symlink())
        self.assertEqual(D.copies(self.refs, self.gallery), [])   # a second run has nothing to do

    def test_same_size_code_and_small_files_are_left_alone(self):
        self.put(self.gallery, "g/a.glb", BIG)
        self.put(self.refs, "g/other.glb", b"n" * D.SMALLEST)
        self.put(self.refs, "g/one.py", BIG)
        self.put(self.refs, "g/two.py", BIG)
        self.put(self.refs, "g/s1.png", b"x")
        self.put(self.refs, "g/s2.png", b"x")
        self.assertEqual(D.copies(self.refs, self.gallery), [])

    def test_two_equal_gallery_files_are_never_touched(self):
        self.put(self.gallery, "g/v1/a.glb", BIG)
        self.put(self.gallery, "g/v2/a.glb", BIG)
        self.assertEqual(D.copies(self.refs, self.gallery), [])

    def test_the_finished_model_is_kept_between_two_sources(self):
        draft, final = self.put(self.refs, "g/gen/m.stl", BIG), self.put(self.refs, "g/model/deep/m.stl", BIG)
        self.assertEqual(D.copies(self.refs, self.gallery), [(draft, final)])

    def test_a_link_that_leads_nowhere_is_reported(self):
        self.refs.mkdir(parents=True)
        (self.refs / "m.glb").symlink_to("gone.glb")
        self.assertEqual(D.broken(self.refs), [self.refs / "m.glb"])


if __name__ == "__main__":
    unittest.main()
