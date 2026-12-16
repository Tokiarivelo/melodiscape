"""Head on the grid sheet, part by part: skull, hair, ears, eyes, mouth, collar (ai/parts/, one modeller each).

~/.venvs/bpy/bin/python build_head.py OUT_DIR --face FACE_CUT.png --profile PROFILE_CUT.png
    [--back BACK_CUT.png@TOP,CHIN] [--res 200] [--neck-to 1.32] [--no PART ...]
Writes OUT_DIR/parts/<part>.ply (head units, vertex colours, one closed mesh per part: skull with the neck, the
eyes' and mouth's relief; hair; ears; collar), OUT_DIR/head.ply (all parts), OUT_DIR/head.json (every measure) and
OUT_DIR/slices.png (the fitted outlines over both panels: look at it first).
Order: the skull is built first (outer head, then inset under the hair), the hair is laid on it, then the ears,
the eyes' and mouth's relief, the collar.
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import sheet, skull, hair, hairline, ears, eyes, mouth, collar, volume  # noqa: E402
from parts.util import FA, write_ply  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--face", required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--back")
    ap.add_argument("--res", type=int, default=200)
    ap.add_argument("--neck-to", type=float, default=1.32)
    ap.add_argument("--n", type=float, default=2.4, help="superellipse exponent of a head slice")
    ap.add_argument("--ear-flare", type=float, default=1.0)
    ap.add_argument("--taubin", type=int, default=30)
    ap.add_argument("--no", nargs="*", default=["collar"],
                    help="parts to leave out: hair ears eyes mouth collar (default: collar, the body build makes the "
                         "shirt collar on the vest; --no with no name builds the head's own)")
    ap.add_argument("--face-sig", type=float, default=0.05,
                    help="row smoothing of the face skin's width (head units; 0: the row widths as measured)")
    ap.add_argument("--profile-rows", action="store_true",
                    help="keep the profile panel's heights (default: warp every part onto the face panel's rows)")
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, "parts"), exist_ok=True)

    g = sheet.measure(a.face, a.profile, a.back, neck_to=a.neck_to)
    hair.measure(g)
    hairline.measure(g)
    hairline.temples(g)
    eyes.measure(g)
    mouth.measure(g)
    print("skin width under the side hair: max change %.3f head" % skull.skin_width(g))
    if a.face_sig > 0:
        print("face width: max change %.3f head" % skull.face_width(g, sig=a.face_sig))
    print("lower face rounded: max change %.3f head" % skull.round_jaw(g))

    G = volume.Grid(a.res, z0=1 - a.neck_to - 0.02)
    occ = {k: G.empty() for k in ("skull", "hair", "ears", "collar")}
    for k, z in enumerate(G.zs):
        s = 1 - z
        if s < g.S[0] or s > g.S[-1]:
            continue
        rel = np.zeros(G.X.shape)
        if "eyes" not in a.no:
            rel = rel + eyes.relief(g, G.X, G.Y, s, z)
        if "mouth" not in a.no:
            rel = rel + mouth.relief(g, G.X, G.Y, s, z)
        m_out = skull.outer(g, G.X, G.Y, s, z, n=a.n)
        m_out = m_out + rel * (m_out > -0.05)
        m_skin = skull.outer(g, G.X, G.Y, s, z, n=a.n, skin=True)     # the head under the side hair
        m_skin = m_skin + rel * (m_skin > -0.05)
        if "hair" in a.no:
            m_skull, m_hair = m_skin, None
        else:
            m_skull, m_hair = hair.split(g, m_out, G.X, G.Y, s, m_skin=m_skin)
        if s < a.neck_to - 0.02:              # the neck ends inside the collar, above the collar's bottom cap: two caps
            # on one plane weld into non-manifold edges; smooth union (0.07 head): the neck stood behind the head's rounded underside as a box at the nape
            m_skull = hair.smax(m_skull, skull.neck(g, G.X, G.Y, s, z), 0.07)
        occ["skull"][:, :, k] = G.occ(m_skull)
        if m_hair is not None:
            occ["hair"][:, :, k] = G.occ(m_hair)
        if "ears" not in a.no:
            occ["ears"][:, :, k] = G.occ(ears.margin(g, G.X, G.Y, s, z, G.xs, flare=a.ear_flare))
        if "collar" not in a.no:
            occ["collar"][:, :, k] = G.occ(collar.margin(g, G.X, G.Y, s, z))

    checks = {"rows": skull.check_rows(g, n=a.n)}
    if checks["rows"]["width_rows"] or checks["rows"]["band_rows"]:
        print("WARNING rows: the skin head stands off the photo (width) or a band crosses the face:", checks["rows"])
    warp = volume.front_warp(g)
    tone = volume.skin_tone(g)
    hair_tone = volume.class_tone(g, FA.HAIR)
    NOT_HAIR = (0, FA.SKIN, FA.RED, FA.CLOTH, FA.BG)
    allv, allf, allc, off, stats, meshes = [], [], [], 0, {}, {}
    for name, o in occ.items():
        v, f, nrm = volume.to_mesh(G, o, taubin=a.taubin)
        if v is None:
            continue
        if name == "skull" and "mouth" not in a.no:     # the lips' detail, finer than a voxel, on a refined mesh
            v, f = mouth.detail_mesh(g, v, f)
            nrm = volume.normals(v, f)
        nrm = volume.smooth_normals(v, f, nrm)          # which panel paints a point: by the broad shape
        if name == "hair":
            col = volume.project(g, v, nrm, want=FA.HAIR, fallback=hair_tone)
            # the sculpted curls' grooves and creases darker (the photo's curls do not line up with them)
            cr = hair.curls(g, v[:, 0], v[:, 1], 1 - v[:, 2]) / hair.CURL_AMP + 0.5
            col = col * (0.62 + 0.38 * np.clip(cr, 0, 1))[:, None]
        elif name == "ears":
            col = volume.project(g, v, nrm, want=FA.SKIN, fallback=tone)
        elif name == "skull":
            # bare skin outside the hairline never takes a panel's hair; inside it (the hair's thin edge, where the
            # scalp shows through) the panels' hair is right
            col = volume.project(g, v, nrm, want=NOT_HAIR, fallback=tone, free_front=True)
            if "hair" not in a.no:
                sv = 1 - v[:, 2]
                Hc = hair.cover(g, v[:, 0], v[:, 1], sv, hair_line=True)[:, None]
                col = col * (1 - Hc) + volume.project(g, v, nrm) * Hc
        elif name == "collar":
            # the shirt's cloth only, its median where no panel shows cloth: unfiltered, the back panel's vest knit
            # painted a red band inside it and its shadows dark streaks at the nape
            col = volume.project(g, v, nrm, want=FA.CLOTH, fallback=volume.class_tone(g, FA.CLOTH))
        else:
            col = volume.project(g, v, nrm)
        if name == "ears":
            col = volume.ear_backs(v, f, nrm, col)
            checks.update(ears.check(g, G, o))
        if name == "skull":                      # the bald scalp deep under the hair: skin, not the hair's photo
            H = hair.cover(g, v[:, 0], v[:, 1], 1 - v[:, 2], hair_line=True, inset=0.05) if "hair" not in a.no else np.zeros(len(v))
            col = col * (1 - H[:, None]) + tone * H[:, None]
        if name == "skull":
            # the neck's sides and back under the jaw: skin only (the back panel's collar sits higher than the
            # model's and painted the neck beige-green); the throat in front keeps the face panel
            az = np.degrees(np.arctan2(np.abs(v[:, 1]), v[:, 0]))
            nk = np.clip(((1 - v[:, 2]) - g.s_ja) / 0.04, 0, 1) * np.clip((az - 50) / 30, 0, 1)
            if (nk > 0).any():
                cs = volume.project(g, v, nrm, want=FA.SKIN, fallback=tone)
                col = col * (1 - nk[:, None]) + cs * nk[:, None]
            # the throat under the chin: the face panel's baby-neck creases and the shadow under the chin, painted on
            # a smooth neck, read as wrinkles; blended over the mesh (the jaw's underside and the collar edge kept)
            throat = ((1 - v[:, 2]) > g.s_ja + 0.03) & (az <= 70)
            if throat.any():
                col = volume.smooth_colours(v, f, col, throat, iters=30)
        if name == "skull":
            # one skin all round the neck and the nape under the hair: the throat's own colour (the face panel, de-lit)
            # faded in from the jaw line and the hair's back edge. The back and profile panels painted the nape another
            # brightness and hue than the throat: a grey band like cement from the hair down the neck
            sv = 1 - v[:, 2]
            az = np.degrees(np.arctan2(np.abs(v[:, 1]), v[:, 0]))
            front = (sv > g.s_ja + 0.04) & (az <= 40)
            neck_tone = np.median(col[front], axis=0) if front.sum() > 20 else tone
            Hn = hair.cover(g, v[:, 0], v[:, 1], sv, hair_line=True) if "hair" not in a.no else np.zeros(len(v))
            w_jaw = np.clip((sv - g.s_ja) / 0.05, 0, 1)                         # under the jaw line
            w_nape = np.clip((az - 80) / 30, 0, 1) * np.clip((sv - (g.s_nape - 0.10)) / 0.06, 0, 1)
            wn = np.maximum(w_jaw, w_nape) * (1 - np.clip(Hn, 0, 1))
            col = col * (1 - wn[:, None]) + np.asarray(neck_tone, float)[None, :] * wn[:, None]
            # the nape (behind the jaw, under the hair's back edge, down the neck): one panel's colour blended into
            # the other's over the mesh
            az = np.degrees(np.arctan2(np.abs(v[:, 1]), v[:, 0]))
            nape = (az > 110) & ((1 - v[:, 2]) > g.s_nape - 0.08)
            if nape.any():
                col = volume.smooth_colours(v, f, col, nape)
        col = np.clip(col, 0, 255).astype(np.uint8)
        meshes[name] = v                         # on the profile's rows, as every measure (bare scalp check)
        if not a.profile_rows:                   # the face panel's rows (colours are already projected)
            v = v.copy()
            v[:, 2] = 1 - warp(1 - v[:, 2])
        write_ply(os.path.join(a.out, "parts", name + ".ply"), v, f, col)
        allv.append(v); allf.append(f + off); allc.append(col); off += len(v)
        stats[name] = {"vertices": int(len(v)), "faces": int(len(f))}
    if "hair" not in a.no and "skull" in meshes and "hair" in meshes:
        share, _ = hairline.exposed(g, meshes["skull"], meshes["hair"],
                                    lambda g_, x, y, s_, i: hair.cover(g_, x, y, s_, hair_line=True, inset=i))
        checks["bare_scalp_share"] = round(share, 4)
    write_ply(os.path.join(a.out, "head.ply"), np.concatenate(allv), np.concatenate(allf), np.concatenate(allc))
    meta = {"face": g.F, "profile": g.P, "warp": {"profile": g.knots_p, "face": g.knots_f},
            "ear": {"col": g.ear_col, "out": g.ear_out, "front": g.ear_front, "back": g.ear_back},
            "neck_half_width": g.neck_w,
            # the neck where the shirt collar sits (body build): centre and half-depth along X, half-width, the
            # collar's front row as z (chin 0, up)
            "collar_neck": {"cx": float((np.interp(g.f2p(g.collar_f), g.S, g.nb) + np.interp(g.f2p(g.collar_f), g.S, g.nf)) / 2),
                            "nd": float(max((np.interp(g.f2p(g.collar_f), g.S, g.nf) - np.interp(g.f2p(g.collar_f), g.S, g.nb)) / 2, 0.02)),
                            "nw": float(g.neck_w), "z_c": float(1 - g.f2p(g.collar_f))}, "jaw_angle": [g.ja_col, g.ja_row],
            "throat": [float(g.throat_col), float(g.throat_row)], "nape_row": g.nape_row,
            "hair": g.hair, "eyes": g.eyes, "lips": {k: (np.round(v, 4).tolist() if isinstance(v, np.ndarray) else v) for k, v in g.lips.items()}, "parts": stats, "checks": checks}
    json.dump(meta, open(os.path.join(a.out, "head.json"), "w"), indent=1, default=float)
    draw_slices(g, os.path.join(a.out, "slices.png"))
    print("checks:", checks)
    print("parts: " + ", ".join("%s %d faces" % (k, v["faces"]) for k, v in stats.items()))
    print("hair: line front %.3f side %.3f back %.3f, thickness front %.3f side %.3f; eyes %d; lips half-width %.3f"
          % (g.hair["line_front"], g.hair["line_side"], g.hair["line_back"], g.hair["t_front"], g.hair["t_side"],
             len(g.eyes), g.lips["half_width"]))


def draw_slices(g, path):
    from PIL import Image, ImageDraw
    fi = Image.fromarray(g.fr.astype(np.uint8)).convert("RGB")
    pi = Image.fromarray(g.pr.astype(np.uint8)).convert("RGB")
    dF, dP = ImageDraw.Draw(fi), ImageDraw.Draw(pi)
    for i, r in enumerate(g.rows):
        s = g.S[i]
        if s <= 1.0:
            fr_r = g.f_top + float(g.p2f(s)) * g.fhh
            for x in (g.cx - g.W[i] * g.fhh, g.cx + g.W[i] * g.fhh):
                dF.point((x, fr_r), fill=(0, 200, 0))
        if np.isfinite(g.ff[i]):
            dP.point((g.pcol(g.plane[i] + g.ridge[i]), r), fill=(0, 200, 0))
            dP.point((g.pcol(g.plane[i]), r), fill=(0, 120, 255))
            dP.point((g.pcol(g.fb[i]), r), fill=(0, 200, 0))
        if s > g.s_ja - 0.05:
            dP.point((g.pcol(g.nb[i]), r), fill=(255, 0, 200))
            dP.point((g.pcol(g.nf[i]), r), fill=(255, 0, 200))
    for e in g.eyes:
        r = g.f_top + float(g.p2f(e["s"])) * g.fhh
        c = g.cx + e["y"] * g.fhh
        dF.ellipse([c - e["ry"] * g.fhh, r - e["rz"] * g.fhh, c + e["ry"] * g.fhh, r + e["rz"] * g.fhh],
                   outline=(255, 0, 0))
    hl = g.f_top + g.hairline_f * g.fhh
    dF.line([(0, hl), (fi.width, hl)], fill=(160, 90, 30))
    dP.line([(g.ear_col, 0), (g.ear_col, pi.height)], fill=(200, 200, 0))
    dP.line([(g.ja_col, g.ja_row), (g.throat_col, g.throat_row)], fill=(255, 0, 0))
    dP.line([(g.ear_col, g.nape_row), (pi.width, g.nape_row)], fill=(255, 140, 0))
    sheet_ = Image.new("RGB", (fi.width + pi.width, max(fi.height, pi.height)), "white")
    sheet_.paste(fi, (0, 0))
    sheet_.paste(pi, (fi.width, 0))
    sheet_.resize((sheet_.width * 2, sheet_.height * 2), Image.NEAREST).save(path)


if __name__ == "__main__":
    main()
