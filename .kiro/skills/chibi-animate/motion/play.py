"""Plays a written GLB without a browser: the points of every part at a time, and strips of pictures. Independent of the solver: it reads the file.

python -m motion.play FILE.glb OUT.png [--clips combo,power_1] [--frames 8] [--az 0] [--size 300]      (from .kiro/skills/chibi-animate/)
"""
import argparse

import numpy as np

from .glb import accessor, chunks
from .turns import spin


class Player:
    def __init__(self, path):
        self.g, self.data = chunks(path)
        g = self.g
        self.nodes = g["nodes"]
        self.up = {c: i for i, n in enumerate(self.nodes) for c in n.get("children", ())}
        self.clips = {a["name"]: a for a in g.get("animations", ())}
        self.skin = g["skins"][0]
        self.ibm = accessor(g, self.data, self.skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
        self.parts, self.shapes = [], {}
        for i, n in enumerate(self.nodes):
            if "mesh" in n:
                p = g["meshes"][n["mesh"]]["primitives"][0]
                at = {k: accessor(g, self.data, v) for k, v in p["attributes"].items()}
                if "targets" in p:
                    self.shapes[i] = np.stack([accessor(g, self.data, q["POSITION"]) for q in p["targets"]])
                self.parts.append((i, n["name"], at, accessor(g, self.data, p["indices"]).reshape(-1, 3).astype(np.int64)))
        self.cache = {name: [(c["target"]["node"], c["target"]["path"], accessor(g, self.data, a["samplers"][c["sampler"]]["input"])[:, 0], accessor(g, self.data, a["samplers"][c["sampler"]]["output"]))
                             for c in a["channels"]] for name, a in self.clips.items()}

    def length(self, name):
        return max(t[-1] for _, _, t, _ in self.cache[name])

    def world(self, name, t):
        here = [dict(translation=np.array(n.get("translation", (0, 0, 0)), float), rotation=np.array(n.get("rotation", (0, 0, 0, 1)), float), scale=np.array(n.get("scale", (1, 1, 1)), float)) for n in self.nodes]
        for node, path, times, x in self.cache.get(name, ()):
            i = int(np.clip(np.searchsorted(times, t) - 1, 0, len(times) - 2))
            k = np.clip((t - times[i]) / (times[i + 1] - times[i]), 0, 1)
            if path == "weights":
                x = x.reshape(len(times), -1)
            v = x[i] + (x[i + 1] - x[i]) * k
            here[node][path] = v / np.linalg.norm(v) if path == "rotation" else v
        M = {}

        def get(i):
            if i not in M:
                m = np.eye(4)
                m[:3, :3] = spin(here[i]["rotation"], np.eye(3)).T * here[i]["scale"]
                m[:3, 3] = here[i]["translation"]
                M[i] = get(self.up[i]) @ m if i in self.up else m
            return M[i]
        self.morph = [n.get("weights") for n in here]
        return np.stack([get(i) for i in range(len(self.nodes))])

    def seen(self, name, node, t, c, look, flow):
        """Colours of an effect at t with its fade and the drawn part of it; soft shapes are thinned, the viewer's shader does it by their outline."""
        e = self.clips[name].get("extras", {})
        read = lambda rows, k: np.interp(t, [r[0] for r in rows], [r[k] for r in rows])
        a = c[:, 3] * (read(e["fade"][node], 1) if node in e.get("fade", {}) else 1) * np.where(look[:, 0] > 0.004, 0.45, 1) * np.where((look[:, 2] > 0.1) & (look[:, 3] < 0.25), 0.3, 1)
        if node in e.get("draw", {}):
            a = a * ((flow[:, 0] >= read(e["draw"][node], 1)) & (flow[:, 0] <= read(e["draw"][node], 2)))
        return np.c_[c[:, :3], a]

    def at(self, name, t):
        """[(part name, points, faces, colours, effect?)] at time t."""
        M = self.world(name, t)
        J = M[self.skin["joints"]] @ self.ibm
        out = []
        for i, n, at, f in self.parts:
            v = at["POSITION"][:, :3]
            if i in self.shapes and self.morph[i] is not None:
                v = v + np.tensordot(self.morph[i], self.shapes[i], 1)
            if "JOINTS_0" in at:
                m = np.einsum("nk,nkij->nij", at["WEIGHTS_0"], J[at["JOINTS_0"]])
                v = np.einsum("nij,nj->ni", m[:, :3, :3], v) + m[:, :3, 3]
            elif np.abs(np.linalg.det(M[i][:3, :3])) < 1e-12:
                continue
            else:
                v = v @ M[i][:3, :3].T + M[i][:3, 3]
            glow = n.startswith("fx_")
            c = at["COLOR_0"]
            if glow and "_LOOK" in at:
                c = self.seen(name, n, t, c, at["_LOOK"], at["_FLOW"])
            out.append((n, v, f, c, glow))
        return out


def picture(things, az=0, el=6, size=300, span=1.9, centre=(0, 0.72, 0), n=420000, seed=0, back=(30, 32, 42)):
    """Points thrown on the faces, nearest first; effects blended over what they stand in front of."""
    r = np.random.default_rng(seed)
    t, e = np.radians([az, el])
    look = np.array([np.sin(t) * np.cos(e), np.sin(e), np.cos(t) * np.cos(e)])
    right = np.array([np.cos(t), 0, -np.sin(t)])
    up = np.cross(look, right)
    light = 0.62 * look + 0.6 * up - 0.45 * right
    k = size / span
    im = np.full((size * size, 3), np.array(back, float) / 255)
    Z = np.full(size * size, -1e9)

    def throw(v, f, c, n):
        T = v[f]
        N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        A = np.linalg.norm(N, axis=1)
        if A.sum() < 1e-12:
            return None
        i = r.choice(len(f), n, p=A / A.sum())
        a, b = r.random((2, n))
        m = a + b > 1
        a[m], b[m] = 1 - a[m], 1 - b[m]
        w = np.c_[1 - a - b, a, b][:, :, None]
        p, col, nn = (T[i] * w).sum(1) - centre, (c[f[i]] * w).sum(1), N[i] / (A[i, None] + 1e-12)
        x, y = np.floor(size / 2 + p @ right * k).astype(int), np.floor(size / 2 - p @ up * k).astype(int)
        ok = (x >= 0) & (x < size) & (y >= 0) & (y < size)
        return (y * size + x)[ok], (p @ look)[ok], col[ok], nn[ok]

    solid, glow = [q for q in things if not q[4]], [q for q in things if q[4]]
    area = np.array([np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1).sum() for _, v, f, *_ in solid])
    got = [q for q in (throw(v, f, c, max(int(n * a / area.sum()), 600)) for (_, v, f, c, _), a in zip(solid, area)) if q]
    pix, z, col, nn = (np.concatenate(x) for x in zip(*got))
    o = np.argsort(z)
    pix, z, col, nn = pix[o], z[o], col[o], nn[o]
    shade = 0.36 + 0.72 * np.clip(nn @ light, 0, 1)
    im[pix] = np.clip(col[:, :3] * shade[:, None], 0, 1) ** (1 / 2.2)
    Z[pix] = z
    for _, v, f, c, _ in glow:
        q = throw(v, f, c, 60000)
        if not q:
            continue
        pix, z, col, _ = q
        front = z > Z[pix] - 1e-3
        pix, z, col = pix[front], z[front], col[front]
        o = np.argsort(z)
        layer, a = np.zeros((size * size, 3)), np.zeros(size * size)
        layer[pix[o]], a[pix[o]] = np.clip(col[o, :3], 0, 1) ** (1 / 2.2), col[o, 3]
        im = im * (1 - a[:, None]) + layer * a[:, None]
    return (np.clip(im, 0, 1) * 255).astype(np.uint8).reshape(size, size, 3)


def strip(path, clips=None, frames=8, az=0, size=300, times=None, **kw):
    from PIL import Image, ImageDraw
    p = Player(path)
    names = clips or list(p.clips)
    out = Image.new("RGB", (frames * size, len(names) * size))
    for r, n in enumerate(names):
        T = p.length(n)
        for c, t in enumerate(times[n] if times and n in times else np.linspace(0, T, frames)):
            im = Image.fromarray(picture(p.at(n, t), az, size=size, **kw))
            ImageDraw.Draw(im).text((6, 5), "%s %.2f s" % (n, t), fill=(255, 255, 255))
            out.paste(im, (c * size, r * size))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("glb")
    ap.add_argument("out")
    ap.add_argument("--clips", default="")
    ap.add_argument("--frames", type=int, default=8)
    ap.add_argument("--az", type=float, default=0)
    ap.add_argument("--size", type=int, default=300)
    ap.add_argument("--span", type=float, default=1.9)
    a = ap.parse_args()
    strip(a.glb, [c for c in a.clips.split(",") if c], a.frames, a.az, a.size, span=a.span).save(a.out)
