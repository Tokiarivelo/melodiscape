"""A display model of separate, thin and open parts becomes one closed solid (skipped without bpy: run it with the Python of `~/.venvs/bpy`)."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ai"))
try:
    import bpy
    import print_solid
except ImportError:
    bpy = None


@unittest.skipIf(bpy is None, "needs bpy")
class OneSolid(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.glb, self.stl = os.path.join(self.dir, "in.glb"), os.path.join(self.dir, "out.stl")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        # A body of 10 x 10 x 40 mm with a thin closed plate on it, an open ribbon that leaves its side, and a crumb that touches nothing.
        self.box("body", (0, 0, 0.02), (0.01, 0.01, 0.04))
        self.box("plate", (0, -0.005, 0.03), (0.006, 0.0001, 0.006))
        self.box("crumb", (0.02, 0, 0.03), (0.002, 0.002, 0.002))
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0.007, 0, 0.02))
        self.named("ribbon", (0.008, 0.002, 1))
        bpy.ops.export_scene.gltf(filepath=self.glb)

    def named(self, name, scale):
        o = bpy.context.object
        o.scale = scale
        o.data.materials.append(bpy.data.materials.new(name))

    def box(self, name, at, size):
        bpy.ops.mesh.primitive_cube_add(size=1, location=at)
        self.named(name, size)

    def solid(self, **rules):
        parts = os.path.join(self.dir, "parts.json")
        with open(parts, "w", encoding="utf-8") as f:
            json.dump(rules, f)
        return print_solid.main([self.glb, self.stl, "--height", "40", "--voxel", "0.1", "--parts", parts])

    def test_closed_open_and_floating_parts(self):
        made = self.solid(offset={"plate": 0.3})
        self.assertEqual(made["loose"], 0)
        self.assertEqual(made["thrown"], 1)  # the crumb floats
        self.assertGreater(made["volume"], 4.0)  # the body alone: 4 ml
        self.assertLess(made["volume"], 4.1)
        self.assertGreater(os.path.getsize(self.stl), 1000)

    def test_a_part_can_be_dropped_or_split_off(self):
        self.assertEqual(self.solid(drop=["crumb"])["thrown"], 0)
        self.assertEqual(self.solid(split=[{"from": "crumb", "to": None, "above": 5}])["thrown"], 0)


if __name__ == "__main__":
    unittest.main()
