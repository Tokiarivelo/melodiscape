"""The arena: one page where every animated figure fights, meets a rival and changes clothes (published as a private-by-default artifact; no server needed).

python3 build.py OUT_DIR ESBUILD      (from anywhere; ESBUILD: path of an esbuild binary, `npm i esbuild` in a scratch folder)
`meshoptimizer` stands beside esbuild (`scripts/blender/tools/setup.sh`). The figures are packed without loss (`pack_figure.mjs`): a host that keeps 256 MB a page is full at thirteen
(the fine detail does not pack): make room before the next one. A phone waits half as long. The host gives no 3D file, whatever its form, to somebody who opens a *public* link: such a visitor sees the page and no figure. Show them a film, or the app.
Figures, clothes and their titles come from the gallery (`apps/api/chibi-gallery`), texts and colours from `cast.json`, faces from `thumbs/`. The owner's likeness (generation 5) and the real child
(generation 8) are not in it: this page is meant to be shared."""
import json
import shutil
import sys
from pathlib import Path

from page import bundle, pack

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
GALLERY = ROOT / "apps/api/chibi-gallery"


def titles(path):
    raw = path.read_bytes()
    told = json.loads(raw[20:20 + int.from_bytes(raw[12:16], "little")])["scenes"][0]["extras"]["wear"]
    return {s: x["titleFr"] for s, x in told["slots"].items() if s != "hair" or not told["bald"]}


def main(out, esbuild):
    cast = json.loads((HERE / "cast.json").read_text())
    home = {who: GALLERY / c.pop("gen") / "anim" for who, c in cast.items()}
    for who in cast:
        (out / who).mkdir(parents=True, exist_ok=True)
    pack([(next(src.glob(name)), out / who / to) for who, src in home.items() for name, to in (("00-*.glb", "figure.glb"), ("wear.glb", "wear.glb"), ("set.glb", "set.glb")) if any(src.glob(name))], esbuild)
    for who, c in cast.items():
        d, src = out / who, home[who]
        c["fine"] = (src / "detail.glb").is_file()
        if c["fine"]:                                                       # read by the cinema mode only; pictures, so not packed
            shutil.copyfile(src / "detail.glb", d / "detail.glb")
        if not (src / "set.glb").is_file():
            c.pop("set", None)
        shutil.copyfile(HERE / "thumbs" / f"{who}.jpg", d / "face.jpg")
        c["size"], c["wear"] = (d / "figure.glb").stat().st_size, titles(src / "wear.glb")
    page = (HERE / "index.html").read_text().replace("/*CAST*/{}", json.dumps(cast, ensure_ascii=False, separators=(",", ":")))
    (out / "index.html").write_text(page)
    bundle(HERE / "arena.ts", "ChibiArena", out / "viewer.js", esbuild)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2])
