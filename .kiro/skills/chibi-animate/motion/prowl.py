"""A figure that stands on two legs, on four paws: she creeps, gallops and pounces as a cat does. Its arms are not written as angles: a hand is given a place on the floor and the arm is found (`reach`).

    P = prowl.Prowl(SKELETON, HANDS)
    c.key(t, "io", **P.fours(at=(0, -0.05, -0.1), pitch=78, bend=0, right=(0.10, 0), left=(0.10, 0)))
    P.gallop(c, t0, t1, way)                            along the stage's x (way: time -> x), turned to it; every frame is a key
    P.act(c, body, limbs)                               stalk, wiggle, pounce, bat: the body by keys, each paw by the places of the floor it is put on: none slides
Places in figure heights, z ahead of her, from where she would stand; x is where a hand or a foot stands beside the middle line."""
import numpy as np

from . import pose, skeleton
from .feline import DUTY, paw_way
from .pose import LAG, leg_frame
from .skeleton import ARM, CHEST, ROOT, SIDE
from .turns import angles_of, inv, spin, unit

DOWN = -66                                                                              # pitch of a hand laid flat, fingers ahead


class Prowl:
    def __init__(self, spec, hands=None, wrist=0.050, wide=0.115):
        """wrist: height of the wrist over the floor when the hand is flat; wide: how far from the middle line a hand is put."""
        self.rig = skeleton.build(spec, hands or {})
        self.floor, self.wrist, self.wide = float(self.rig.rest[1, 1]), wrist, wide

    def fours(self, at=(0, -0.06, -0.10), pitch=78.0, bend=0.0, face=4.0, right=(0.16, 0.0), left=(0.16, 0.0), foot_r=(0, 0, 0, 0), foot_l=(0, 0, 0, 0), yaw=0.0, roll=0.0, look=0.0, tilt=0.0, low=0.0):
        """pitch: 90 is a level back; bend: + round, - hollow; face: where the nose points, + down; right, left: (z, height[, pitch]) of the hands; yaw, roll: of the hips alone (the wiggle); look, tilt: of the head;
        low: all of it lower by so much (off the plinth)."""
        p = dict(at=(at[0], at[1] - low, at[2]), hips=(pitch - bend, yaw, roll), chest=(2 * bend, -yaw, -roll), head=(face - pitch - bend, look, tilt), squash=0, tuck=0,
                 foot_r=(foot_r[0], foot_r[1] - low, *foot_r[2:]), foot_l=(foot_l[0], foot_l[1] - low, *foot_l[2:]))
        ch = pose.bake(self.rig, [(0, p)], 0, lag=False)
        X, Q = pose.solve(self.rig, ch)
        for s, h in (("r", right), ("l", left)):
            z, y, turn = (*h, DOWN)[:3]
            goal = np.array([self.wide * SIDE[s], self.floor + self.wrist + y - low, z])
            p["arm_" + s] = self.reach(X[0], Q[0], s, goal + [0, 0, self.rig.rest[ROOT, 2]])
            p["grip_" + s] = (1, turn, 0, 0)
        return p

    def reach(self, X, Q, s, goal):
        """(swing, plane, swing, plane) that bring the wrist to `goal`, the elbow behind and a little out."""
        j, R = ARM[s], self.rig.rest
        A, B = np.linalg.norm(R[j + 1] - R[j]), np.linalg.norm(R[j + 2] - R[j + 1])
        k, e, _ = leg_frame(X[j][None], goal[None], A, B, np.array([[0.55 * SIDE[s], 0.15, -1.0]]))
        back = inv(Q[CHEST])
        a, b = angles_of(spin(back, unit(k[0] - X[j])), SIDE[s]), angles_of(spin(back, unit(e[0] - k[0])), SIDE[s])
        return (*a, *b)

    def stride(self, phase, half, stride):
        """What `fours` wants at a phase of the gallop (0-1): the same order as a cat, hands down, back round, feet down ahead of them, a push, and nothing on the floor."""
        hand = paw_way([(0.0, half, 0, DOWN), (0.5 * DUTY, 0, 0, DOWN), (DUTY, -half, 0, DOWN + 30), (DUTY + 0.10, -half - 0.05, 0.07, 34), (0.52, 0.0, 0.13, 40), (0.74, half + 0.04, 0.17, -30), (0.90, half + 0.06, 0.07, -60)])
        foot = paw_way([(0.0, half, 0, 0), (0.5 * DUTY, 0, 0, 4), (DUTY, -half, 0, 34), (DUTY + 0.10, -half - 0.09, 0.07, 72), (0.50, -half - 0.02, 0.13, 78), (0.70, 0.02, 0.12, 34), (0.88, half + 0.03, 0.06, 0)])

        def limb(way, start):
            q = np.mod(phase - start, 1)
            z, y, turn = way(q)
            return (half - q * stride, 0.0, turn) if q < DUTY else (float(z), max(0.0, float(y)), float(turn))
        a = 2 * np.pi * phase
        r, l = limb(hand, 0.0), limb(hand, 0.13)
        fr, fl = limb(foot, 0.52), limb(foot, 0.62)
        return dict(at=(0, -0.045 + 0.040 * np.cos(2 * a - 4 * np.pi * 0.92) + 0.022 * np.cos(a - 2 * np.pi * 0.20), -0.12 + 0.045 * np.cos(a - 2 * np.pi * 0.46)), pitch=80 + 11 * np.cos(a - 2 * np.pi * 0.14), bend=8 + 19 * np.cos(a - 2 * np.pi * 0.42),
                    face=6 + 4 * np.cos(a), right=(0.17 + r[0], *r[1:]), left=(0.17 + l[0], *l[1:]), foot_r=(-0.012, fr[1], fr[0] - 0.02, fr[2]), foot_l=(0.012, fl[1], fl[0] - 0.02, fl[2]))

    def gallop(self, c, t0, t1, way, stride=1.0, low=lambda x: 0.0, fps=30, first=0.0):
        """Keys at every frame from t0 to t1: she runs along `way` (time -> x), turned to where it goes. Whatever follows later (`pose.LAG`) is written that much sooner, so that a hand does not slide."""
        side = np.sign(way(t1) - way(t0))
        half = 0.5 * DUTY * stride

        def frame(t):
            return self.fours(**self.stride(first + abs(way(t) - way(t0)) / stride, half, stride), low=low(way(np.clip(t, t0, t1))))
        soon = {}
        for t in np.arange(t0, t1 + 1e-6, 1 / fps):
            p = {}
            for ch in frame(float(t)):
                u = round(float(t) + LAG.get(ch, 0.0), 4)
                if u not in soon:
                    soon[u] = frame(u)
                p[ch] = soon[u][ch]
            c.key(round(float(t), 4), "lin", slide=(float(way(t)), 0), turn=90 * side, **p)
        return c


    def act(self, c, body, limbs, turn=90.0, low=lambda x: 0.0, arc=0.055, fps=30):
        """body: [(time, ease, dict(x=, at=, pitch=, bend=, face=, yaw=, roll=, look=, tilt=, squash=))], what is not named holds. limbs: right, left, foot_r, foot_l = [(time, x on the stage[, height[, pitch]])]: a paw
        goes from one place to the next in the time between two rows, lifted by `arc` when both are on the floor; two rows at one place hold it there while the body goes on."""
        base = dict(x=0.0, at=(0, -0.08, -0.1), pitch=78.0, bend=0.0, face=4.0, yaw=0.0, roll=0.0, look=0.0, tilt=0.0, squash=0.0)
        rows, now = [], base
        for t, ease, p in body:
            now = dict(now, **p)
            rows.append((t, ease, {k: np.atleast_1d(np.array(v, float)) for k, v in now.items()}))
        side = np.sign(turn)

        def between_(t):
            t = float(np.clip(t, rows[0][0], rows[-1][0]))
            for (a, _, u), (b, e, v) in zip(rows[:-1], rows[1:]):
                if t <= b:
                    r = pose.EASE[e](np.clip((t - a) / max(b - a, 1e-9), 0, 1))
                    return {k: u[k] + (v[k] - u[k]) * r for k in u}
            return rows[-1][2]

        def limb(n, t):
            w = [(r[0], r[1], r[2] if len(r) > 2 else 0.0, r[3] if len(r) > 3 else (DOWN if n in ("right", "left") else 0.0)) for r in limbs[n]]
            t = float(np.clip(t, w[0][0], w[-1][0]))
            for u, v in zip(w[:-1], w[1:]):
                if t <= v[0]:
                    q = np.clip((t - u[0]) / max(v[0] - u[0], 1e-9), 0, 1)
                    r = q * q * (3 - 2 * q)
                    up = arc * np.sin(np.pi * q) * (abs(v[1] - u[1]) > 0.01 and u[2] == 0 and v[2] == 0)
                    return [u[i] + (v[i] - u[i]) * r + (up if i == 2 else 0) for i in (1, 2, 3)]
            return list(w[-1][1:])

        def frame(t):
            b = between_(t)
            x = float(b["x"][0])
            k = {n: float(b[n][0]) for n in ("pitch", "bend", "face", "yaw", "roll", "look", "tilt")}
            for n in ("right", "left"):
                q = limb(n, t)
                k[n] = (side * (q[0] - x), q[1], q[2])
            for n, s in (("foot_r", -1), ("foot_l", 1)):
                q = limb(n, t)
                k[n] = (0.012 * s, q[1], side * (q[0] - x), q[2])
            p = self.fours(at=tuple(b["at"]), low=low(x), **k)
            return dict(p, squash=float(b["squash"][0]), slide=(x, 0.0), turn=turn)
        soon = {}
        for t in np.arange(rows[0][0], rows[-1][0] + 1e-6, 1 / fps):
            p = {}
            for ch in ("slide", "turn", "at", "hips", "chest", "head", "squash", "tuck", "foot_r", "foot_l", "arm_r", "arm_l", "grip_r", "grip_l"):
                u = round(float(t) + LAG.get(ch, 0.0), 4)
                if u not in soon:
                    soon[u] = frame(u)
                p[ch] = soon[u][ch]
            c.key(round(float(t), 4), "lin", **p)
        return c

__all__ = ["Prowl"]
