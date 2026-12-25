"""The drawing's own paint on the modelled parts: each part takes the colour the drawing shows where the drawing's camera sees it.

$PY -m morpho.drawnpaint FIGURE.blend CUT.png PINS.json OUT.blend [--strength 0.9]     (from ai/)
PINS.json: camera (az, el, centre, span, aspect), size of the frame, place of the cut in it (scale, x, y), pins [[drawing x, y, model x, y], ...] in that
frame, keep (parts left as they are), soft (parts that take only the broad tone: skin), mirror (part prefix: x of its plane of symmetry), limit (parts that
refuse a colour far from their own middle one). The shapes stay the model's: the pins only bend the drawing onto them.
What the drawing does not show takes the colour of its mirror image, then the colour the drawing gives to the same part where it is turned the same way
("lights"), so that the back of a helmet shines like its front. same: parts that lie on one another and share their paint; tone: a factor on parts kept as they are.
metal: parts whose painted light is taken out again and written as OUT_room.png, which they mirror (shine: how strongly), so that reflections move; borrow, tint: a part too little
drawn takes the light of another; trim: pixels inside its outline where a part starts to take paint; lit: soft parts drawn both in full light and in shadow.
"""
import argparse
import json
import math
import os

import bpy  # noqa: I001
import numpy as np


def camera(c):
    """World to picture: (x, y in pixels, depth)."""
    az, el, at, span, asp, S = c["az"], c["el"], np.array(c["centre"], float), c["span"], c["aspect"], c["height"]
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
    D = max(span * 4.1, 1100)
    r = np.array([math.cos(a), math.sin(a), 0])
    u = np.cross(d, r)
    f = S / 2 / (span / 2 / D)
    eye = at + d * D

    def to(p):
        q = p - eye
        z = -(q @ d)
        return np.stack([S * asp / 2 + f * (q @ r) / z, S / 2 - f * (q @ u) / z, z], 1)
    return to, eye


def bend(pins, smooth=30.0):
    """Thin plate: model pixels to drawing pixels, a little stiff so that a pin read 5 pixels off does not fold the picture."""
    P = np.array(pins, float)
    src, dst = P[:, 2:], P[:, :2] - P[:, 2:]
    U = lambda r2: np.where(r2 > 0, r2 * np.log(r2 + 1e-9), 0) / 2
    n = len(src)
    K = U(((src[:, None] - src[None]) ** 2).sum(2)) + smooth * n * np.eye(n)
    Q = np.c_[np.ones(n), src]
    w = np.linalg.solve(np.block([[K, Q], [Q.T, np.zeros((3, 3))]]), np.r_[dst, np.zeros((3, 2))])

    def f(p):
        out = np.empty((len(p), 2))
        for i in range(0, len(p), 200000):
            q = p[i:i + 200000]
            out[i:i + 200000] = q + U(((q[:, None] - src[None]) ** 2).sum(2)) @ w[:n] + np.c_[np.ones(len(q)), q] @ w[n:]
        return out
    return f


def sample(im, p):
    h, w = im.shape[:2]
    x, y = np.clip(p[:, 0] - 0.5, 0, w - 1.001), np.clip(p[:, 1] - 0.5, 0, h - 1.001)
    i, j = x.astype(int), y.astype(int)
    a, b = (x - i)[:, None], (y - j)[:, None]
    return (im[j, i] * (1 - a) + im[j, i + 1] * a) * (1 - b) + (im[j + 1, i] * (1 - a) + im[j + 1, i + 1] * a) * b


def cover(o, p):
    """The part's surface as points no more than about a pixel apart (coarse cloth has faces ten pixels wide)."""
    o.data.calc_loop_triangles()
    t = np.empty(len(o.data.loop_triangles) * 3, np.int32)
    o.data.loop_triangles.foreach_get("vertices", t)
    t = t.reshape(-1, 3)
    q = p[t]
    e = np.linalg.norm(q[:, [0, 1, 2], :2] - q[:, [1, 2, 0], :2], axis=2).max(1)
    out = [p]
    for n, lo, hi in ((3, 1, 2), (5, 2, 4), (9, 4, 8), (17, 8, 16), (33, 16, 1e9)):
        s = (e > lo) & (e <= hi)
        if not s.any():
            continue
        g = np.array([(i, j, n - 1 - i - j) for i in range(n) for j in range(n - i)], float) / (n - 1)
        out.append(np.einsum("gk,tkd->gtd", g, q[s]).reshape(-1, 3))
    return np.concatenate(out)


def lights(n, c, w, to_cam, bins=24):
    """Colour by direction, learned where the drawing shows the part: a smooth table over the normal, seen from the camera."""
    from scipy.ndimage import gaussian_filter
    m = n @ to_cam.T
    x, y = ((m[:, 0] + 1) / 2 * (bins - 1)), ((m[:, 1] + 1) / 2 * (bins - 1))
    T, K = np.zeros((bins, bins, 3)), np.zeros((bins, bins))
    i, j = np.round(x).astype(int).clip(0, bins - 1), np.round(y).astype(int).clip(0, bins - 1)
    np.add.at(K, (j, i), w)
    np.add.at(T, (j, i), c * w[:, None])
    A, B = 0, 0
    for s, k in ((1.2, 1.0), (3.5, 0.05), (9, 0.002)):                           # near directions first, far ones only where nothing else is known
        A = A + k * np.stack([gaussian_filter(T[..., q], s) for q in range(3)], 2)
        B = B + k * gaussian_filter(K, s)
    return lambda n: sample(A / (B[..., None] + 1e-9), np.stack([((n @ to_cam.T)[:, k] + 1) / 2 * (bins - 1) + 0.5 for k in (0, 1)], 1))


def room(R, path, h=256):
    """The room the steel mirrors, as an image all round (the camera of the drawing at azimuth 0): a surface turned by n shows what stands at 2 (n.v) n - v."""
    from PIL import Image
    j, i = np.mgrid[0:h, 0:2 * h]
    a, e = (0.5 - (i + 0.5) / (2 * h)) * 2 * math.pi, (0.5 - (j + 0.5) / h) * math.pi
    d = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], 2).reshape(-1, 3)              # world: x right, y away, z up
    m = np.stack([d[:, 0], d[:, 2], 1 - d[:, 1]], 1)                                                      # half way to the camera: right, up, towards it
    m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9
    c = np.clip(R(m) / 2.5, 0, 1).reshape(h, 2 * h, 3)
    s = np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
    Image.fromarray((s * 255 + 0.5).astype(np.uint8)).save(path)


def smoothstep(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def blurred(rgb, mask, s):
    """The masked colours spread by s pixels; beyond their reach, the nearest of them (never black)."""
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    w = gaussian_filter(mask.astype(float), s)
    out = np.stack([gaussian_filter(rgb[..., k] * mask, s) for k in range(3)], 2) / (w[..., None] + 1e-6)
    j, i = distance_transform_edt(w < 0.05, return_indices=True)[1]
    return out[j, i]


def even(o, x, n=3):
    """A value per vertex, averaged with its neighbours n times: no saw teeth where two tones meet."""
    e = np.empty(len(o.data.edges) * 2, np.int32)
    o.data.edges.foreach_get("vertices", e)
    a, b = e.reshape(-1, 2).T
    d = np.bincount(a, minlength=len(x)) + np.bincount(b, minlength=len(x)) + 1
    for _ in range(n):
        x = (x + np.bincount(a, x[b], len(x)) + np.bincount(b, x[a], len(x))) / d
    return x


def main():
    ap = argparse.ArgumentParser()
    for k in ("blend", "cut", "pins", "out"):
        ap.add_argument(k)
    ap.add_argument("--strength", type=float, default=0.92)
    a = ap.parse_args()
    from PIL import Image
    from scipy.ndimage import distance_transform_edt, grey_erosion
    J = json.load(open(a.pins))
    cam = J["camera"]
    to, eye = camera(cam)
    H, WI = cam["height"], int(cam["height"] * cam["aspect"])
    im = Image.open(a.cut).convert("RGBA")
    s, ox, oy = J["place"]
    big = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    page = Image.new("RGBA", (WI, H), (0, 0, 0, 0))
    page.paste(big, (round(ox), round(oy)))
    A = np.asarray(page, float) / 255
    alpha = A[..., 3] > 0.97
    inside = distance_transform_edt(alpha)
    lin = np.where(A[..., :3] <= 0.04045, A[..., :3] / 12.92, ((A[..., :3] + 0.055) / 1.055) ** 2.4)
    near = distance_transform_edt(~(inside > 3), return_indices=True)[1]
    lin = lin[near[0], near[1]]                                                 # the outline's halo never reaches the paint
    f = bend(J["pins"])

    bpy.ops.wm.open_mainfile(filepath=a.blend)
    obs = [o for o in bpy.data.objects if o.type == "MESH" and "Col" in o.data.color_attributes]
    V, N = {}, {}
    zb, ids = np.full((H, WI), 1e9), np.full((H, WI), -1)
    for k, o in enumerate(obs):
        n = len(o.data.vertices)
        v, m = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
        o.data.vertices.foreach_get("co", v)
        o.data.vertex_normals.foreach_get("vector", m)
        M = np.array(o.matrix_world)
        V[o.name], N[o.name] = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], m.reshape(-1, 3)
        t = V[o.name]
        if (N[o.name] * (t - t.mean(0))).sum() < 0:                              # some meshes are wound inside out
            N[o.name] = -N[o.name]
        p = cover(o, to(V[o.name]))
        i, j = np.floor(p[:, 0]).astype(int), np.floor(p[:, 1]).astype(int)
        ok = (i > 0) & (i < WI - 1) & (j > 0) & (j < H - 1)
        for di in (0, 1):
            for dj in (0, 1):
                ii, jj, z = i[ok] + di, j[ok] + dj, p[ok, 2]
                q = np.lexsort((-z,))
                ii, jj, z = ii[q], jj[q], z[q]
                win = np.full((H, WI), 1e9)
                win[jj, ii] = z
                b = win < zb
                zb[b], ids[b] = win[b], k
    zmin = grey_erosion(zb, 3)
    trim = J.get("trim", {})                                                    # how far inside its outline a part starts to take the paint, in pixels

    def seen(v, n, k, small):
        p = to(v)
        i, j = np.clip(np.round(p[:, 0]).astype(int), 0, WI - 1), np.clip(np.round(p[:, 1]).astype(int), 0, H - 1)
        d = eye - v
        face = (n * d).sum(1) / np.linalg.norm(d, axis=1)
        edge = own[k][j, i]
        w = smoothstep(face, 0.12, 0.45) * (p[:, 2] < zmin[j, i] + 9) * smoothstep(edge, *trim.get(obs[k].name, (0.5, 2.5) if small else (2, 7)))
        return w, f(p[:, :2])

    group = {k: [t for t, x in enumerate(obs) if x.name == o.name or any(o.name in g and x.name in g for g in J.get("same", []))] for k, o in enumerate(obs)}
    own = {k: distance_transform_edt(np.isin(ids, group[k])) for k in range(len(obs))}
    a_, e_ = math.radians(cam["az"]), math.radians(cam["el"])
    R = np.array([[math.cos(a_), math.sin(a_), 0], [-math.sin(a_) * math.sin(e_), math.cos(a_) * math.sin(e_), math.cos(e_)],
                  [math.sin(a_) * math.cos(e_), -math.cos(a_) * math.cos(e_), math.sin(e_)]])                                  # right, up, towards the camera
    metal = lambda name: any(name.startswith(x) for x in J.get("metal", []))
    shine = None
    if J.get("metal"):                                                          # the light of the drawn steel, by direction: taken out of the paint, given back as a room to mirror
        N_, C_, W_ = [], [], []
        for k, o in enumerate(obs):
            if metal(o.name):
                w, q = seen(V[o.name], N[o.name], k, False)
                w = w * (sample(inside[..., None], q)[:, 0] > 1)
                g = w > 0.4
                N_.append(N[o.name][g])
                C_.append(sample(lin, q[g]))
                W_.append(w[g] / g.sum() ** 0.5)
        N_, C_, W_ = np.concatenate(N_), np.concatenate(C_), np.concatenate(W_)
        T = lights(N_, C_, W_, R, 36)
        mean = np.average(C_, 0, W_) @ [0.3, 0.6, 0.1]
        shine = lambda m: np.clip((T(m @ R) + 0.02) / (mean + 0.02), 0.04, 6) ** J.get("shine", 0.7)       # m: right, up, towards the camera
        room(shine, os.path.splitext(a.out)[0] + "_room.png")
    for k, o in enumerate(obs):
        if any(o.name.startswith(x) for x in J["keep"]):
            g = next((r for x, r in J.get("tone", {}).items() if o.name.startswith(x)), None)
            if g:
                ca = o.data.color_attributes["Col"].data
                c = np.empty(len(ca) * 4, np.float32)
                ca.foreach_get("color", c)
                c = c.reshape(-1, 4)
                c[:, :3] *= np.where(c[:, :3].min(1, keepdims=True) > 0.97, 1, g)          # the painted glints stay white
                ca.foreach_set("color", c.ravel())
            continue
        v, n = V[o.name], N[o.name]
        ca = o.data.color_attributes["Col"].data
        c = np.empty(len(ca) * 4, np.float32)
        ca.foreach_get("color", c)
        c = c.reshape(-1, 4)
        base = c[:, :3].astype(float).copy()
        small = (ids == k).sum() < 9000
        soft = next((r for x, r in J["soft"].items() if o.name.startswith(x)), 0)
        w, q = seen(v, n, k, small)
        w = w * (sample(inside[..., None], q)[:, 0] > 1)
        src = lin
        if soft:                                                                # broad tone only: this part's own pixels in the drawing, features left out
            both = [seen(V[obs[t].name], N[obs[t].name], t, small) for t in group[k]] if len(group[k]) > 1 else [(w, q)]          # layers of one cloth: one tone
            wa, qa = np.concatenate([x[0] for x in both]), np.concatenate([x[1] for x in both])
            med = np.median(sample(lin, qa[wa > 0.6]), 0)
            g = np.log(lin + 0.01) - np.log(med + 0.01)
            loose = 1.7 if any(o.name.startswith(x) for x in J.get("lit", [])) else 1       # cloth in full light and in shadow is still that cloth
            like = (np.abs(g).max(2) < 1.0 * loose) & (np.abs((g[..., 0] - g[..., 2])) < 0.95 * loose) & alpha
            i, j = np.clip(qa[wa > 0.2].astype(int).T, 0, [[WI - 1], [H - 1]])
            zone = np.zeros((H, WI), bool)
            zone[j, i] = True
            like &= distance_transform_edt(~zone) < 6
            src = blurred(lin, distance_transform_edt(like) > 2, soft)
        got = sample(src, q)
        if soft:                                                                # the modelled lines (lids, mouth) stay drawn over it
            lum = base @ [0.3, 0.6, 0.1]                                          # lids, lips
            got = got * np.clip(lum / (0.72 * np.median(lum[w > 0.5])), 0.12, 1)[:, None]
        steel = metal(o.name)
        m = n @ R.T
        if steel:
            got = got / np.clip(shine(m), 0.15, 4)
        lim = next((r for x, r in J["limit"].items() if o.name.startswith(x)), 0)
        if lim and (w > 0.5).sum() > 50:
            m = np.median(got[w > 0.5], 0)
            w = w * (1 - smoothstep(np.abs(np.log(got + 0.02) - np.log(m + 0.02)).max(1), lim * 0.7, lim))
        if (w > 0.5).sum() < 30:
            continue
        lum = base @ [0.3, 0.6, 0.1]
        if steel:
            lum = even(o, lum)
        m = n @ R.T
        m[:, 2] = np.abs(m[:, 2])                                                 # the far side is lit as if the figure had been turned round
        sel = w > 0.5
        if steel:
            out = np.median(got[sel], 0) * np.clip(lum / np.percentile(lum, 70), 0.18, 1.5)[:, None]
        else:
            lender = next((t for t, x in enumerate(obs) if x.name == J.get("borrow", {}).get(o.name)), None)
            tab = (n[sel], got[sel], w[sel])
            if lender is not None:                                              # too little of this part is drawn: its light comes from a part of the same stuff
                wl, ql = seen(V[obs[lender].name], N[obs[lender].name], lender, False)
                b = wl > 0.5
                tab = (N[obs[lender].name][b], sample(lin, ql[b]), wl[b])
            out = lights(*tab, R)(m @ R)
            if lender is not None:                                              # its middle tone, and only a part of the drawn contrast: the white glint of one lock is not the colour of all
                out = np.percentile(tab[1], 42, 0) ** 0.6 * out ** 0.4 * J.get("tint", {}).get(o.name, [1, 1, 1])
                w = 0 * w
            out = out * np.clip(lum / np.median(lum), 0.55, 1.35)[:, None]
        plane = next((x for p, x in J["mirror"].items() if o.name.startswith(p)), None)
        if plane is not None:
            mv, mn = v * [-1, 1, 1] + [2 * plane, 0, 0], n * [-1, 1, 1]
            twin = o.name[:-2] + {"_l": "_r", "_r": "_l"}.get(o.name[-2:], o.name[-2:])
            kk = next((t for t, x in enumerate(obs) if x.name == twin), k)
            wm, qm = seen(mv, mn, kk, small)
            wm = (wm * (sample(inside[..., None], qm)[:, 0] > 1))[:, None]
            gm = sample(src, qm)
            if steel:
                gm = gm / np.clip(shine(mn @ R.T), 0.15, 4)
            out = out * (1 - 0.8 * wm) + 0.8 * wm * gm
        w = (a.strength * w)[:, None]
        c[:, :3] = np.clip(out * (1 - w) + got * w, 0, 1)
        ca.foreach_set("color", c.ravel())
        print("%-10s painted %4.0f %% from the drawing" % (o.name, 100 * float(w.mean())))
    steels = set()
    for o in obs:                                                                # the steel parts get their own material: metal that mirrors the drawing's room
        if metal(o.name):
            m = o.data.materials[0]
            if m.name not in steels:
                m = m.copy()
                m.name = "drawn_steel_" + o.name
                o.data.materials[0] = m
            steels.add(m.name)
    if shine:
        im = bpy.data.images.load(os.path.splitext(os.path.abspath(a.out))[0] + "_room.png")
        im.name = "drawn_room"
        im.pack()
        im.use_fake_user = True
    for m in bpy.data.materials:                                                # the reflections are painted now: a real mirror over them would show two
        b = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
        if b:
            if m.name in steels:
                b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 1.0, 0.2
                continue
            b.inputs["Specular IOR Level"].default_value = min(b.inputs["Specular IOR Level"].default_value, 0.22)          # no grey veil over the painted blacks
        if b and b.inputs["Metallic"].default_value > 0.2:
            b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 0.15, 0.36
    bpy.context.scene["rig"] = "painted"
    bpy.ops.wm.save_as_mainfile(filepath=a.out)


if __name__ == "__main__":
    main()
