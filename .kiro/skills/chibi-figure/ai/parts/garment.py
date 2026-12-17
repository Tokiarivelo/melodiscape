"""Garments from flat sewing patterns, folded onto the body (skill `chibi-garment-patterns`).

A shirt collar is two flat pattern pieces sewn together, not a sculpted volume:
- the **stand** (pied de col), a band as long as half the neckline from the centre back to the front, its lower edge
  sewn to the shirt's neckline, its ends curved;
- the **fall** (col tombant), sewn on the stand's top edge, as wide as the stand plus a little at the centre back and
  widening to the **points** at the front, its front edge slanting forward past the stand's end.
On the body the stand wraps round the neck, upright; the fall rolls over the stand's top (the fold, a half circle of
one cloth thickness plus a slit), hangs down over the stand, then lies outward on the shoulders and the chest (the
vest), stiff enough to bridge a steep drop. Every point of a piece keeps its distance along the fold from the seam
(the pattern's v), so the cut shape (points, curved edge) is the shape seen on the figure.

Pattern numbers are fractions of the neck's girth C (menswear drafting: stand 3 to 3.5 cm, fall 4 to 4.5 cm at the
centre back, points 7 to 8 cm for a 38 cm neck), lengthened for a chibi (the collar is part of the face's frame).
Frame: head units, chin at z = 0, face +X, the figure's left +Y. Pieces come out as closed meshes (a sheet of the
pattern's shape, solidified to the cloth's thickness): printable, and thin and crisp at any grid resolution.
"""
import numpy as np

from . import clothes as CL, torso as T
from .util import FA

STAND_H = 0.15       # stand height, x C
STAND_END = 0.30     # the stand's front end, half-width / the neck's half-width (an open top button)
FALL_BACK = 0.19    # fall width at the centre back, x C (covers the stand, the seam and a strip of the vest)
FALL_POINT = 0.21    # fall width at the point, x C
FALL_TIP = 0.05      # how much of FALL_POINT the point alone carries (its neighbours are that much shorter), x C
POINT_EXT = 0.0       # the point's reach forward past the stand's end, x C (pattern: the front edge's slant; 0: a straight front edge, its columns past the stand's end
                     # crossed the others on the drop and creased the fronts)
SPREAD = 1.40        # how far the fronts fold open: the lay direction turned outward at the front (radians)
CLOTH = 0.014        # cloth thickness, head units (0.6 mm printed at 120 mm)
SLIT = 0.004         # the fold's slit between the stand and the fall
VEST_CLEAR = 0.004   # the fall's clearance over the vest's own surface (`body_margin`: the trunk, the vest with its
                     # ribbed V and its strap over the shoulder). Laid 0.022 over the bare trunk instead, the strap
                     # still came through (red patches by the points) and the fronts stood 0.04 head too far forward
EDGE_REST = 0.035    # the fall's outer edge drapes down onto the vest over this arc (head units): a stiff edge stood
                     # off the vest, the collar and the vest read as two separate pieces
GAP = 0.006          # between the neck and the stand
FRONT_DROP = 0.04    # the neckline lower in front than at the back (head units): shirt drafting's front neck drop
STAND_FRONT = 0.30   # the stand's height at the front / at the back (the stand pattern narrows to its ends)
FRONT_OUT = 0.025    # the neckline forward of the neck in front when the chest is not found (head units); otherwise
                     # it comes forward to the chest, where the stand's ends sit on the plackets
FLARE_FRONT = 0.75    # in front the fall lies on the chest (the X grid: a stiff front stood 0.1 head off the vest)
STAND_LEAN = 0.7     # the share of the stand's forward reach (to the plackets) taken back at its top
CHEST_ANGLE = 1.25   # the fronts laid on the chest at this angle from straight down (radians): with FALL_POINT the
                     # points land at Y +-0.14, z -0.136 head (photo +-0.15, -0.13; the X, Y, Z grid)
SEAM_SMOOTH = 6      # samples (of 181) the fall is smoothed over along the collar where the two lays meet
DROP_OUT = 1.5       # at the sides the fall drops out from the stand (dr / dz), a cone: dropped straight down it hugged
                     # the neck and its top sat 0.04-0.06 head under the photo's at |Y| 0.15-0.2 (none at the front, back)
FLARE = 0.3          # the steepest drop the fall bridges in the air (dz/dr): stiffer than that, it lies on the body


def neck_girth(nk):
    """The neck's girth C (head units): the ellipse (half-depth nd, half-width nw) perimeter, Ramanujan."""
    a, b = nk["nd"] + GAP, nk["nw"] + GAP
    h = ((a - b) / (a + b)) ** 2
    return float(np.pi * (a + b) * (1 + 3 * h / (10 + np.sqrt(4 - 3 * h))))


def neckline(nk, n=721):
    """Azimuths from the front (0) round the left side to the centre back (pi) and the arc length from the centre
    back: the pattern's u along the seam."""
    th = np.linspace(np.pi, 0.0, n)
    a, b = nk["nd"] + GAP, nk["nw"] + GAP
    x, y = a * np.cos(th), b * np.sin(th)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    return th, s


def pattern(nk):
    """The half collar as drafted, in head units: stand length (centre back to its front end), stand height, fall
    width at the back and at the point, the point's forward reach. Returns a dict."""
    C = neck_girth(nk)
    th, s = neckline(nk)
    b = nk["nw"] + GAP
    th_end = float(np.arcsin(np.clip(STAND_END * nk["nw"] / b, 0, 1)))
    u_end = float(np.interp(-th_end, -th, s))
    return {"C": C, "u_end": u_end, "th_end": th_end, "stand_h": STAND_H * C, "fall_back": FALL_BACK * C,
            "fall_point": FALL_POINT * C, "tip": FALL_TIP * C, "ext": POINT_EXT * C}


def fall_width(p, u):
    """The fall's outer edge (pattern v at u, |u| from the centre back): a curve from the back width to the point."""
    t = np.clip(np.abs(u) / (p["u_end"] + p["ext"]), 0, 1)
    # the point stands out of the curve over the last 15 % (a shirt collar's sharp corner): the columns beside the
    # point are shorter, so the outer edge rises from the point to the shoulder instead of running level
    tip = np.clip((t - 0.85) / 0.15, 0, 1) ** 2
    return p["fall_back"] + (p["fall_point"] - p["tip"] - p["fall_back"]) * t ** 2.2 + p["tip"] * tip


def fall_front(p, u):
    """The fall's front edge: v starts at 0 up to the stand's end, then slants out to the point."""
    if p["ext"] <= 0:                    # a straight front edge from the stand's end: the point is its outer corner
        return np.zeros_like(np.asarray(u, float))
    t = np.clip((np.abs(u) - p["u_end"]) / p["ext"], 0, 1)
    return t * (fall_width(p, u) - 0.004)


def theta_of_u(nk, u):
    """The neckline's azimuth at arc length |u| from the centre back (sign of u: the side), continued past the front
    as the ellipse goes on."""
    th, s = neckline(nk)
    a = np.interp(np.abs(u), s, th)
    return np.where(np.asarray(u) < 0, -a, a)       # u = 0 is the centre back (pi), never the front


def _frame(nk, th):
    """Neck surface point and outward normal (horizontal) at azimuth th."""
    a, b = nk["nd"], nk["nw"]
    px, py = nk["cx"] + a * np.cos(th), b * np.sin(th)
    nx, ny = b * np.cos(th), a * np.sin(th)
    nn = np.hypot(nx, ny)
    return px, py, nx / nn, ny / nn


def surface_table(f, nk, th, r, z_hi, z_lo=None, dz=0.003, spread=None):
    """The body's top surface (trunk, vest) along rays from the neck's surface: z_s[i, k] at azimuth th[i] and
    distance r[k] along the lay direction. The highest z where the trunk's margin is >= 0; z_lo where none."""
    z_lo = z_hi - 0.45 if z_lo is None else z_lo
    px, py, nx, ny = _frame(nk, th)
    phi = np.arctan2(ny, nx) + (spread if spread is not None else 0.0)
    dx, dy = np.cos(phi), np.sin(phi)
    r_drop = GAP + 1.5 * CLOTH + SLIT                                  # the fall's drop, outside the stand
    X = px[:, None] + r_drop * nx[:, None] + r[None, :] * dx[:, None]
    Y = py[:, None] + r_drop * ny[:, None] + r[None, :] * dy[:, None]
    zs = np.full(X.shape, z_lo)
    found = np.zeros(X.shape, bool)
    for z in np.arange(z_hi, z_lo, -dz):
        inside = (T.margin(f, X, Y, z) >= 0) & ~found
        zs[inside] = z
        found |= inside
        if found.all():
            break
    return zs


def lay_paths(px, py, nx, ny, sp, r, turn=0.06):
    """The fall's lay paths on the horizontal plane, from the drop's foot (outside the stand) outward: at distance r[k]
    along column i, (X[i, k], Y[i, k]). The direction turns from the neck's normal to the spread over the first
    `turn` head (smoothstep). The body is sampled under these very paths: sampling it along straight rays at the
    full spread put the fronts at the shoulder's height, floating in front of the chest (seen on the X grid)."""
    r_drop = GAP + 1.5 * CLOTH + SLIT
    a0 = np.arctan2(ny, nx)
    sm = np.clip(r / turn, 0, 1)
    ang = a0[:, None] + sp[:, None] * (sm * sm * (3 - 2 * sm))[None, :]
    dr = np.diff(r, prepend=r[0])
    X = (px + r_drop * nx)[:, None] + np.cumsum(np.cos(ang) * dr[None, :], axis=1)
    Y = (py + r_drop * ny)[:, None] + np.cumsum(np.sin(ang) * dr[None, :], axis=1)
    return X, Y


def body_margin(f, X, Y, z, arms=None):
    """What the collar lies on: the trunk, and the vest over it when the arms are known (its strap over the
    shoulder and the ribbed V stand proud of the trunk)."""
    m = T.margin(f, X, Y, z)
    if arms:
        m = np.maximum(m, CL.vest(f, X, Y, z, arms))
    return m


def surface_at(f, X, Y, z_hi, z_lo=None, dz=0.0015, arms=None):
    """The body's top surface (`body_margin` >= 0, scanned down) at the points (X, Y)."""
    z_lo = z_hi - 0.45 if z_lo is None else z_lo
    zs = np.full(X.shape, z_lo)
    found = np.zeros(X.shape, bool)
    for z in np.arange(z_hi, z_lo, -dz):
        inside = (body_margin(f, X, Y, z, arms) >= 0) & ~found
        zs[inside] = z
        found |= inside
        if found.all():
            break
    return zs


def spread_of(th):
    """The lay direction's turn outward (radians, signed with the side): 0 at the back and sides, SPREAD at the
    front, so the open fronts and the points fall down and outward as on an open shirt, not straight forward."""
    # a gentle ramp from the side seam (|th| 0.6 pi) to the front: neighbouring columns turn alike and never cross. As
    # w^3 over a quarter turn the spread grew in a narrow band at the front and crossed columns past SPREAD 1.1
    # full spread on the fronts (|th| < 0.35: the columns from the stand's ends to the points), the ramp past them:
    # ramped from th = 0 the points' columns got 78 % of it and went more forward than sideways
    w = np.clip((0.6 * np.pi - np.abs(th)) / (0.6 * np.pi - 0.35), 0, 1) ** 1.5
    return np.sign(th) * SPREAD * w


def fall_profile(z_top, r0, r_drop, zs_row, r_grid, v_max, ds=0.002, z_seam=None, flare=FLARE, drop_out=0.0):
    """One azimuth's fold, in the plane (r out from the neck's surface, z): the roll over the stand's top (r0, the
    stand's centre line, to r_drop), the drop down over the stand, then the lay on the body (or a stiff bridge no
    steeper than FLARE). The body's surface `zs_row` is sampled at r_grid past r_drop. Returns (r, z, s) along the
    fall's centre line, s the arc length from the seam (the pattern's v)."""
    rad = (r_drop - r0) / 2
    a = np.linspace(np.pi, 0, 24)                                       # the roll: a half circle over the stand's top
    pr = list(r0 + rad + rad * np.cos(a))
    pz = list(z_top + rad * np.sin(a))
    r, z = r_drop, pz[-1]
    s_tot = float(np.sum(np.hypot(np.diff(pr), np.diff(pz))))
    surf = lambda rr: float(np.interp(rr - r_drop, r_grid, zs_row)) + CLOTH / 2 + VEST_CLEAR   # noqa: E731
    z_floor = -np.inf if z_seam is None else z_seam
    # the drop over the stand, down to the body or to the stand's foot at most: in front, where the chest is far
    # below, the fall bridges outward from there (a straight drop to the chest made an L-shaped front edge)
    # drop_out: the drop also moves out from the stand (dr / dz), a cone round the neck rather than a wall
    while s_tot < v_max + 0.02 and z - ds > max(surf(r + ds * drop_out), z_floor):
        z -= ds
        r += ds * drop_out
        s_tot += ds * float(np.hypot(1.0, drop_out))
        pr.append(r); pz.append(z)
    r_lay = r                                                           # where the lay starts (past the drop)
    while s_tot < v_max + 0.02:                                         # the lay (or a stiff bridge)
        dr = ds * 0.7
        fl = flare if v_max - s_tot > EDGE_REST else max(flare, 3.0)   # the edge drapes onto the vest
        zn = max(surf(r + dr), z - fl * dr)
        s_tot += float(np.hypot(dr, zn - z))
        r, z = r + dr, zn
        pr.append(r); pz.append(z)
    pr, pz = np.array(pr), np.array(pz)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(pr), np.diff(pz)))])
    return pr, pz, s, r_lay


def solidify(P, thick):
    """A sheet (grid of centre points P[i, j], i along u, j along v) made a closed solid of thickness `thick`:
    offset both ways along the normal, the border closed by a strip. Returns (verts, triangles), outward."""
    nu, nv, _ = P.shape
    du = np.gradient(P, axis=0)
    dv = np.gradient(P, axis=1)
    n = np.cross(du, dv)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
    top = (P + n * thick / 2).reshape(-1, 3)
    bot = (P - n * thick / 2).reshape(-1, 3)
    V = np.concatenate([top, bot])
    idx = np.arange(nu * nv).reshape(nu, nv)
    off = nu * nv
    F = []
    a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
    F += [np.stack([a, b, c], 1), np.stack([a, c, d], 1)]
    F += [np.stack([a + off, c + off, b + off], 1), np.stack([a + off, d + off, c + off], 1)]
    ring = np.concatenate([idx[:, 0], idx[-1, 1:], idx[-2::-1, -1], idx[0, -2:0:-1]])   # the border, one loop
    r0, r1 = ring, np.roll(ring, -1)
    F += [np.stack([r0, r0 + off, r1], 1), np.stack([r1, r0 + off, r1 + off], 1)]
    F = np.concatenate(F)
    if _signed_volume(V, F) < 0:
        F = F[:, ::-1]
    return V, F


def _signed_volume(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)


def collar(f, nk, nu=181, nv=44, arms=None):
    """The shirt collar from its pattern, folded on the neck and laid on the vest: (stand, fall, point buttons)
    meshes, each a closed solid (verts, triangles). Also sets `f.collar_open`, the shirt's opening under the stand's ends."""
    p = pattern(nk)
    hs = p["stand_h"]
    # the neckline seam where the neck meets the shoulders (the trunk's top just outside the stand), smoothed
    # round the neck; the head build's collar row is only an upper bound (the chin hides the neck in front)
    tb = np.linspace(-np.pi, np.pi, 145)
    zb = surface_table(f, nk, tb, np.array([0.0]), nk["z_c"] + 0.02, dz=0.002)[:, 0]
    zb = np.convolve(np.concatenate([zb[-6:], zb, zb[:6]]), np.ones(13) / 13, mode="valid")
    front = lambda th_: np.clip(np.cos(th_), 0, 1) ** 2                 # noqa: E731
    # the roll line runs down from the centre back already: 0 at the back, 0.35 at the sides, 1 in front (the X grid:
    # on the photo the collar's top is +0.04 at the back, +0.01 at the neck's side, under the chin in front)
    down = lambda th_: ((1 + np.cos(th_)) / 2) ** 1.5                  # noqa: E731
    # the neckline drops and comes forward in front, and the stand narrows there: the roll line runs down from the
    # back to the front (a level roll made two upright blocks beside the neck)
    seam = lambda th_: np.interp(th_, tb, zb) - FRONT_DROP * down(th_)    # noqa: E731
    h_of = lambda th_: hs * (1 - (1 - STAND_FRONT) * down(th_))           # noqa: E731
    p["seam"] = zb
    # the collar is part of the shirt: each stand's end is sewn on the top of its front's placket, on the chest.
    # The neckline comes forward in front by what it takes to reach the chest's surface there
    th_e = np.array([p["th_end"]])
    ex, ey, enx, eny = _frame(nk, th_e)
    z_end = float(seam(th_e)[0])
    r_s = GAP + CLOTH / 2
    x_t = float(front_surface(f, ey + r_s * eny, np.array([z_end]))[0]) + PLACKET_T / 2
    out_end = x_t - (ex[0] + r_s * enx[0]) if np.isfinite(x_t) else FRONT_OUT * front(th_e)[0]
    k_out = max(out_end, 0.0) / max(front(th_e)[0], 1e-3)
    fwd = lambda th_: k_out * front(th_)                               # noqa: E731
    # the stand leans back toward the neck as it rises: its ends sit forward on the plackets, its top hugs the neck
    # (stood straight up from the chest, the collar's front was 0.04-0.06 head before the photo in profile)
    lean = lambda th_, z_: fwd(th_) * STAND_LEAN * np.clip((z_ - seam(th_)) / h_of(th_), 0, 1)  # noqa: E731
    y_end = float(ey[0] + r_s * eny[0])            # straight forward (+X): the opening keeps the stand's width
    # the stand: u over both halves to its ends, v up the neck; its ends rounded (top drops, bottom rises: the
    # pattern's curved end)
    ue = p["u_end"] - 0.012                         # 0.012 head shorter than the fall: its end hides under the fall
    us = np.linspace(-ue, ue, nu)
    t = np.abs(us) / ue
    v_lo = 0.0 * t                                  # the stand's foot on the neckline to its ends: sewn on the plackets
    v_hi = hs * (1 - 0.30 * t ** 6)
    th = theta_of_u(nk, us)
    px, py, nx, ny = _frame(nk, th)
    px = px + fwd(th)
    j = np.linspace(0, 1, 12)
    V = (v_lo[:, None] + (v_hi - v_lo)[:, None] * j[None, :]) * (h_of(th) / hs)[:, None]
    rs = GAP + CLOTH / 2
    S = np.stack([np.broadcast_to((px + rs * nx)[:, None], V.shape),
                  np.broadcast_to((py + rs * ny)[:, None], V.shape), seam(th)[:, None] + V], axis=2)
    S[..., 0] -= lean(th[:, None], S[..., 2])
    stand = solidify(S, CLOTH)

    # the fall: u over both halves to the points; per azimuth the fold's profile, v from the seam
    U = p["u_end"] + p["ext"]
    uf = np.linspace(-U, U, nu)
    thf = theta_of_u(nk, uf)
    px, py, nx, ny = _frame(nk, thf)
    px = px + fwd(thf)
    sp = spread_of(thf)
    # the lay directions fan out and never cross: on each side the direction only turns one way from the front to
    # the back (crossing columns folded the sheet over itself at the stand's ends)
    phi = np.arctan2(ny, nx) + sp
    for side in (thf >= 0, thf < 0):
        idx = np.flatnonzero(side)
        order = idx[np.argsort(np.abs(thf[idx]))]
        g = np.abs(phi[order])
        phi[order] = np.sign(phi[order]) * np.maximum.accumulate(g)
    sp = phi - np.arctan2(ny, nx)
    r_grid = np.arange(0.0, 0.40, 0.004)
    zt = seam(thf) + h_of(thf)
    LX, LY = lay_paths(px, py, nx, ny, sp, r_grid)
    zs = surface_at(f, LX, LY, float(zt.max()), arms=arms)
    # cloth bridges narrow dips (the step from the shirt in the V up to the vest's rib): a local maximum first (it
    # rests on the ridges' tops), then smoothed. Smoothing alone sank the fall under the rib: jagged red notches
    zs = _smooth(_smooth(_dilate(_dilate(zs, 1, 4), 0, 3), 1, 3), 0, 5)
    vmax = fall_width(p, uf)
    vmin = fall_front(p, uf)
    P = np.zeros((nu, nv, 3))
    lay = np.zeros((nu, nv))
    chest = ChestTable(f, float(zt.max()), arms)
    r0, r_drop = GAP + CLOTH / 2, GAP + 1.5 * CLOTH + SLIT
    for i in range(nu):
        fl = FLARE + (FLARE_FRONT - FLARE) * float(front(thf[i]))
        wf = float(np.clip((0.8 - abs(thf[i])) / 0.45, 0, 1))
        wf = wf * wf * (3 - 2 * wf)                         # smoothstep: no crease where the two lays meet
        # the cone only on the front sides (|th| 0.6 to 1.0 in, full to 1.3, out by 2.0), where the photo's collar
        # rises toward the jaw: kept off the fronts on the chest (mixed lays pleated them) and off the sides and the
        # back (seen in profile the vest showed under it; at the back it stood off the shoulders as a cape)
        cone = float(np.clip((abs(thf[i]) - 0.6) / 0.4, 0, 1) * np.clip((2.0 - abs(thf[i])) / 0.7, 0, 1))
        cone = cone * cone * (3 - 2 * cone)
        pr, pz, s, r_lay = fall_profile(zt[i], r0, r_drop, zs[i], r_grid, vmax[i], z_seam=float(seam(thf[i])), flare=fl,
                                 drop_out=DROP_OUT * cone)
        v = vmin[i] + (vmax[i] - vmin[i]) * np.linspace(0, 1, nv)
        rr, zz = np.interp(v, s, pr), np.interp(v, s, pz)
        # the roll and the drop along the neck's normal, then the lay along its path (`lay_paths`, the one the
        # body was sampled under)
        k = np.clip(rr - r_drop, 0, None)
        P[i, :, 0] = np.where(rr <= r_drop, px[i] + rr * nx[i], np.interp(k, r_grid, LX[i]))
        P[i, :, 1] = np.where(rr <= r_drop, py[i] + rr * ny[i], np.interp(k, r_grid, LY[i]))
        P[i, :, 2] = zz
        # the pull ramps in past the drop, no crease (from the roll, it pulled the sides' cone, still in the air,
        # onto the body: pinches at the roll over the buttons)
        lay[i] = np.clip((rr - r_lay) / 0.05, 0, 1)
        # the fronts laid on the chest itself: a height field seen from above cannot drape down a near-vertical
        # chest (a point goes lower only by going forward), so the fronts either stood forward and hung near the
        # centre or stayed level as rounded tabs. Here the lay runs in the (Y, z) plane at CHEST_ANGLE from down,
        # X on the chest's surface; blended into the plain lay toward the sides
        if wf > 0:
            # from the drop's foot (r_lay): with the sides' cone the drop is already past r_drop, and started at its
            # top the chest lay jumped 0.04 head between columns (pinches over the buttons)
            k0 = int(np.searchsorted(pr, r_lay + 1e-6))
            s0 = float(s[max(k0 - 1, 0)])
            sl = np.clip(v - s0, 0, None)
            if sl.max() > 0:
                # one angle for every blended column: ramped toward level (pi/2) the side columns lay sideways
                # at one height and the fronts read as flat shelves over the shoulders
                ang = CHEST_ANGLE
                j0 = int(np.argmin(np.abs(v - s0)))
                y0, z0 = P[i, j0, 1], P[i, j0, 2]
                yc = y0 + np.sign(thf[i]) * sl * np.sin(ang)
                zc = z0 - sl * np.cos(ang)
                xc_ = chest.x(yc, zc)
                ok = np.isfinite(xc_)
                b = wf * np.clip(sl / 0.03, 0, 1) * ok
                xc_ = np.where(ok, xc_, P[i, :, 0])
                P[i, :, 0] = (1 - b) * P[i, :, 0] + b * xc_
                P[i, :, 1] = (1 - b) * P[i, :, 1] + b * yc
                P[i, :, 2] = (1 - b) * P[i, :, 2] + b * zc
    P[..., 0] -= lean(thf[:, None], P[..., 2])
    P = wrap_on_body(f, P, lay, arms)
    # where the fronts on the chest meet the cone at the sides the two lays left a crease down the fall: smoothed
    # along the collar there (past the roll only: smoothed with it, the roll grooved; the points keep their shape)
    wu = np.clip((np.abs(thf) - 0.4) / 0.15, 0, 1) * np.clip((1.6 - np.abs(thf)) / 0.3, 0, 1)
    w = (wu[:, None] * lay)[..., None]
    P = P * (1 - w) + _smooth(P, 0, SEAM_SMOOTH) * w
    fall = solidify(P, CLOTH)
    # the button-down collar: a small button near each point, on the fall's top face (reference)
    du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
    nrm = np.cross(du, dv)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=2, keepdims=True), 1e-12)
    pts = []
    for sgn in (1, -1):
        i = int(np.argmin(np.abs(uf - sgn * (p["u_end"] - 0.03))))
        jj = int(0.72 * (nv - 1))
        n = nrm[i, jj]
        if n[2] < 0:
            n = -n
        pts.append(_dome(P[i, jj] + n * (CLOTH / 2 + 0.0015), 0.0055, 0.004, axis=n))
    z_hi = z_end
    # the opening: from the stand's ends to the first button just under them (the stands nearly meet on the
    # placket, reference); a long V of skin read as an open-necked shirt
    f.collar_open = {"z_hi": z_hi, "w_hi": y_end, "z_lo": z_hi - 0.05, "xc": nk["cx"]}
    return stand, fall, pts


def _smooth(a, axis, k):
    """A box filter of half-width k along one axis, the ends held (edge-padded)."""
    a = np.moveaxis(np.asarray(a, float), axis, 0)
    pad = np.concatenate([np.repeat(a[:1], k, 0), a, np.repeat(a[-1:], k, 0)])
    c = np.cumsum(np.concatenate([np.zeros_like(a[:1]), pad]), 0)
    out = (c[2 * k + 1:] - c[:-2 * k - 1]) / (2 * k + 1)
    return np.moveaxis(out, 0, axis)


class ChestTable:
    """The body's front surface (trunk and vest, `body_margin`) as X over a (Y, z) grid, plus the fall's clearance:
    where the fronts lie on the chest."""

    def __init__(self, f, z_hi, arms=None, dy=0.004, dz=0.004, dx=0.002):
        self.y = np.arange(-0.36, 0.36 + 1e-9, dy)
        self.z = np.arange(z_hi, z_hi - 0.36, -dz)
        X = np.full((len(self.z), len(self.y)), np.nan)
        for a, zz in enumerate(self.z):
            row = X[a]
            for x in np.arange(0.6, f.trunk["xc"], -dx):
                todo = np.isnan(row)
                if not todo.any():
                    break
                hit = todo & (body_margin(f, np.full(self.y.shape, x), self.y, float(zz), arms) >= 0)
                row[hit] = x
        # the gaps (beside the body, under the table) filled from the nearest value along the row, then down the
        # rows: a point with no chest under it kept the plain lay and the blend jumped between the two (blades)
        for row in X:
            ok = np.isfinite(row)
            if ok.any() and not ok.all():
                idx = np.flatnonzero(ok)
                row[:] = np.interp(np.arange(len(row)), idx, row[idx])
        for a in range(1, len(X)):
            X[a] = np.where(np.isfinite(X[a]), X[a], X[a - 1])
        self.X = X + CLOTH / 2 + VEST_CLEAR

    def x(self, Y, z):
        from scipy.ndimage import map_coordinates
        ci = (np.asarray(Y) - self.y[0]) / (self.y[1] - self.y[0])
        ri = (self.z[0] - np.asarray(z)) / (self.z[0] - self.z[1])
        filled = np.where(np.isfinite(self.X), self.X, -9.0)
        out = map_coordinates(filled, [ri, ci], order=1, mode="nearest")
        return np.where(out > -1.0, out, np.nan)


def wrap_on_body(f, P, lay, arms=None, reach=0.15, step=0.002):
    """The lay pulled back onto the body horizontally. The lay paths run at the height the surface scan found;
    where a path leaves the chest's footprint (the chest is nearly vertical in front) the scan finds nothing and the
    cloth hung as a curtain 0.06 head in front of the chest (the X grid). Each lay point moves toward the trunk's
    axis until it is CLOTH/2 + VEST_CLEAR off the body; the pull is smoothed over the sheet so it bends, not creases."""
    xc = f.trunk["xc"]
    Q = P.reshape(-1, 3)
    d = np.sqrt((Q[:, 0] - xc) ** 2 + Q[:, 1] ** 2)
    ux, uy = (xc - Q[:, 0]) / np.maximum(d, 1e-9), -Q[:, 1] / np.maximum(d, 1e-9)
    # in front straight back (-X): toward the axis it also pulled the points in toward the centre (Y 0.10, photo 0.20)
    fr = Q[:, 0] > xc
    ux, uy = np.where(fr, -1.0, ux), np.where(fr, 0.0, uy)
    hit = np.full(len(Q), np.nan)
    zb = np.round(Q[:, 2] / 0.003) * 0.003
    for z in np.unique(zb):
        sel = np.flatnonzero((zb == z) & (lay.ravel() > 0))
        if len(sel) == 0:
            continue
        for t in np.arange(0.0, reach, step):
            todo = sel[np.isnan(hit[sel])]
            if len(todo) == 0:
                break
            X, Y = Q[todo, 0] + t * ux[todo], Q[todo, 1] + t * uy[todo]
            inside = body_margin(f, X, Y, float(z), arms) >= 0
            hit[todo[inside]] = t
    pull = np.nan_to_num(hit, nan=0.0) - (CLOTH / 2 + VEST_CLEAR)
    raw = np.clip(pull, 0, None).reshape(lay.shape)
    # a local minimum first (never past what the neighbourhood allows: smoothed alone it sank into the vest's bulges,
    # red specks), then smoothed (capped point by point it crumpled)
    low = -_dilate(_dilate(-raw, 0, 2), 1, 2)
    pull = _smooth(_smooth(_smooth(_smooth(low, 0, 4), 1, 4), 0, 4), 1, 4) * lay
    out = P.copy()
    out[..., 0] += pull * ux.reshape(lay.shape)
    out[..., 1] += pull * uy.reshape(lay.shape)
    return out


def _dilate(a, axis, k):
    """A running maximum over 2k+1 samples along `axis` (edges clamped)."""
    out = a.copy()
    n = a.shape[axis]
    for d in range(1, k + 1):
        for sh in (d, -d):
            idx = np.clip(np.arange(n) + sh, 0, n - 1)
            out = np.maximum(out, np.take(a, idx, axis=axis))
    return out


def vertex_normals(V, F):
    """Area-weighted vertex normals."""
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], n)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)


# --- the shirt's front: the opening under the collar's stand, the placket, the buttons ---------------------------

def open_half(f, z):
    """Half-width of the shirt's opening in front at height z: from the stand's ends (`collar`) down to the first
    button, one straight line each side."""
    o = f.collar_open
    return o["w_hi"] * float(np.clip((z - o["z_lo"]) / (o["z_hi"] - o["z_lo"]), 0, None))


SHIRT_IN = 0.015      # the shirt's surface under the vest's (the trunk inset, build_body)
PLACKET_W = 0.018     # each front's placket (button stand), head units
PLACKET_T = 0.008     # its cloth, two layers folded
BUTTON_R = 0.0095     # button radius; 0.006 thick


def shirt_front(f, X, Y, z, m):
    """The shirt's body (the trunk part, inset under the vest): only the opening recessed (0.006 head) so the skin
    between the fronts sits behind them. The fronts' plackets and the buttons are their own pieces
    (`shirt_pieces`), sewn on this body and on the collar's stand."""
    if not hasattr(f, "collar_open"):
        return m
    o = f.collar_open
    if not (o["z_lo"] - 0.02 < z < o["z_hi"] + 0.05):
        return m
    front = X > f.trunk["xc"]
    w = open_half(f, z)
    return m - 0.006 * np.clip((w - np.abs(Y)) / 0.004, 0, 1) * front * (z > o["z_lo"])


def button_rows(f):
    """The buttons on the placket under the opening: the first where the fronts meet, the next 0.07 head down
    (reference: two show above the vest's V)."""
    z_lo = f.collar_open["z_lo"]
    return (z_lo - 0.012, z_lo - 0.075)


def shirt_colours(f, v, col):
    """The shirt's body: one cloth colour; skin in the opening (the chest between the fronts)."""
    out = np.broadcast_to(np.median(col, axis=0), col.shape).copy()
    if not hasattr(f, "collar_open"):
        return out
    o = f.collar_open
    front = v[:, 0] > f.trunk["xc"]
    w = np.array([open_half(f, z) for z in v[:, 2]])
    sk = f.rgb[f.m & (f.k == FA.SKIN)]
    skin = np.median(sk, axis=0) if len(sk) else np.array([190, 130, 95])
    opening = front & (np.abs(v[:, 1]) < w - 0.002) & (v[:, 2] > o["z_lo"])
    out[opening] = skin
    return out


def front_surface(f, Y, z, x_hi=0.7, dx=0.0015):
    """The shirt body's front surface X at (Y, z) (arrays, same shape): scanned in from the front."""
    Y, z = np.broadcast_arrays(np.asarray(Y, float), np.asarray(z, float))
    X = np.full(Y.shape, np.nan)
    for zz in np.unique(z):
        sel = z == zz
        yy = Y[sel]
        xs = np.full(yy.shape, np.nan)
        for x in np.arange(x_hi, f.trunk["xc"], -dx):
            hit = np.isnan(xs) & (T.margin(f, np.full(yy.shape, x), yy, zz) - SHIRT_IN >= 0)
            xs[hit] = x
            if not np.isnan(xs).any():
                break
        X[sel] = xs
    return X


def shirt_pieces(f, nk, nz=70, nw=8):
    """The shirt's fronts, sewn on its body: each front's placket a band from the collar stand's end (the seam) down
    under the vest, its inner edge on the opening (`open_half`: apart above the first button, side by side below,
    the figure's left over the right by the cloth); the buttons on the seam between them, round, domed.
    Returns [(verts, triangles), ...] for the plackets, and the buttons apart."""
    o = f.collar_open
    z_top = o["z_hi"] + 0.014                             # up into the stand's end: the seam overlaps
    z_bot = f.trunk["z_top"] - 0.30                       # well under the vest's V (hidden there)
    zs = np.linspace(z_top, z_bot, nz)
    plackets = []
    for sgn in (1, -1):
        w_in = np.array([open_half(f, z) for z in zs])
        j = np.linspace(0, 1, nw)
        Yg = sgn * (w_in[:, None] + PLACKET_W * j[None, :])
        Zg = np.broadcast_to(zs[:, None], Yg.shape)
        Xs = front_surface(f, Yg, Zg)
        Xs = np.where(np.isnan(Xs), np.nanmin(Xs), Xs)
        lift = PLACKET_T / 2 + 0.001 + (0.0015 if sgn > 0 else 0.0)
        P = np.stack([Xs + lift, Yg, Zg], axis=2)
        plackets.append(solidify(P if sgn > 0 else P[:, ::-1], PLACKET_T))
    buttons = []
    for zb in button_rows(f):
        xb = float(front_surface(f, np.array([0.0]), np.array([zb]))[0]) + PLACKET_T + 0.002
        buttons.append(_dome(np.array([xb, 0.0, zb]), BUTTON_R, 0.006))
    return plackets, buttons


def _dome(c, r, t, n=20, m=6, axis=(1.0, 0.0, 0.0)):
    """A button: a flattened closed sphere (radius r, thickness t) facing `axis` at centre c."""
    th = np.linspace(0, np.pi, m + 2)[1:-1]
    ph = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rings = [np.stack([np.full(n, np.cos(a) * t / 2), np.sin(a) * r * np.cos(ph), np.sin(a) * r * np.sin(ph)], 1)
             for a in th]
    V = np.concatenate([[[t / 2, 0, 0]], *rings, [[-t / 2, 0, 0]]])
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    b = np.cross(a, [0.0, 0.0, 1.0]) if abs(a[2]) < 0.9 else np.cross(a, [0.0, 1.0, 0.0])
    b /= np.linalg.norm(b)
    V = V @ np.stack([a, b, np.cross(a, b)]) + c
    F = []
    for k in range(n):
        F.append([0, 1 + k, 1 + (k + 1) % n])
    for i in range(m - 1):
        a0, a1 = 1 + i * n, 1 + (i + 1) * n
        for k in range(n):
            k1 = (k + 1) % n
            F += [[a0 + k, a1 + k, a1 + k1], [a0 + k, a1 + k1, a0 + k1]]
    last, bot = 1 + (m - 1) * n, len(V) - 1
    for k in range(n):
        F.append([bot, last + (k + 1) % n, last + k])
    F = np.array(F)
    if _signed_volume(V, F) < 0:
        F = F[:, ::-1]
    return V, F
