"""Rotations as unit quaternions (x, y, z, w), arrays of any length. Degrees in, right-handed, y up."""
import numpy as np


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def about(axis, deg):
    a = np.radians(np.asarray(deg, float))[..., None] / 2
    axis = unit(np.asarray(axis, float))
    return np.concatenate([np.broadcast_to(axis, a.shape[:-1] + (3,)) * np.sin(a), np.cos(a)], -1)


def mul(a, b):
    a, b = np.broadcast_arrays(a, b)
    av, bv, aw, bw = a[..., :3], b[..., :3], a[..., 3:], b[..., 3:]
    return np.concatenate([aw * bv + bw * av + np.cross(av, bv), aw * bw - (av * bv).sum(-1, keepdims=True)], -1)


def inv(q):
    return q * [-1, -1, -1, 1]


def spin(q, v):
    """The vector v turned by q."""
    q, v = np.asarray(q, float), np.asarray(v, float)
    a, v = np.broadcast_arrays(q[..., :3], v)
    u = 2 * np.cross(a, v)
    return v + q[..., 3:] * u + np.cross(a, u)


def euler(pyr):
    """Pitch (positive: bows to the front), yaw (positive: turns to its left), roll (positive: leans to its left), in degrees."""
    p, y, r = np.moveaxis(np.asarray(pyr, float), -1, 0)
    return mul(mul(about((0, 1, 0), y), about((1, 0, 0), p)), about((0, 0, 1), -r))


def between(a, b):
    """The shortest turn that brings direction a onto direction b."""
    a, b = np.broadcast_arrays(unit(np.asarray(a, float)), unit(np.asarray(b, float)))
    w = 1 + (a * b).sum(-1, keepdims=True)
    q = np.concatenate([np.cross(a, b), w], -1)
    flat = w[..., 0] < 1e-6
    if np.any(flat):
        q[flat] = (1, 0, 0, 0)
    return unit(q)


def towards(swing, plane, side):
    """A limb's turn from hanging straight down: raised by `swing` degrees in the vertical plane at `plane` degrees (0 to the front, 90 away from the body,
    180 to the back). Continuous everywhere but straight up; side: -1 for the figure's right limb, 1 for its left one."""
    a = np.radians(np.asarray(plane, float))
    axis = np.stack([-np.cos(a), 0 * a, side * np.sin(a)], -1)                              # down x way
    return about(axis, swing)


def angles_of(d, side):
    """(swing, plane) of a direction."""
    d = unit(np.asarray(d, float))
    return np.array([np.degrees(np.arccos(np.clip(-d[1], -1, 1))), np.degrees(np.arctan2(d[0] * side, d[2]))])


def nlerp(a, b, k):
    b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b)
    return unit(a + (b - a) * k)


def smooth_signs(q):
    """The same turns, each quaternion on the side of the one before: a player blends the short way."""
    s = np.sign((q[1:] * q[:-1]).sum(-1))
    s[s == 0] = 1
    return q * np.concatenate([[1], np.cumprod(s)])[:, None]
