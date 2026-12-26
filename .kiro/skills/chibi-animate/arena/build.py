"""The arena: one page where every animated figure fights, meets a rival and changes clothes (published as a private-by-default artifact; no server needed).

python3 build.py OUT_DIR ESBUILD      (from anywhere; ESBUILD: path of an esbuild binary, `npm i esbuild` in a scratch folder)
The figures are packed (gzip): a host that keeps 256 MB a page has room for twenty, and a phone waits half as long.
Figures, clothes and their titles come from the gallery (`apps/api/chibi-gallery`), texts and colours from `cast.json`, faces from `thumbs/`. The owner's likeness (generation 5) and the real child
(generation 8) are not in it: this page is meant to be shared."""
import gzip
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
GALLERY = ROOT / "apps/api/chibi-gallery"


def titles(path):
    raw = path.read_bytes()
    told = json.loads(raw[20:20 + int.from_bytes(raw[12:16], "little")])["scenes"][0]["extras"]["wear"]
    return {s: x["titleFr"] for s, x in told["slots"].items() if s != "hair" or not told["bald"]}


def main(out, esbuild):
    cast = json.loads((HERE / "cast.json").read_text())
    for who, c in cast.items():
        d = out / who
        d.mkdir(parents=True, exist_ok=True)
        src = GALLERY / c.pop("gen") / "anim"
        figure = next(p for p in src.glob("00-*.glb"))
        (d / "figure.glb").write_bytes(gzip.compress(figure.read_bytes(), 9, mtime=0))              # less than half the bytes; the page opens it (`read`)
        shutil.copyfile(src / "wear.glb", d / "wear.glb")
        c["fine"] = (src / "detail.glb").is_file()
        if c["fine"]:                                                       # read by the cinema mode only; pictures, so not packed
            shutil.copyfile(src / "detail.glb", d / "detail.glb")
        if (src / "set.glb").is_file():
            shutil.copyfile(src / "set.glb", d / "set.glb")
        else:
            c.pop("set", None)
        shutil.copyfile(HERE / "thumbs" / f"{who}.jpg", d / "face.jpg")
        c["size"], c["wear"] = (d / "figure.glb").stat().st_size, titles(src / "wear.glb")
    page = (HERE / "index.html").read_text().replace("/*CAST*/{}", json.dumps(cast, ensure_ascii=False, separators=(",", ":")))
    (out / "index.html").write_text(page)
    subprocess.run([esbuild, HERE / "arena.ts", "--bundle", "--minify", "--format=iife", "--global-name=ChibiArena", f"--outfile={out / 'viewer.js'}", f"--alias:three={ROOT / 'apps/web/node_modules/three'}", "--log-level=error"], check=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2])
