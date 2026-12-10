"""Forge director prompt (spec 18 task 7.2). Provider-neutral; bump `FORGE_PROMPT_VERSION` on any change."""

import json
from typing import Any

from music_world.forge.domain.plan import OBJECTS
from music_world.schemas.forge import SongSummary

FORGE_PROMPT_VERSION = "forge-v4"

CAST = {
    "iron-warden": "a small hooded knight in steel and bronze, calm and solemn",
    "lyra-strand": "a young bard heroine with a lyre shield, bright and lyrical",
    "bassbreaker": "a stocky guardian machine built from speaker cabinets, heavy and loud",
    "echo-fox": "a fox scout with a scarf and a whistle, playful and quick",
    "hollow-regent": "a masked sovereign in a dark hood holding green fire, menacing and grand",
    "lion-study": "a carved stone lion, proud and still",
    "cottage": "a cottage built wall by wall, room by room, warm and homely",
    "lighthouse": "a striped lighthouse on a rocky point built course by course, its lamp lit at the end",
    "townhouse": "a two-floor brick townhouse with six rooms built floor by floor, homely and busy",
    "music-box": "a music box assembled part by part that runs on the beat, lively and intricate",
}


def plan_schema(family: str) -> dict[str, Any]:
    ids = [i for fam, objs in OBJECTS.items() if family in ("any", fam) for i in objs]
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["objectId", "rim", "blockMaterial", "title"],
        "properties": {
            "objectId": {"type": "string", "enum": ids},
            "rim": {"type": "string", "pattern": "^#[0-9a-fA-F]{6}$"},
            "blockMaterial": {"type": "string", "enum": ["stone", "clay", "wood", "ice"]},
            "title": {"type": "string", "minLength": 1, "maxLength": 40},
        },
    }


def system_prompt(family: str) -> str:
    ids = plan_schema(family)["properties"]["objectId"]["enum"]
    cast = "\n".join(f"- {i}: {CAST[i]}" for i in ids)
    return (
        "You are the art director of a music forge: a song sculpts, builds or assembles one object on a pedestal.\n"
        "From the song's numbers, choose the object whose character fits the mood, the colour of the rim light, the "
        "material of the starting block and a short evocative title (at most 40 characters, no quotes, no artist or "
        "brand names). Objects:\n"
        f"{cast}\n"
        "Reply with one JSON object only, matching the schema."
    )


def user_prompt(song: SongSummary) -> str:
    return json.dumps(
        {
            "durationSec": round(song.duration_sec, 1),
            "tempoBpm": round(song.tempo_bpm, 1),
            "mode": "minor" if song.minor else "major",
            "energy": round(song.energy, 2),
        }
    )
