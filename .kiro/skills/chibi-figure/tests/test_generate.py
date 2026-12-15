"""Spec 19: the one-command pipeline (`pipeline/generate.py`) plans the right commands; nothing is run here."""
import io
import contextlib
import json
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pipeline"))
import generate  # noqa: E402


def args(out, **kw):
    base = dict(out=out, engine="hunyuan2mv-space", engine_raw="", paint_opt=[], approved=True, engine_view=["front=f", "back=b"],
                scale_by="top-width", decimate=200000, paint="f,b", prior="", name="doom", search=40, head_share=0.4)
    base.update(kw)
    return SimpleNamespace(**base)


REFS = {"f": ("f.png", -20.0, 0.0), "b": ("b.png", 180.0, 0.0), "lo": ("lo.png", -20.0, 0.0),
        "head": ("h.png", -90.0, 0.55)}
QA = {"views": {"ref_f": {"az": -19.0, "el": 6.0}, "ref_b": {"az": -170.0, "el": 18.0}}}


class Plan(unittest.TestCase):
    def test_parse_ref_with_and_without_top(self):
        self.assertEqual(generate.parse_ref("f=a@b.png@-20"), ("f", "a@b.png", -20.0, 0.0))
        self.assertEqual(generate.parse_ref("p=p.png@-90@0.55"), ("p", "p.png", -90.0, 0.55))

    def test_partial_view_is_painted_not_scored(self):
        self.assertEqual(generate.paint_views_from(QA, REFS, ["head"]), ["head=h.png@-90@0@0.55"])
        with tempfile.TemporaryDirectory() as d:
            full = generate.plan(args(d, paint="f,head"), REFS, 16.0, QA)
            self.assertFalse(any("h.png" in x for x in full["qa_shape"]))
            self.assertIn("--view=head=h.png@-90@0@0.55", full["paint"])

    def test_engine_raw_copies_the_mesh(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "raw.glb")
            open(src, "wb").write(b"glb")
            out = os.path.join(d, "run")
            with contextlib.redirect_stdout(io.StringIO()):
                generate.main([out, "--ref", "f=f.png@0", "--engine-view", "front=f", "--paint", "f",
                               "--engine-raw", src, "--only", "engine"])
            self.assertEqual(open(os.path.join(out, "engine", "raw_200000.glb"), "rb").read(), b"glb")

    def test_front_azimuth_from_inspection(self):
        self.assertEqual(generate.front_az_from({"ref_azimuth_deg": -4.0}, -20.0), 16.0)

    def test_paint_views_use_the_fitted_cameras(self):
        self.assertEqual(generate.paint_views_from(QA, REFS, ["f", "b"]), ["f=f.png@-19@6", "b=b.png@-170@18"])
        with self.assertRaises(KeyError):
            generate.paint_views_from(QA, REFS, ["lo"])

    def test_steps_appear_as_their_inputs_exist(self):
        with tempfile.TemporaryDirectory() as d:
            first = generate.plan(args(d), REFS)
            self.assertEqual(sorted(first), ["engine", "inspect"])
            eng = first["engine"]
            self.assertIn("--view=front=f.png", eng)
            self.assertIn("--view=back=b.png", eng)
            self.assertIn("--approved", eng)
            self.assertEqual(eng[-3:], ["--", "--scale-by", "top-width"])
            self.assertEqual(first["inspect"][first["inspect"].index("--ref") + 1], "f.png")   # first engine view
            full = generate.plan(args(d, prior="t.ply@110", paint_opt=["power=5"]), REFS, 16.0, QA)
            self.assertIn("--power=5", full["paint"])
            self.assertIn("--front-az", full["qa_shape"])
            self.assertIn("--view=f=f.png@-19@6", full["paint"])
            self.assertEqual(full["paint"][-3:-1], ["--prior", "t.ply@110"])
            self.assertTrue(full["qa_paint"][2].endswith("paint/doom.glb"))

    def test_unknown_reference_is_refused(self):
        err = io.StringIO()
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stderr(err), self.assertRaises(SystemExit):
            generate.main([d, "--ref", "f=f.png@0", "--engine-view", "front=x", "--paint", "f"])
        self.assertIn("unknown reference", err.getvalue())

    def test_dry_run_writes_nothing_but_the_folder(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "run")
            with contextlib.redirect_stdout(io.StringIO()):
                generate.main([out, "--ref", "f=f.png@0", "--engine-view", "front=f", "--paint", "f",
                               "--engine", "triposr", "--dry-run", "--only", "engine"])
            self.assertEqual(os.listdir(out), [])
            self.assertFalse(os.path.exists(os.path.join(out, "run.json")))


if __name__ == "__main__":
    unittest.main()
