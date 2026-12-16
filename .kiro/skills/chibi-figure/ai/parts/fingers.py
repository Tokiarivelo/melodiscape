"""Finger modeller: one finger as three phalanges (round cones) bending by `curl` degrees in total, chibi-chunky.

finger(base, direction, bend_axis, length, radius, curl): points base -> knuckles -> tip, each phalanx 0.42 / 0.32 /
0.26 of the length, radius tapering to 0.8 at the tip; the bend turns about bend_axis (the hand's side axis), so a
curled finger hooks toward the palm. Chibi rule: fingers are short and thick (radius ~ 0.2 x length), the thumb
shorter and thicker, set lower on the palm and turned toward the front.
"""
import numpy as np

from .sdf import chain


def rot(v, axis, deg):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    a = np.radians(deg)
    return v * np.cos(a) + np.cross(axis, v) * np.sin(a) + axis * (axis @ v) * (1 - np.cos(a))


def finger_points(base, direction, bend_axis, length, curl):
    pts = [np.asarray(base, float)]
    d = np.asarray(direction, float) / np.linalg.norm(direction)
    for share, bend in ((0.42, 0.2), (0.32, 0.4), (0.26, 0.4)):
        d = rot(d, bend_axis, curl * bend)
        pts.append(pts[-1] + d * length * share)
    return pts


def margin(X, Y, z, base, direction, bend_axis, length, radius, curl=30):
    pts = finger_points(base, direction, bend_axis, length, curl)
    if z > max(p[2] for p in pts) + radius or z < min(p[2] for p in pts) - radius:
        return np.full(X.shape, -1.0)
    return chain(X, Y, z, pts, [radius, radius * 0.95, radius * 0.88, radius * 0.8], k=0.006)
