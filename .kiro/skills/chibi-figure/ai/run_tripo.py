"""Step 4 of the method: reconstruct with a specialised image-to-3D model (TripoSR, MIT, CPU).

python run_tripo.py <cut.png (RGBA)> <out_dir> [--res 256] [--fill 0.85]
Writes <out_dir>/raw.glb and raw.obj (vertex colours) and input.png (what the model saw). Raw files are never edited.
"""
import argparse
import os
import sys
import time

import numpy as np
import torch
from PIL import Image

sys.path.insert(0, os.environ.get("TRIPOSR_DIR", os.path.expanduser("~/src/TripoSR")))  # git clone of VAST-AI-Research/TripoSR (MIT)
from tsr.system import TSR  # noqa: E402
from tsr.utils import resize_foreground  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("cut")
ap.add_argument("out")
ap.add_argument("--res", type=int, default=256)
ap.add_argument("--fill", type=float, default=0.85)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
torch.set_num_threads(os.cpu_count() or 4)

t0 = time.time()
model = TSR.from_pretrained("stabilityai/TripoSR", config_name="config.yaml", weight_name="model.ckpt")
model.renderer.set_chunk_size(8192)
model.to("cpu")
print("model loaded %.0fs" % (time.time() - t0), flush=True)

img = resize_foreground(Image.open(a.cut).convert("RGBA"), a.fill)
arr = np.asarray(img).astype(np.float32) / 255.0
arr = arr[:, :, :3] * arr[:, :, 3:4] + (1 - arr[:, :, 3:4]) * 0.5   # grey background, as in the official run.py
img = Image.fromarray((arr * 255).astype(np.uint8))
img.save(os.path.join(a.out, "input.png"))

t1 = time.time()
with torch.no_grad():
    codes = model([img], device="cpu")
print("scene codes %.0fs" % (time.time() - t1), flush=True)
t2 = time.time()
mesh = model.extract_mesh(codes, True, resolution=a.res)[0]
print("mesh %.0fs: %d verts %d faces" % (time.time() - t2, len(mesh.vertices), len(mesh.faces)), flush=True)
mesh.export(os.path.join(a.out, "raw.obj"))
mesh.export(os.path.join(a.out, "raw.glb"))
print("total %.0fs" % (time.time() - t0), flush=True)
