"""Eye modeller: both eyes measured on the face panel (dark blobs beside the centre line, at the eye row), then a
shallow socket under the brow and the eyeball's dome inside it, as a relief on the skull's front.

measure(g): per eye its centre (y, share) and half sizes in head units; the profile's eye row is the share (the
face panel's eye row maps onto it). relief(): socket -depth x gaussian at 1.6 x the eye, dome +ball x the eye's
ellipse; only on the front (X ahead of the slice centre). The iris, lids and highlights are the projected photo.
"""
import numpy as np


def measure(g):
    from scipy import ndimage as ndi
    eyes = []
    er = g.F["eye"]
    for side in (-1, 1):
        dark = (g.fL < 30) & g.fm
        y0, y1 = int(er - 0.06 * g.fhh), int(er + 0.06 * g.fhh)
        x0, x1 = (int(g.cx - 0.3 * g.fhh), int(g.cx - 0.03 * g.fhh)) if side < 0 else \
            (int(g.cx + 0.03 * g.fhh), int(g.cx + 0.3 * g.fhh))
        sub = np.zeros_like(dark)
        sub[y0:y1, x0:x1] = dark[y0:y1, x0:x1]
        lab, n = ndi.label(sub)
        if not n:
            continue
        k = 1 + int(np.argmax(ndi.sum(sub, lab, range(1, n + 1))))
        ys, xs = np.nonzero(lab == k)
        cy, cxx = ys.mean(), xs.mean()
        eyes.append({"y": (cxx - g.cx) / g.fhh, "s": g.f2p(g.fs(cy)),
                     "ry": max((xs.max() - xs.min()) / 2, 2) / g.fhh, "rz": max((ys.max() - ys.min()) / 2, 2) / g.fhh})
    g.eyes = eyes
    return eyes


def relief(g, X, Y, s, z, socket=0.010, ball=0.008):
    d = np.zeros(X.shape)
    for e in g.eyes:
        dz = (s - e["s"]) / (1.6 * e["rz"])
        if abs(dz) > 3:
            continue
        dy = (Y - e["y"]) / (1.6 * e["ry"])
        d -= socket * np.exp(-(dy ** 2 + dz ** 2))
        r1 = ((Y - e["y"]) / e["ry"]) ** 2 + ((s - e["s"]) / e["rz"]) ** 2
        d += ball * np.clip(1 - r1, 0, 1) ** 1.5          # a soft mound under the lids (a dome's sqrt edge read as a disc)
    front = X > float(np.interp(s, g.S, g.xc))
    return d * front
