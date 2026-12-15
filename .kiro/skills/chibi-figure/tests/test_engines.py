"""Spec 19 requirement 2.1: engine adapters behind one interface (no engine is run here)."""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pipeline", "engines"))
from PIL import Image  # noqa: E402

import base  # noqa: E402
import hunyuan_space  # noqa: E402
import prep  # noqa: E402
import run  # noqa: E402


def figure(w, h, head_w, size=(600, 800), top=50):
    """A white canvas with an alpha figure: a `head_w` wide head over a `w` wide body, `h` tall."""
    im = Image.new("RGBA", size)
    x0 = (size[0] - w) // 2
    hx0 = (size[0] - head_w) // 2
    for y in range(top, top + h):
        a, b = (hx0, hx0 + head_w) if y < top + h // 3 else (x0, x0 + w)
        for x in range(a, b):
            im.putpixel((x, y), (90, 130, 80, 255))
    return im


class CheckViews(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.png = os.path.join(self.tmp.name, "a.png")
        Image.new("RGBA", (4, 4)).save(self.png)

    def tearDown(self):
        self.tmp.cleanup()

    def test_front_required(self):
        self.assertIn("needs the 'front' view", " ".join(base.check_views(base.ENGINES["hunyuan2mv-space"],
                                                                           {"back": self.png})))

    def test_single_view_engine_refuses_back(self):
        self.assertTrue(base.check_views(base.ENGINES["triposr"], {"front": self.png, "back": self.png}))

    def test_unknown_view_and_missing_file(self):
        p = base.check_views(base.ENGINES["hunyuan2mv-space"], {"front": "/nope.png", "top": self.png})
        self.assertEqual(len(p), 2)

    def test_valid_set(self):
        self.assertEqual(base.check_views(base.ENGINES["hunyuan2mv-space"], {"front": self.png, "back": self.png}), [])


class ApprovalGate(unittest.TestCase):
    def test_cloud_engine_needs_approval(self):
        with tempfile.TemporaryDirectory() as d:
            png = os.path.join(d, "f.png")
            Image.new("RGBA", (4, 4)).save(png)
            err = io.StringIO()
            with contextlib.redirect_stderr(err), self.assertRaises(SystemExit):
                run.main(["hunyuan2mv-space", d, "--view", f"front={png}"])
            self.assertIn("--approved", err.getvalue())

    def test_local_engine_needs_no_approval_flag(self):
        self.assertFalse(base.ENGINES["triposr"].sends_images)


class Prepare(unittest.TestCase):
    def test_front_fills_canvas_and_views_share_top(self):
        out, _ = prep.prepare({"front": figure(200, 600, 150), "back": figure(100, 300, 75)}, size=512)
        f, b = prep.bbox(out["front"]), prep.bbox(out["back"])
        self.assertAlmostEqual(f[3] - f[1], 512 * 0.88, delta=2)
        self.assertEqual(f[1], b[1])
        self.assertAlmostEqual(b[3] - b[1], f[3] - f[1], delta=2)     # height mode: same height

    def test_top_width_keeps_head_width_when_bottom_is_lost(self):
        front = figure(200, 600, 150)
        back = figure(200, 450, 150).crop((0, 0, 600, 50 + 450))       # same figure, bottom cut off
        out, _ = prep.prepare({"front": front, "back": back}, size=512, scale_by="top-width")
        self.assertAlmostEqual(prep.top_width(out["back"]), prep.top_width(out["front"]), delta=2)

    def test_front_required(self):
        with self.assertRaises(ValueError):
            prep.prepare({"back": figure(10, 10, 5)})


class SpaceOutput(unittest.TestCase):
    def test_update_dict_and_plain_path(self):
        self.assertEqual(hunyuan_space.remote_path([{"value": "/tmp/g/x.glb", "__type__": "update"}]), "/tmp/g/x.glb")
        self.assertEqual(hunyuan_space.remote_path(["/tmp/g/y.glb", "", {}]), "/tmp/g/y.glb")

    def test_bad_output(self):
        with self.assertRaises(ValueError):
            hunyuan_space.remote_path([{"value": None}])

    def test_file_urls(self):
        self.assertTrue(all(u.startswith("https://tencent-hunyuan3d-2mv.hf.space/") and u.endswith("=/tmp/x.glb")
                            for u in hunyuan_space.file_urls("/tmp/x.glb")))


if __name__ == "__main__":
    unittest.main()
