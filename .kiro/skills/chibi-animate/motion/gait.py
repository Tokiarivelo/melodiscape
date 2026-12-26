"""How a small body with a big head goes on foot: a walk and a run worked out from where the feet are, frame by frame.

c.go(0.95, 2.6, (0, -1.0), (0, 0), 5)                  five steps and the one that brings the feet together, from one place of the stage to another
c.go(0, 1.04, (-2.3, 0), (-0.12, 0), 6, "run", moving=True)      already running when seen, not stopped at the end: the next pose brakes

The poses written by hand still count: what they say of the hips, the chest and the head is added to the gait (a careful man, a proud one), an arm named in `held` stays as they put it.
What makes it a walk, in the order it is worked out:
 1. the places of the feet, then when each one leaves and lands. A foot on the ground does not move. It lands on the heel, toes up; lies flat; the heel rises and it turns on the ball; it goes
    toes last, passes under the hip with the knee bent, and reaches out.
 2. the way of the body over them, without a jolt: slow to leave, slow to stop.
 3. the hips: the side of the leg in front goes forward, the side of the leg in the air hangs, the weight goes over the foot that carries.
 4. their height, from what the legs can reach: low when both feet are down, high over a straight leg. Never a number written by hand: a leg that is too short lifts the foot and the figure skates.
 5. the shoulders against the hips, the head still and level, the arms against the legs, the forearm late.
All sizes come from the skeleton: the same line of code walks a tall figure and a short one. Pure: the same frames whatever is asked first."""
from dataclasses import dataclass

import numpy as np

from .skeleton import ARM, BODY, LEG, MOVER, SIDE
from .turns import about, angles_of, euler, inv, spin


@dataclass(frozen=True)
class Style:
    both: float                                                                         # share of a step with both feet down; under 0, the share with none
    lead: float                                                                         # how far ahead of the hips a foot lands, in steps
    near: float                                                                         # how much nearer to the middle the feet are put
    land: float                                                                         # degrees, toes up, when it lands
    push: float                                                                         # degrees, heel up, when it goes
    lift: float                                                                         # height of the ankle when it passes, in ankle heights
    yaw: float                                                                          # degrees of the hips, then of the shoulders the other way
    back: float
    drop: float                                                                         # degrees: the hip of the free leg hangs
    sway: float                                                                         # the weight goes over the foot that carries, in half widths of the hips
    lean: float                                                                         # degrees forward
    arm: float                                                                          # degrees the arms swing, how much the elbow is bent, how far they hang from the body
    elbow: float
    away: float
    crouch: float                                                                       # share of the leg the hips are kept lower
    spring: float                                                                       # share of the leg the body goes up and down by itself (a run)


WALK = Style(0.24, 0.50, 0.42, -20, 46, 0.42, 11, 15, 5.0, 0.42, 5, 30, 20, 20, 0.020, 0.0)
RUN = Style(-0.34, 0.36, 0.62, -8, 62, 1.05, 14, 22, 4.0, 0.18, 6, 54, 86, 22, 0.06, 0.16)
SINK = 0.008                                                                            # how far the soft tip of a shoe may go in the floor
SIGN = 0.4                                                                              # before the first step, in steps: the weight goes over the foot that stays
STYLES = dict(walk=WALK, run=RUN, stroll=Style(0.28, 0.50, 0.40, -16, 38, 0.36, 9, 11, 4.5, 0.45, 1, 20, 14, 18, 0.015, 0.0),
              sneak=Style(0.34, 0.50, 0.40, -10, 42, 0.60, 7, 8, 3.0, 0.45, 9, 14, 34, 22, 0.10, 0.0))


def smooth(x, s):
    """A bell of s frames, the ends held."""
    if s < 0.3:
        return x
    n = int(np.ceil(3 * s))
    w = np.exp(-0.5 * (np.arange(-n, n + 1) / s) ** 2)
    return np.convolve(np.r_[np.full(n, x[0]), x, np.full(n, x[-1])], w / w.sum(), "valid")


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def sole(rig, s):
    """Under the ankle: how high it is, and where the heel, the ball and the toes are along the foot."""
    j = LEG[s] + 2
    toe = max(float(rig.tips[j][2] - rig.rest[j][2]), 0.05)
    return float(rig.rest[j][1] - rig.rest[MOVER][1]), -0.42 * toe, 0.56 * toe, toe


def turned(pitch, h, pivot):
    """Where the ankle goes, up and along, when the foot turns by `pitch` degrees (toes down) on a point of its sole."""
    a = np.radians(pitch)
    return h * np.cos(a) + pivot * np.sin(a) - h, pivot - pivot * np.cos(a) + h * np.sin(a)


def pivot(rig, ch, fps):
    """Who turns on the spot does it on one foot, not on two that slide: the ball of one foot goes under the body, the other foot leaves the ground and comes close. By how fast the figure turns, and only
    where the poses leave both feet at their place on the floor."""
    rate = np.gradient(ch["turn"][:, 0]) * fps
    k = np.clip(np.abs(smooth(rate, 0.05 * fps)) / 260 - 0.25, 0, 1) * np.clip(1 - 3 * ch["tuck"][:, 0], 0, 1) * np.clip(1 + ch["grow"][:, 0], 0, 1)
    k = k * np.clip(1.25 - np.abs(ch["at"][:, 1] - np.minimum(ch["at"][:, 1], 0)) / 0.04, 0, 1)
    for f in "rl":
        k = k * np.clip(1 - np.linalg.norm(ch["foot_" + f][:, :3], axis=1) / 0.05, 0, 1)
    left = np.arange(len(k)) / fps
    k = smooth(k, 0.05 * fps) * ease(np.minimum(left, left[-1] - left) / 0.15)
    if k.max() < 0.05:
        return ch
    on = "l" if rate[np.argmax(np.abs(rate))] > 0 else "r"                                 # to its left on the left foot
    for f, a in LEG.items():
        h, _, ball, toe = sole(rig, f)
        x = rig.rest[a + 2, 0]
        if f == on:
            up, along = turned(24.0 * k, h, ball)
            ch["foot_" + f] += np.stack([-0.85 * x * k, up, along - (rig.rest[a + 2, 2] + ball) * k, 24 * k], 1)
        else:
            ch["foot_" + f] += np.stack([-0.45 * x * k, 0.55 * h * k, -0.03 * k, 26 * k], 1)
    ch["at"][:, 1] += (turned(24.0, sole(rig, on)[0], sole(rig, on)[2])[0] * 0.75) * k
    return ch


def settle(rig, ch, fps):
    """A figure the poses move a little with both feet on the ground does not slide like a chessman: one foot goes, then the other. Fast lunges stay what they are."""
    turn = about((0, 1, 0), ch["turn"][:, 0])
    way = np.stack([ch["slide"][:, 0], 0 * ch["slide"][:, 0], ch["slide"][:, 1]], 1)
    at = {}
    for f, a in LEG.items():
        at[f] = way + spin(turn, rig.rest[a + 2] - rig.rest[MOVER] + ch["foot_" + f][:, :3] + ch["tuck"] * ch["at"])
    down = lambda f: at[f][:, 1] < rig.rest[LEG[f] + 2, 1] - rig.rest[MOVER, 1] + 0.012
    speed = {f: np.linalg.norm(np.diff(at[f][:, [0, 2]], axis=0, append=at[f][-1:, [0, 2]]), axis=1) for f in "rl"}
    go = down("r") & down("l") & (np.minimum(speed["r"], speed["l"]) > 0.0012) & (ch["grow"][:, 0] > -0.5)
    edges = np.flatnonzero(np.diff(np.r_[0, go.astype(int), 0]))
    for a, b in zip(edges[::2], edges[1::2]):
        far = {f: float(np.linalg.norm((at[f][b - 1] - at[f][a])[[0, 2]])) for f in "rl"}
        if b - a < 0.2 * fps or max(speed["r"][a:b].max(), speed["l"][a:b].max()) > 0.06 or min(far.values()) < 0.035:
            continue
        u = np.arange(b - a) / (b - a - 1)
        ahead = spin(turn[a:a + 1], np.array([[1.0, 0, 0]]))[0]
        first = "l" if (at["l"][b - 1] - at["l"][a]) @ ahead > 0 else "r"                # the foot on the side it goes to
        for f in "rl":
            k = ease(u / 0.56) if f == first else ease((u - 0.44) / 0.56)
            goal = at[f][a] + (at[f][b - 1] - at[f][a]) * k[:, None]
            goal[:, 1] = at[f][a:b, 1] + (0.16 + 0.8 * min(far[f], 0.25)) * sole(rig, f)[0] * np.sin(np.pi * k)
            ch["foot_" + f][a:b, :3] += spin(inv(turn[a:b]), goal - at[f][a:b])
            ch["foot_" + f][a:b, 3] += 16 * np.sin(np.pi * k) * (1 - k)
    return ch


def lowest(pitch, h, heel, toe):
    """How far under the ground the sole goes at that pitch with the ankle at its height of rest."""
    a = np.radians(pitch)
    return np.maximum(0, np.maximum(-(h - h * np.cos(a) - heel * np.sin(a)), -(h - h * np.cos(a) - toe * np.sin(a))))


@dataclass
class Go:
    t0: float
    t1: float
    a: tuple
    b: tuple
    steps: int
    style: Style
    first: str = "r"
    held: tuple = ()
    moving: bool = False
    power: float = 1.0

    def falls(self):
        """(foot, when it lands, how far along the way), in order; the feet's first places are far in the past."""
        n, way = self.steps, float(np.hypot(self.b[0] - self.a[0], self.b[1] - self.a[1]))
        other = "l" if self.first == "r" else "r"
        side = lambda k: self.first if k % 2 else other
        if self.moving:
            step, T = way / n, (self.t1 - self.t0) / n
            return [(side(k), self.t0 + k * T, (k + self.style.lead) * step) for k in range(-3, n + 4)], T, step, way
        step, T = way / n, (self.t1 - self.t0) / (n + 1 + SIGN)
        return [(side(0), -1e3, 0.0), (side(1), -1e3, 0.0)] + [(side(k), self.t0 + (k + SIGN) * T, min(k, n) * step) for k in range(1, n + 2)], T, step, way

    def body(self, t, falls, T, step, way):
        """How far along the way the hips are."""
        if self.moving:
            return way * (t - self.t0) / (self.t1 - self.t0)
        from scipy.interpolate import PchipInterpolator
        n = self.steps
        at = [0.0, 0.05 * step] + [(min(k, n) - self.style.lead) * step for k in range(1, n + 1)] + [way]
        return PchipInterpolator(self.t0 + T * np.r_[0, SIGN + np.arange(n + 2)], at)(np.clip(t, self.t0, self.t1))

    def foot(self, s, t, falls, T, rig):
        """Along the way, height and pitch of an ankle, whether the foot is down, and how near to the middle it is put (0 its place at rest, 1 the gait's)."""
        q = self.style
        h, heel, ball, toe = sole(rig, s)
        mine = [(a, x) for f, a, x in falls if f == s]
        x, y, p, down = np.full(len(t), mine[0][1]), np.zeros(len(t)), np.zeros(len(t)), np.ones(len(t), bool)
        mid = np.ones(len(t)) * self.moving
        push = [q.push] * len(mine)
        if not self.moving:                                                             # a first step pushes less than one in full stride; the last one comes to rest beside the other
            push[0], small = 0.55 * q.push, 0.5
        swing = (1 - q.both) * T
        for i, (a, place) in enumerate(mine):
            last = i == len(mine) - 1
            leaves = 1e3 if last else mine[i + 1][0] - swing
            on = (t >= a) & (t <= leaves)
            land = 0.0 if a < -1e2 else q.land * (small if not self.moving and last else 1)
            flat = 0.34 * T
            r = land * (1 - ease((t - a) / flat))                                       # the toes come down
            up = 0 * t if last else push[i] * np.clip((t - leaves + 0.62 * T) / (0.62 * T), 0, 1) ** 1.7            # the heel rises
            dy, dx = turned(np.where(up > 0.01, up, r), h, np.where(up > 0.01, ball, heel))
            dy = np.maximum(dy, (lowest(up, h, heel, toe) - SINK) * (up > 0.01))         # a shoe does not bend: past the ball it stands on its toes
            x, y, p = np.where(on, place + dx, x), np.where(on, dy, y), np.where(on, np.where(up > 0.01, up, r), p)
            if last:
                continue
            b, there = mine[i + 1]
            u = np.clip((t - leaves) / (b - leaves), 0, 1)
            fly = (t > leaves) & (t < b)
            end = q.land * (small if not self.moving and i + 1 == len(mine) - 1 else 1)
            y0, x0 = turned(push[i], h, ball)
            y0 = max(y0, float(lowest(push[i], h, heel, toe)) - SINK)
            y1, x1 = turned(end, h, heel)
            k = u - 0.11 * np.sin(2 * np.pi * u)                                         # it hangs back a little, goes by fast, is held out before it lands
            turn = np.interp(u, [0, 0.12, 0.62, 0.9, 1], [push[i], 1.12 * push[i], 0.18 * end, end, end])
            high = y0 + (y1 - y0) * ease(u) + q.lift * h * np.sin(np.pi * np.clip(u, 0, 1) ** 0.85) ** 1.5 * np.clip(abs(there - place) / 0.12, 0.55, 1)
            clear = 0.012 * np.sin(np.pi * u)
            high = np.maximum(high, lowest(turn, h, heel, toe) + clear)
            if not self.moving:                                                         # it goes to the side in the air, never on the ground
                was, will = float(i > 0), float(i + 1 < len(mine) - 1)
                mid = np.where(t > leaves, was + (will - was) * ease(u), mid)
            x, y, p, down = np.where(fly, place + x0 + (there + x1 - place - x0) * k, x), np.where(fly, high, y), np.where(fly, turn, p), down & ~fly
        return x, y, p, down, mid

    def apply(self, rig, ch, fps, release=0.12):
        """Writes the gait in the channels `ch` of a baked clip."""
        T = len(ch["at"])
        t = np.arange(T) / fps
        q, w = self.style, self.power
        falls, beat, step, way = self.falls()
        s = self.body(t, falls, beat, step, way)
        feet = {f: self.foot(f, t, falls, beat, rig) for f in "rl"}
        turn = {f: feet[f][2] for f in feet}
        inside = (t >= self.t0 - 1e-6) & (t <= self.t1 + 1e-6)
        still = 0.045 * fps
        ahead = smooth(np.clip((feet["r"][0] - feet["l"][0]) / step, -1.3, 1.3), 0.6 * still)              # 1: the right foot in front
        carry = smooth(np.where(feet["r"][3] & feet["l"][3], 0, np.where(feet["r"][3], 1.0, np.where(feet["l"][3], -1.0, 0))), 0.20 * beat * fps)       # 1: on the right foot
        if self.moving:                                                                 # in the air between two feet, the weight is already going to the next one
            ph = np.pi * (t - self.t0) / beat - np.pi * (0.5 + 0.5 * q.both)
            carry = (1 if self.first == "l" else -1) * np.cos(ph)
        hip = abs(rig.rest[LEG["l"], 0])
        live = ease((t - self.t0) / (0.8 * beat)) * ease((self.t1 - t) / (0.8 * beat)) if not self.moving else np.ones(T)
        hips = np.stack([q.lean * live, w * q.yaw * ahead, w * q.drop * carry], 1)
        nod = np.cos(2 * np.pi * (t - self.t0) / beat)                                  # twice a stride, forward as a foot lands
        chest = np.stack([0.3 * q.lean * live + 1.4 * nod * live, -w * (q.yaw + q.back) * ahead, -1.5 * w * q.drop * carry], 1)
        late = int(round(0.05 * fps))
        net = np.roll(hips + chest, 1, 0)                                               # the head knows what the body does, a frame late
        net[:1] = (hips + chest)[0]
        head = np.stack([-0.8 * net[:, 0], -0.86 * net[:, 1], -0.55 * net[:, 2] + 0.35 * w * q.drop * carry], 1)
        shift = -w * q.sway * hip * carry                                               # the figure's right is -x
        hq = euler(ch["hips"] + hips)
        room = np.full(T, 1.0)                                                          # how high the hips may be for each leg to reach its foot
        fall = {}
        for f, a in LEG.items():
            L = np.linalg.norm(rig.rest[a + 1] - rig.rest[a]) + np.linalg.norm(rig.rest[a + 2] - rig.rest[a + 1])
            x, y, p, down, mid = feet[f]
            foot_x = rig.rest[a + 2, 0] * (1 - q.near * mid)
            fall[f] = foot_x - rig.rest[a + 2, 0]
            j = rig.rest[BODY] - rig.rest[MOVER] + spin(hq, rig.rest[a] - rig.rest[BODY])
            gx, gz, gy = foot_x - j[:, 0] - shift - ch["at"][:, 0], x - s + rig.rest[a + 2, 2] - j[:, 2] - ch["at"][:, 2], rig.rest[a + 2, 1] - rig.rest[MOVER, 1] + y
            tight = 0.992 * L
            reach = np.sqrt(np.maximum(tight * tight - gx * gx - gz * gz, (0.35 * L) ** 2))
            room = np.where(down, np.minimum(room, gy + reach - j[:, 1]), room)
        L = np.linalg.norm(rig.rest[LEG["l"] + 1] - rig.rest[LEG["l"]]) + np.linalg.norm(rig.rest[LEG["l"] + 2] - rig.rest[LEG["l"] + 1])
        own = -q.crouch * L * live
        if q.spring:                                                                    # down on the foot that receives, up in the air
            own = own - q.spring * L * live * np.cos(2 * np.pi * ((t - self.t0) / beat - 0.5 - 0.5 * q.both)) * 0.5
        high = np.minimum(own, np.where(room > 0.9, own, room))
        high = np.minimum(smooth(high, 1.1), np.where(room > 0.9, 1.0, room))
        press = np.clip((high - smooth(high, 0.5 * beat * fps)) / L, -0.2, 0.2)
        new = {"slide": np.stack([self.a[k] + (self.b[k] - self.a[k]) * s / max(way, 1e-9) for k in (0, 1)], 1),
               "at": ch["at"] + np.stack([shift, high, 0 * t], 1), "hips": ch["hips"] + hips, "chest": ch["chest"] + chest, "head": ch["head"] + head,
               "squash": ch["squash"] + 0.22 * press[:, None]}
        for f in "rl":
            x, y, p, *_ = feet[f]
            new["foot_" + f] = np.stack([fall[f], y, x - s, p], 1)
            new["arm_" + f] = self.arm(rig, f, ch["arm_" + f], (1 if f == "l" else -1) * ahead, live, late)
        for c, v in new.items():
            after = t > self.t1 + 1e-6
            gap = v[inside][-1] - ch[c][after][0] if after.any() else 0 * v[0]          # what the poses say next, not what they said while it walked
            x = np.where(inside[:, None], v, ch[c])
            ch[c][:] = np.where(after[:, None], x + gap * (1 - ease((t - self.t1) / release))[:, None], x)
        return ch

    def arm(self, rig, f, now, forward, live, late):
        """forward: 1 the arm in front. A free arm hangs and swings from the shoulder, its forearm after it, the elbow bent more in front than behind; one that holds a thing only gives a little."""
        q, side = self.style, SIDE[f]
        back = np.roll(forward, late)
        back[:late] = forward[0]
        if "arm_" + f in self.held:
            return now + np.stack([2.5 * back, 0 * back, 4.0 * back, 0 * back], 1) * self.power
        j = ARM[f]
        hang = min(q.away, 0.75 * float(angles_of(rig.rest[j + 1] - rig.rest[j], side)[0]))

        def way(a, b):
            a, b = np.radians(a), np.radians(b)
            d = np.stack([side * np.sin(b) * np.ones_like(a), -np.cos(b) * np.cos(a), np.cos(b) * np.sin(a)], 1)
            return np.degrees(np.arccos(np.clip(-d[:, 1], -1, 1))), np.degrees(np.arctan2(d[:, 0] * side, d[:, 2]))
        a = self.power * q.arm * (forward - 0.12)
        up = way(a, hang)
        low = way(self.power * q.arm * (back - 0.12) + q.elbow * (1 + 0.45 * back), 0.35 * hang if q.elbow < 60 else -10)
        x = np.stack([*up, *low], 1)
        k = live[:, None]
        if self.moving:
            return x
        gap = x - now                                                                   # the short way round for the planes
        gap[:, [1, 3]] = (gap[:, [1, 3]] + 180) % 360 - 180
        return now + gap * k
