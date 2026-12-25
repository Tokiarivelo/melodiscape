"""A clip: poses on a time line, effects, and what a game must know (when it hits, when the player gets the hand back)."""
import numpy as np

from .pose import EASE, bake, solve, tracks
from .turns import euler, smooth_signs, spin

FPS = 30


class Clip:
    """title: shown name, English or (English, French). kind: idle, entrance, attack, power, ultimate, hit, victory. startup: seconds before the first hit; active: [(from, to), ...]; recovery: from this
    time on nothing can hurt any more and the figure comes back. loop: the last frame is the first."""

    def __init__(self, name, title, kind, length, startup=None, active=(), loop=False, breath=1.0):
        self.title, self.titre = title if isinstance(title, tuple) else (title, title)
        self.name, self.kind, self.length, self.loop, self.breath = name, kind, length, loop, breath
        self.startup, self.active = startup if startup is not None else (active[0][0] if active else None), list(active)
        self.keys, self.effects, self.events = [], [], []
        self.key(0)

    def key(self, t, ease="io", **pose):
        """The pose at time t, reached with `ease`; what is not named holds."""
        self.keys.append((t, pose, ease))
        return self

    def fx(self, mesh, *keys, parent=None, follow=None):
        """An effect. keys: (time, place, scale[, turn (pitch, yaw, roll)[, ease]]); scale a number or three. It does not exist before the first nor after the last.
        parent: a joint that carries it, turns included. follow=(joint, point of the modelled figure): its places are counted from that point, it keeps its own turns."""
        self.effects.append((mesh, keys, parent, follow))
        return self

    def hit(self, t, power=0.5, kind="impact"):
        """A moment the stage must feel: a shake, a stop, a sound."""
        self.events.append(dict(t=round(t, 3), kind=kind, power=power))
        return self

    def extras(self):
        e = dict(title=self.title, title_fr=self.titre, kind=self.kind, loop=self.loop, events=self.events)
        if self.active:
            e.update(startup=round(self.startup, 3), active=[[round(a, 3), round(b, 3)] for a, b in self.active], recovery=round(self.active[-1][1], 3))
        return e

    def bake(self, rig, springs=()):
        """(tracks, effects) for `glb.write`; effects: node name -> (mesh, parent)."""
        ch, X, Q = self.poses(rig, springs)
        t = np.arange(len(X)) / FPS
        out, nodes = tracks(rig, ch, X, Q), {}
        for i, (mesh, keys, parent, follow) in enumerate(self.effects):
            n = "fx_%s_%d" % (self.name, i)
            nodes[n] = (mesh, parent)
            x = effect_tracks(keys, t)
            if parent:                                                                  # its place is written in the figure's frame, as the rest
                x["translation"] = x["translation"] - rig.rest[rig[parent]]
            if follow:
                j = rig[follow[0]]
                x["translation"] = x["translation"] + X[:, j] + spin(Q[:, j], np.array(follow[1], float) - rig.rest[j])
            out.update({(n, k): v for k, v in x.items()})
        return out, nodes

    def poses(self, rig, springs=()):
        """(channels, places, turns) of the joints, a row a frame."""
        ch = bake(rig, self.keys, self.length, FPS, lag=not self.loop)
        T = len(ch["at"])
        t = np.arange(T) / FPS
        a = 2 * np.pi * t * (max(1, round(self.length / 2.4)) / self.length if self.loop else 1 / 2.4)
        calm = self.breath * (1 if self.loop else np.clip(np.minimum(t, t[-1] - t) / 0.4, 0, 1))                    # none at both ends: the next clip starts from the modelled pose
        w = np.sin(a) * calm
        ch["chest"][:, 0] += -1.3 * w                                                  # it breathes, whatever it does
        ch["head"][:, 0] += 0.9 * w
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
