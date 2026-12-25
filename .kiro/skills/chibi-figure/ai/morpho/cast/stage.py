"""What every character shares: solids of revolution and of section, wrinkles, posed hands, the scene and its shots.

Figure frame of `kit`: x = image right, y = depth (front negative), z = up, the soles at z = 0.
"""
import json
import math
import time

import bpy  # noqa: I001
import numpy as np

from .. import cloth, figure, hand
from ..kit import V, chain, evaluate, grad, grid_faces, mesh, pchip, relax, smooth01, spline, tubes
from ..paint import srgb, to_linear


def rgb(*c):
    return to_linear(srgb(*c))


def rot(x=0, y=0, z=0):
    """Rotation matrix, degrees, applied x then y then z (columns = the turned axes)."""
    a, b, c = map(math.radians, (x, y, z))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


def frame(d, up=(0, 0, 1)):
    """Turned axes whose third one is d."""
    d = V(*d) / np.linalg.norm(d)
    x = np.cross(up, d)
    if np.linalg.norm(x) < 1e-6:
        x = V(1, 0, 0)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(d, x), d], 1)


def local(P, c, R=None):
    q = P - V(*c)
    return q if R is None else q @ R


def box(P, c, h, r=2.0, R=None):
    """Rounded box: h = half sizes, r = the edge's radius."""
    q = np.abs(local(P, c, R)) - (V(*h) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r


def disc(P, c, R, r, h, e=1.5):
    """Round plate of radius r, half thickness h, along R's third axis."""
    q = local(P, c, R)
    a = np.stack([np.hypot(q[:, 0], q[:, 1]) - r + e, np.abs(q[:, 2]) - h + e], 1)
    return np.linalg.norm(np.maximum(a, 0), axis=1) + np.minimum(a.max(1), 0) - e


def ring(P, c, R, r, t, flat=1.0):
    q = local(P, c, R)
    return np.hypot(np.hypot(q[:, 0], q[:, 1]) - r, q[:, 2] * flat) - t


def column(P, rows, n=2.3):
    """A body by its sections: rows (z, cx, cy, rx, ry), super-ellipse of exponent n, ends cut flat."""
    a = np.array(sorted(rows), float)
    z = P[:, 2]
    s = pchip(a[:, 0], a[:, 1:], z)
    u, v = np.abs(P[:, 0] - s[:, 0]) / s[:, 2], np.abs(P[:, 1] - s[:, 1]) / s[:, 3]
    k = (u ** n + v ** n) ** (1 / n) + 1e-9
    d = (k - 1) * np.hypot(P[:, 0] - s[:, 0], P[:, 1] - s[:, 1]) / k
    d = np.where(k < 0.3, -0.7 * np.minimum(s[:, 2], s[:, 3]), d)
    return np.maximum(d, np.maximum(a[0, 0] - z, z - a[-1, 0]))


def ridge(P, scale, seed=0, stretch=(1, 1, 1)):
    """Cloth wrinkles, 0..1: soft crests along one direction (a small stretch lengthens them)."""
    from ..kit import noise
    return (1 - np.abs(np.clip(noise(P * V(*stretch), scale, seed), -1, 1))) ** 2


def lathe(prof, c=(0, 0, 0), n=160, R=None):
    """Closed solid of revolution from its profile [(r, z)...] bottom to top. Returns verts, faces, caps."""
    p = np.array(prof, float)
    a = 2 * np.pi * np.arange(n) / n
    v = np.stack([p[:, :1] * np.cos(a), p[:, :1] * np.sin(a), np.repeat(p[:, 1:], n, 1)], -1).reshape(-1, 3)
    q = grid_faces(n, len(p), True)
    v = np.r_[v, [[0, 0, p[0, 1]]], [[0, 0, p[-1, 1]]]]
    i, j, t = np.arange(n), (np.arange(n) + 1) % n, (len(p) - 1) * n
    f = np.r_[np.stack([j, i, 0 * i + n * len(p)], 1), np.stack([t + i, t + j, 0 * i + n * len(p) + 1], 1)]
    return (v if R is None else v @ R.T) + V(*c), q, f


def tube(pts, r, n=40, sides=10):
    """One cord through points; r a number or one radius per point."""
    p = np.array(pts, float)
    r = np.broadcast_to(r, len(p))
    s = spline(np.c_[p, r], n)
    s[[0, -1], 3] *= 0.3
    return tubes(s[None, :, :3], s[None, :, 3], sides)


HAND_AT = V(164.5 + cloth.CX, -6, 330)
POSES = dict(half=(hand.FINGERS, hand.THUMB), fist=(hand.FIST, hand.FIST_THUMB), open=(hand.OPEN, hand.OPEN_THUMB))


def posed_hand(P, wrist, R, s=1.0, side=1, fist=False, pose=None):
    """`hand.skin` at a wrist: R's third axis points up the forearm, its second one to the back of the figure."""
    q = local(P, wrist, R) / s
    q[:, 0] *= side
    return hand.skin(q + HAND_AT, *POSES[pose or ("fist" if fist else "half")]) * s


def finger_joints(wrist, R, s=1.0, side=1, pose="open"):
    """Where the fingers bend, in the figure's frame, for a rig: index to little finger, then the thumb, four points each."""
    f, t = POSES[pose]
    q = np.array([[p[:3] for p in J] for J in [*f, t]], float) - (164.5, -6, 330)
    return (q * [side, 1, 1] * s) @ R.T + V(*wrist)


def hand_colour(P, wrist, R, s, base, side=1, pose="half"):
    q = local(P, wrist, R) / s
    q[:, 0] *= side
    return hand.colour(q + HAND_AT, base, *POSES[pose])


def mix(c, m, col):
    """Paints col over c where the mask m is 1."""
    c += np.asarray(m, float)[:, None] * (np.asarray(col) - c)
    return c


def print_on(P, path, x0, z0, box, ok, scale=1.0):
    """A flat print read on the sheet: (mask, colour) at figure points; ok(rgb) says which pixels are ink."""
    from PIL import Image
    from scipy import ndimage as nd
    im = np.asarray(Image.open(path).convert("RGB"), float) / 255
    u, v = x0 + P[:, 0] / scale, z0 - P[:, 2] / scale
    ink = ok(im[..., 0], im[..., 1], im[..., 2]).astype(float)
    g = [nd.map_coordinates(ink, [v, u], order=1)] + [nd.map_coordinates(im[..., i], [v, u], order=1) for i in range(3)]
    inside = (u > box[0]) & (u < box[2]) & (v > box[1]) & (v < box[3])
    return smooth01((g[0] - 0.25) / 0.5) * inside, to_linear(np.stack(g[1:], 1))


def wash(field, v, k):
    """How open the surface is at each vertex, read on the field itself along the normal: 1 on crests, 1 - k in creases."""
    n = grad(field, v)
    o = np.mean([np.clip(evaluate(field, v + n * h) / h, 0, 1) for h in (5, 12, 26)], 0)
    return 1 - k * smooth01((0.97 - o) / 0.42)


class Stage:
    def __init__(self, parts=()):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.t0, self.parts, self.only, self.skip = time.time(), parts, (), ()        # only, skip: beginnings of names, to build one piece again or to share the work

    def want(self, k):
        return not self.parts or k in self.parts

    def takes(self, name):
        return (not self.only or name.startswith(tuple(self.only))) and not (self.skip and name.startswith(tuple(self.skip)))

    def vol(self, name, field, lo, hi, step, col, mat, smooth=2, ao=0.0):
        """Meshes a field; col is a colour or a function of the vertices; ao darkens the hollows (paint wash)."""
        if not self.takes(name):
            return None
        v, f = mesh(field, lo, hi, step)
        v = relax(v, f, smooth) if smooth else v
        c = col(v) if callable(col) else col
        return figure.add(name, v, f, c * wash(field, v, ao)[:, None] if ao else c, mat)

    def solid(self, name, parts, col, mat):
        if not self.takes(name):
            return None
        v, *f = parts
        o = figure.add(name, v, f, col(v) if callable(col) else col, mat)
        figure.recalc(o)
        return o

    def say(self, s):
        print("%6.1f s  %s" % (time.time() - self.t0, s), flush=True)

    def save(self, out, shots, who=""):
        bpy.context.scene["shots"] = json.dumps(shots)
        bpy.context.scene["cast"] = who
        bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
        self.say("saved " + out)


__all__ = ["V", "box", "chain", "column", "disc", "evaluate", "frame", "lathe", "local", "mix", "print_on", "rgb", "ridge", "ring", "rot", "tube"]
