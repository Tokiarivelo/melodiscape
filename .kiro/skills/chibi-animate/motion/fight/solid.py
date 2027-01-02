"""What a power makes that is solid: bodies drawn in ink (dragons, cats with bones of their own) and stone. They hide what is behind them, so they are no light and no water: thinned as the figure itself is, by `meshoptimizer`.
The black line of an inked piece is the same skin a little larger, seen from inside: it is not thinned by itself, it takes the triangles of its skin, or one would come through the other."""
import numpy as np

from .thin import thin

COLOUR, TURN, BEND = 0.030, 0.012, 0.10                                                 # heights of the figure: what a wrong colour, a normal that looks elsewhere, a point that follows another bone are worth
ALONG = 0.20                                                                            # the place along a body and round it: the scales are drawn from it
SMALL = 0.30                                                                            # a wrong colour on a piece smaller than this is wrong on a small place: it counts for less
SKIN = 0.4                                                                              # the skin under paint moves less than the rest
LIFT = 0.75                                                                             # and the paint (an eye, a stripe) stands off it by this share of what it may move: it had gone under
LEAST = 4                                                                               # triangles of a piece that stays
KINDS = ("ink", "stone")


def kind(look, flow):
    """"ink", "stone", or None for light and water: the same question as `chibi-effects.ts`."""
    if (look[:, 1] < 0.5).any() or (look[:, 3] < 0.75).any():
        return None
    return "stone" if (flow[:, 3] < -0.25).all() else "ink"


def lines(cut):
    """{number of a piece: number of the piece whose black line it is}."""
    known, out = {}, {}
    for k, (first, n, f, c) in enumerate(cut):
        if np.ptp(c, axis=0).max() < 1e-6 and c[0, :3].max() < 0.05:
            skin = known.get((n, f[:, ::-1].tobytes()))
            if skin is not None:
                out[k] = skin
                continue
        known[n, f.tobytes()] = k
    return out


def painted(s):
    return s.solid == "ink" and (s.flow[:, 2] > 0.5).any()


def lifted(s, size, far):
    """The points of a shape, its paint a little over its skin."""
    if not painted(s):
        return s.v
    return s.v + s.n * ((s.flow[:, 2] > 0.5) * LIFT * SKIN * min(far, 0.02) / size)[:, None]


def codes(joints, weights, wide=6):
    """The bones of a point in a few numbers, as `body.codes`."""
    k = np.random.default_rng(3).normal(size=(joints.max() + 1, wide))
    return np.einsum("nk,nkd->nd", weights, (k / np.linalg.norm(k, axis=1, keepdims=True))[joints])


def faces(wanted, pieces):
    """wanted: [(shape, how large it is shown, how far the picture may move)], all in one go. Returns the faces left of each, over its own points."""
    jobs, plans = [], []
    for s, size, far in wanted:
        cut = [(first, n, f, s.c[first:first + n]) for first, n, f in pieces(s)]
        of, plan = lines(cut), []
        under = painted(s)
        for k, (first, n, f, c) in enumerate(cut):
            if k in of:
                plan.append((first, of[k], None))
                continue
            at = slice(first, first + n)
            long = float(np.ptp(s.v[at], axis=0).max()) * size + 1e-9
            v = s.v[at]
            f = f[(np.abs(v[f] - v[np.roll(f, 1, 1)]).max(2) > 1e-7).all(1)]                 # both ends of a lock are shut on one place, by a ring of points
            little = min(1.0, long / SMALL) / long
            scaled = float(s.solid == "stone" or (np.abs(s.flow[at, 3]) > 1e-3).any())     # round the body the place matters to the scales alone
            extra = [s.n[at], c[:, :3], s.flow[at, :3]]
            weights = [TURN * little] * 3 + [COLOUR * little] * 3 + [ALONG / long, ALONG * scaled / long, COLOUR * little]
            if s.joints is not None:
                more = codes(s.joints[at], s.weights[at])
                extra.append(more)
                weights += [BEND / long] * more.shape[1]
            plan.append((first, None, len(jobs)))
            jobs.append((f, v, np.concatenate(extra, 1), weights, LEAST, far * (SKIN if under and n > 1000 else 1) / long, ["Permissive"]))
        plans.append(plan)
    done = [f for f, _ in thin(jobs)]
    out = []
    for plan in plans:
        mine = []
        for first, skin, job in plan:
            mine.append(done[job] + first if skin is None else done[plan[skin][2]][:, ::-1] + first)
        out.append(np.concatenate(mine))
    return out
