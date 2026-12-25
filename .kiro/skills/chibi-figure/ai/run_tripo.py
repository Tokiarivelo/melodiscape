"""Step 4 of the method: reconstruct with a specialised image-to-3D model (TripoSR, MIT; CPU, CUDA or Apple MPS).

python run_tripo.py <cut.png (RGBA)> <out_dir> [--res 256] [--fill 0.85] [--device auto|cuda|mps|cpu]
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


def stand_ins():
    """torchmcubes needs a compiler and rembg a model we do not use here (the cut-out is made before): small replacements when they are missing."""
    import importlib.util
    import types
    if importlib.util.find_spec("torchmcubes") is None:
        from skimage.measure import marching_cubes as mc

        def marching_cubes(vol, iso):
            v, f, _, _ = mc(vol.detach().cpu().numpy(), iso)
            return torch.from_numpy(v[:, ::-1].copy().astype(np.float32)), torch.from_numpy(f[:, ::-1].copy().astype(np.int64))
        sys.modules["torchmcubes"] = types.ModuleType("torchmcubes")
        sys.modules["torchmcubes"].marching_cubes = marching_cubes
    if importlib.util.find_spec("rembg") is None:
        sys.modules["rembg"] = types.ModuleType("rembg")


stand_ins()
from tsr.system import TSR  # noqa: E402
from tsr.utils import resize_foreground  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("cut")
ap.add_argument("out")
ap.add_argument("--res", type=int, default=256)
ap.add_argument("--fill", type=float, default=0.85)
ap.add_argument("--device", default="auto", help="auto (cuda if available, else mps on Apple, else cpu), cuda, cuda:1, mps, cpu")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
torch.set_num_threads(os.cpu_count() or 4)
if a.device == "auto":
    if torch.cuda.is_available():
        a.device = "cuda"
    elif getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available():
        a.device = "mps"
    else:
        a.device = "cpu"
elif a.device.startswith("cuda") and not torch.cuda.is_available():
    sys.exit("--device %s: this torch build has no CUDA (install torch with CUDA from pytorch.org)" % a.device)
print("device", a.device, flush=True)

t0 = time.time()
model = TSR.from_pretrained("stabilityai/TripoSR", config_name="config.yaml", weight_name="model.ckpt")
model.renderer.set_chunk_size(8192)
model.to(a.device)
print("model loaded %.0fs" % (time.time() - t0), flush=True)

img = resize_foreground(Image.open(a.cut).convert("RGBA"), a.fill)
arr = np.asarray(img).astype(np.float32) / 255.0
arr = arr[:, :, :3] * arr[:, :, 3:4] + (1 - arr[:, :, 3:4]) * 0.5   # grey background, as in the official run.py
img = Image.fromarray((arr * 255).astype(np.uint8))
img.save(os.path.join(a.out, "input.png"))

t1 = time.time()
with torch.no_grad():
    codes = model([img], device=a.device)
print("scene codes %.0fs" % (time.time() - t1), flush=True)
t2 = time.time()
mesh = model.extract_mesh(codes, True, resolution=a.res)[0]
print("mesh %.0fs: %d verts %d faces" % (time.time() - t2, len(mesh.vertices), len(mesh.faces)), flush=True)
mesh.export(os.path.join(a.out, "raw.obj"))
mesh.export(os.path.join(a.out, "raw.glb"))
print("total %.0fs" % (time.time() - t0), flush=True)
