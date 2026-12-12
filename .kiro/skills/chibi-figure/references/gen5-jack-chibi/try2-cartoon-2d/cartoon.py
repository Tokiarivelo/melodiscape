"""2D chibi cartoon from a selfie: traced hair and face silhouettes, exaggerated (bigger head and eyes, shorter
rounder lower face), flat cel colours with one shadow tone, measured colours. Writes chibi_2d.svg and .png."""
import math
import sys

import numpy as np
from PIL import Image
from scipy import ndimage
from skimage import measure

OUT = sys.argv[1] if len(sys.argv) > 1 else "cartoon"
import os  # noqa: E402
os.makedirs(OUT, exist_ok=True)

hair = np.load("hair.npy")
skin = np.load("skin.npy")
rgb = np.asarray(Image.open("src/photo.jpg").convert("RGB"))

# ---------------------------------------------------------------- landmarks (photo pixels, 1536 x 2048)
EYE_L, EYE_R = np.array([770, 937]), np.array([1039, 911])
MID = (EYE_L + EYE_R) / 2
ANG = math.atan2(EYE_R[1] - EYE_L[1], EYE_R[0] - EYE_L[0])     # head tilt, levelled
EYE_Y = MID[1]


def med(x0, y0, x1, y1):
    return np.median(rgb[y0:y1, x0:x1].reshape(-1, 3), 0).astype(int)


def hexc(c, k=1.0):
    c = np.clip(np.array(c) * k, 0, 255).astype(int)
    return "#%02x%02x%02x" % tuple(c)


SKIN = med(800, 700, 1000, 780)          # forehead, lit
SKIN_S = med(1050, 1000, 1150, 1100)     # cheek in shade
HAIR = med(800, 450, 1000, 550)
SHIRT = np.array([72, 70, 76])
LIP = med(850, 1180, 980, 1210)
print("skin", SKIN, "shade", SKIN_S, "hair", HAIR, "lip", LIP)


def chibi(p):
    """Photo pixel -> cartoon head space: level the tilt, then shorten and round the lower face."""
    p = np.asarray(p, float) - MID
    c, s = math.cos(-ANG), math.sin(-ANG)
    p = np.array([c * p[0] - s * p[1], s * p[0] + c * p[1]])
    if p[1] > 0:                                   # below the eye line
        t = min(1.0, p[1] / 520.0)
        p = np.array([p[0] * (1 + 0.10 * t - 0.12 * t * t), p[1] * 0.74])
    return p


def contour(mask, sigma=5, tol=2.5):
    m = ndimage.gaussian_filter(mask.astype(float), sigma)
    cs = measure.find_contours(m, 0.5)
    c = max(cs, key=len)
    c = measure.approximate_polygon(c, tol)
    return [chibi((x, y)) for y, x in c]


def path(pts, close=True):
    """Smooth closed path through points (Catmull-Rom as cubic Beziers)."""
    P = [np.asarray(p) for p in pts]
    n = len(P)
    d = "M %.1f %.1f " % tuple(P[0])
    rng = range(n) if close else range(n - 1)
    for i in rng:
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
        if not close:
            p0 = P[max(i - 1, 0)]
            p3 = P[min(i + 2, n - 1)]
        c1 = p1 + (p2 - p0) / 6
        c2 = p2 - (p3 - p1) / 6
        d += "C %.1f %.1f %.1f %.1f %.1f %.1f " % (*c1, *c2, *p2)
    return d + ("Z" if close else "")


# head silhouettes: the face without the neck (cut a little under the chin), hair as traced (curly edge kept)
face_m = skin.copy()
face_m[1440:] = False
face_m[:, 1290:] = False                       # the ear is drawn on its own
face_pts = contour(face_m, sigma=9, tol=3)
hair_pts = contour(hair, sigma=4, tol=2.0)

# scale the head into the canvas
S = 0.72
CX, CY = 450, 455                               # eye-line centre on the canvas


def T(p):
    p = np.asarray(p)
    return np.array([CX + p[0] * S, CY + p[1] * S])


face_pts = [T(p) for p in face_pts]
hair_pts = [T(p) for p in hair_pts]


def L(p):
    return T(chibi(p))


eyeL, eyeR = L(EYE_L), L(EYE_R)
nose = L((911, 1075))
mouth = L((921, 1222))
chin = L((935, 1430))
def round_face(pts, eyes_y, mouth_y):
    P = np.array(pts)
    c = np.array([P[:, 0].mean(), eyes_y + 10])
    th = np.degrees(np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0]))     # 90 = down
    r = np.hypot(P[:, 0] - c[0], P[:, 1] - c[1])
    grid = np.arange(-180, 180, 3.0)
    rr = np.interp(grid, np.sort(th), r[np.argsort(th)], period=360)
    # the jaw (below the mouth corners, angles 30..150): an ellipse, wide and soft, chin below the mouth
    half_w = 0.5 * (np.interp(-5, grid, rr) + np.interp(-175, grid, rr))   # cheek half width at the eyes
    jaw_h = (mouth_y - c[1]) + 0.50 * half_w
    for i, g in enumerate(grid):
        if -10 < g < 190 or g < -170:
            gg = g if g > -170 else g + 360
            a = math.radians(gg)
            e = 1.0 / math.sqrt((math.cos(a) / half_w) ** 2 + (max(math.sin(a), 0) / jaw_h) ** 2 + 1e-12)
            w = min(1.0, (min(gg + 10, 190 - gg)) / 25.0)
            rr[i] = (1 - w) * rr[i] + w * e
    k = np.ones(5) / 5                       # smooth the radius (no notch at the ear)
    rr = np.convolve(np.r_[rr[-2:], rr, rr[:2]], k, "valid")
    return [c + R * np.array([math.cos(math.radians(g)), math.sin(math.radians(g))]) for g, R in zip(grid, rr)]


face_pts = round_face(face_pts, (eyeL[1] + eyeR[1]) / 2, mouth[1])
chin = np.array([450, max(p[1] for p in face_pts)])
face_w = max(p[0] for p in face_pts) - min(p[0] for p in face_pts)
fx0, fx1 = min(p[0] for p in face_pts), max(p[0] for p in face_pts)
print("face width", round(face_w), "chin", chin.round(), "mouth", mouth.round())

ink = "#2a1712"
sk, sk_s = hexc(SKIN, 1.0), hexc(SKIN_S, 0.92)
svg = []
A = svg.append
A('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 1200" width="900" height="1200">')
A('<defs><radialGradient id="bg" cx="50%%" cy="40%%" r="70%%"><stop offset="0" stop-color="#fdf1e4"/>'
  '<stop offset="1" stop-color="#f2d9c4"/></radialGradient>'
  '<filter id="soft" x="-30%%" y="-30%%" width="160%%" height="160%%"><feGaussianBlur stdDeviation="14"/></filter>'
  '<filter id="soft4"><feGaussianBlur stdDeviation="4"/></filter>'
  '<clipPath id="faceclip"><path d="%s"/></clipPath></defs>' % path(face_pts))
A('<rect width="900" height="1200" fill="url(#bg)"/>')
A('<ellipse cx="450" cy="1135" rx="230" ry="34" fill="#e2c3aa"/>')

# ---------------------------------------------------------------- body (tiny, under the big head)
by = chin[1] - 34
sh_w = face_w * 0.33
legs_top = by + 225
for sx in (-1, 1):
    # arms (skin) and sleeves
    A('<path d="M %.0f %.0f Q %.0f %.0f %.0f %.0f" stroke="%s" stroke-width="44" stroke-linecap="round" fill="none"/>'
      % (450 + sx * (sh_w + 10), by + 120, 450 + sx * (sh_w + 40), by + 190, 450 + sx * (sh_w + 30), by + 228, ink))
    A('<path d="M %.0f %.0f Q %.0f %.0f %.0f %.0f" stroke="%s" stroke-width="36" stroke-linecap="round" fill="none"/>'
      % (450 + sx * (sh_w + 10), by + 120, 450 + sx * (sh_w + 40), by + 190, 450 + sx * (sh_w + 30), by + 228, sk))
    # legs, jeans, sneakers
    lx = 450 + sx * 52
    A('<rect x="%.0f" y="%.0f" width="78" height="120" rx="30" fill="#33405e" stroke="%s" stroke-width="5"/>'
      % (lx - 39, legs_top - 10, ink))
    A('<path d="M %.0f %.0f h 96 a 30 28 0 0 1 0 56 h -96 a 20 28 0 0 1 0 -56 Z" fill="#f4f4f2" stroke="%s" '
      'stroke-width="5"/>' % (lx - 50 + (8 if sx > 0 else -8), legs_top + 98, ink))
    A('<path d="M %.0f %.0f h 104" stroke="#9aa0a6" stroke-width="8" stroke-linecap="round"/>'
      % (lx - 50 + (8 if sx > 0 else -8), legs_top + 146))
# tee: rounded trapezoid with short sleeves
tee = [(450 - sh_w, by + 40), (450 - sh_w - 70, by + 120), (450 - sh_w - 40, by + 160), (450 - sh_w + 10, by + 140),
       (450 - sh_w + 20, by + 235), (450 + sh_w - 20, by + 235), (450 + sh_w - 10, by + 140), (450 + sh_w + 40, by + 160),
       (450 + sh_w + 70, by + 120), (450 + sh_w, by + 40)]
A('<path d="M %s Z" fill="%s" stroke="%s" stroke-width="6" stroke-linejoin="round"/>'
  % (" L ".join("%.0f %.0f" % p for p in tee), hexc(SHIRT), ink))
A('<path d="M %.0f %.0f Q 450 %.0f %.0f %.0f" fill="none" stroke="#2e2c31" stroke-width="12" stroke-linecap="round"/>'
  % (400, by + 40, by + 82, 500, by + 40))
A('<text x="450" y="%.0f" text-anchor="middle" font-family="Arial Black, Archivo Black, Impact, sans-serif" '
  'font-weight="900" font-size="50" fill="#d21f3c" stroke="#7a0f20" stroke-width="2">MATH</text>' % (by + 185))
for sx in (-1, 1):   # hands
    A('<circle cx="%.0f" cy="%.0f" r="26" fill="%s" stroke="%s" stroke-width="5"/>'
      % (450 + sx * (sh_w + 30), by + 232, sk, ink))
# neck
A('<rect x="415" y="%.0f" width="70" height="60" fill="%s" stroke="%s" stroke-width="5"/>' % (by + 2, sk_s, ink))

# ---------------------------------------------------------------- head
# ears (the right one traced, the left mirrored), behind the face
for sx in (-1, 1):
    ex = (fx1 - 6) if sx > 0 else (fx0 + 6)
    ey = (eyeL[1] + eyeR[1]) / 2 + 52
    A('<ellipse cx="%.0f" cy="%.0f" rx="34" ry="50" fill="%s" stroke="%s" stroke-width="6"/>' % (ex, ey, sk, ink))
    A('<path d="M %.0f %.0f q %.0f 10 0 46" fill="none" stroke="%s" stroke-width="5" stroke-linecap="round"/>'
      % (ex + 6 * sx, ey - 22, 14 * sx, hexc(SKIN_S, 0.75)))
A('<path d="%s" fill="%s" stroke="%s" stroke-width="7" stroke-linejoin="round"/>' % (path(face_pts), sk, ink))
# cel shadow: right cheek and jaw, under the hairline
A('<g clip-path="url(#faceclip)">')
A('<ellipse cx="%.0f" cy="%.0f" rx="%.0f" ry="%.0f" fill="%s" opacity="0.55" filter="url(#soft)"/>'
  % (fx1 + 40, mouth[1] - 10, face_w * 0.28, face_w * 0.55, sk_s))
A('<ellipse cx="%.0f" cy="%.0f" rx="%.0f" ry="34" fill="%s" opacity="0.5" filter="url(#soft)"/>'
  % ((fx0 + fx1) / 2 + 20, min(p[1] for p in face_pts) + 22, face_w * 0.5, sk_s))
A('</g>')
# blush
for e in (eyeL, eyeR):
    A('<ellipse cx="%.0f" cy="%.0f" rx="36" ry="18" fill="#e0795c" opacity="0.35"/>' % (e[0] + (e[0] - 450) * 0.15, e[1] + 70))

# hair, over the forehead edge, with a few curl strokes inside
A('<path d="%s" fill="%s" stroke="%s" stroke-width="6" stroke-linejoin="round"/>' % (path(hair_pts), hexc(HAIR, 0.8), ink))
hx0, hx1 = min(p[0] for p in hair_pts), max(p[0] for p in hair_pts)
hy0 = min(p[1] for p in hair_pts)
rnd = np.random.default_rng(3)
hair_poly = measure.points_in_poly
inside = np.array(hair_pts)
for k in range(26):
    x, y = rnd.uniform(hx0 + 20, hx1 - 20), rnd.uniform(hy0 + 18, hy0 + 190)
    if not measure.points_in_poly([[x, y]], inside)[0]:
        continue
    r = rnd.uniform(13, 22)
    a0 = rnd.uniform(0, 360)
    A('<path d="M %.1f %.1f a %.1f %.1f 0 1 1 %.1f %.1f" fill="none" stroke="#565c66" stroke-width="4" opacity="0.7" '
      'stroke-linecap="round"/>' % (x + r * math.cos(math.radians(a0)), y + r * math.sin(math.radians(a0)), r, r,
                                     -2 * r * math.cos(math.radians(a0)) * 0.9, -2 * r * math.sin(math.radians(a0)) * 0.9))

# brows: thick near the nose, tapering out, nearly straight
for e, sx in ((eyeL, -1), (eyeR, 1)):
    x0, x1 = e[0] - 62 * sx * -1 * -1, e[0] + 62 * sx
    xi, xo = e[0] - 46 * sx, e[0] + 64 * sx
    y = e[1] - 62
    A('<path d="M %.0f %.0f Q %.0f %.0f %.0f %.0f Q %.0f %.0f %.0f %.0f Z" fill="%s"/>'
      % (xi, y + 4, (xi + xo) / 2, y - 14, xo, y + 6, (xi + xo) / 2, y - 2, xi, y + 16, hexc(HAIR, 0.7)))

# eyes: big almond, heavy calm upper lid, brown iris, two highlights
for e, sx in ((eyeL, -1), (eyeR, 1)):
    w, h = 64, 34
    x, y = e
    almond = "M %.0f %.0f Q %.0f %.0f %.0f %.0f Q %.0f %.0f %.0f %.0f Z" % (
        x - w, y + 2, x, y - h * 1.25, x + w, y - 2 * sx * -1, x + 4 * sx, y + h * 1.05, x - w, y + 2)
    A('<clipPath id="eye%d"><path d="%s"/></clipPath>' % (sx, almond))
    A('<path d="%s" fill="#fbf6ef"/>' % almond)
    A('<g clip-path="url(#eye%d)">' % sx)
    A('<circle cx="%.0f" cy="%.0f" r="31" fill="#5b2e14"/>' % (x + 6 * sx, y + 4))
    A('<circle cx="%.0f" cy="%.0f" r="24" fill="#3b1d0c"/>' % (x + 6 * sx, y + 6))
    A('<circle cx="%.0f" cy="%.0f" r="13" fill="#120804"/>' % (x + 6 * sx, y + 6))
    A('<path d="M %.0f %.0f h 140 v 22 h -140 Z" fill="#c9b8a8" opacity="0.6"/>' % (x - 70, y - 40))
    A('</g>')
    A('<circle cx="%.0f" cy="%.0f" r="9" fill="#fff"/>' % (x - 6 + 6 * sx, y - 6))
    A('<circle cx="%.0f" cy="%.0f" r="4" fill="#fff"/>' % (x + 16 + 6 * sx, y + 14))
    # heavy upper lid line and lid crease
    A('<path d="M %.0f %.0f Q %.0f %.0f %.0f %.0f" fill="none" stroke="%s" stroke-width="9" stroke-linecap="round"/>'
      % (x - w - 4, y + 4, x, y - h * 1.28, x + w + 4, y - 2 * sx * -1, ink))
    A('<path d="M %.0f %.0f Q %.0f %.0f %.0f %.0f" fill="none" stroke="%s" stroke-width="4" stroke-linecap="round"/>'
      % (x - w + 14, y - 22, x, y - h * 1.55, x + w - 6, y - 22, hexc(SKIN_S, 0.7)))
    A('<path d="M %.0f %.0f Q %.0f %.0f %.0f %.0f" fill="none" stroke="%s" stroke-width="3" stroke-linecap="round" '
      'opacity="0.7"/>' % (x - w + 18, y + 22, x, y + h * 1.05, x + w - 16, y + 16, hexc(SKIN_S, 0.7)))

# nose: broad soft tip and nostrils
nx, ny = nose
A('<path d="M %.0f %.0f Q %.0f %.0f %.0f %.0f" fill="none" stroke="%s" stroke-width="5" stroke-linecap="round"/>'
  % (nx - 34, ny + 2, nx, ny + 22, nx + 34, ny + 2, hexc(SKIN_S, 0.62)))
for sx in (-1, 1):
    A('<ellipse cx="%.0f" cy="%.0f" rx="8" ry="5" fill="%s"/>' % (nx + 16 * sx, ny + 8, hexc(SKIN_S, 0.5)))
A('<ellipse cx="%.0f" cy="%.0f" rx="26" ry="12" fill="#fff" opacity="0.08" filter="url(#soft4)"/>' % (nx - 4, ny - 16))

# mouth: calm closed smile, full lower lip
mx, my = mouth
A('<path d="M %.0f %.0f Q %.0f %.0f %.0f %.0f Q %.0f %.0f %.0f %.0f Z" fill="%s"/>'
  % (mx - 60, my - 4, mx, my + 34, mx + 62, my - 8, mx, my + 8, mx - 60, my - 4, hexc(LIP, 0.85)))
A('<path d="M %.0f %.0f Q %.0f %.0f %.0f %.0f" fill="none" stroke="%s" stroke-width="6" stroke-linecap="round"/>'
  % (mx - 66, my - 8, mx, my + 10, mx + 68, my - 12, ink))

# goatee: soul patch and chin beard, short and soft-edged, with stubble dots
gy0, gy1 = my + 26, chin[1] - 6
A('<g clip-path="url(#faceclip)">')
A('<path d="M %.0f %.0f Q %.0f %.0f %.0f %.0f Q %.0f %.0f %.0f %.0f Q %.0f %.0f %.0f %.0f Z" fill="%s" opacity="0.7" filter="url(#soft4)"/>'
  % (mx - 58, gy0 + 6, mx, gy0 - 4, mx + 58, gy0 + 4, mx + 48, gy1 + 10, mx, gy1 + 14, mx - 50, gy1 + 10, mx - 58, gy0 + 6,
     hexc(HAIR, 1.1)))
A('</g>')
A('<path d="M %.0f %.0f q 13 -4 26 0 l -5 16 q -8 3 -16 0 Z" fill="%s" opacity="0.8"/>' % (mx - 13, my + 14, hexc(HAIR, 1.0)))
for k in range(70):
    x, y = rnd.uniform(fx0 + 50, fx1 - 50), rnd.uniform(my + 10, chin[1] + 10)
    if abs(x - mx) < 70 and y > gy0:
        continue
    if not measure.points_in_poly([[x, y]], np.array(face_pts))[0]:
        continue
    A('<circle cx="%.1f" cy="%.1f" r="1.6" fill="%s" opacity="0.45"/>' % (x, y, hexc(HAIR, 1.2)))
A('</svg>')
open(os.path.join(OUT, "chibi_2d.svg"), "w").write("\n".join(svg))
print("svg written")
