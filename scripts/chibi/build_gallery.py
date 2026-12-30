"""Build the moderators' chibi gallery folder (`CHIBI_GALLERY_DIR`, default `apps/api/chibi-gallery`).

Each generation of the chibi-figure skill log becomes `<out>/<generation>/manifest.json` plus its files, by version
(the format `chibi_gallery.infrastructure.filesystem_store` reads). Sources, by version `root`:

- `refs`: `.kiro/skills/chibi-figure/references/` (committed);
- `study`: `docs/reference/figurines/copies/` (git-ignored reference-rebuild study, this machine only);
- `forge`: `--forge DIR`, the output of `scripts/blender/build_forge_figurines.py --out DIR`;
- `private`: `--private DIR`, laid out `<DIR>/<generation>/<version>/<file>` (personal likenesses).

The folder is committed and ships in the API image, so the gallery works on every checkout and server. A generation
whose sources are not on this machine is left as it is in the folder (its committed files stay); a generation with no
files at all still gets its log entry. Private generations are committed too, at the owner's request (2026-12-15: the gallery ships to production for
moderators); their sources stay out of git (`--private`).

    python3 scripts/chibi/build_gallery.py [--out apps/api/chibi-gallery] [--private ~/chibi-private] [--forge DIR]
        [--mirror DIR ...] [--no-mirror]

Every generation rebuilt here is also copied into each folder an API on this machine actually reads (`--mirror`, plus
`CHIBI_GALLERY_DIR` from the environment, from `apps/api/.env` and from every running `music_world` API process,
relative paths taken from `apps/api` or the process's own folder). A mirror only gains or replaces the rebuilt
generations (never one holding more files than the rebuilt copy): what only it holds is never deleted. `--private` defaults to `CHIBI_PRIVATE_DIR`,
else `~/chibi-private` when it exists.

Never under `apps/web/public`: the files are served to moderators only, by the API.
"""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REFS = ROOT / ".kiro/skills/chibi-figure/references"
STUDY = ROOT / "docs/reference/figurines/copies"
LICENSED = "Licensed character: personal use only, not MIT, never shipped"
PRIVATE = "Private likeness: moderators only, never published"
ORIGINAL = "Original Melodiscape character (MIT)"
SHEET = "Look taken from a character sheet sent by the owner, its author not known: personal use, not MIT, not shipped"
ADVERT = "Look taken from a third-party picture sent by the owner: personal use, not MIT, not shipped"


def wear_items(path: Path) -> list[dict]:
    """The pieces of a wardrobe file (`motion.wear`, skill chibi-animate) others can wear, read from its scene extras. Hair cut for its own helmet is left out."""
    raw = path.read_bytes()
    told = json.loads(raw[20:20 + int.from_bytes(raw[12:16], "little")])["scenes"][0]["extras"]["wear"]
    return [{"slot": slot, "title": x["title"], "title_fr": x["titleFr"]} for slot, x in told["slots"].items() if slot != "hair" or not told["bald"]]


def v(vid, label, note="", model=None, images=(), metrics=(), yaw=0, root="refs"):
    """A version: `model` and each image are (source path, caption); sources are relative to `root`."""
    return {"id": vid, "label": label, "note": note, "model": model, "images": list(images),
            "metrics": [{"label": k, "value": val} for k, val in metrics], "yaw": yaw, "root": root}


def scout(number, who, title, outfit, moves, model, triposr):
    """One of the five variants of generation 12: same boy, his own clothes, thing in hand and powers."""
    d = f"gen12-scouts/{who}"
    return {
        "id": f"gen12-{who}", "number": number, "title": title, "date": "2026-12-25",
        "method": "Five drawings, one boy modelled once, each outfit cut as loose pieces, checked against TripoSR", "rights": ORIGINAL,
        "summary": f"Generation 12, one of five scouts who share a face and a body. {outfit}",
        "versions": [
            v("v1", "v1, as drawn", "One drawing, seen from the front and a little above. Profile and back are guesses.", model=f"{d}/morpho/model/{who}.glb",
              images=[(f"{d}/morpho/comparison.jpg", "Drawing, model and TripoSR at the same angles")],
              metrics=[("Outline", model[0]), ("Outline, TripoSR", triposr[0]), ("ΔE", model[1]), ("ΔE, TripoSR", triposr[1])]),
            v("anim", "Animated, with powers", f"Four entrances, a combo, {moves}. Play them with the buttons under the stage, against another figure; dress him from the wardrobe.",
              model=f"{d}/animated/{who}.glb", images=[(f"{d}/animated/moves.jpg", "Every move")], metrics=[("Moves", "12")]),
        ],
    }


GENERATIONS = [
    {
        "id": "gen1-doom", "number": 1, "title": "Hooded armoured villain", "date": "2026-12-10/11",
        "method": "Hand-built in Blender from primitives, then a sculpt pass", "rights": LICENSED,
        "summary": "Four product renders and a photo of the real mask. Block-out, then an angular mask, deeper folds, "
                   "the machine block, and a final sculpt fusing the figure into one volume.",
        "versions": [
            v("v1", "Pass 1, block-out", "Head size, hood cutter and limb thickness settled.",
              images=[("gen1-doom/history/v1/comparison.png", "Reference vs render")]),
            v("v2", "Pass 2, mask and folds", "Faceted mask, cloth folds, rebuilt machine block.",
              images=[("gen1-doom/history/v2/comparison.png", "Reference vs render")]),
            v("final", "Pass 3, sculpt (final)", "Cloth drape, one fused volume, rebuilt legs and boots. The GLB keeps only "
              "some material colours (the procedural shading was not exported): the renders show the real look.",
              model="gen1-doom/model/chibi.glb", images=[("gen1-doom/renders/comparison.png", "Reference vs render")]),
            v("study", "Reference rebuild study (latest)", "Rebuilt from the front, rear and three-quarter "
              "views with the chibi-reference-rebuild method: lofted hood, one-sheet cape, "
              "plate-map mask, then a sculpt pass.",
              model="ref-copy-doctor-doom.glb", root="study"),
        ],
    },
    {
        "id": "gen2-captain", "number": 2, "title": "Star-spangled shield hero", "date": "2026-12-11",
        "method": "Smooth vinyl chibi built from primitives, then fused", "rights": LICENSED,
        "summary": "One 3/4 product shot. Back, side and close-ups extrapolated. Fused into one volume after the "
                   "'loose parts' feedback, then the mask, face and ears were reworked.",
        "versions": [
            v("v1", "Pass 1–2", images=[("gen2-captain/history/v1/front.png", "Front"),
                                        ("gen2-captain/history/v1/ref.png", "Reference angle")]),
            v("v2", "Pass 3, fused", images=[("gen2-captain/history/v2/sheet.png", "Every angle")]),
            v("final", "Pass 5 (final)", "Radial face opening, real ears, eye windows cut through the skin.",
              model="gen2-captain/model/chibi.glb",
              images=[("gen2-captain/renders/sheet.png", "Every angle"), ("gen2-captain/renders/face.png", "Face")]),
        ],
    },
    {
        "id": "gen3-thor", "number": 3, "title": "Winged-helmet hammer hero", "date": "2026-12-12",
        "method": "AI path: TripoSR on CPU, then Blender correction", "rights": LICENSED,
        "summary": "First generation with the image-to-3D method: generate, inspect, correct. Rubber finish, then "
                   "photo palette transfer and ironed, folded cape.",
        "versions": [
            v("raw", "Raw TripoSR", "The raw GLB is Z-up and lies on its back: see the renders.",
              images=[("gen3-thor/gen/tripo_256/inspect/sheet.png", "Every angle")],
              metrics=[("IoU", "0.937"), ("Time", "35 s CPU")]),
            v("v1", "Corrected", model="gen3-thor/gen/tripo_256/corrected/thor.glb",
              images=[("gen3-thor/gen/tripo_256/inspect_corrected/sheet.png", "Every angle")], yaw=-90),
            v("v2", "Rubber finish", model="gen3-thor/gen/tripo_256/corrected_rubber/thor.glb",
              images=[("gen3-thor/gen/tripo_256/inspect_rubber/sheet.png", "Every angle"),
                      ("gen3-thor/gen/tripo_256/glass_vs_rubber.png", "Glass vs rubber")],
              metrics=[("IoU", "0.938"), ("ΔE", "16.8")], yaw=-90),
            v("final", "Colour and cape (final)", model="gen3-thor/model/thor.glb",
              images=[("gen3-thor/gen/tripo_256/inspect_v3/sheet.png", "Every angle"),
                      ("gen3-thor/gen/tripo_256/cape_back_rubber_vs_v3.png", "Cape before / after")],
              metrics=[("IoU", "0.940"), ("ΔE", "16.8"), ("STL", "closed")], yaw=-90),
            v("morpho", "Modelled part by part", "Every shape solved through the drawing's camera, the drawing's colours on the parts "
              "(spec 19, tasks 2.47-2.49). Profile and back are guesses: only one drawing exists. In this viewer the steel mirrors "
              "the studio, not the drawing's own room.",
              model="gen3-thor/morpho/model/hammer_hero.glb",
              images=[("gen3-thor/morpho/renders/drawing_draw.jpg", "The drawing"),
                      ("gen3-thor/morpho/renders/model_draw.jpg", "The model at the drawing's angle"),
                      ("gen3-thor/morpho/renders/prior_draw.jpg", "TripoSR at the drawing's angle"),
                      ("gen3-thor/morpho/renders/turn.jpg", "Every angle"), ("gen3-thor/morpho/renders/close.jpg", "Close-ups")],
              metrics=[("Outline", "0.957"), ("Outline, TripoSR", "0.948"), ("ΔE", "16.2"), ("STL", "closed")]),
            v("anim", "Animated, with powers", "Entrance on lightning, a three-blow combo, the hammer thrown and called back, a thunderclap, a storm. Play them with the buttons under the stage, against another figure (skill chibi-animate). Lighter mesh than the figurine.",
              model="gen3-thor/animated/hammer_hero.glb", images=[("gen3-thor/animated/moves.jpg", "Every move")],
              metrics=[("Moves", "12")]),
        ],
    },
    {
        "id": "gen4-doom-ai", "number": 4, "title": "Hooded armoured villain, AI path", "date": "2026-12-12",
        "method": "AI path: TripoSR on CPU, then Blender correction", "rights": LICENSED,
        "summary": "Same character as generation 1, from one product render on a dark set: silhouette, pose, "
                   "pedestal and mask in minutes; softer rivets than the hand-built one.",
        "versions": [
            v("raw", "Raw TripoSR", "The raw GLB is Z-up and lies on its back: see the renders.",
              images=[("gen4-doom-ai/gen/tripo_256/inspect/sheet.png", "Every angle")],
              metrics=[("IoU", "0.952"), ("Time", "87 s CPU")]),
            v("final", "Corrected (final)", model="gen4-doom-ai/model/doom.glb",
              images=[("gen4-doom-ai/gen/tripo_256/inspect_corrected/sheet.png", "Every angle")],
              metrics=[("IoU", "0.944"), ("ΔE", "25.8"), ("STL", "closed")], yaw=-100),
        ],
    },
    {
        "id": "gen5-self", "number": 5, "title": "The user's own chibi, from a selfie", "date": "2026-12-12",
        "method": "Primitive and SVG tries, then the AI path on an image-generator sheet", "rights": PRIVATE,
        "summary": "Straight from the selfie both tries looked generic. A figurine sheet made with an image generator "
                   "then went through TripoSR and the correction, with a painted-figurine finish in v2.",
        "versions": [
            v("try1", "Try 1, vinyl primitives", model="gen5-jack-chibi/try1-vinyl-primitives/final/me_chibi.glb",
              images=[("gen5-jack-chibi/try1-vinyl-primitives/final/turnaround.png", "Turnaround")]),
            v("try2", "Try 2, 2D cartoon (SVG)", "Traced from the selfie's segmentation: still generic, no 3D model.",
              images=[("gen5-jack-chibi/try2-cartoon-2d/cartoon/chibi_2d.png", "Cartoon"),
                      ("gen5-jack-chibi/try2-cartoon-2d/cartoon/cmp.png", "Selfie vs cartoon")]),
            v("raw", "Raw TripoSR", "The raw GLB is Z-up and lies on its back: see the renders.",
              images=[("gen5-jack-chibi/ai/inspect/sheet.png", "Every angle")], metrics=[("IoU", "0.956")]),
            v("v1", "Corrected", model="gen5-jack-chibi/ai/corrected/me_chibi.glb",
              images=[("gen5-jack-chibi/ai/views.png", "Views"), ("gen5-jack-chibi/ai/headcmp.png", "Head")],
              metrics=[("IoU", "0.923"), ("ΔE", "23.7")], yaw=-45),
            v("v2", "Figurine finish (final)", model="gen5-jack-chibi/ai/corrected_v2/me_chibi.glb",
              images=[("gen5-jack-chibi/ai/views_v2.png", "Views"), ("gen5-jack-chibi/ai/headcmp_v2.png", "Head")],
              metrics=[("ΔE", "19.4"), ("STL", "closed")], yaw=-45),
            v("morpho", "Modelled part by part", "Every drawing's true angle measured, tilted views redrawn straight, the head from its own "
              "outlines, the relief of brow and sockets from TripoSR (spec 19, task 2.45).",
              model="gen5-jack-chibi/morpho/model/gen5_jack.glb",
              images=[("gen5-jack-chibi/morpho/renders/drawing_model_triposr.png", "Drawing, model and TripoSR at each true angle"),
                      ("gen5-jack-chibi/morpho/renders/turnaround.png", "Every angle"),
                      ("gen5-jack-chibi/morpho/renders/closeups.png", "Close-ups"),
                      ("gen5-jack-chibi/morpho/renders/redrawn_views.png", "Tilted drawings and the same redrawn straight")],
              metrics=[("Outline, five views", "0.955"), ("STL", "closed")]),
            v("open", "Open arms, two hands", "Same head; arms, hands and shirt made again so that he can move (spec 19, task 2.55).",
              model="gen5-jack-chibi/open/model/jack_open.glb", images=[("gen5-jack-chibi/open/comparison.jpg", "Drawing, model and TripoSR at the same angles")],
              metrics=[("Outline", "0.932"), ("Outline, TripoSR", "0.899"), ("ΔE", "14.1"), ("ΔE, TripoSR", "16.9"), ("STL", "closed")]),
            v("anim", "Animated, with powers", "Four entrances, a combo, the clock that stops, the shield of clouds, DREAM BIG. Play them with the buttons under the stage, against another figure (skill chibi-animate). Lighter mesh than the figurine.",
              model="gen5-jack-chibi/open/animated/jack.glb", images=[("gen5-jack-chibi/open/animated/moves.jpg", "Every move")],
              metrics=[("Moves", "12")]),
        ],
    },
    {
        "id": "gen8-sheet", "number": 8, "title": "A curly-haired toddler, local CPU replay", "date": "2026-12-14",
        "method": "Generation 7's recipe replayed on this machine (TripoSR on CPU)", "rights": PRIVATE,
        "summary": "Same kind of sheet as generation 7. v1 replays its options; the skin's saturation fell inside the "
                   "red vest's colour window, which v2 tightens.",
        "versions": [
            v("raw", "Raw TripoSR", model="raw/boy.glb", images=[("raw/turnaround.png", "Every angle")],
              metrics=[("IoU", "0.903"), ("ΔE", "27.7"), ("Time", "574 s CPU")], yaw=-90, root="private"),
            v("v1", "v1, generation 7 recipe", "Red patches on the temples and cheeks (skin inside the cloth window).",
              model="v1/boy.glb",
              images=[("v1/compare.png", "Sheet vs model, 4 angles"), ("v1/turnaround.png", "Every angle")],
              metrics=[("IoU", "0.888"), ("ΔE", "25.5"), ("STL", "closed")], yaw=-90, root="private"),
            v("v2", "v2, delivered", "Cloth window tightened: --cloth-tol 6 --cloth-chroma 60.", model="v2/boy.glb",
              images=[("v2/compare.png", "Sheet vs model, 4 angles"), ("v2/turnaround.png", "Every angle")],
              metrics=[("IoU", "0.891"), ("ΔE", "22.7"), ("STL", "closed, 59 × 55 × 121 mm")], yaw=-90,
              root="private"),
            v("v3", "v3, pipeline v2 colouring test", "The raw TripoSR shape coloured by paint_views.py from the "
              "figurine and the face, profile and back panels (partial views registered above the chest, one view per "
              "point, facing power 5). Colours land in place on every side, but on the generator's flat face the "
              "painted eyes and mouth stay blurred: below v2, which sculpts nose, lips and ears. Lesson: projected "
              "colour needs the face relief first (v1 face modules or a multi-view shape).",
              model="v3/boy.glb",
              images=[("v3/compare.png", "Panels vs model: face, 3/4, profile, back"),
                      ("v3/turnaround.png", "Every angle")],
              metrics=[("IoU", "0.897"), ("ΔE", "20.4"), ("Raw ΔE", "19.8"), ("STL", "closed, 56.5 × 53.4 × 120 mm")],
              yaw=-86, root="private"),
            v("v4", "v4, face fixed", "Owner: a hollow between the cheek and the chin, and stripes across the face. "
              "The jaw was tapered to the full-body figurine, drawn 15-28 % narrower than the face panel: "
              "--taper-panel takes the face panel's widths (and may widen below the ears). The final profile fit "
              "moved height bands one row at a time: smoothed over 4 rows on a 3-vertex front line. Then a Taubin "
              "pass per body part (face 16, jaw 24, neck 10, body 4; hair, ears and plinth untouched). Recipe and "
              "files: .kiro/skills/chibi-figure/references/gen8-sheet/.",
              model="v4/boy.glb",
              images=[("v4/compare.png", "Panels vs model: face, profile, 3/4"),
                      ("v4/turnaround.png", "Every angle")],
              metrics=[("IoU", "0.894"), ("ΔE", "22.8"), ("STL", "closed, 59 × 55 × 121 mm")], yaw=-90, root="private"),
            v("parts-v2", "Parts v2, hairline and ears", "No generator for the shape: skull, hair, ears, eyes, mouth, "
              "body and clothes modelled part by part from the grid sheet (ai/build_head.py, ai/build_body.py). "
              "Hairline measured all around, temples narrowed, colour by class, ears rebuilt. Model lightened to "
              "214 k faces for the page.",
              model="parts-v2/boy.glb",
              images=[("parts-v2/head.jpg", "Head: colour, clay, ears"), ("parts-v2/turnaround.jpg", "Every angle")],
              metrics=[("Bare scalp", "0.1 %"), ("Ear IoU", "0.997"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("parts-v3", "Parts v3, head optimised", "Owner: the head is still not right. Skin head narrowed under "
              "the side hair (no flaps beside the eyes), forehead skin under the fringe (no hollow), nose and lips off "
              "the face base (no band from ear to ear), superellipse-radius margin (no rings), crown smoothed as "
              "squares, occiput sloped into the neck. Model lightened to 214 k faces for the page.",
              model="parts-v3/boy.glb",
              images=[("parts-v3/before_after.png", "Clay: parts v2 (top) vs v3 (bottom)"),
                      ("parts-v3/head.png", "Head: panels, colour, clay"),
                      ("parts-v3/closeups.png", "Face close-ups: colour and clay"),
                      ("parts-v3/turnaround.png", "Every angle")],
              metrics=[("Bare scalp", "0.01 %"), ("Ear IoU", "0.997"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("parts-v4", "Parts v4, head fixes", "Owner: the line from the eye corner to the ear, the band on the "
              "cheek in profile, the collar off the neck, painted curls. The profile panel's drawn eye (further back "
              "than the face panel's) is erased before projection; the face width kink at the ear's bottom smoothed; "
              "the collar hugs the neck with a V in front; curls sculpted. Model lightened to 214 k faces.",
              model="parts-v4/boy.glb",
              images=[("parts-v4/before_after.png", "Face: v3 (top) vs v4 (bottom)"),
                      ("parts-v4/collar.png", "Neck and collar in clay: before, after (front, 3/4)"),
                      ("parts-v4/head.png", "Head: panels, colour, clay"),
                      ("parts-v4/turnaround.png", "Every angle")],
              metrics=[("Body IoU", "0.892"), ("STL", "closed, 51.6 × 51.6 × 120 mm")], root="private"),
            v("parts-v5", "Parts v5, mouth and lower face", "Owner: the mouth is not right and the cheek-to-chin "
              "transition does not match the front view. Lower face measured on the face panel and closed as a round "
              "chin, cheek band at the lobe's width (no jowl corner), every part warped onto the face panel's rows; "
              "lips as their own volume (lip line on both panels, outline from colour), vermilion roll, mouth line, "
              "corner pits and philtrum displaced on a refined mesh. Model lightened to 214 k faces.",
              model="parts-v5/boy.glb",
              images=[("parts-v5/before_after.png", "Front: reference | v4 colour, clay, 3/4 (top) vs v5 (bottom)"),
                      ("parts-v5/mouth.png", "Mouth: v4 clay (top), v5 colour and clay"),
                      ("parts-v5/head.png", "Head: panels, colour, clay"),
                      ("parts-v5/turnaround.png", "Every angle")],
              metrics=[("Lips half-width", "0.072"), ("Body IoU", "0.892"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("parts-v6", "Parts v6, cheek bosses removed", "Owner: bosses between the cheek and the face. The skin's "
              "width in front of the side hair jumped at the eyes (the temple narrowing faded out while the width still "
              "held the hair): each slice's front half now takes the smoothed face width, and the nose's gaussian no "
              "longer pushes the cheeks forward. Model lightened to 214 k faces.",
              model="parts-v6/boy.glb",
              images=[("parts-v6/before_after.png", "Face: v5 colour, v6 colour, v5 clay, v6 clay (front, 3/4, profile)"),
                      ("parts-v6/depth.png", "Skin depth map: before (bands at the eyes and nose), after"),
                      ("parts-v6/head.png", "Head: panels, colour, clay"),
                      ("parts-v6/turnaround.png", "Every angle")],
              metrics=[("Body IoU", "0.892"), ("STL", "closed, 51.6 × 51.6 × 120 mm")], root="private"),
            v("parts-v7", "Parts v7, temple shelf removed", "Owner: a bump runs from the eyes to the ears in front view. "
              "The face panel's outline at the eye rows is the side hair over the ear's top, but the hair ends above: "
              "that width came out as skin, 0.06-0.09 head outside the photo's skin. The skin now takes the photo's "
              "skin run in front of the ear and keeps the outline behind it. Model lightened to 214 k faces.",
              model="parts-v7/boy.glb",
              images=[("parts-v7/before_after.png", "Front: reference | colour | clay, v6 (top) vs v7 (bottom)"),
                      ("parts-v7/face_clay.png", "Face in clay: v6 (top) vs v7 (bottom), front, 3/4, profile"),
                      ("parts-v7/head.png", "Head: panels, colour, clay"),
                      ("parts-v7/turnaround.png", "Every angle")],
              metrics=[("Body IoU", "0.892"), ("STL", "closed, 51.6 × 51.6 × 120 mm")], root="private"),
            v("parts-v8", "Parts v8, every angle and a row check", "Owner: fix what is still wrong. Curls as round "
              "domes with a ring groove (no smooth helmet), the back of the ears a cup bridged to the head, the neck "
              "smoothly united (no box at the nape), the temple skin narrowed under the side hair, the profile's "
              "erased eye filled without a light band. An automatic row check compares the visible skin with the "
              "photo before any render: 0 rows off (22 in v5). Model lightened to 214 k faces.",
              model="parts-v8/boy.glb",
              images=[("parts-v8/before_after.png", "Reference | v7 colour | v8 colour | v8 clay: front, profile, back"),
                      ("parts-v8/angles.png", "Every close view, colour and clay"),
                      ("parts-v8/head.png", "Head: panels, colour, clay"),
                      ("parts-v8/turnaround.png", "Every angle")],
              metrics=[("Rows off the photo", "0"), ("Body IoU", "0.892"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("parts-v9", "Parts v9, temples and nape", "Owner: continue. The skin no longer keeps the hair's width "
              "behind the ear (fins above the ears in front view), the nape is curved and its colours blended (no "
              "tab, no light column), the curls cover the thin side hair too. Model lightened to 214 k faces.",
              model="parts-v9/boy.glb",
              images=[("parts-v9/before_after.png", "Face: reference | colour | clay, v8 (top) vs v9 (bottom)"),
                      ("parts-v9/angles.png", "Every close view, colour and clay"),
                      ("parts-v9/head.png", "Head: panels, colour, clay"),
                      ("parts-v9/turnaround.png", "Every angle")],
              metrics=[("Rows off the photo", "0"), ("Body IoU", "0.892"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("parts-v10", "Parts v10, side hair and fringe edge", "Owner: continue with what is left. The side "
              "hair in front of the ear was too thin to be meshed (the skull painted dark, under a ledge): it now starts "
              "0.018 thick and tapers; the curls reach the fringe's edge without punching holes. Model lightened to "
              "214 k faces.",
              model="parts-v10/boy.glb",
              images=[("parts-v10/before_after.png", "Profile: reference | colour | clay, v9 (top) vs v10 (bottom)"),
                      ("parts-v10/angles.png", "Every close view, colour and clay"),
                      ("parts-v10/head.png", "Head: panels, colour, clay"),
                      ("parts-v10/turnaround.png", "Every angle")],
              metrics=[("Rows off the photo", "0"), ("Body IoU", "0.892"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("parts-v11", "Parts v11, forehead and neck root", "Owner: the forehead sloped into the hair and a big "
              "hollow sat between the jaw and the nape. The forehead's skin no longer follows the fringe's outline; the "
              "neck's top widens under the ear and meets the head. Model lightened to 214 k faces.",
              model="parts-v11/boy.glb",
              images=[("parts-v11/before_after.png", "Forehead and under the ear: v10 (top) vs v11 (bottom)"),
                      ("parts-v11/angles.png", "Every close view, colour and clay"),
                      ("parts-v11/head.png", "Head: panels, colour, clay"),
                      ("parts-v11/turnaround.png", "Every angle")],
              metrics=[("Rows off the photo", "0"), ("Body IoU", "0.892"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("parts-v12", "Parts v12, skin colour and body", "Owner: stains by the ears and on the nape, a flaw "
              "between cheek and chin, a separation at the shoulders and hands. Back photo matched to the profile's "
              "exposure, soft colour masks, cheek-to-chin rounded; the shoulder slab removed, arms full from the "
              "shoulder, hands with fingers and a wrist, real shoes. Model lightened to 214 k faces.",
              model="parts-v12/boy.glb",
              images=[("parts-v12/before_after.png", "v11 (top) vs v12 (middle); hand, feet, ear: v11 | v12"),
                      ("parts-v12/body.png", "Body, hands, feet from six angles"),
                      ("parts-v12/ears_nape.png", "Ears, jaw and nape, colour"),
                      ("parts-v12/head.png", "Head: panels, colour, clay"),
                      ("parts-v12/turnaround.png", "Every angle")],
              metrics=[("Rows off the photo", "0"), ("Body IoU", "0.888"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("parts-v13", "Parts v13, neck, collar and colour without light", "Owner: a dark stain and wrinkles "
              "on the neck, a collar that is not right at the neck and nape, a cut at the shoulder; the colour must "
              "be the material, the lighting makes the shadows. Every photo de-lit per material; the shirt collar "
              "as a stand and a fall over the vest; the vest strap over the arm, a knitted back; straight trousers.",
              model="parts-v13/boy.glb",
              images=[("parts-v13/before_after.png", "Neck and collar: v12 (top) vs v13 (bottom)"),
                      ("parts-v13/neck.png", "Neck, collar and nape, colour and clay"),
                      ("parts-v13/body.png", "Body from six angles, colour and clay"),
                      ("parts-v13/feet.png", "Trousers and shoes"),
                      ("parts-v13/turnaround.png", "Every angle")],
              metrics=[("Rows off the photo", "0"), ("Body IoU", "0.889"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("parts-v14", "Parts v14, shirt collar on the vest", "Owner: the collar and the rest of the clothes are "
              "not joined, as if a piece sat at the neck; a colour change between the neck and the nape. The collar "
              "is now built with the body as the shirt's: a stand round the neck and a fall lying on the vest, its "
              "points over the V; the armhole covers the sleeve's top; one skin tone round the neck.",
              model="parts-v14/boy.glb",
              images=[("parts-v14/before_after.png", "Neck and collar: v13 (top) vs v14 (bottom)"),
                      ("parts-v14/neck.png", "Neck, collar and nape, colour and clay"),
                      ("parts-v14/body.png", "Body from six angles, colour and clay"),
                      ("parts-v14/turnaround.png", "Every angle")],
              metrics=[("Rows off the photo", "0"), ("Body IoU", "0.889"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("parts-v15", "Parts v15, a folded shirt collar", "Owner: the collar lay flat along the vest, not "
              "folded like the reference. Now a stand round the neck and wings folded over it, coming down against "
              "it and flaring to rest on the vest's neckline, open in front, pointed; one cloth colour.",
              model="parts-v15/boy.glb",
              images=[("parts-v15/before_after.png", "Collar, clay: v14 (top) vs v15 (bottom)"),
                      ("parts-v15/neck.png", "Neck and collar, colour and clay"),
                      ("parts-v15/body.png", "Body from six angles, colour and clay"),
                      ("parts-v15/turnaround.png", "Every angle")],
              metrics=[("Rows off the photo", "0"), ("Body IoU", "0.889"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("parts-v16", "Parts v16, collar fold, shirt in the V, armhole", "Owner: the collar's fold did not show, "
              "the shirt did not show in the vest, square collar points, a flat armhole edge. The collar's section "
              "is now a stand, a rounded fold with a slit and a wing; the V is wide with a ribbed edge over the "
              "shirt's placket and buttons; the armhole an egg from the shoulder to under the arm, ribbed.",
              model="parts-v16/boy.glb",
              images=[("parts-v16/before_after.png", "Neck and collar: v15 (top) vs v16 (bottom)"),
                      ("parts-v16/neck.png", "Neck and collar, colour and clay"),
                      ("parts-v16/body.png", "Body from six angles, colour and clay"),
                      ("parts-v16/turnaround.png", "Every angle")],
              metrics=[("Rows off the photo", "0"), ("Body IoU", "0.889"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("parts-v17", "Parts v17, the open shirt collar", "Owner: still not the right collar, no fold, no buttons, "
              "no join with the shirt. Redone from the reference and photos of collars under a vest: the collar open "
              "on a V of skin down to the first button, broad wings with outer points, the shirt's placket and "
              "buttons between them, one opening line through collar and shirt.",
              model="parts-v17/boy.glb",
              images=[("parts-v17/before_after.png", "Reference | v16 | v17"),
                      ("parts-v17/neck.png", "Neck and collar, colour and clay"),
                      ("parts-v17/body.png", "Body from six angles, colour and clay"),
                      ("parts-v17/turnaround.png", "Every angle")],
              metrics=[("Rows off the photo", "0"), ("Body IoU", "0.889"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("parts-v18", "Parts v18, the shirt cut from its patterns", "Owner: still not the collar; download images "
              "and patterns, fold them; then: only a collar, not a whole shirt. The collar is drafted flat (stand, "
              "fall) and folded on the neck as cloth; the shirt is assembled as one garment: body, sleeves, collar, "
              "plackets from the stand's ends and domed buttons.",
              model="parts-v18/boy.glb",
              images=[("parts-v18/before_after.png", "Reference | v17 | v18"),
                      ("parts-v18/collar_close.png", "Collar and shirt front, close, colour and clay"),
                      ("parts-v18/neck.png", "Neck and collar from six angles"),
                      ("parts-v18/body.png", "Body from six angles, colour and clay"),
                      ("parts-v18/turnaround.png", "Every angle")],
              metrics=[("Rows off the photo", "0"), ("Body IoU", "0.889"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("parts-v19", "Parts v19, the collar sewn on the shirt's opening", "Owner: the collar and the shirt are "
              "very different from the photo; the collar is part of the shirt, attached to its opening. The roll "
              "line now runs down to the front, the neckline drops and comes onto the chest, each stand's end is "
              "sewn on its placket, the stands nearly meet, two buttons and button-down points.",
              model="parts-v19/boy.glb",
              images=[("parts-v19/before_after.png", "Reference | v18 | v19"),
                      ("parts-v19/collar_close.png", "Collar and shirt front, close, colour and clay"),
                      ("parts-v19/neck.png", "Neck and collar from six angles"),
                      ("parts-v19/body.png", "Body from six angles, colour and clay"),
                      ("parts-v19/turnaround.png", "Every angle")],
              metrics=[("Rows off the photo", "0"), ("Body IoU", "0.889"), ("STL", "closed, 51.6 × 51.6 × 120 mm")],
              root="private"),
            v("morpho", "Modelled by anatomy", "One skin for the head, cheek volume, two tilted drawings redrawn straight before any 3D "
              "(spec 19, task 2.46).",
              model="gen8-sheet/morpho/model/gen8.glb",
              images=[(f"gen8-sheet/morpho/renders/{kind}_{view}.jpg", f"{name}, {view}") for view in ("face", "quarter", "side", "back")
                      for kind, name in (("drawing", "Drawing"), ("model", "Model"))]
              + [("gen8-sheet/morpho/renders/turn.jpg", "Every angle"), ("gen8-sheet/morpho/renders/close.jpg", "Close-ups")],
              metrics=[("Outline, face", "0.949"), ("Outline, 3/4", "0.937"), ("Outline, profile", "0.915"), ("Outline, back", "0.939"),
                       ("STL", "closed")]),
        ],
    },
    {
        "id": "forge-cast", "number": 9, "title": "Forge cast: five original figurines", "date": "2026-12-10/11",
        "method": "Hand-built in Blender from primitives (spec 18, build_forge_figurines.py)", "rights": ORIGINAL,
        "summary": "The collectible cast of the forge, original characters sculpted by the music: a hooded "
                   "knight, a bard, a speaker-cabinet guardian, a fox scout and a masked sovereign. "
                   "Under the 40 000-triangle budget.",
        "versions": [
            v("iron-warden", "Iron Warden", "Hooded knight resting both hands on a planted longsword.",
              model="iron-warden/model.glb", metrics=[("Triangles", "37 886")], root="forge"),
            v("lyra-strand", "Lyra Strand", "Young bard playing her lyre-shield.",
              model="lyra-strand/model.glb", metrics=[("Triangles", "33 650")], root="forge"),
            v("bassbreaker", "Bassbreaker", "Stocky guardian machine built from studio speaker cabinets.",
              model="bassbreaker/model.glb", metrics=[("Triangles", "12 540")], root="forge"),
            v("echo-fox", "Echo", "Red fox scout on digitigrade legs, whistle in paw.",
              model="echo-fox/model.glb", metrics=[("Triangles", "12 496")], root="forge"),
            v("hollow-regent", "The Hollow Regent", "Masked sovereign who steals the music as green fire.",
              model="hollow-regent/model.glb", metrics=[("Triangles", "15 318")], root="forge"),
        ],
    },
    {
        "id": "gen9-ondin", "number": 11, "title": "Ondin, the lighthouse keeper", "date": "2026-12-25",
        "method": "Face traced on its enlarged drawing, figure modelled part by part, checked against TripoSR", "rights": ORIGINAL,
        "summary": "Generation 9, an original character made to improve heads and faces: every line of the face is read on the drawing and laid "
                   "on the head as a thin part. The drawing came from a local open-source image generator.",
        "versions": [
            v("v1", "v1, traced face", "First delivery. Owner: correct the cheek, the ear, the hood and the hand.",
              images=[("gen9-ondin/morpho/v1/comparison.jpg", "Drawing, model and TripoSR"), ("gen9-ondin/morpho/v1/turn.jpg", "Every angle")],
              metrics=[("Outline", "0.945"), ("ΔE", "16.4")]),
            v("v2", "v2, cheek, ear, hood, hands", "Fuller cheeks, ear folds traced, one smooth pointed hood, mitten hands, socks and boots at "
              "their height, a finer chain, light from the drawing's side. Profile and back are guesses.",
              model="gen9-ondin/morpho/model/ondin.glb",
              images=[("gen9-ondin/morpho/comparison.jpg", "Drawing, model and TripoSR at the same angles"),
                      ("gen9-ondin/morpho/turn.jpg", "Every angle"), ("gen9-ondin/morpho/close.jpg", "Close-ups")],
              metrics=[("Outline", "0.956"), ("Outline, TripoSR", "0.881"), ("ΔE", "13.2"), ("ΔE, TripoSR", "15.6"), ("STL", "closed, 88 × 60 × 120 mm")]),
            v("anim", "Animated, with powers", "Entrance out of the waves, lantern and boot, the lighthouse beam, the spring tide, what sleeps in the deep. Play them with the buttons under the stage, against another figure (skill chibi-animate). Lighter mesh than the figurine.",
              model="gen9-ondin/animated/ondin.glb", images=[("gen9-ondin/animated/moves.jpg", "Every move")],
              metrics=[("Moves", "12")]),
        ],
    },
    {
        "id": "gen10-ravinala", "number": 12, "title": "Kapiteny Ravinala, a captain from Madagascar", "date": "2026-12-25",
        "method": "Own sketch refined into a drawing, face traced, figure modelled part by part, checked against TripoSR", "rights": ORIGINAL,
        "summary": "Generation 10, an original character: zebu horns and the golden fan of the ravinala on a red helmet, green tunic, ivory sash, "
                   "a pointed shield in white, red and green.",
        "versions": [
            v("v1", "v1, as drawn", "One drawing, seen from the front. Profile and back are guesses.",
              model="gen10-ravinala/morpho/model/kapiteny_ravinala.glb",
              images=[("gen10-ravinala/morpho/comparison.jpg", "Drawing, model and TripoSR at the same angles"),
                      ("gen10-ravinala/morpho/turn.jpg", "Every angle"), ("gen10-ravinala/morpho/close.jpg", "Close-ups")],
              metrics=[("Outline", "0.960"), ("Outline, TripoSR", "0.933"), ("ΔE", "12.4"), ("ΔE, TripoSR", "19.4"), ("STL", "closed, 61 × 46 × 120 mm")]),
            v("anim", "Animated, with powers", "Entrance from the sky, fist, shield and horns, the zebu's charge, the ravinala fan, the baobab forest. Play them with the buttons under the stage, against another figure (skill chibi-animate). Lighter mesh than the figurine.",
              model="gen10-ravinala/animated/kapiteny_ravinala.glb", images=[("gen10-ravinala/animated/moves.jpg", "Every move")],
              metrics=[("Moves", "12")]),
        ],
    },
    {
        "id": "gen11-feo", "number": 13, "title": "Feo, headphones and a music player", "date": "2026-12-25",
        "method": "Own sketch refined into a drawing, face traced, figure modelled part by part, checked against TripoSR", "rights": ORIGINAL,
        "summary": "Generation 11, an original character: two puffs, coral headphones, a hoodie with a note, a player in her hand and a record under her feet. Her powers are notes.",
        "versions": [
            v("v1", "v1, as drawn", "One drawing, seen from the front. Profile and back are guesses.",
              model="gen11-feo/morpho/model/feo.glb", images=[("gen11-feo/morpho/comparison.jpg", "Drawing, model and TripoSR at the same angles")],
              metrics=[("Outline", "0.890"), ("Outline, TripoSR", "0.862"), ("ΔE", "13.8"), ("ΔE, TripoSR", "20.6"), ("STL", "closed, 68 × 56 × 120 mm")]),
            v("anim", "Animated, with powers", "Four entrances, the record thrown, a stave of notes, the equalizer wall, the concert. Play them with the buttons under the stage, against another figure (skill chibi-animate). Lighter mesh than the figurine.",
              model="gen11-feo/animated/feo.glb", images=[("gen11-feo/animated/moves.jpg", "Every move")],
              metrics=[("Moves", "12")]),
        ],
    },
    scout(14, "voninafo", "Voninafo, the flower of fire", "Yellow cap with ivory horns, tunic with red bands, a staff that ends in a red bud.",
          "the seed that opens, the ring of fire, the great lotus", ("0.834", "23.9"), ("0.905", "20.1")),
    scout(15, "fanilo", "Fanilo, the lantern bearer", "White hat with a golden spear, shirt and strap, a red lantern and a duster.",
          "three lights thrown, the duster's whirl, the night of lanterns", ("0.839", "24.8"), ("0.837", "19.8")),
    scout(16, "lokanga", "Lokanga, the harp of mist", "White helmet with golden horns, open jacket, a harp made of a horn. The drawing shows the horn only: its strings are invented.",
          "the notes that cut, gone in the mist, the two great harps", ("0.835", "24.0"), ("0.862", "21.3")),
    scout(17, "jiro", "Jiro, the lamp", "Straw hat, long leather jacket, a bronze lamp.",
          "the lamp's flash, the dome of light, the lighthouse in the sky", ("0.891", "25.6"), ("0.876", "18.0")),
    scout(18, "rivotra", "Rivotra, the wind", "Small horns, long tunic with crossed straps, a staff with a wheel of leaves that turns.",
          "the whirlwind, the headwind, the cyclone", ("0.808", "23.4"), ("0.849", "19.4")),
    {
        "id": "gen13-vavahady", "number": 19, "title": "Vavahady, the doorway", "date": "2026-12-25",
        "method": "Drawn after free photographs, modelled by hand, checked against TripoSR", "rights": ORIGINAL,
        "summary": "Generation 13, an original teleporter: long sand coat with a violet lining, a white lock, an old key, ten bronze rings that leave his arms to open doors.",
        "versions": [
            v("v1", "v1, as drawn", "One drawing, seen from the front and 9 degrees above. Profile and back are guesses.", model="gen13-vavahady/morpho/model/vavahady.glb",
              images=[("gen13-vavahady/morpho/comparison.jpg", "Drawing, model and TripoSR at the same angles"), ("gen13-vavahady/src/drawing.jpg", "The drawing")],
              metrics=[("Outline", "0.920"), ("Outline, TripoSR", "0.841"), ("ΔE", "19.8"), ("ΔE, TripoSR", "17.9")]),
            v("anim", "Animated, with powers", "Four entrances through doors, a combo from three places, the ten rings, everywhere at once, the tower with no way out. Play them with the buttons under the stage, against another figure.",
              model="gen13-vavahady/animated/vavahady.glb", images=[("gen13-vavahady/animated/moves.jpg", "Every move")], metrics=[("Moves", "12")]),
        ],
    },
    {
        "id": "gen14-sakamanga", "number": 20, "title": "Sakamanga, the elf of the cats", "date": "2026-12-25",
        "method": "One picture, traced and modelled by hand, checked against TripoSR", "rights": ADVERT,
        "summary": "Generation 14, from the owner's first picture: blue hair in two long tails, elf ears, a cat onesie with paws. Her powers were proposed here: the moon of the cats.",
        "versions": [
            v("v1", "v1, arms down", "The picture itself is not kept: it belongs to its maker. Profile and back are guesses.", model="gen14-sakamanga/morpho/model/sakamanga.glb",
              images=[("gen14-sakamanga/morpho/comparison.jpg", "Model and TripoSR at the same angles, arms open as drawn"), ("gen14-sakamanga/morpho/front.jpg", "The model")],
              metrics=[("Outline", "0.902"), ("Outline, TripoSR", "0.861"), ("ΔE", "16.5"), ("ΔE, TripoSR", "17.9")]),
            v("anim", "Animated, with powers", "A crescent sets her down, a runaway ball of wool chased on four paws, a fall on her feet, a box; paw, paw and a curtain of hair; the paw of the moon, the runaway wool, the night of nine cats that run as cats do and a tenth as tall as a house. Play them with the buttons under the stage, against another figure.",
              model="gen14-sakamanga/animated/sakamanga.glb", images=[("gen14-sakamanga/animated/moves.jpg", "Every move")], metrics=[("Moves", "12")]),
        ],
    },
    {
        "id": "gen15-landy", "number": 21, "title": "Landy, the painter of dragons", "date": "2026-12-25",
        "method": "Drawn whole from a bust, modelled by hand, checked against TripoSR", "rights": ADVERT,
        "summary": "Generation 15, from the owner's second picture, which shows a bust only: dark bob with magenta under it, black silk, a slender sword. She paints dragons of water, ember and ink in the manner of Japanese animation; the dragons and breaths are our own.",
        "versions": [
            v("v1", "v1, as drawn", "Skirt, shoes and sword are imagined, as are the profile and the back.", model="gen15-landy/morpho/model/landy.glb",
              images=[("gen15-landy/morpho/comparison.jpg", "Drawing, model and TripoSR at the same angles"), ("gen15-landy/src/drawing.jpg", "The drawing")],
              metrics=[("Outline", "0.867"), ("Outline, TripoSR", "0.903"), ("ΔE", "18.7"), ("ΔE, TripoSR", "19.4")]),
            v("anim", "Animated, with dragons", "Painted by an ink dragon, down from the river dragon, the ink circle, petals; three breaths; the river, the ember, the living painting with three dragons. Play them with the buttons under the stage, against another figure.",
              model="gen15-landy/animated/landy.glb", images=[("gen15-landy/animated/moves.jpg", "Every move")], metrics=[("Moves", "12")]),
        ],
    },
    {
        "id": "gen16-tany", "number": 22, "title": "Tany, the listener", "date": "2026-12-30",
        "method": "Drawn as a chibi after a character sheet, modelled by hand, checked against TripoSR", "rights": SHEET,
        "summary": "Generation 16, from a character sheet the owner sent (four views, six heads): long black hair with a swept fringe, braided pink earmuffs, mustard scarf, brown pea coat, pleated skirt, loafers. "
                   "Every line of the face was measured on the sheet. Her powers are the earth's and are our own: her muffs shut out the noise so that she hears the ground through her feet.",
        "versions": [
            v("v1", "v1, after the sheet", "Face, fringe, clothes and colours follow the sheet; the proportions are a chibi's. The top of the head under the braid, the palms and the soles are imagined.", model="gen16-tany/morpho/model/tany.glb",
              images=[("gen16-tany/morpho/comparison.jpg", "Drawing, model and TripoSR at the same angles"), ("gen16-tany/src/drawing.jpg", "The drawing")],
              metrics=[("Outline", "0.925"), ("Outline, TripoSR", "0.905"), ("ΔE", "15.6"), ("ΔE, TripoSR", "16.1")]),
            v("anim", "Animated, with the earth", "Lifted by basalt columns, on a slab that slides, inside a geode, down a stair that grows under her feet; a stone, needles and a column; the forest of needles, the basalt organ, the mountain that gets up; a pebble that wants to be patted. Play them with the buttons under the stage, against another figure.",
              model="gen16-tany/animated/tany.glb", images=[("gen16-tany/animated/moves.jpg", "Every move")], metrics=[("Moves", "12")]),
        ],
    },
    {
        "id": "gen18-nofy", "number": 23, "title": "Nofy, the other world", "date": "2026-12-30",
        "method": "Drawn whole from a head in profile, modelled by hand at the photograph's own camera, checked against TripoSR", "rights": ADVERT,
        "summary": "Generation 18, from an advertisement the owner sent (a head in profile only): lavender bob, white headset with neon edges, blue eyes under indigo shadow. "
                   "Her name means dream in Malagasy. Her powers are illusions of our own: she lends the other world she wears on her forehead, and whoever takes it falls through rooms that are not there.",
        "versions": [
            v("v1", "v1, after the profile", "The profile line, the bob, the headset, the make-up and the colours follow the picture, which is not kept; the front view, the back, the body and the clothes are imagined.", model="gen18-nofy/morpho/model/nofy.glb",
              images=[("gen18-nofy/morpho/comparison.jpg", "Drawing, model and TripoSR at the same angles"), ("gen18-nofy/src/drawing.jpg", "The drawing, made here")],
              metrics=[("Outline", "0.895"), ("Outline, TripoSR", "0.871"), ("ΔE", "20.7"), ("ΔE, TripoSR", "19.9")]),
            v("anim", "Animated, with illusions", "She loads from the feet up, three of her that become one, a thousand wings, a corridor of light; a window, another her, a box that shuts; the borrowed headset, the room that turns over, six of her and a sky of glass; a butterfly on her finger. Play them with the buttons under the stage, against another figure.",
              model="gen18-nofy/animated/nofy.glb", images=[("gen18-nofy/animated/moves.jpg", "Every move")], metrics=[("Moves", "12")]),
        ],
    },
    {
        "id": "bench1-doom-engines", "number": 10, "title": "Engine bench on the hooded villain", "date": "2026-12-15",
        "method": "Spec 19 bench: TripoSR vs Hunyuan3D-2mv, same references, same QA", "rights": LICENSED,
        "summary": "Generation 4's references fed to two engines and scored by qa_views.py at each reference's own "
                   "angle. TripoSR sees one view; Hunyuan3D-2mv (official Hugging Face Space, free GPU) sees the "
                   "front and the back. Hunyuan's shape is untextured, so only silhouettes and relief compare.",
        "versions": [
            v("compare", "Side by side (grey clay)", "Top row TripoSR, bottom row Hunyuan3D-2mv, same angles: front, "
              "3/4, profile, rear 3/4, back, other profile, head. Hunyuan brings back the hood's drooping peak, the "
              "cape folds at the back and a crisper mask; it left a small hole in the back of the cape.",
              images=[("bench1-engines/compare/clay_compare.png", "TripoSR (top) vs Hunyuan3D-2mv (bottom)")],
              root="study"),
            v("triposr", "TripoSR 256, one view (baseline)", "Single front view, CPU.",
              images=[("bench1-engines/triposr/clay.png", "Grey clay, 7 angles"),
                      ("bench1-engines/triposr/qa_sheet.png", "QA: standard views and every reference view")],
              metrics=[("IoU front", "0.951"), ("IoU front lo", "0.811"), ("IoU rear 3/4", "0.837"),
                       ("IoU rear", "0.882")], root="study"),
            v("hunyuan2mv", "Hunyuan3D-2mv, front + back", "Official tencent/Hunyuan3D-2mv Space, turbo, 5 steps, "
              "octree 384, seed 1234; 1.76 M faces reduced to 200 k. Shape only: the Space's textured endpoint "
              "failed. ΔE is not meaningful until it is coloured.",
              model="bench1-engines/hunyuan2mv/hunyuan2mv_shape.glb",
              images=[("bench1-engines/hunyuan2mv/clay.png", "Grey clay, 7 angles"),
                      ("bench1-engines/hunyuan2mv/input_views.png", "The two views sent, at one scale"),
                      ("bench1-engines/hunyuan2mv/qa_sheet.png", "QA: standard views and every reference view")],
              metrics=[("IoU front", "0.927"), ("IoU front lo", "0.803"), ("IoU rear 3/4", "0.838"),
                       ("IoU rear", "0.892"), ("GPU time", "3.4 s")], yaw=-16, root="study"),
            v("painted", "Hunyuan3D-2mv, coloured (bench 2)", "The owner's engine, coloured by paint_views.py: the "
              "front and back photos projected at the cameras the QA fitted, surfaces no photo sees (two thirds: "
              "no profile view) named by the aligned TripoSR mesh and shaded from the photos' palette. Left: thin "
              "light streaks on the cape's right side and dark ones on its back edge. STL closed, 73 × 66 × 120 mm.",
              model="bench1-engines/painted/doom_hy_painted.glb",
              images=[("bench1-engines/painted/painted_7views.png", "Coloured, 7 angles"),
                      ("bench1-engines/painted/registration.png", "Photos with the registered model outline"),
                      ("bench1-engines/painted/qa_sheet.png", "QA: standard views and every reference view")],
              metrics=[("IoU front", "0.928"), ("IoU rear", "0.893"), ("ΔE front", "17.5"), ("ΔE rear", "19.7"),
                       ("ΔE rear 3/4", "26.3"), ("Unseen by the photos", "68 %")], yaw=-16, root="study"),
        ],
    },
]


# Original characters anyone may play a song with (`/api/chibi/cast`). Never a likeness, never a figure under someone's licence.
CAST = frozenset({"gen9-ondin", "gen10-ravinala", "gen11-feo", "gen12-fanilo", "gen12-jiro", "gen12-lokanga", "gen12-rivotra", "gen12-voninafo", "gen13-vavahady"})
PORTRAIT = "portrait.webp"


def _env_value(text: str, key: str) -> str | None:
    """Value of `key` in dotenv text (last one wins); only that key is looked at."""
    value = None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("export "):
            line = line[7:].lstrip()
        if line.startswith(key + "="):
            value = line[len(key) + 1:].split(" #")[0].strip().strip("'\"")
    return value


def api_gallery_dirs(api_dir: Path = ROOT / "apps/api", proc: Path = Path("/proc")) -> list[Path]:
    """Every gallery folder an API on this machine reads: environment, `apps/api/.env`, running API processes."""
    found: list[Path] = []

    def add(value: str | None, base: Path) -> None:
        if value:
            path = Path(os.path.expanduser(value))
            path = (path if path.is_absolute() else base / path).resolve()
            if path not in found:
                found.append(path)

    add(os.environ.get("CHIBI_GALLERY_DIR"), api_dir)
    env_file = api_dir / ".env"
    if env_file.is_file():
        add(_env_value(env_file.read_text(encoding="utf-8", errors="replace"), "CHIBI_GALLERY_DIR"), api_dir)
    if proc.is_dir():
        for pid in proc.iterdir():
            if not pid.name.isdigit():
                continue
            try:
                if b"music_world" not in (pid / "cmdline").read_bytes():
                    continue
                env = (pid / "environ").read_bytes().decode(errors="replace").replace("\0", "\n")
                add(_env_value(env, "CHIBI_GALLERY_DIR"), (pid / "cwd").resolve())
            except OSError:
                continue
    return found


def mirror(out: Path, generation_ids: list[str], targets: list[Path]) -> None:
    """Copy the rebuilt generations into each other gallery folder; nothing else there is touched."""
    for target in targets:
        if target == out or ROOT / "apps/web/public" in [target, *target.parents]:
            continue
        target.mkdir(parents=True, exist_ok=True)
        done = 0
        for gid in generation_ids:
            dst = target / gid
            if dst.exists():
                if _file_count(dst) > _file_count(out / gid):
                    print(f"  {target.name}/{gid}: kept (it holds more files than the rebuilt one)", file=sys.stderr)
                    continue
                shutil.rmtree(dst)
            shutil.copytree(out / gid, dst)
            done += 1
        print(f"mirrored {done} generation(s) to {target}")


def _file_count(folder: Path) -> int:
    return sum(1 for f in folder.rglob("*") if f.is_file())


def build(out: Path, private: Path | None, forge: Path | None, only: tuple[str, ...] = ()) -> list[str]:
    """Rebuild every generation whose sources are here (or `only` those named); returns their ids. Where some sources are
    missing, the committed versions stay as they are and only new versions whose own sources are here are added."""
    roots = {"refs": REFS, "study": STUDY if STUDY.is_dir() else None, "forge": forge}
    out.mkdir(parents=True, exist_ok=True)
    rebuilt: list[str] = []
    for gen in GENERATIONS:
        if only and gen["id"] not in only:
            continue
        gen_dir = final_dir = out / gen["id"]
        bases = {ver["id"]: roots.get(ver["root"]) if ver["root"] != "private" else (private / gen["id"] if private
                 else None) for ver in gen["versions"]}
        partial = gen_dir.exists() and any(b is None for b in bases.values())
        versions, copied, wanted = [], 0, gen["versions"]
        if partial:
            try:
                versions = json.loads((gen_dir / "manifest.json").read_text(encoding="utf-8"))["versions"]
            except (OSError, ValueError, KeyError):
                versions = []
            known = {ver["id"] for ver in versions}
            wanted = [ver for ver in gen["versions"] if versions and ver["id"] not in known and bases[ver["id"]] is not None]
            if not wanted:
                print(f"{gen['id']}: kept as it is (sources not on this machine)")
                continue
        else:
            # Built beside, then swapped: a source may be a link to the very file it makes here (`dedupe_references.py`).
            gen_dir = out / f".{gen['id']}.building"
            shutil.rmtree(gen_dir, ignore_errors=True)
        gen_dir.mkdir(exist_ok=True)
        for ver in wanted:
            base = bases[ver["id"]]
            folder = gen_dir / ver["id"]
            folder.mkdir(exist_ok=True)

            def take(src: str, index: int) -> str | None:
                nonlocal copied
                source = base / src if base else None
                if source is None or not source.is_file():
                    print(f"  missing {gen['id']}/{ver['id']}: {src}", file=sys.stderr)
                    return None
                name = f"{index:02d}-{source.name}"
                shutil.copyfile(source, folder / name)
                copied += 1
                return name

            model = take(ver["model"], 0) if ver["model"] else None
            images = [{"file": n, "caption": cap} for i, (src, cap) in enumerate(ver["images"], 1) if (n := take(src, i))]
            pieces = base / Path(ver["model"]).parent / "wear.glb" if base and ver["id"] == "anim" else None
            wear = {}
            if pieces and pieces.is_file():
                shutil.copyfile(pieces, folder / "wear.glb")
                copied += 1
                wear = {"wear": {"file": "wear.glb", "items": wear_items(pieces)}}
            fine = base / Path(ver["model"]).parent / "detail.glb" if base and ver["id"] == "anim" else None
            if fine and fine.is_file():
                shutil.copyfile(fine, folder / "detail.glb")
                copied += 1
                wear = wear | {"detail": "detail.glb"}
            place = base / Path(ver["model"]).parent / "set.glb" if base and ver["id"] == "anim" else None
            if place and place.is_file():
                shutil.copyfile(place, folder / "set.glb")
                copied += 1
                wear = wear | {"place": "set.glb"}
            versions.append({k: val for k, val in ver.items() if k != "root"} | {"model": model, "images": images} | wear)
        manifest = {k: val for k, val in gen.items() if k != "id"} | {"versions": versions}
        if gen["id"] in CAST:
            face = bases.get("anim") and next((bases["anim"] / Path(v["model"]).parent / PORTRAIT for v in gen["versions"] if v["id"] == "anim"), None)
            if face and face.is_file():
                shutil.copyfile(face, gen_dir / "anim" / PORTRAIT)
            manifest["cast"] = {"version": "anim", "portrait": PORTRAIT}
        (gen_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        if gen_dir != final_dir:
            shutil.rmtree(final_dir, ignore_errors=True)
            gen_dir.rename(final_dir)
        print(f"{gen['id']}: {len(versions)} versions, {copied} files")
        rebuilt.append(gen["id"])
    return rebuilt


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=ROOT / "apps/api/chibi-gallery")
    default_private = os.environ.get("CHIBI_PRIVATE_DIR") or (
        str(Path.home() / "chibi-private") if (Path.home() / "chibi-private").is_dir() else None)
    ap.add_argument("--private", type=Path, default=default_private,
                    help="private generations: <DIR>/<generation>/<version>/ (default CHIBI_PRIVATE_DIR or ~/chibi-private)")
    ap.add_argument("--forge", type=Path, default=None, help="output folder of build_forge_figurines.py --out")
    ap.add_argument("--mirror", type=Path, action="append", default=[], help="another gallery folder to keep in step")
    ap.add_argument("--only", action="append", default=[], help="a generation id to rebuild, the others stay as they are")
    ap.add_argument("--no-mirror", action="store_true", help="write only --out")
    args = ap.parse_args()
    out = args.out.resolve()
    if ROOT / "apps/web/public" in [out, *out.parents]:
        sys.exit("refused: the gallery never goes under apps/web/public")
    mirrors = [] if args.no_mirror else [*api_gallery_dirs(), *(m.resolve() for m in args.mirror)]
    mirror(out, build(out, args.private, args.forge, tuple(args.only)), mirrors)


if __name__ == "__main__":
    main()
