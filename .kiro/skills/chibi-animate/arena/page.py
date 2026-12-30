"""What the stand-alone pages share (this arena, the atelier of the skill `making-stage`): figures packed without loss, one script for the browser."""
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
THREE = HERE.parents[3] / "apps/web/node_modules/three"


def modules(esbuild):
    """The node_modules folder esbuild is in: `meshoptimizer` stands beside it."""
    return Path(esbuild).absolute().parent.parent


def pack(pairs, esbuild):
    """pairs: (file of the gallery, file of the page). A few seconds each, four at a time."""
    runs = [["node", HERE / "pack_figure.mjs", modules(esbuild), *(p for pair in pairs[i::4] for p in pair)] for i in range(min(4, len(pairs)))]
    for run in [subprocess.Popen(r) for r in runs]:
        if run.wait():
            raise SystemExit("a figure was not packed")


def bundle(source, name, out, esbuild):
    """The unpacking is done by the plain script of meshoptimizer: the page works where its host refuses WebAssembly (0.2 s for a figure)."""
    slow = modules(esbuild) / "meshoptimizer/meshopt_decoder_reference.js"
    subprocess.run([esbuild, source, "--bundle", "--minify", "--format=iife", "--define:import.meta.url=location.href", f"--global-name={name}", f"--outfile={out}", f"--alias:three/examples/jsm/libs/meshopt_decoder.module.js={slow}",
                    f"--alias:three={THREE}", "--log-level=error"], check=True)
