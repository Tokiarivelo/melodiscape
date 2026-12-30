"""The atelier: one page where a song makes a character or an object, and shows the city, the island and the rides (no server needed).

python3 build.py OUT_DIR ESBUILD VIEWS_DIR [--owner]     VIEWS_DIR: the pictures named in index.html, 16:9 JPEGs taken with scripts/blender/look/look.cjs
Then  node check.cjs OUT_DIR thumbs [ID ...]   makes the small pictures of the things from the page itself, and shows that each can be read; build again after it.
Publish every file but the folder vignettes/, in calls of 64 MB at most.
Only original characters are in it (`catalogue.json`): no likeness, no figure under someone's licence.
--owner adds the list "owner" (characters whose rights are not settled), for a page that nobody but the owner can open: build without it before sharing."""
import base64
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
GALLERY = ROOT / "apps/api/chibi-gallery"
MODELS = ROOT / "apps/web/public/models"
sys.path.insert(0, str(HERE.parents[1] / "chibi-animate/arena"))
from page import bundle, pack  # noqa: E402


def main(out, esbuild, views, owner=False):
    told = json.loads((HERE / "catalogue.json").read_text())
    private = {gen for _, gen, *_ in told["owner"]}
    told["chibis"] += told["owner"] if owner else []
    items, home = [], {who: GALLERY / gen / "anim" for who, gen, *_ in told["chibis"]}
    for who in home:
        (out / "chibis" / who).mkdir(parents=True, exist_ok=True)
    pack([(next(src.glob("00-*.glb")), out / "chibis" / who / "figure.glb") for who, src in home.items()], esbuild)
    for who, gen, name, note in told["chibis"]:
        src, d = GALLERY / gen / "anim", out / "chibis" / who
        assert gen in private or json.loads((GALLERY / gen / "manifest.json").read_text()).get("cast"), f"{gen} is not in the public cast"
        for part in ("detail.glb", "set.glb"):
            shutil.copyfile(src / part, d / part)
        items.append({"id": who, "group": "Personnages", "name": name, "note": note, "kind": "chibi", "size": (d / "figure.glb").stat().st_size})
    (out / "models").mkdir(parents=True, exist_ok=True)
    for group, things in told["objects"].items():
        for model, name, kind, front, *paint in things:
            shutil.copyfile(MODELS / f"{model}.glb", out / "models" / f"{model}.glb")
            items.append({"id": model.replace("_", "-"), "group": group, "name": name, "kind": kind, "model": model, "front": front} | ({"paint": paint[0]} if paint else {}))
    for gear in (ROOT / "apps/web/public/making").glob("mech_*.glb"):  # the running gear of the vehicles, beside their models
        shutil.copyfile(gear, out / "models" / gear.name)
    page = (HERE / "index.html").read_text().replace("/*ITEMS*/[]", json.dumps(items, ensure_ascii=False, separators=(",", ":")))
    (out / "index.html").write_text(page)
    (out / "vues").mkdir(exist_ok=True)
    for view in set(re.findall(r"vues/([\w-]+\.jpg)", page)):
        shutil.copyfile(views / view, out / "vues" / view)
    small = {p.stem: "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode() for p in sorted((out / "vignettes").glob("*.jpg"))}
    (out / "vignettes.js").write_text("self.VIGNETTES=" + json.dumps(small, indent=0))
    if not (out / "remontoir.mp3").exists():
        with tempfile.TemporaryDirectory() as tmp:                                    # the tune as sound, once: a phone should not have to
            subprocess.run([esbuild, HERE / "sound.ts", "--bundle", "--platform=node", f"--outfile={tmp}/sound.js", f"--alias:three={ROOT / 'apps/web/node_modules/three'}", "--log-level=error"], check=True)
            subprocess.run(["node", f"{tmp}/sound.js", f"{tmp}/tune.wav"], check=True)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{tmp}/tune.wav", "-b:a", "160k", str(out / "remontoir.mp3")], check=True)
    bundle(HERE / "atelier.ts", "Atelier", out / "atelier.js", esbuild)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2], Path(sys.argv[3]).resolve(), "--owner" in sys.argv)
