"""Poses written once, worn by every character.

A pose is a dict of channels; what it does not name keeps its last value. Limbs are given as directions, not joint angles, so a figure modelled with a fist on its
hip and one with its arms down make the same punch. Lengths are in figure heights (feet to crown about 1); degrees.
  at (x, y, z)      the hips moved, in the turned frame       slide (x, z)   where the figure stands on the stage
  turn y            the whole figure turned to its left       hips, chest, head (pitch, yaw, roll)   forward, to its left, leaning to its left; each on top of the one before
  arm_r, arm_l      (swing, plane, swing, plane) of the upper arm then the forearm, in the chest's frame: swing 0 hangs, 90 level, 180 up; plane 0 forward, 90 outwards,
                    180 back, negative across the body. REST gives back the modelled pose, or the `stance` of the skeleton
  hand_r, hand_l    (pitch, yaw, roll) of the wrist           grip_r, grip_l   (how much 0-1, pitch, yaw, roll): the hand and what it holds, turned in the figure's frame
  fingers_r, fingers_l   (index, middle, ring, little, thumb), or one number for all: 0 open as modelled, 1 a fist, below 0 stretched
  foot_r, foot_l    (x, y, z, pitch) of the foot from its place; knees bend by themselves        tuck   0-1: the feet leave the ground with the hips
  squash s          taller (+) or flatter (-), the volume kept      grow g   the whole figure larger or smaller; -1: not there yet
  roll_NAME a       a wheel turned about its own axle (`axles` of the skeleton), degrees
  free_NAME         (how much 0-1, x, y, z, pitch, yaw, roll): a joint let go, placed in the stage's frame (a thrown hammer)
"""
import numpy as np

from .skeleton import ARM, BODY, CHEST, HEAD, LEG, MOVER, ROOT, SIDE, SPINE
from .turns import about, angles_of, between, euler, inv, mul, nlerp, spin, towards, unit

REST = "rest"
SIZE = dict(at=3, slide=2, turn=1, hips=3, chest=3, head=3, arm_r=4, arm_l=4, hand_r=3, hand_l=3, grip_r=4, grip_l=4, fingers_r=5, fingers_l=5, foot_r=4, foot_l=4, tuck=1, squash=1, grow=1)
LAG = dict(chest=0.02, head=0.045, arm_r=0.03, arm_l=0.03, hand_r=0.06, hand_l=0.06, fingers_r=0.05, fingers_l=0.05)        # what hangs further out follows later


def size_of(k):
    return SIZE[k] if k in SIZE else 1 if k[:5] == "roll_" else 7


def rest_of(rig, k):
    if k in rig.stance:
        return rig.stance[k]
    if k in ("arm_r", "arm_l"):
        j, s = ARM[k[-1]], SIDE[k[-1]]
        return np.r_[angles_of(rig.rest[j + 1] - rig.rest[j], s), angles_of(rig.rest[j + 2] - rig.rest[j + 1], s)]
    if k[:8] == "fingers_":
        return np.full(5, rig.curl.get(k[-1], 0.0))
    return np.zeros(size_of(k))


def back_out(t):
    return 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2


EASE = dict(io=lambda t: t * t * (3 - 2 * t), lin=lambda t: t, out=lambda t: 1 - (1 - t) ** 3, snap=lambda t: 1 - (1 - t) ** 5, over=back_out, hold=lambda t: 0 * t, **{"in": lambda t: t ** 3})


def bake(rig, keys, length, fps=30, lag=True):
    """keys: [(time, pose, ease of the way to it)], each one complete: what a key does not name holds. Returns channel -> (T, k)."""
    T = int(round(length * fps)) + 1
    t = np.arange(T) / fps
    keys = sorted(keys, key=lambda k: k[0])
    names = sorted(set(SIZE) | {c for _, p, *_ in keys for c in p})
    out = {}
    for c in names:
        now, val = rest_of(rig, c), []
        for _, p, *_ in keys:
            if c in p:
                now = rest_of(rig, c) if isinstance(p[c], str) else np.atleast_1d(np.array(p[c], float))
                if c[:8] == "fingers_" and len(now) == 1:
                    now = np.repeat(now, 5)
                if len(now) != size_of(c):
                    raise ValueError("%s wants %d numbers" % (c, size_of(c)))
            val.append(now)
        x = np.repeat(val[0][None], T, 0).astype(float)
        s = np.maximum(t - (LAG.get(c, 0) if lag else 0), 0)
        for (a, *_), (b, _, *e), u, v in zip(keys[:-1], keys[1:], val[:-1], val[1:]):
            k = (s >= a) & (s <= b) if b > a else s >= b
            r = EASE[e[0] if e else "io"](np.clip((s - a) / max(b - a, 1e-9), 0, 1))[:, None]
            x = np.where(k[:, None], u + (v - u) * r, x)
            x = np.where((s > b)[:, None], v, x)
        out[c] = x
    return out


def leg_frame(h, t, a, b, pole):
    """Two-bone reach from h towards t: the turns of both bones' frames, the knee, the ankle that is reached."""
    d = t - h
    n = np.linalg.norm(d, axis=-1, keepdims=True)
    e = d / (n + 1e-9)
    n = np.clip(n, abs(a - b) + 1e-4, (a + b) * 0.9995)
    x = (a * a - b * b + n * n) / (2 * n)
    y = np.sqrt(np.maximum(a * a - x * x, 0))
    p = unit(pole - (pole * e).sum(-1, keepdims=True) * e)
    knee = h + e * x + p * y
    return knee, h + e * n, p


def square(p, d):
    """The part of p at right angles to d."""
    return unit(p - (p * d).sum(-1, keepdims=True) * d)


def frame_turn(d0, p0, d1, p1):
    """The turn that takes direction d0 with its side p0 to d1 with p1."""
    q = between(np.broadcast_to(d0, d1.shape), d1)
    s = spin(q, np.broadcast_to(p0, d1.shape))
    a = np.degrees(np.arctan2((np.cross(s, p1) * d1).sum(-1), (s * p1).sum(-1)))
    return mul(about(d1, a), q)


def halfway(q):
    """Half of each turn of a track. The end of a clip is near the rest: signs are followed back from there, so that a limb that goes past half a circle does not make its half jump."""
    q = np.array(q, float)
    if q[-1, 3] < 0:
        q[-1] *= -1
    for i in range(len(q) - 2, -1, -1):
        if q[i] @ q[i + 1] < 0:
            q[i] *= -1
    return unit(q + [0, 0, 0, 1])


def back(u, u0):
    """How far a direction of the leg went behind the one it has at rest, in radians."""
    return np.arctan2(-u[..., 2], -u[..., 1]) - np.arctan2(-u0[2], -u0[1])


def drop(q, shin, ankle, most=8):
    """The turn, in the thigh, of cloth that falls from the knee: with the shin, but never further back than `most` degrees from hanging straight."""
    a = spin(mul(q, shin), np.broadcast_to(np.asarray(ankle, float), (len(q), 3)))
    over = np.maximum(np.degrees(back(a, ankle)) - most, 0)
    return mul(inv(q), mul(about((1, 0, 0), -over), mul(q, shin)))


def fall(q, shin, knee, ankle, front=0.25, wide=0.7):
    """How cloth hangs behind a leg, from the turns of the thigh and of the shin and the places of the knee and the ankle, each in its parent.
    It rests on what goes furthest back, the knee or the heel; when the leg goes forward it follows by a quarter (`front`), or it would lie under the floor of somebody who sits; it opens with the leg (`wide`)."""
    knee, foot = np.asarray(knee, float), np.asarray(knee, float) + ankle
    k = spin(q, np.broadcast_to(knee, (len(q), 3)))
    a = k + spin(mul(q, shin), np.broadcast_to(np.asarray(ankle, float), (len(q), 3)))
    out = lambda u: np.arctan2(u[..., 0], np.hypot(u[..., 1], u[..., 2]))
    t = np.maximum(back(k, knee), back(a, foot))
    t = np.degrees(np.where(t < 0, front * t, t))
    return mul(about((0, 0, 1), np.degrees(wide * (out(k) - out(knee)))), about((1, 0, 0), t))


def carried(yaw, hold=60):
    """How far the feet turn (degrees) when the hips do: not at all for a guard or a wind-up, up to `hold`; past it they go round with them, a whole turn for a whole turn. The legs would cross otherwise."""
    n = np.floor(np.abs(yaw) / 360)
    u = np.clip((np.abs(yaw) - 360 * n - hold) / (360 - 2 * hold), 0, 1)
    return np.sign(yaw) * 360 * (n + u * u * (3 - 2 * u))


def pole(way, d):
    """Where a knee points: `way`, and up as the leg rises in front (down as it rises behind). A kick above the level would turn the knee over."""
    a = (d * unit(way)).sum(-1, keepdims=True)
    return way + 2 * np.sign(a) * np.clip((np.abs(a) - 0.75) / 0.2, 0, 1) * [0, 1, 0]


def solve(rig, ch, springs=(), fps=30, loop=False):
    """World places (T, J, 3) and turns (T, J, 4) of a baked clip."""
    T, J = len(ch["at"]), len(rig.names)
    X, Q = np.zeros((T, J, 3)), np.zeros((T, J, 4))
    Q[..., 3] = 1
    R = rig.rest
    off = lambda j: R[j] - R[rig.parents[j]]
    slide = np.stack([ch["slide"][:, 0], 0 * ch["slide"][:, 0], ch["slide"][:, 1]], 1)
    turn = about((0, 1, 0), ch["turn"][:, 0])
    X[:, ROOT] = R[ROOT]
    X[:, MOVER] = R[MOVER] + slide
    Q[:, BODY] = mul(turn, euler(ch["hips"]))
    X[:, BODY] = X[:, MOVER] + spin(turn, off(BODY) + ch["at"])
    for j, r in ((SPINE, euler(ch["chest"] / 2)), (CHEST, euler(ch["chest"] / 2)), (HEAD, euler(ch["head"]))):
        p = rig.parents[j]
        X[:, j], Q[:, j] = X[:, p] + spin(Q[:, p], off(j)), mul(Q[:, p], r)
    for s, a in ARM.items():
        side, x = SIDE[s], ch["arm_" + s]
        for j, k in ((a, 0), (a + 1, 2)):
            u = angles_of(R[j + 1] - R[j], side)
            Q[:, j] = mul(Q[:, CHEST], mul(towards(x[:, k], x[:, k + 1], side), inv(towards(u[0], u[1], side))))
            p = rig.parents[j]
            X[:, j] = X[:, p] + spin(Q[:, p], off(j))
        X[:, a + 2] = X[:, a + 1] + spin(Q[:, a + 1], off(a + 2))
        held = mul(Q[:, a + 1], euler(ch["hand_" + s]))
        g = ch["grip_" + s]
        Q[:, a + 2] = nlerp(held, mul(turn, euler(g[:, 1:])), g[:, :1])
    feet = mul(turn, about((0, 1, 0), carried(ch["hips"][:, 1])))
    for s, a in LEG.items():
        f = ch["foot_" + s]
        A, B = np.linalg.norm(R[a + 1] - R[a]), np.linalg.norm(R[a + 2] - R[a + 1])
        X[:, a] = X[:, BODY] + spin(Q[:, BODY], off(a))
        goal = X[:, MOVER] + spin(feet, R[a + 2] - R[MOVER] + f[:, :3])
        goal[:, 1] += ch["tuck"][:, 0] * ch["at"][:, 1]
        goal += ch["tuck"] * spin(turn, ch["at"] * [1, 0, 1])
        way = np.array([0.3 * SIDE[s], 0, 1])
        k0, e0, p0 = leg_frame(R[a][None], R[a + 2][None], A, B, way[None])
        k1, e1, p1 = leg_frame(X[:, a], goal, A, B, pole(spin(feet, way), unit(goal - X[:, a])))
        d0, d1 = unit(k0 - R[a]), unit(k1 - X[:, a])
        Q[:, a] = frame_turn(d0[0], square(p0, d0)[0], d1, square(p1, d1))
        d0, d1 = unit(e0 - k0), unit(e1 - k1)
        Q[:, a + 1] = frame_turn(d0[0], square(p0, d0)[0], d1, square(p1, d1))
        X[:, a + 1] = X[:, a] + spin(Q[:, a], off(a + 1))
        X[:, a + 2] = X[:, a + 1] + spin(Q[:, a + 1], off(a + 2))
        Q[:, a + 2] = mul(feet, euler(np.stack([f[:, 3], 0 * f[:, 3], 0 * f[:, 3]], 1)))
    swing = {s[0]: s[1:] for s in springs}
    for j in range(LEG["l"] + 3, J):
        p, n = rig.parents[j], rig.names[j]
        X[:, j], Q[:, j] = X[:, p] + spin(Q[:, p], off(j)), Q[:, p]
        if j in rig.half:
            Q[:, j] = mul(Q[:, p], halfway(mul(inv(Q[:, p]), Q[:, rig.half[j]])))
            continue
        if j in rig.fall:
            a = rig.fall[j]
            Q[:, j] = mul(Q[:, p], fall(mul(inv(Q[:, p]), Q[:, a]), mul(inv(Q[:, a]), Q[:, a + 1]), off(a + 1), off(a + 2)))
            continue
        if j in rig.drop:
            a = rig.drop[j]
            b = rig.parents[a - 1]
            Q[:, j] = mul(Q[:, p], drop(mul(inv(Q[:, b]), Q[:, a - 1]), mul(inv(Q[:, a - 1]), Q[:, a]), off(a + 1)))
            continue
        if j in rig.flex:
            s, i, axis, closed = rig.flex[j]
            Q[:, j] = mul(Q[:, p], about(axis, closed * ch["fingers_" + s][:, i]))
            continue
        if n in swing:
            low = rig.tips[j][1] - 0.01                 # it was modelled just above the floor: so are the upper joints of a chain, that hold the lower ones off it
            Q[:, j] = hang(X[:, j], Q[:, p], rig.tips[j] - R[j], *swing[n][:3], fps, loop, low, *swing[n][3:])
        if "roll_" + n in ch:
            Q[:, j] = mul(Q[:, p], about(rig.axles[n], ch["roll_" + n][:, 0]))
        if "free_" + n in ch:
            w = ch["free_" + n]
            X[:, j] = X[:, j] + (w[:, 1:4] - X[:, j]) * w[:, :1]
            Q[:, j] = nlerp(Q[:, j], euler(w[:, 4:]), w[:, :1])
    return X, Q


def on_floor(c, tip, L, floor):
    """The end of a thing of length L held at c, kept above the floor: it lies down sideways, the way it was already leaning."""
    if tip[1] >= floor or c[1] <= floor:
        return tip
    way = tip - c
    way[1] = 0
    n = np.linalg.norm(way)
    way = way / n if n > 1e-4 else np.array([np.sign(c[0]) or 1.0, 0, 0])
    y = max(floor - c[1], -L)
    return c + way * np.sqrt(L * L - y * y) + [0, y, 0]


def hang(x, q, arm, gravity, damp, stiff, fps, loop, floor=-1e9, limit=180.0):
    """A swinging thing (lantern, cape): a weight at the end of `arm`, pulled down, held near its rest by `stiff`, that lands on
    the floor instead of going through it. Verlet steps, four per frame.
    limit: how many degrees it may leave its rest (cloth on a back does not come round to the front)."""
    L, T, n = np.linalg.norm(arm), len(x), 4
    still = mul(between(spin(q, arm), stiff * spin(q, arm) + [0, -gravity, 0]), q)        # where it rests
    dt, least = 1 / fps / n, np.cos(np.radians(limit))
    tip = x[0] + spin(mul(still[0], inv(q[0])), spin(q[0], arm))
    old = tip.copy()
    out = np.zeros((T, 4))
    order = ([0] * 20 + list(range(T))) if not loop else list(range(T - 1)) * 2 + list(range(T))
    for i, k in enumerate(order):
        b = order[i - 1] if i else k
        for m in range(1, n + 1):
            c, r = x[b] + (x[k] - x[b]) * m / n, nlerp(q[b], q[k], m / n)
            acc = np.array([0, -gravity, 0]) + stiff * (c + spin(r, arm) - tip)
            new = tip + (tip - old) * (1 - damp * dt) + acc * dt * dt
            way, home = unit(new - c), unit(spin(r, arm))
            if way @ home < least:
                side = unit(way - (way @ home) * home)
                way = least * home + np.sqrt(1 - least * least) * side
            new = on_floor(c, c + way * L, L, floor)
            old, tip = tip, new
        out[k] = mul(between(spin(q[k], arm), tip - x[k]), q[k])
    if not loop:                                                                        # calm at the end: the next clip starts from there
        k = np.clip((np.arange(T) - T + 1 + 0.7 * fps) / (0.7 * fps), 0, 1)[:, None]
        out = nlerp(out, still, k * k * (3 - 2 * k))
        tip = np.array([on_floor(c, c + v, L, floor) for c, v in zip(x, spin(out, arm))])
        out = mul(between(spin(out, arm), tip - x), out)
    return out


def tracks(rig, ch, X, Q):
    """Local tracks of the joints, for the file."""
    from .turns import smooth_signs
    out = {}
    s = ch["squash"][:, 0]
    for j, n in enumerate(rig.names):
        p = rig.parents[j]
        if p < 0:
            continue
        q = Q[:, j] if j == MOVER else mul(inv(Q[:, p]), Q[:, j])
        t = X[:, j] - X[:, p] if p == ROOT else spin(inv(Q[:, p]), X[:, j] - X[:, p])
        out[n, "rotation"] = smooth_signs(unit(q))
        if np.abs(t - (rig.rest[j] - rig.rest[p])).max() > 1e-5 or j in (MOVER, BODY):
            out[n, "translation"] = t
    g = np.maximum(1 + ch["grow"][:, 0], 1e-4)
    if np.abs(s).max() > 1e-6 or np.abs(g - 1).max() > 1e-6:
        w = 1 / np.sqrt(1 + s)
        out["mover", "scale"] = np.stack([w * g, (1 + s) * g, w * g], 1)
    return out
