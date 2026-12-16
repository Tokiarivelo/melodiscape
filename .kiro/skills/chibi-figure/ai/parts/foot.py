"""Foot modeller: the shoe (a chibi foot is its shoe) from the shoe rows of the front panel.

Shoe rows: from the ankle down to the soles (the plinth's top). Width = the widest leg run there; length = `ratio`
x width (a toddler's sneaker is about 1.45 times as long as it is wide; 1.9 made flat slabs), toe forward of the ankle by
`toe` of the length; height from the rows. Upper: the sole's outline seen from above (a
superellipse, round toe and heel) under a top rising from a low toe box to the instep, plus an ankle collar of the
leg's radius (inside the trouser hem); sole: the same outline 5 % wider, 0.22 of the height, the upper sunk into it.
"""
import numpy as np



def measure(f, side, xc, ratio=1.45, toe=0.2, under=0.05):
    rows = np.arange(f.ankle, f.plinth_top)
    w = f.leg_w[rows, side]
    c = f.leg_c[rows, side]
    ok = np.isfinite(w)
    if not ok.any():
        return None
    hw = float(np.nanmax(w)) / f.hh
    yc = f.y(float(np.nanmedian(c[ok])))
    zt, zb = f.z(f.ankle) + under, f.sole                          # the upper goes up under the trouser hem
    L = ratio * 2 * hw
    # the ankle collar's radius: the leg's at the ankle row (the trousers' hem), so the upper stays inside them
    la = f.leg_w[max(f.ankle - 3, 0):f.ankle + 1, side]
    ra = float(np.nanmedian(la)) / f.hh if np.isfinite(la).any() else 0.8 * hw
    return {"y": yc, "hw": hw, "z_top": zt, "z_bot": zb, "len": L, "x": xc + toe * L, "ankle_x": xc,
            "ankle_r": min(0.85 * ra, 0.9 * hw)}


def _plan(s, X, Y, scale=1.0, n=2.4):
    """The sole's outline seen from above: a superellipse, round at the toe and the heel (a rounded box read as a
    sausage with flat ends)."""
    a, b = s["len"] / 2 * scale, s["hw"] * scale
    q = (np.abs((X - s["x"]) / a) ** n + np.abs((Y - s["y"]) / b) ** n) ** (1 / n)
    return (1 - q) * min(a, b)


def _smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def margin(s, X, Y, z, part="shoe"):
    if s is None or z > s["z_top"] + 0.02 or z < s["z_bot"] - 0.01:
        return np.full(X.shape, -1.0)
    h = s["z_top"] - s["z_bot"]
    hs = 0.22 * h                                                  # the sole: a white rim, a quarter of the height
    if part == "sole":
        m = _plan(s, X, Y, 1.05)
        return _smin(_smin(m, (s["z_bot"] + hs) - z, 0.008), z - s["z_bot"], 0.004)
    # the upper: the plan outline under a top rising from a low toe box (0.5 of the upper's height at the toe) to the
    # instep, softened at its edge; plus the ankle collar (the leg's radius: at the shoe's width it stood out of the
    # trousers as a ball above each shoe)
    hu = h - hs
    front = s["x"] + s["len"] / 2
    u = np.clip((front - X) / s["len"], 0, 1)
    top = s["z_bot"] + hs + hu * (0.5 + 0.25 * u * u * (3 - 2 * u))
    m = _smin(_plan(s, X, Y, 0.98), top - z, 0.03)
    m = _smin(m, z - (s["z_bot"] + 0.6 * hs), 0.004)              # down into the sole, no gap
    r = s.get("ankle_r", 0.8 * s["hw"])
    ax = s.get("ankle_x", s["x"] - 0.2 * s["len"])
    col = r - np.sqrt((X - ax) ** 2 + (Y - s["y"]) ** 2)
    col = np.minimum(col, s["z_top"] + 0.02 - z)
    k = 0.03
    hh = np.clip(0.5 + 0.5 * (col - m) / k, 0, 1)                 # smooth union
    return col * hh + m * (1 - hh) + k * hh * (1 - hh)
