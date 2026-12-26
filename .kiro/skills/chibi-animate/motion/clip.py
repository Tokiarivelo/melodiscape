"""A clip: poses on a time line, effects, and what a game must know (when it hits, when the player gets the hand back)."""
import numpy as np
from scipy.interpolate import CubicSpline

from . import fx, hands
from .gait import STYLES, Go, pivot, settle
from .pose import EASE, bake, solve, tracks
from .turns import euler, smooth_signs, spin

FPS = 30


class Clip:
    """title: shown name, English or (English, French). kind: idle, entrance, attack, power, ultimate, hit, down, victory. startup: seconds before the first hit; active: [(from, to), ...]; recovery: from this
    time on nothing can hurt any more and the figure comes back. loop: the last frame is the first."""

    def __init__(self, name, title, kind, length, startup=None, active=(), loop=False, breath=1.0):
        self.title, self.titre = title if isinstance(title, tuple) else (title, title)
        self.name, self.kind, self.length, self.loop, self.breath = name, kind, length, loop, breath
        self.startup, self.active = startup if startup is not None else (active[0][0] if active else None), list(active)
        self.rival, self.step_back, self.looks = None, None, {}
        self.keys, self.effects, self.events, self.lights, self.shade, self.wakes, self.marks = [], [], [], [], [], [], {}
        self.ways, self.puppets, self.gaits = {}, [], []
        self.key(0)

    def key(self, t, ease="io", **pose):
        """The pose at time t, reached with `ease`; what is not named holds."""
        self.keys.append((t, pose, ease))
        return self

    def fx(self, mesh, *keys, parent=None, follow=None, fade=None, draw=None):
        """An effect. keys: (time, place, scale[, turn (pitch, yaw, roll)[, ease]]); scale a number or three. It does not exist before the first nor after the last.
        parent: a joint that carries it, turns included. follow=(joint, point of the modelled figure): its places are counted from that point, it keeps its own turns.
        fade: [(time, strength 0-1)], a straight line between two. draw: [(time, tail, head)]: only what lies between tail and head (0-1 along its form) is seen, so a bolt comes
        down, a crack runs, a trail follows its blade."""
        self.effects.append((mesh, keys, parent, follow, fade, draw))
        return self

    def puppet(self, mesh, first, place, turn, size, X, Q, S, fade):
        """An effect that has bones of its own (`feline`): from frame `first`, where its ground stands (T, 3), its turn (T, 4), its size (T,), and in that frame each bone's place (T, J, 3), turn (T, J, 4) and
        stretch {bone: (T, 3)}. fade as for `fx`: the only thing that shows or hides it."""
        self.puppets.append((mesh, first, place, turn, size, X, Q, S, fade))
        return self

    def carry(self, joint, *keys):
        """A joint let go that follows an effect: keys as for `fx` (time, place, anything[, turn[, ease]]); it leaves its place at the first one and is back in it at the last. Unlike `free_NAME` in the poses,
        the poses written in between do not cut its way."""
        self.ways["free_" + joint] = keys
        return self

    def go(self, t0, t1, a, b, steps, style="walk", first="r", held=(), moving=False, power=1.0):
        """On foot from a to b (places of the stage, x and z), in so many steps: feet, hips, shoulders, arms and head are worked out (`gait`). The poses only say where it stands before
        and after, `turn` towards b, and what is particular to this figure; held: the arms they keep ("arm_r"). moving: seen already on its way, and not stopped at the end."""
        self.gaits.append(Go(t0, t1, a, b, steps, STYLES[style], first, tuple(held), moving, power))
        return self

    def track(self, channel, rows):
        """A channel given frame by frame, whatever the poses say: rows = f(times) -> (T, k)."""
        self.ways[channel] = rows
        return self

    def wake(self, colour, t0, t1, joint, near, far, late=0.16, keep=0.22, power=1.0, band=None):
        """The trail a thing leaves, along the way it really goes: the ribbon between two points of the modelled figure (`near` the hand, `far` its tip) carried by a joint from t0
        to t1. keep: seconds of way seen behind it; late: how long the end takes to go out.
        band: for a thing that spins in its flight, half the height of a level ribbon round `near`, whatever its turns."""
        self.wakes.append((colour, t0, t1, joint, near, far, late, keep, power, band))
        return self

    def light(self, colour, *keys, follow=None):
        """What an effect throws on the figure and on the ground. keys: (time, place, strength); 1 lights the figure like the studio does. At most three at a time are shown."""
        self.lights.append((colour, keys, follow))
        return self

    def dark(self, *keys):
        """The studio goes down so that the light is seen. keys: (time, share 0-1)."""
        self.shade = [(0, 0)] + list(keys) if keys[0][0] > 0 else list(keys)
        return self

    def hit(self, t, power=0.5, kind="impact"):
        """A moment the stage must feel: a shake, a stop, a sound."""
        self.events.append(dict(t=round(t, 3), kind=kind, power=power))
        return self

    def foe(self, azimuth, distance):
        """Where the rival stands for this move: degrees from the figure's front towards its left, and how far (figure heights). The stage puts somebody there, who takes the hits."""
        self.rival = [azimuth, distance]
        return self

    def view(self, *keys):
        """The camera steps back (and comes home) for something large. keys: (time, how many times further)."""
        self.step_back = [[round(float(v), 3) for v in k] for k in keys]
        return self

    def look(self, **ways):
        """What the face does beside what it does by itself: lids, mouth or brows = [(time, value), ...]. Lids and mouth 0-1, the larger one wins; brows -1 a frown, 1 surprise, added."""
        self.looks.update(ways)
        return self

    def extras(self):
        e = dict(title=self.title, title_fr=self.titre, kind=self.kind, loop=self.loop, events=self.events)
        if self.active:
            e.update(startup=round(self.startup, 3), active=[[round(a, 3), round(b, 3)] for a, b in self.active], recovery=round(self.active[-1][1], 3))
        if self.rival:
            e["foe"] = self.rival
        if self.step_back:
            e["view"] = self.step_back
        e.update(self.marks)
        return e

    def bake(self, rig, springs=()):
        """(tracks, effects) for `glb.write`; effects: node name -> (mesh, parent)."""
        ch, X, Q = self.poses(rig, springs)
        t = np.arange(len(X)) / FPS
        out, nodes = tracks(rig, ch, X, Q), {}
        point = lambda f, at: X[at, rig[f[0]]] + spin(Q[at, rig[f[0]]], np.array(f[1], float) - rig.rest[rig[f[0]]])
        fades, draws = {}, {}
        for i, (mesh, keys, parent, follow, fade, draw) in enumerate(self.effects + [trail_of(rig, X, Q, *w) for w in self.wakes]):
            n = "fx_%s_%d" % (self.name, i)
            nodes[n] = (mesh, parent)
            x = effect_tracks(keys, t)
            if parent:                                                                  # its place is written in the figure's frame, as the rest
                x["translation"] = x["translation"] - rig.rest[rig[parent]]
            if follow:
                x["translation"] = x["translation"] + point(follow, slice(None))
            if fade:
                fades[n] = [[round(float(v), 3) for v in k] for k in fade]
            if draw:
                draws[n] = [[round(float(v), 3) for v in k] for k in draw]
            out.update({(n, k): v for k, v in x.items()})
        for mesh, first, place, turn, size, X_, Q_, S_, fade in self.puppets:
            n = "fx_%s_%d" % (self.name, len(nodes))
            nodes[n] = (mesh, None)
            own = "bone_%s_%d" % (self.name, len(nodes) - 1)
            k = slice(max(0, -first), max(1, len(t) - first))                               # what lies outside the clip is not written
            at = max(first, 0)
            out.update({(own, "translation"): (at, place[k]), (own, "rotation"): (at, turn[k]), (own, "scale"): (at, np.repeat(size[k, None], 3, 1))})
            for j, b in enumerate(mesh.bones):
                out[own + "_" + b, "translation"], out[own + "_" + b, "rotation"] = (at, X_[k, j]), (at, Q_[k, j])
                if b in S_:
                    out[own + "_" + b, "scale"] = (at, S_[b][k])
            a, b = fade[0], fade[-1]
            fades[n] = [[round(float(v), 3) for v in q] for q in ([(a[0] - 0.004, 0)] if a[1] else []) + list(fade) + ([(b[0] + 0.004, 0)] if b[1] else [])]
        lamps = []
        for colour, keys, follow in self.lights:
            if follow:                                                                  # ten places a second are enough for a light
                u = np.unique(np.r_[[k[0] for k in keys], np.arange(keys[0][0], keys[-1][0], 0.1)])
                at = point(follow, np.clip(np.round(u * FPS).astype(int), 0, len(X) - 1))
                keys = [(a, np.array([np.interp(a, [k[0] for k in keys], [k[1][m] for k in keys]) for m in range(3)]) + b, np.interp(a, [k[0] for k in keys], [k[2] for k in keys])) for a, b in zip(u, at)]
            lamps.append(dict(color=[round(float(v), 4) for v in colour[:3]], keys=[[round(float(v), 3) for v in (k[0], *k[1], k[2])] for k in keys]))
        self.marks = {k: v for k, v in dict(fade=fades, draw=draws, lights=lamps, dark=[[round(float(v), 3) for v in k] for k in self.shade]).items() if v}
        return out, nodes

    def poses(self, rig, springs=()):
        """(channels, places, turns) of the joints, a row a frame."""
        ch = bake(rig, self.keys, self.length, FPS, lag=not self.loop)
        settle(rig, pivot(rig, ch, FPS), FPS)
        for g in self.gaits:
            g.apply(rig, ch, FPS)
        T = len(ch["at"])
        t = np.arange(T) / FPS
        for n, keys in self.ways.items():
            if callable(keys):
                ch[n] = keys(t)
                continue
            place = effect_tracks([(k[0], k[1], 1, *k[3:]) for k in keys], t)["translation"]
            on = ((t >= keys[0][0]) & (t <= keys[-1][0])).astype(float)
            ch[n] = np.c_[on, place, np.zeros((T, 3))]
        a = 2 * np.pi * t * (max(1, round(self.length / 2.4)) / self.length if self.loop else 1 / 2.4)
        calm = self.breath * (1 if self.loop else np.clip(np.minimum(t, t[-1] - t) / 0.4, 0, 1))                    # none at both ends: the next clip starts from the modelled pose
        w = np.sin(a) * calm
        ch["chest"][:, 0] += -1.3 * w                                                  # it breathes, whatever it does
        ch["head"][:, 0] += 0.9 * w
        for s, rest in rig.curl.items():
            x = ch["fingers_" + s]
            if not any("fingers_" + s in p for _, p, _ in self.keys):
                x[:] = hands.acting(self, t, s, rest)
            x += 0.045 * np.stack([np.sin(a + 0.8 * i + (s == "l")) - np.sin(0.8 * i + (s == "l")) for i in range(5)], 1) * (calm if np.ndim(calm) == 0 else calm[:, None]) * np.clip(1.4 - 1.4 * x, 0.15, 1)  # never quite still
        ch["at"][:, 1] += 0.002 * (np.cos(a) - 1) * calm * (ch["tuck"][:, 0] < 0.5)
        return ch, *solve(rig, ch, springs, FPS, self.loop)


def effect_tracks(keys, t):
    full = []
    for k in keys:
        at, scale, turn, ease = k[1], k[2], k[3] if len(k) > 3 and k[3] is not None else (0, 0, 0), k[4] if len(k) > 4 else "out"
        full.append((k[0], np.array(at, float), np.broadcast_to(np.array(scale, float), 3), np.array(turn, float), ease))
    a, b, c = (np.repeat(full[0][i][None], len(t), 0).astype(float) for i in (1, 2, 3))
    for u, v in zip(full[:-1], full[1:]):
        r = EASE[v[4]](np.clip((t - u[0]) / max(v[0] - u[0], 1e-9), 0, 1))[:, None]
        k = (t >= u[0])[:, None]
        a, b, c = (np.where(k, u[i] + (v[i] - u[i]) * r, x) for i, x in ((1, a), (2, b), (3, c)))
    b = b * ((t >= full[0][0]) & (t <= full[-1][0]))[:, None]
    return {"translation": a, "scale": b, "rotation": smooth_signs(euler(c))}


def trail_of(rig, X, Q, colour, t0, t1, joint, near, far, late, keep, power, band):
    """A `wake` as an effect: its ribbon, its time on stage, the part of it that is seen."""
    j = rig[joint]
    k = np.arange(max(0, int(np.floor(t0 * FPS)) - 1), min(len(X) - 1, int(np.ceil(t1 * FPS)) + 1) + 1)
    n = int(np.clip((t1 - t0) * 150, 16, 220))
    u = np.linspace(t0, t1, n)
    way = lambda p: CubicSpline(k / FPS, X[k, j] + spin(Q[k, j], np.array(p, float) - rig.rest[j]))(u)
    a, b = (way(near), way(far)) if band is None else (CubicSpline(k / FPS, X[k, j])(u) + [0, s * band, 0] for s in (-1, 1))
    span = t1 - t0
    head = lambda t: [t, (t - t0 - keep) / span, (t - t0) / span]
    end = t1 + late
    draw = [[t0, -0.1, 0.0], *([[t0 + keep, 0.0, keep / span]] if keep < span else []), head(t1), [end, 1.1, 1.0 + late / span]]
    draw = [[t, max(-0.1, x), y] for t, x, y in draw]
    mesh = fx.ribbon(a, b, colour, power) if band is None else fx.join([fx.ribbon((a + b) / 2, b, colour, power), fx.ribbon((a + b) / 2, a, colour, power)])
    return mesh, [(t0, (0, 0, 0), 1), (end, (0, 0, 0), 1)], None, None, [(t0, 1), (t1, 1), (end, 0)], draw
