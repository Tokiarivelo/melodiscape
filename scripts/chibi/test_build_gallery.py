"""The gallery builder keeps every folder an API reads in step (`python3 -m unittest scripts/chibi/test_build_gallery.py`)."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_gallery as B  # noqa: E402


class Mirrors(unittest.TestCase):
    def test_env_value_reads_only_its_key(self):
        text = "SECRET=x\nexport CHIBI_GALLERY_DIR='.data/g'  # local\nCHIBI_GALLERY_DIRX=no\n"
        self.assertEqual(B._env_value(text, "CHIBI_GALLERY_DIR"), ".data/g")
        self.assertIsNone(B._env_value("A=1", "CHIBI_GALLERY_DIR"))

    def test_dirs_from_env_file_and_running_api(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            api = d / "api"
            api.mkdir()
            (api / ".env").write_text("CHIBI_GALLERY_DIR=.data/chibi-gallery\n")
            proc = d / "proc"
            (proc / "42").mkdir(parents=True)
            (proc / "42" / "cmdline").write_bytes(b"uvicorn\0music_world.main:create_app\0")
            (proc / "42" / "environ").write_bytes(b"HOME=/x\0CHIBI_GALLERY_DIR=other\0")
            (proc / "42" / "cwd").symlink_to(api)
            (proc / "43").mkdir()
            (proc / "43" / "cmdline").write_bytes(b"bash\0")
            with mock.patch.dict(os.environ, {"CHIBI_GALLERY_DIR": "chibi-gallery"}):
                found = B.api_gallery_dirs(api, proc)
            self.assertEqual(found, [(api / "chibi-gallery").resolve(), (api / ".data/chibi-gallery").resolve(),
                                     (api / "other").resolve()])

    def test_mirror_replaces_rebuilt_and_keeps_the_rest(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            out, target = d / "out", d / "mirror"
            for g, n in (("new", 2), ("small", 1)):
                (out / g).mkdir(parents=True)
                for i in range(n):
                    (out / g / f"f{i}").write_text("x")
            (target / "private").mkdir(parents=True)
            (target / "private" / "p").write_text("keep")
            (target / "small").mkdir()
            for i in range(3):
                (target / "small" / f"old{i}").write_text("more")
            with mock.patch("sys.stdout"), mock.patch("sys.stderr"):
                B.mirror(out, ["new", "small"], [target, out])
            self.assertEqual(sorted(p.name for p in (target / "new").iterdir()), ["f0", "f1"])
            self.assertTrue((target / "private" / "p").exists())
            self.assertEqual(len(list((target / "small").iterdir())), 3)   # never shrunk


if __name__ == "__main__":
    unittest.main()
