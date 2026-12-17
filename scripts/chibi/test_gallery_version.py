"""One gallery version added and the local ones pruned (`python3 -m unittest scripts/chibi/test_gallery_version.py`)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gallery_version as G  # noqa: E402


def _gen(d: Path, ids: list[str]) -> Path:
    gen = d / "gen8"
    gen.mkdir()
    for vid in ids:
        (gen / vid).mkdir()
        (gen / vid / "00-boy.glb").write_bytes(b"x")
    (gen / "manifest.json").write_text(json.dumps({"title": "t", "versions": [{"id": v} for v in ids]}))
    return gen


class GalleryVersion(unittest.TestCase):
    def test_add_takes_the_files_present_in_order(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            gen, src = _gen(d, ["parts-v1"]), d / "src"
            src.mkdir()
            for name in ("boy.glb", "neck.png", "avant_apres.png"):
                (src / name).write_bytes(b"x")
            G.add_version(gen, "parts-v2", src, "L", "N", [("IoU", "0.9")])
            entry = json.loads((gen / "manifest.json").read_text())["versions"][-1]
            self.assertEqual(entry["model"], "00-boy.glb")
            self.assertEqual([i["file"] for i in entry["images"]], ["01-avant_apres.png", "05-neck.png"])
            self.assertTrue((gen / "parts-v2" / "05-neck.png").is_file())
            G.add_version(gen, "parts-v2", src, "L2", "N", [])          # re-adding replaces, never duplicates
            ids = [v["id"] for v in json.loads((gen / "manifest.json").read_text())["versions"]]
            self.assertEqual(ids, ["parts-v1", "parts-v2"])

    def test_prune_keeps_the_latest_and_the_committed(self):
        with tempfile.TemporaryDirectory() as d:
            gen = _gen(Path(d), ["raw", "parts-v9", "parts-v10", "parts-v22", "parts-v23", "parts-v24", "parts-v25"])
            dropped = G.prune_gallery(gen, 3, protected={"raw", "parts-v9", "parts-v10"})
            self.assertEqual(dropped, ["parts-v22"])                    # numeric order, not text order
            ids = [v["id"] for v in json.loads((gen / "manifest.json").read_text())["versions"]]
            self.assertEqual(ids, ["raw", "parts-v9", "parts-v10", "parts-v23", "parts-v24", "parts-v25"])
            self.assertFalse((gen / "parts-v22").exists())

    def test_prune_owner_folders(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            for n in (8, 9, 10, 11):
                (d / f"parties-v{n}").mkdir()
            (d / "page").mkdir()
            G.prune_owner(d, 3)
            self.assertEqual(sorted(p.name for p in d.iterdir()), ["page", "parties-v10", "parties-v11", "parties-v9"])


    def test_committed_versions_asked_in_the_gallery_checkout(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            gen = _gen(Path(d), ["parts-v1", "parts-v2"])
            subprocess.run(["git", "init", "-q"], cwd=d, check=True)
            subprocess.run(["git", "add", "gen8/parts-v1"], cwd=d, check=True)
            self.assertEqual(G.committed_versions(gen), {"parts-v1"})


if __name__ == "__main__":
    unittest.main()
