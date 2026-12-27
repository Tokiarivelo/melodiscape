"""The people aboard (bpy 5): crews and travellers sitting in the aircraft of the towns, own designs, nobody's face (`people_kit.py`).

    ~/.venvs/bpy/bin/python scripts/blender/build_people.py --out <scratch> [--only crew_yoke,guest_reader]

Each stands in the frame of its cushion (see `people_kit.py`): the app puts it where `Deck.sitter` said (`xr/views/cabin-life.json`), turns its head and lets it breathe.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
from deck_kit import Deck  # noqa: E402
from people_kit import INK, NAVY, WHITE, person  # noqa: E402

PEDALS = [(0.70, -0.10, -0.325), (0.70, 0.10, -0.325)]  # ankles, the feet on the pedals of `flight_deck`
FLOOR = [(0.46, -0.12, -0.375), (0.40, 0.12, -0.375)]
FIST = lambda x, y, z, s, axis=(0.1, 0, 1), way=(1, 0, 0.05): ("fist", (x, s * y, z), way, axis)
YOKE = [FIST(0.548, 0.150, 0.150, -1), FIST(0.548, 0.150, 0.150, 1)]  # on the horns
HELM = [FIST(0.425, 0.128, 0.215, -1, (0.45, 0.75, 0.9), (1, 0.12, 0.10)), FIST(0.425, 0.128, 0.215, 1, (0.45, -0.75, 0.9), (1, -0.12, 0.10))]  # on the rim of the wheel
KNEES = [("flat", (0.175, -0.120, 0.185), (1, 0.14, -0.10), (0.10, 0, 1)), ("flat", (0.190, 0.115, 0.183), (1, -0.18, -0.10), (0.10, 0, 1))]
LAP = [("flat", (0.085, -0.090, 0.215), (0.62, 0.85, -0.06), (0, 0, 1)), ("flat", (0.105, 0.085, 0.190), (0.62, -0.85, -0.06), (0, 0, 1))]
READ = [FIST(0.215, 0.190, 0.235, -1, (0.62, 0.1, 0.78), (0.8, 0.10, 0.45)), FIST(0.215, 0.190, 0.235, 1, (0.62, -0.1, 0.78), (0.8, -0.10, 0.45))]
DESK = [("flat", (0.300, -0.165, 0.262), (1, 0.35, 0.0), (0, 0, 1)), ("fist", (0.330, 0.120, 0.285), (1, -0.25, -0.10), (-0.55, 0.1, 0.8))]
STICK = [("flat", (0.150, -0.130, 0.262), (1, 0.12, 0.05), (-0.05, 0, 1)), FIST(0.215, 0.040, 0.250, 1, (0.1, 0, 1), (1, -0.45, -0.05))]

PILOT = dict(coat=NAVY, shirt=WHITE, tie="#14161c", legs=NAVY, collar=WHITE, cuffs=3, ranks=3, wings=True, buttons=2, feet=PEDALS, toes=-32)
PEOPLE = {
    "crew_yoke": {**PILOT, "hands": YOKE, "skin": "#c98f6c", "hair": "#3a2a1e", "cut": "short", "hat": "headset", "stubble": 0.7, "eyes": "#3f5a68"},
    "crew_yoke_b": {**PILOT, "coat": WHITE, "shirt": None, "collar": WHITE, "cuffs": 0, "button": "#d8d4ca", "hands": YOKE, "skin": "#7a4a2e", "hair": "#15100d", "cut": "bun", "hat": "headset", "wide": 0.90, "bust": 0.062, "jaw": 0.90, "nose": 0.9, "size": 0.96},
    "crew_helm": {**PILOT, "coat": "#26324a", "hands": HELM, "feet": FLOOR, "toes": 0, "skin": "#d3a07e", "hair": "#8d8a86", "cut": "short", "hat": "cap", "beard": True, "eyes": "#4c6a7a", "belly": 0.03},
    "crew_helm_b": {**PILOT, "coat": "#26324a", "hands": HELM, "feet": FLOOR, "toes": 0, "skin": "#b87c55", "hair": "#241812", "cut": "bun", "hat": "cap", "wide": 0.90, "bust": 0.062, "jaw": 0.90, "nose": 0.88, "size": 0.96, "lips": "#8c3a34"},
    "crew_flyer": dict(coat="#6b4227", stuff="leather", legs="#8a7a5c", collar="#cbb58a", shoe="#3b2415", hands=STICK, glove="#7a4d2c", scarf="#e6dfcf", hat="helmet", cut="none", skin="#cf9a78", hair="#4a3423", feet=[(0.52, -0.11, -0.130), (0.52, 0.11, -0.130)], toes=-40, buttons=0, stubble=0.5),
    "crew_stick": {**PILOT, "coat": "#2b3340", "shirt": None, "collar": "#2b3340", "cuffs": 0, "ranks": 2, "hands": [("fist", (0.250, -0.262, 0.075), (0.1, 0, -1), (0.92, 0, 0.4)), FIST(0.290, 0.030, 0.280, 1, (0.1, 0, 1), (1, -0.45, 0.0))], "skin": "#b67d58", "hair": "#1a1410", "cut": "short", "hat": "headset", "glasses": "#17181b", "beard": True},
    "crew_light": dict(coat="#c9b68f", legs="#4a5560", collar="#c9b68f", hands=[FIST(0.362, 0.150, 0.170, -1), FIST(0.362, 0.150, 0.170, 1)], feet=PEDALS, toes=-32, hat="headset", glasses="#17181b", cut="short", hair="#7a4f2c", skin="#d8a683", eyes="#5a6b4a", buttons=2, button="#e6dcc4", stubble=0.4, shoe="#6b4a30"),
    "crew_soarer": dict(coat="#2f6f8f", legs="#3a4048", collar="#e4e0d6", hands=STICK, hat="beret", hat_color="#e9e4d6", cut="short", skin="#a86f4a", hair="#17110d", glasses="#1c1d20", lean=33, size=0.92, feet=[(0.66, -0.10, -0.03), (0.66, 0.10, -0.03)], toes=-45, buttons=0),
    "crew_chart": dict(coat=WHITE, legs=NAVY, collar=WHITE, tie=None, shirt=None, ranks=2, wings=True, button="#d8d4ca", hands=DESK, cut="curls", hair="#2a1c14", skin="#8a5636", glasses="#7a4d2c", lean=-9, feet=[(0.22, -0.13, -0.38), (0.10, 0.13, -0.38)], buttons=3),
    "crew_log": dict(coat=WHITE, legs=NAVY, collar=WHITE, ranks=2, wings=True, button="#d8d4ca", hands=READ, holds=("magazine", (0.315, 0, 0.300)), cover="#22406e", hat="headset", cut="short", hair="#2b1f18", skin="#c08a66", beard=True, buttons=3),
    "guest_reader": dict(coat="#7d8f74", legs="#3b3f4a", collar="#f0ece2", hands=READ, holds=("magazine", (0.315, 0, 0.300)), cut="short", hair="#6b4a2c", skin="#d9a988", glasses="#2a2320", buttons=4, button="#5a4632", part=-0.03),
    "guest_window": dict(coat="#a8453a", legs="#2c3040", skirt="#2f3a56", collar="#f0ece2", hands=LAP, cut="long", hair="#5b3420", skin="#dba988", wide=0.88, bust=0.062, jaw=0.88, nose=0.86, size=0.95, lips="#a8443e", buttons=4, button="#e6dfd0", shoe="#5a2a20"),
    "guest_elder": dict(coat="#5c5348", shirt="#dfe4e6", tie="#7a2f2c", legs="#4a4640", hands=KNEES, cut="bald", hair="#c9c5bd", skin="#c78f70", glasses="#8f979c", belly=0.055, buttons=2, button="#2a211a", nose=1.15),
    "guest_dreamer": dict(coat="#d9a441", legs="#33507a", collar="#d9a441", hands=[KNEES[0], ("fist", (0.235, 0.075, 0.235), (0.9, -0.55, 0.1), (0, 0, 1))], holds=("cup", (0.303, 0.040, 0.245)), cut="curls", hair="#16100d", skin="#6b3f28", wide=0.90, bust=0.058, jaw=0.90, size=0.96, loose=True, buttons=0, shoe="#e4e0d8"),
    "guest_child": dict(coat="#e6e0d0", stripes="#2f6f8f", legs="#8a5a34", collar="#e6e0d0", hands=[("flat", (0.075, -0.095, 0.245), (0.75, 0.75, 0.1), (0, -0.6, 0.8)), ("flat", (0.085, 0.095, 0.235), (0.75, -0.75, 0.1), (0, 0.6, 0.8))], holds=("bear", (0.105, 0, 0.215)), cut="short", hair="#8a5a30", skin="#e0b193", jaw=0.88, nose=0.75, size=0.72, head=1.20, eye=1.22, feet=[(0.36, -0.10, -0.33), (0.37, 0.10, -0.31)], buttons=0, shoe="#c8372d", lean=11),
}


def _make(name):
    def build():
        k = Deck()
        person(k, PEOPLE[name])
        return k.done(name, lambda: person(k, PEOPLE[name], 3.0), hollow=0.62, reach=0.16)
    return build


MODELS = {name: _make(name) for name in PEOPLE}
if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
