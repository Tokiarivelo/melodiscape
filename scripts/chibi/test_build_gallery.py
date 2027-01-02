"""The gallery builder keeps every folder an API reads in step (`python3 -m unittest scripts/chibi/test_build_gallery.py`)."""
import json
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

    def test_a_new_version_joins_a_generation_whose_old_sources_are_gone(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            refs, out = d / "refs", d / "out"
            refs.mkdir()
            (refs / "new.glb").write_bytes(b"glb")
            (out / "g" / "old").mkdir(parents=True)
            (out / "g" / "old" / "00-a.glb").write_bytes(b"old")
            (out / "g" / "manifest.json").write_text('{"number": 1, "versions": [{"id": "old", "model": "00-a.glb"}]}')
            gens = [{"id": "g", "number": 1, "versions": [B.v("old", "Old", model="a.glb", root="private"), B.v("new", "New", model="new.glb")]},
                    {"id": "other", "number": 2, "versions": [B.v("x", "X", model="new.glb")]}]
            with mock.patch.object(B, "GENERATIONS", gens), mock.patch.object(B, "REFS", refs), mock.patch("sys.stdout"):
                self.assertEqual(B.build(out, None, None, ("g",)), ["g"])
                self.assertEqual(B.build(out, None, None, ("g",)), [])                 # nothing new: untouched
            made = json.loads((out / "g" / "manifest.json").read_text())["versions"]
            self.assertEqual([v["id"] for v in made], ["old", "new"])
            self.assertEqual((out / "g" / "old" / "00-a.glb").read_bytes(), b"old")
            self.assertEqual((out / "g" / "new" / "00-new.glb").read_bytes(), b"glb")
            self.assertFalse((out / "other").exists())

    def test_a_figure_open_to_the_duel_alone_is_named_and_marked_as_such(self):
        """Its full model stays with the moderators: what the API may serve is read from these lines."""
        self.assertFalse(set(B.DUEL_ONLY) & set(B.CAST))
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            refs, out = d / "refs", d / "out"
            refs.mkdir()
            for f in ("new.glb", "fight.glb", "moves.glb"):
                (refs / f).write_bytes(b"glb")
            gens = [{"id": "g", "number": 1, "versions": [B.v("anim", "New", model="new.glb")]}]
            with mock.patch.object(B, "GENERATIONS", gens), mock.patch.object(B, "REFS", refs), mock.patch.object(B, "DUEL_ONLY", {"g": "Gita"}), mock.patch("sys.stdout"):
                B.build(out, None, None, ("g",))
            made = json.loads((out / "g" / "manifest.json").read_text())
            self.assertEqual(made["cast"], {"version": "anim", "portrait": B.PORTRAIT, "only": "duel", "name": "Gita"})
            self.assertEqual([made["versions"][0][k] for k in ("fight", "moves")], ["fight.glb", "moves.glb"])

    def test_a_source_that_is_a_link_to_the_gallery_survives_a_rebuild(self):
        with tempfile.TemporaryDirectory() as d:
            refs, out = Path(d) / "refs", Path(d) / "out"
            refs.mkdir()
            (out / "g" / "v1").mkdir(parents=True)
            (out / "g" / "v1" / "00-m.glb").write_bytes(b"only copy")
            (out / "g" / "v1" / "stale.glb").write_bytes(b"old")
            (refs / "m.glb").symlink_to("../out/g/v1/00-m.glb")
            gens = [{"id": "g", "number": 1, "versions": [B.v("v1", "V1", model="m.glb")]}]
            with mock.patch.object(B, "GENERATIONS", gens), mock.patch.object(B, "REFS", refs), mock.patch("sys.stdout"):
                B.build(out, None, None)
            self.assertEqual((refs / "m.glb").read_bytes(), b"only copy")
            self.assertFalse((out / "g" / "v1" / "00-m.glb").is_symlink())
            self.assertFalse((out / "g" / "v1" / "stale.glb").exists())
            self.assertEqual([p.name for p in out.iterdir()], ["g"])

    def test_the_wardrobe_file_next_to_an_animated_figure_is_taken_with_its_pieces(self):
        told = {"bald": True, "slots": {"hat": {"title": "Helmet", "titleFr": "Casque"}, "hair": {"title": "Hair", "titleFr": "Cheveux"}}}
        text = json.dumps({"scenes": [{"extras": {"wear": told}}]}).encode()
        with tempfile.TemporaryDirectory() as d:
            refs, out = Path(d) / "refs", Path(d) / "out"
            (refs / "a").mkdir(parents=True)
            (refs / "a" / "m.glb").write_bytes(b"glb")
            (refs / "a" / "wear.glb").write_bytes(b"glTF" + bytes(8) + len(text).to_bytes(4, "little") + b"JSON" + text)
            (refs / "a" / "detail.glb").write_bytes(b"glTF")
            (refs / "a" / "set.glb").write_bytes(b"glTF")
            (refs / "a" / "fight.glb").write_bytes(b"glTF")
            (refs / "a" / "moves.glb").write_bytes(b"glTF")
            gens = [{"id": "g", "number": 1, "versions": [B.v("v1", "As drawn", model="a/m.glb"), B.v("anim", "Animated", model="a/m.glb")]}]
            with mock.patch.object(B, "GENERATIONS", gens), mock.patch.object(B, "REFS", refs), mock.patch("sys.stdout"):
                B.build(out, None, None)
            still, anim = json.loads((out / "g" / "manifest.json").read_text())["versions"]
            self.assertNotIn("wear", still)
            self.assertNotIn("detail", still)
            self.assertEqual(anim["detail"], "detail.glb")
            self.assertEqual(anim["place"], "set.glb")
            self.assertEqual(anim["fight"], "fight.glb")
            self.assertTrue((out / "g" / "anim" / "fight.glb").is_file())
            self.assertEqual(anim["moves"], "moves.glb")
            self.assertTrue((out / "g" / "anim" / "moves.glb").is_file())
            self.assertTrue((out / "g" / "anim" / "set.glb").is_file())
            self.assertTrue((out / "g" / "anim" / "detail.glb").is_file())
            # Hair cut for its own helmet is not lent.
            self.assertEqual(anim["wear"], {"file": "wear.glb", "items": [{"slot": "hat", "title": "Helmet", "title_fr": "Casque"}]})
            self.assertTrue((out / "g" / "anim" / "wear.glb").is_file())


if __name__ == "__main__":
    unittest.main()
