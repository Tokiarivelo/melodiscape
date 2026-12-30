"""The wardrobe: what each figure wears, as a small file of loose pieces with the measures that let somebody else wear them.

~/.venvs/bpy/bin/python -m motion.wear WHO FIGURE.glb OUT.glb [--least 900] [--ratio 0.35]      (from .kiro/skills/chibi-animate/; needs bpy, for the lighter meshes)

FIGURE is the light file `motion.build` was given: same parts, same frame. OUT holds the pieces with their weights, no clips, and in the scene's extras `wear`:
slots (names, titles, parts), the measures of the body (`fit`), of the hands (`grips`), the colours of skin and hair. The viewer (`apps/web/src/xr/chibi-wardrobe.ts`) moves
every point from one body to the other with these measures, then hangs it on the other's joints. Nothing is guessed there: what fits badly is measured badly here.
"""
import argparse
import dataclasses
import fnmatch
import importlib
import os
import subprocess
import sys
import tempfile

import numpy as np

from . import build, glb, hands, skeleton
from .hands import Hand
from .skeleton import FINGERS
from .turns import about

SLOTS = ("hat", "hair", "top", "cape", "gloves", "bottom", "shoes", "prop_r", "prop_l")
HAIR = ("Wavy hair", "Cheveux ondulés")


def scout(hat, top, bottom, shoes, prop, hold, gloved="lr"):
    slots = dict(hat=(*hat, ["hat_*"]), hair=(*HAIR, ["hair*"]), top=(*top, ["top_*"]), gloves=("Leather gloves", "Gants de cuir", ["gloves_*"]), bottom=(*bottom, ["bottom_*"]), shoes=(*shoes, ["shoes_*"]), prop_r=(*prop, ["prop_*"]))
    return dict(slots=slots, hold=dict(prop_r=hold), skin=["top_arm_*", "bottom_leg*"], gloved=gloved)


CAST = {
    "voninafo": scout(("Yellow cap, ivory horns", "Calotte jaune, cornes d'ivoire"), ("Tunic with red bands", "Tunique à bandes rouges"), ("Red trousers", "Pantalon rouge"), ("Laced boots, dark cuffs", "Bottes lacées, revers sombres"), ("Staff of the red bud", "Bâton au bourgeon rouge"), "upright", "l"),
    "fanilo": scout(("White hat, golden spear", "Chapeau blanc, lance dorée"), ("Shirt and shoulder strap", "Chemise et bandoulière"), ("Olive trousers", "Pantalon olive"), ("Laced boots, red ribbons", "Bottes lacées, rubans rouges"), ("Red lantern and duster", "Lanterne rouge et plumeau"), "hang"),
    "lokanga": scout(("White helmet, golden horns", "Casque blanc, cornes dorées"), ("Open jacket, green vest", "Veste ouverte, gilet vert"), ("Green trousers", "Pantalon vert"), ("Boots with buckles", "Bottes à boucles"), ("Harp of horn", "Harpe de corne"), "hang"),
    "jiro": scout(("Straw hat", "Chapeau de paille"), ("Long leather jacket", "Longue veste de cuir"), ("Burgundy trousers", "Pantalon bordeaux"), ("Boots, tan cuffs", "Bottes à revers fauves"), ("Bronze lamp", "Lampe de bronze"), "hang"),
    "rivotra": scout(("Small horns", "Petites cornes"), ("Long tunic, crossed straps", "Longue tunique, sangles croisées"), ("Short breeches", "Culotte courte"), ("High boots", "Bottes hautes"), ("Staff of the wind wheel", "Bâton à la roue de vent"), "upright", "l"),
    "vavahady": dict(slots=dict(
        hair=("Swept hair, white lock", "Cheveux tirés, mèche blanche", ["hair*"]), top=("Long coat and tunic, the key", "Long manteau et tunique, la clé", ["top_*"]), gloves=("Ten bronze rings", "Dix anneaux de bronze", ["gloves_*"]),
        bottom=("Linen trousers, violet skirt", "Pantalon de lin, jupe violette", ["bottom_*"]), shoes=("Brown boots", "Bottes brunes", ["shoes_*"])), skin=["top_arm_*"]),
    "sakamanga": dict(slots=dict(
        hair=("Blue pigtails and pom-poms", "Couettes bleues et pompons", ["hair*", "hat_*"]), top=("Cat onesie, top", "Pyjama chat, haut", ["top_[!r]*"]), bottom=("Cat onesie, trousers", "Pyjama chat, pantalon", ["bottom_*", "top_rib_*"]), shoes=("Paw slippers", "Chaussons pattes", ["shoes_*"]))),
    "landy": dict(slots=dict(
        hat=("Flower pin, heart, earrings", "Épingle à fleur, cœur, boucles d'oreilles", ["hat_*"]), hair=("Bob, pink underneath", "Carré, rose dessous", ["hair*"]), top=("Black silk, pale sleeves", "Soie noire, manches pâles", ["top_*"]),
        bottom=("Skirt with embroidered flowers", "Jupe aux fleurs brodées", ["bottom_*"]), shoes=("Black boots", "Bottines noires", ["shoes_*"]), prop_r=("Slender sword, pink tassel", "Épée fine au gland rose", ["prop_*"])), hold=dict(prop_r="hand"), skin=["top_skin", "top_arm_*", "bottom_leg*"], gloved="r"),
    "tany": dict(slots=dict(
        hat=("Braided earmuffs, white fur", "Cache-oreilles tressés, fourrure blanche", ["hat_*"]), hair=("Long straight hair", "Longs cheveux lisses", ["hair*"]), top=("Pea coat, scarf and tie", "Caban, écharpe et cravate", ["top_*"]),
        bottom=("Pleated skirt", "Jupe plissée", ["bottom_*"]), shoes=("Loafers, slouch socks", "Mocassins, chaussettes plissées", ["shoes_*"])), skin=["bottom_leg*"]),
    "nofy": dict(slots=dict(
        hat=("Headset, neon edges", "Casque de réalité virtuelle, bords néon", ["hat_*"]), hair=("Lavender bob", "Carré lavande", ["hair*"]), top=("Pearl jacket, night suit, belt", "Blouson nacré, combinaison nuit, ceinture", ["top_*"]),
        bottom=("Suit with lines of light", "Combinaison aux lignes de lumière", ["bottom_*"]), shoes=("White boots, blue soles", "Bottes blanches, semelles bleues", ["shoes_*"]))),
    "feo": dict(slots=dict(
        hat=("Coral headphones", "Casque audio corail", ["phones_*"]), hair=("Two puffs", "Deux chignons", ["hair", "puff_*", "tie_*"]), top=("Hoodie with a note", "Sweat à la note", ["hoodie", "hood", "pocket", "cord_*", "cuff_*", "note"]),
        bottom=("Trousers", "Pantalon", ["trousers"]), shoes=("Trainers", "Baskets", ["shoe_*", "midsole_*", "sole_*", "lace_*"]), prop_r=("Music player", "Lecteur de musique", ["player*"])), hold=dict(prop_r="hand"), with_={"cable*": ("hat", "prop_r")}),
    "jack": dict(slots=dict(
        hair=("Curls", "Boucles", ["curls", "hair_mass"]), top=("Printed T-shirt", "T-shirt imprimé", ["shirt", "arm_?", "collar", "print"]), gloves=("Watch", "Montre", ["strap", "watch"]),
        bottom=("Trousers with pockets", "Pantalon à poches", ["trousers", "pocket_*"]), shoes=("Trainers with laces", "Baskets à lacets", ["shoe_*", "*sole_*", "lace_*"])), skin=["arm_?"]),
    "hammer": dict(slots=dict(
        hat=("Winged helmet", "Casque ailé", ["helmet", "wings", "bosses"]), hair=("Long blond hair", "Longs cheveux blonds", ["hair", "hair_front"]), top=("Tunic with discs", "Tunique à disques", ["tunic", "sleeves", "belt", "straps", "discs", "ring", "hip", "tab_*", "skirt"]),
        cape=("Red cape", "Cape rouge", ["cape", "cape_cowl"]), gloves=("Steel bracers", "Brassards d'acier", ["bracer_*"]), bottom=("Dark trousers", "Pantalon sombre", ["trousers"]), shoes=("Steel boots", "Bottes d'acier", ["boot_*", "sole_*"]),
        prop_r=("Hammer", "Marteau", ["hammer", "handle"])), hold=dict(prop_r="hand"), bald=True, grips=dict(r=dict(at=(-0.233, 0.417, 0.080), up=(-0.127, -0.227, 0.070), out=(0.9, -0.3, 0.3)))),
    "ravinala": dict(slots=dict(
        hat=("Red helmet, zebu horns", "Casque rouge, cornes de zébu", ["helmet", "band", "fan", "gem", "horn_*", "boss_?"]), hair=("Short hair", "Cheveux courts", ["hair", "hair_*"]),
        top=("Star tunic", "Tunique à l'étoile", ["tunic", "sash*", "strap", "trim", "epaulette_*", "braid_*", "medal_*", "stud_*", "chain", "collar", "hem", "belt", "buckle", "ruby", "point_*", "cuff_*"]), gloves=("Bracers", "Brassards", ["bracer_*"]),
        bottom=("Straight trousers", "Pantalon droit", ["trousers"]), shoes=("Boots", "Bottes", ["boot_*", "sole_*"]), prop_l=("Shield of the traveller's tree", "Bouclier du ravinala", ["shield*", "rose*", "grip"])), hold=dict(prop_l="hand"), bald=True,
        grips=dict(l=dict(at=(0.158, 0.372, 0.112), up=(-0.4, 0.75, 0.3), out=(-0.6, -0.2, -0.75)))),
    "ondin": dict(bald=True, slots=dict(
        hat=("Wide hat", "Grand chapeau", ["hat"]), hair=("Auburn hair", "Cheveux auburn", ["hair", "hair_*"]), top=("Coat and vest", "Manteau et gilet", ["coat", "collar", "shirt", "vest", "toggle_*", "loop*", "belt", "buckle", "button_*", "clasp_*", "cuff_*", "pocket_*", "point_*", "cord", "cord_r", "knob"]),
        bottom=("Breeches and socks", "Culotte et chaussettes", ["breeches", "sock_*", "fly"]), shoes=("Boots with a rim", "Bottes à bourrelet", ["boot_*", "bootring_*", "sole_*"]), prop_r=("Lantern on a chain", "Lanterne à chaîne", ["lamp_*", "chain"])), hold=dict(prop_r="hang"),
        grips=dict(r=dict(at=(-0.262, 0.420, 0.112), up=(-0.1, 0.35, 0.93), out=(0.1, -0.9, 0.35)))),
}


def named(name, patterns):
    return any(fnmatch.fnmatchcase(name, p) for p in patterns)


def slot_of(who, name):
    """Which slots a part goes with; more than one for a cable between two of them; none for the body itself."""
    c = CAST[who]
    for p, slots in c.get("with_", {}).items():
        if fnmatch.fnmatchcase(name, p):
            return slots
    return tuple(s for s, (_, _, parts) in c["slots"].items() if named(name, parts))[:1]


def unit(v):
    return np.asarray(v, float) / np.linalg.norm(v)


def box(P, name):
    """The top of a head as six numbers: middle x, half width, back, front, the eyes' height, the top. Ears and flicks are left out."""
    return dict(zip(("x", "w", "back", "front", "eye", "top"), (round(float(v), 4) for v in name)))


def head_boxes(model):
    """skull: the bare head, for hair; crown: the head with its hair, for hats."""
    get = lambda names: np.concatenate([p.v for p in model.parts if named(p.name, names)])
    eye = float(get(["eye_?"])[:, 1].mean())
    out = {}
    for key, names in (("skull", ["head"]), ("crown", ["head", "hair", "hair_*", "curls"])):
        P = get(names)
        top = float(np.percentile(P[P[:, 1] > eye, 1], 99.5))
        q = P[(P[:, 1] > eye + 0.35 * (top - eye)) & (P[:, 1] < eye + 0.75 * (top - eye))]                     # over the ears
        lo, hi = np.percentile(q[:, 0], [1, 99])
        z = np.percentile(q[:, 2], [1, 99])
        out[key] = box(P, ((lo + hi) / 2, (hi - lo) / 2, z[0], z[1], eye, top))
    return out


ROWS, COLS, LOWEST = 10, 24, -30.0


def shell(model, box):
    """How far the bare skull goes in every direction from its middle: ROWS heights from LOWEST degrees to the pole, COLS ways round from the front."""
    P = next(p for p in model.parts if p.name == "head").v - [box["x"], box["eye"], (box["back"] + box["front"]) / 2]
    r = np.linalg.norm(P, axis=1)
    el, az = np.degrees(np.arcsin(P[:, 1] / r)), np.degrees(np.arctan2(P[:, 0], P[:, 2])) % 360
    out = np.zeros((ROWS, COLS))
    step = (90 - LOWEST) / (ROWS - 1)
    for i in range(ROWS):
        for j in range(COLS):
            near = np.abs((az - 360 * j / COLS + 180) % 360 - 180) * np.cos(np.radians(min(LOWEST + i * step, 85)))
            k = np.exp(-(near ** 2 + (el - LOWEST - i * step) ** 2) / (2 * 6.0 ** 2)) * (r < np.percentile(r, 99.8))
            out[i, j] = (k * r).sum() / k.sum()
    return out.round(4).tolist()


def grips(who, m, rig):
    """Where each hand holds a thing: the place, the way of a stick (towards the thumb), where the palm looks; and the turns that close the fingers."""
    out, closed = {}, {}
    own = dict(getattr(m, "HANDS", {}))
    if "r" not in own and hasattr(m, "scout"):
        own["r"] = Hand((-0.204, 0.442, 0.013), m.scout.TURN[-1], 0.00114, -1)
    for s in "rl":
        if s in CAST[who].get("grips", {}):
            g = CAST[who]["grips"][s]
            out[s] = dict(at=list(g["at"]), up=unit(g["up"]).round(4).tolist(), out=unit(g["out"]).round(4).tolist())
        elif s in own:
            C, palm = own[s].chains, unit(own[s].palm[1])
            at = C[:4, 0].mean(0) + 0.55 * np.linalg.norm(C[1, 1] - C[1, 0]) * (palm + 0.7 * unit(C[1, 1] - C[1, 0]))
            up = unit(C[0, 0] - C[3, 0])
            out[s] = dict(at=at.round(4).tolist(), up=up.round(4).tolist(), out=unit(palm - up * (palm @ up)).round(4).tolist())
        else:
            j = rig["hand_" + s]
            way, k = unit(rig.tips[j] - rig.rest[j]), 1 if s == "l" else -1
            up = unit(np.array([0, 0, 1.0]) - way * way[2])
            out[s] = dict(at=(rig.rest[j] + 0.6 * (rig.tips[j] - rig.rest[j])).round(4).tolist(), up=up.round(4).tolist(), out=unit(np.cross(way, up) * k).round(4).tolist())
    for j, (s, i, axis, deg) in rig.flex.items():
        closed[rig.names[j]] = about(axis, 0.86 * deg).round(4).tolist()
    return out, closed


def colour(model, names, y0=-9.0):
    c = [p.c[p.v[:, 1] > y0, :3] for p in model.parts if named(p.name, names)]
    return np.median(np.concatenate(c), 0).round(4).tolist() if c else None


def measures(who, m, rig, model):
    c = CAST[who]
    holds, closed = grips(who, m, rig)
    at = lambda n: rig.rest[rig[n]].round(4).tolist()
    parents = {n: (rig.names[p] if p >= 0 else None) for n, p in zip(rig.names, rig.parents)}
    fit = dict(joints={n: at(n) for n in rig.names}, tips={n: t.round(4).tolist() for n, t in zip(rig.names, rig.tips)}, parents=parents, floor=round(float(rig.rest[1, 1]), 4),
               trunk=rig.trunk.round(4).tolist(), arm=rig.limb["arm"], leg=rig.limb["leg"], **head_boxes(model))
    fit["shell"] = dict(lowest=LOWEST, rows=shell(model, fit["skull"]))
    head = next(p for p in model.parts if p.name == "head")
    cheek = head.c[(head.v[:, 1] < fit["skull"]["eye"]) & (head.v[:, 2] > 0), :3]
    return dict(fit=fit, grips=holds, closed=closed, skin=np.median(cheek, 0).round(4).tolist(), hair=colour(model, c["slots"]["hair"][2]), bald=bool(c.get("bald")), hand={s: colour(model, ["hand_" + s]) for s in "rl"}, gloved=c.get("gloved", ""))


def lighter(src, out, ratio, least):
    subprocess.run([sys.executable, "-W", "ignore", "-m", "motion.lighten", src, out, "--ratio", str(ratio), "--least", str(least)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=os.path.join(os.path.dirname(__file__), ".."))


MOST = 45000


def thin(part, most=MOST):
    """Curls by the thousand do not decimate: near points become one, in cells just large enough. Before skinning."""
    cell = 0.0015
    while len(part.v) > most:
        key = np.unique(np.floor(part.v / cell).astype(int), axis=0, return_inverse=True)[1].ravel()
        n = np.bincount(key)
        mean = lambda a: np.stack([np.bincount(key, a[:, i]) / n for i in range(a.shape[1])], 1).astype(np.float32)
        normal = mean(part.n)
        f = key[np.asarray(part.f).reshape(-1, 3)]
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        part = dataclasses.replace(part, v=mean(part.v), n=(normal / np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-6)).astype(np.float32), c=mean(part.c), f=np.unique(f, axis=0))
        cell *= 1.25
    return part


def wear(who, src, out, ratio=0.35, least=900):
    m = importlib.import_module(".cast." + who, __package__)
    own = getattr(m, "HANDS", {})
    rig = skeleton.build(m.SKELETON, own)
    told = measures(who, m, rig, skeleton.skin(hands.ready(glb.read(src), m), rig, m.PARTS))
    with tempfile.TemporaryDirectory() as d:
        small = os.path.join(d, "small.glb")
        lighter(src, small, ratio, least)
        model = hands.ready(glb.read(small), m)
        model.parts = [thin(p) for p in model.parts]
        model = skeleton.skin(model, rig, m.PARTS)
    model.materials, model.extensions = [build.dress(x) for x in model.materials], []
    model.parts = [build.outward(p) for p in model.parts if slot_of(who, p.name)]
    c = CAST[who]
    names = {p.name: slot_of(who, p.name) for p in model.parts}
    slots = {}
    for s, (en, fr, _) in c["slots"].items():
        slots[s] = dict(title=en, titleFr=fr, parts=[n for n, of in names.items() if of == (s,)])
        if not slots[s]["parts"]:
            raise ValueError("%s: nothing in slot %s" % (who, s))
        if s in c.get("hold", {}):
            slots[s]["hold"] = c["hold"][s]
    told.update(who=who, slots=slots, skinParts=[n for n in names if named(n, c.get("skin", []))], shared={n: list(of) for n, of in names.items() if len(of) > 1})
    for s, how in c.get("hold", {}).items():                                            # which way it hangs or stands when it is held
        hung = next((n for n in ("prop", "lamp", "hammer", "shield", "player") if n in rig.names), None)
        stick = unit(rig.tips[rig[hung]] - rig.rest[rig[hung]]) if hung else unit(np.subtract(m.scout.held((0, 0, 250)), m.scout.held((0, 0, 0))))
        slots[s]["way"] = stick.round(4).tolist()
    glb.write(out, model, rig, {}, {}, extras=dict(wear=told))
    return told, model


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("who")
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--ratio", type=float, default=0.35)
    ap.add_argument("--least", type=int, default=900)
    a = ap.parse_args()
    told, model = wear(a.who, a.src, a.out, a.ratio, a.least)
    print("%s: %s; %d parts, %d points, %.1f MB" % (a.who, ", ".join("%s %d" % (s, len(x["parts"])) for s, x in told["slots"].items()), len(model.parts), sum(len(p.v) for p in model.parts), os.path.getsize(a.out) / 1e6))
