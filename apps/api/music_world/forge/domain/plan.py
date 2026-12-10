"""Deterministic forge director (spec 18 task 5.1): the song's mood chooses the object and its look.

Mood from tempo, mode and energy: a calm minor song gets a stone sculpture under a cold rim light, a lively major one a
cottage in warm light, a fast energetic one the music box; the same summary always gives the same plan.
"""

import hashlib
from dataclasses import dataclass
from typing import cast

from music_world.schemas.forge import BlockMaterial, ForgeFamily, ForgeObjectId, ForgePlan, SongSummary

OBJECTS: dict[str, tuple[ForgeObjectId, ...]] = {
    "sculpt": ("iron-warden", "lyra-strand", "bassbreaker", "echo-fox", "hollow-regent", "lion-study"),
    "build": ("cottage", "lighthouse", "townhouse"),
    "assemble": ("music-box",),
}
RIMS = {"cold": "#58f0a0", "warm": "#ffb347", "bright": "#b04cff", "dark": "#4fa3ff"}
TITLES = {
    "iron-warden": "The Warden of {tempo} BPM",
    "lyra-strand": "Lyra Plays {tempo} BPM",
    "bassbreaker": "Bassbreaker at {tempo} BPM",
    "echo-fox": "Echo Hears {tempo} BPM",
    "hollow-regent": "The Regent Takes {tempo} BPM",
    "lion-study": "A Lion in {tempo} BPM",
    "cottage": "A House at {tempo} BPM",
    "lighthouse": "A Light Kept at {tempo} BPM",
    "townhouse": "Two Floors of {tempo} BPM",
    "music-box": "The Box that Plays {tempo} BPM",
}


@dataclass(frozen=True)
class Mood:
    lively: bool
    energetic: bool
    minor: bool

    @property
    def light(self) -> str:
        if self.minor:
            return "dark" if self.energetic else "cold"
        return "bright" if self.energetic else "warm"


def mood_of(song: SongSummary) -> Mood:
    return Mood(lively=song.tempo_bpm >= 110, energetic=song.energy >= 0.5, minor=song.minor)


def seed_of(song: SongSummary, family: str) -> int:
    key = f"{song.duration_sec:.2f}|{song.tempo_bpm:.1f}|{song.minor}|{song.energy:.3f}|{family}"
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:4], "big") & 0x7FFFFFFF


def choose_family(mood: Mood) -> ForgeFamily:
    if mood.lively and mood.energetic:
        return "assemble"
    if mood.lively or not mood.minor:
        return "build" if not mood.minor else "sculpt"
    return "sculpt"


def choose_forge_plan(song: SongSummary, family: str = "any") -> ForgePlan:
    mood = mood_of(song)
    fam: ForgeFamily = choose_family(mood) if family == "any" else cast(ForgeFamily, family)
    seed = seed_of(song, fam)
    options = OBJECTS[fam]
    object_id: ForgeObjectId = options[seed % len(options)]
    if fam == "sculpt":
        # The cast follows the mood: calm minor → Iron Warden, loud slow minor → the Hollow Regent, loud fast minor →
        # Bassbreaker, major → Lyra or Echo.
        if mood.minor:
            object_id = ("bassbreaker" if mood.lively else "hollow-regent") if mood.energetic else "iron-warden"
        else:
            object_id = ("lyra-strand", "echo-fox")[seed % 2]
    material: BlockMaterial = "stone" if mood.minor else ("clay" if not mood.energetic else "wood")
    if fam == "sculpt" and mood.minor and not mood.lively:
        material = "ice" if song.energy < 0.2 else "stone"
    return ForgePlan(
        object_id=object_id,
        family=fam,
        rim=RIMS[mood.light],
        block_material=material,
        title=TITLES[object_id].format(tempo=round(song.tempo_bpm))[:40],
        seed=seed,
    )
