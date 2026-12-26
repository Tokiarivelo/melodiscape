"""Which lines of a build script draw the most triangles (to lighten a model over the 4 MiB limit):

    $PY -W ignore scripts/blender/tools/weigh.py build_legends castle
"""
import collections
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bpy  # noqa: E402,F401  (first: the kits need it)
import real_kit  # noqa: E402

count = collections.Counter()
add = real_kit.Kit.add


def weighed(self, v, faces, *a, **k):
    frame, way = sys._getframe(1), []
    while frame and len(way) < 3:
        if frame.f_code.co_name not in ("<lambda>", "box", "quads", "on", "place", "ranked"):
            way.append(f"{frame.f_code.co_name}:{frame.f_lineno}")
        frame = frame.f_back
    n = len(self.f)
    out = add(self, v, faces, *a, **k)
    count[" < ".join(way)] += sum(len(f) for f in self.f[n:])
    return out


real_kit.Kit.add = weighed
real_kit.Kit.finish = lambda self, *a, **k: None
script = importlib.import_module(sys.argv[1].removesuffix(".py"))
try:
    getattr(script, sys.argv[2])()
except (AttributeError, TypeError):  # what comes after `finish` has no object to work on
    pass
for way, n in count.most_common(18):
    print(f"{n:8d}  {way}")
