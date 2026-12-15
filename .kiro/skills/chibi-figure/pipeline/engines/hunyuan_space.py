"""Hunyuan3D-2mv through its official Hugging Face Space (`tencent/Hunyuan3D-2mv`, free ZeroGPU, anonymous quota).

python hunyuan_space.py OUT --view front=CUT.png [--view back=CUT.png --view left=… --view right=…]
                        [--scale-by height|top-width] [--steps 5] [--octree 384] [--seed 1234]

Runs in an environment with `gradio_client` and Pillow (`HF_PYTHON`, default ~/.venvs/hf:
`uv venv -p 3.12 ~/.venvs/hf && uv pip install -p ~/.venvs/hf/bin/python gradio_client pillow numpy`).
The images are sent to a third-party service: the owner approves each character first (`run.py --approved`).
Licence of the model: Tencent Hunyuan 3D 2.0 Community, which excludes the EU, the UK and South Korea.

Views are prepared at one scale (`prep.py`) and sent with their own alpha (`check_box_rembg` off: our cut-outs are
better than the Space's background removal on dark sets). Shape only: the Space's textured endpoint
(`/generation_all`) failed on 2026-12-15 with "Unknown format for load: ply". The mesh comes back as a Gradio update
(a path on the Space), so it is fetched from the Space's file route. Writes `views/`, `raw.glb`, `engine.json`.
"""

import argparse
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image  # noqa: E402

import prep  # noqa: E402

SPACE = "tencent/Hunyuan3D-2mv"
SPACE_URL = "https://tencent-hunyuan3d-2mv.hf.space"


def remote_path(result) -> str:
    """The mesh path in `/shape_generation`'s first output: a plain path or a Gradio update dict."""
    first = result[0]
    if isinstance(first, dict):
        first = first.get("value") or first.get("path")
    if not isinstance(first, str) or not first.endswith(".glb"):
        raise ValueError(f"unexpected Space output: {str(result[0])[:200]}")
    return first


def file_urls(path: str) -> list[str]:
    """Download URLs to try for a file the Space wrote (Gradio 4/5 route, then the older one)."""
    return [f"{SPACE_URL}/gradio_api/file={path}", f"{SPACE_URL}/file={path}"]


def fetch(path: str, dst: Path) -> None:
    if os.path.isfile(path):          # the client already downloaded it
        dst.write_bytes(Path(path).read_bytes())
        return
    last = None
    for url in file_urls(path):
        try:
            with urllib.request.urlopen(url, timeout=300) as r:
                dst.write_bytes(r.read())
            return
        except OSError as e:
            last = e
    raise RuntimeError(f"could not download {path}: {last}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--view", action="append", default=[], help="VIEW=CUT.png, VIEW in front, left, back, right")
    ap.add_argument("--scale-by", default="height", choices=("height", "top-width"))
    ap.add_argument("--steps", type=int, default=5)
    ap.add_argument("--octree", type=int, default=384)
    ap.add_argument("--seed", type=int, default=1234)
    a = ap.parse_args()
    views = dict(v.split("=", 1) for v in a.view)
    out = Path(a.out)
    (out / "views").mkdir(parents=True, exist_ok=True)
    prepared, scales = prep.prepare({k: Image.open(p) for k, p in views.items()}, scale_by=a.scale_by)
    for k, im in prepared.items():
        im.save(out / f"views/{k}.png")

    from gradio_client import Client, handle_file

    t0 = time.time()
    client = Client(SPACE, verbose=False)
    arg = {f"mv_image_{k}": handle_file(str(out / f"views/{k}.png")) if k in prepared else None
           for k in ("front", "back", "left", "right")}
    result = client.predict(caption=None, image=None, **arg, steps=a.steps, guidance_scale=5.0, seed=a.seed,
                            octree_resolution=a.octree, check_box_rembg=False, num_chunks=8000,
                            randomize_seed=False, api_name="/shape_generation")
    fetch(remote_path(result), out / "raw.glb")
    stats = result[2] if len(result) > 2 and isinstance(result[2], dict) else {}
    meta = {"engine": "hunyuan2mv-space", "space": SPACE, "model": stats.get("model", {}),
            "views": {k: os.path.abspath(p) for k, p in views.items()}, "scales": scales,
            "params": {"steps": a.steps, "octree": a.octree, "seed": a.seed, "scale_by": a.scale_by},
            "reported": {k: v for k, v in stats.items() if k != "model"}, "seconds": round(time.time() - t0, 1)}
    (out / "engine.json").write_text(json.dumps(meta, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"raw": str(out / "raw.glb"), "seconds": meta["seconds"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
