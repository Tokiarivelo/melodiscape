"""Nofy: a face that keeps the profile it was measured on, and a skin that does not depend on how the mesh is cut in blocks."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

AI = Path(__file__).resolve().parents[1] / "ai"
sys.path.insert(0, str(AI))
from morpho.cast import gen18  # noqa: E402


class Nofy(unittest.TestCase):
    def test_the_profile_is_the_photographs(self):
        """How far the tip of the nose, the lips and the chin stand out, at the height each has on the photograph."""
        S = json.loads((AI / "morpho/cast/gen18-face.json").read_text())["shares"]
        y = np.arange(-190, -90, 0.5)
        line = {}
        for k in ("tip", "upper", "mouth", "lower", "chin"):
            z = -S[k][1] * gen18.FACE_HIGH - gen18.LOWER
            d = gen18.FACE.skin_field(np.c_[0 * y, y, 0 * y + z])
            line[k] = -y[np.flatnonzero(d < 0)[0]]
        self.assertGreater(line["tip"], max(line["upper"], line["lower"]) + 5)                                       # the nose leads
        self.assertGreater(min(line["upper"], line["lower"]), line["mouth"])                                         # the line between the lips lies in
        self.assertLess(abs((line["tip"] - line["chin"]) / gen18.FACE_HIGH - (S["tip"][0] - S["chin"][0])), 0.05)

    def test_blocks_of_the_mesh_agree(self):
        """A block behind the face used to skip the cut under the jaw: a thorn of skin beside the neck."""
        far = np.array([(x, y, z) for x in (-60, -45, 0, 45) for y in (-38, -30, -10) for z in (-124, -132, -140, -146)], float)
        near = np.array([(0, -120, -20), (10, -118, -60)], float)
        np.testing.assert_allclose(gen18.FACE.skin_field(far), gen18.FACE.skin_field(np.r_[far, near])[:len(far)], atol=1e-9)

    def test_the_cheek_is_free(self):
        """No side lock starts nearer to the face than on the photograph: 60 degrees from the front at the eyes' height."""
        for k, c in gen18.locks().items():
            if k[0] in "rl":
                p = c[np.abs(c[:, 2] - 20).argmin()]
                self.assertGreater(np.degrees(np.arctan2(abs(p[0]), 34 - p[1])), 60, k)

    def test_no_slit_behind(self):
        """The two last locks meet at the back: with a wider step the last one was missing and a dark slit showed."""
        side = {k[0]: max(np.degrees(np.arctan2(abs(p[0]), 34 - p[1])) for n, c in gen18.locks().items() if n[0] == k[0] for p in c[np.abs(c[:, 2] - 20) < 40]) for k in "rl"}
        self.assertGreater(min(side.values()), 174)


if __name__ == "__main__":
    unittest.main()
