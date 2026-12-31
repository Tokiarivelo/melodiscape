"""A fighter on foot, for ever: one stride of `gait` cut out of a long way and closed on itself. The rules carry the fighter along the line, so here it goes on the spot: what a foot on the ground loses is
exactly what the fighter gains (`speed`, heights a second, the one of `engine/duel/rules.ts`), and on the stage it does not move."""
from dataclasses import replace

import numpy as np

from ..clip import FPS, Clip
from ..gait import RUN, WALK, Go
from ..pose import bake, solve

# In guard: light on its feet, hips low, hands where they are; it never brings its feet together.
FORWARD = replace(WALK, both=0.06, near=0.10, land=-16, push=48, lift=0.62, yaw=9, back=13, drop=4.5, sway=0.34, lean=9, crouch=0.035, spring=0.05)
BACK = replace(WALK, both=0.10, near=0.10, land=-8, push=34, lift=0.50, yaw=7, back=8, drop=3.5, sway=0.36, lean=-3, crouch=0.045, spring=0.03)
RUSH = replace(RUN, near=0.35, lean=20, crouch=0.10)
LONG = 8                                                                               # steps walked before and round the stride that is kept


class Stride(Clip):
    """Two steps that close. pose: the guard it keeps; held: the arms the gait leaves alone; a speed under nothing goes back."""

    def __init__(self, name, title, speed, period, style, pose, held=("arm_l", "arm_r"), power=1.0):
        super().__init__(name, title, "idle", period, loop=True, breath=0.0)
        self.speed, self.style, self.held, self.power = speed, style, held, power
        self.keys = [(0, dict(pose), "io")]

    def poses(self, rig, springs=()):
        n = int(round(self.length * FPS))
        way = abs(self.speed) * self.length * LONG / 2
        T = self.length * LONG / 2
        ch = bake(rig, self.keys, T, FPS, lag=False)
        Go(0, T, (0, 0), (0, way), LONG, self.style, held=self.held, moving=True, power=self.power).apply(rig, ch, FPS)
        first = int(round(T * FPS / 2)) // n * n
        out = {k: x[first:first + n + 1].copy() for k, x in ch.items()}
        t = np.arange(n + 1) / FPS
        out["slide"][:, 1] -= out["slide"][0, 1] + abs(self.speed) * t
        for k, x in out.items():                                                        # it closes to the point
            x -= (x[-1] - x[0]) * (t / t[-1])[:, None]
        if self.speed < 0:                                                              # backwards: the same steps, seen the other way round
            out = {k: x[::-1].copy() for k, x in out.items()}
        return out, *solve(rig, out, springs, FPS, True)
