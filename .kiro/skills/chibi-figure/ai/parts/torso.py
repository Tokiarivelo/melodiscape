"""Torso modeller: the trunk from the collar to the hips, slice by slice.

Width per row from the front panel (figure.torso: the run holding the centre line, sleeves excluded; under the vest
the hips are the outer edges of the legs), smoothed; depth = `depth` x width (a toddler's trunk is round: 0.72; a
profile panel showing the chest replaces it, build_body --depth-from-sheet), centre `xc` (the chest's mid-depth on
the head's frame). The top (0.03 above the collar row) is rounded into the shoulders (the shoulders slope over 0.13 head, as a quarter circle, down from the
neck's half-width 0.13), the bottom closes under
the crotch. Slices are superellipses (n 2.4): a chibi trunk is a soft box, not a cylinder.
"""
import numpy as np

from .util import smooth1


def prepare(f, depth=0.72, xc=-0.02, cap=0.13, neck=0.13):
    rows = np.arange(len(f.torso))
    w = f.torso.copy()
    hip = np.nanmax(np.abs(f.leg_c - f.cx) + f.leg_w, 1) / f.hh       # under the vest: outer edges of the legs
    sel = (rows > f.hem) & (rows <= f.crotch + 0.06 * f.hh)
    w[sel] = np.where(np.isfinite(hip[sel]), hip[sel], np.nan)
    ok = np.isfinite(w) & (rows >= f.collar)
    first, last = rows[ok].min(), rows[ok].max()
    # above the armpit the vest's straps cover the top of the arms: that run is trunk + arm, and taken as the trunk it
    # stood as a flat slab over the arms (a shelf at the shoulders, the arms hanging under it). The trunk there is no
    # wider than the chest just under the armpit; the arm makes the shoulder's outer round
    z_rows = f.z(rows)
    chest_band = ok & (z_rows < f.z(f.collar) - 0.34) & (z_rows > f.z(f.collar) - 0.46)
    if chest_band.sum() > 3:
        chest = float(np.nanmedian(w[chest_band]))
        top = ok & (z_rows >= f.z(f.collar) - 0.34)
        w[top] = np.minimum(w[top], chest)
    w = smooth1(np.where(ok, w, np.nan), 0.04 * f.hh)
    zs = f.z(rows)
    f.trunk = {"z": zs, "w": w, "z_top": float(f.z(f.collar)) + 0.03, "z_bot": float(f.z(last)), "depth": depth,
               "xc": xc, "cap": cap, "neck": neck, "w_top": float(w[first])}
    return f.trunk


def margin(f, X, Y, z, n=2.4):
    t = f.trunk
    if z > t["z_top"] or z < t["z_bot"] - 0.08:
        return np.full(X.shape, -1.0)
    w = float(np.interp(-z, -t["z"], t["w"]))
    if z > t["z_top"] - t["cap"]:                                     # rounded into the shoulders
        u = (z - (t["z_top"] - t["cap"])) / t["cap"]
        w = max(t["neck"], w * np.sqrt(max(1 - u * u, 0.0)))
    if z < t["z_bot"]:                                                # closed under the crotch
        w *= np.sqrt(max(1 - ((t["z_bot"] - z) / 0.08) ** 2, 0.0))
    d = t["depth"] * w
    if w < 0.01:
        return np.full(X.shape, -1.0)
    df, db = d, d
    pr = t.get("profile")
    if pr is not None:                                                # the profile panel's chest, row by row
        zp, fr, bk = pr
        k = float(np.clip(min(zp.max() - z, z - zp.min()) / 0.05, 0, 1))   # blended in over 0.05 head at its ends
        if z <= zp.max() + 0.05 and z >= zp.min() - 0.05:
            zz = float(np.clip(z, zp.min(), zp.max()))
            df = (1 - k) * d + k * max(float(np.interp(zz, zp, fr)) - t["xc"], 0.02)
            db = (1 - k) * d + k * max(t["xc"] - float(np.interp(zz, zp, bk)), 0.02)
    dx = np.where(X >= t["xc"], df, db)
    q = (np.abs((X - t["xc"]) / dx) ** n + np.abs(Y / w) ** n) ** (1 / n)
    return (1 - q) * np.minimum(w, dx)
