"""18-music-forge task 3.1: the build contract keeps the graph sound and bounded."""

import pytest
from pydantic import ValidationError

from music_world.schemas.build import BuildObject


def obj(parts, stages=("ground", "walls")):
    return {
        "schema": "music-world.build.v1",
        "id": "cottage",
        "name": "Cottage",
        "family": "build",
        "stages": [{"id": s} for s in stages],
        "rooms": [{"id": "kitchen", "name": "Kitchen"}],
        "parts": parts,
    }


SLAB = {"id": "slab", "color": "#888888", "stage": "ground", "arrival": "pour", "weight": "heavy"}


def test_accepts_a_sound_object():
    wall = {"id": "wall", "color": "#aa7755", "stage": "walls", "dependsOn": ["slab"], "room": "kitchen"}
    built = BuildObject.model_validate(obj([SLAB, wall]))
    assert built.parts[1].depends_on == ["slab"]


@pytest.mark.parametrize(
    "parts",
    [
        [SLAB, {**SLAB}],  # duplicate id
        [{"id": "a", "color": "#000000", "stage": "roof"}],  # unknown stage
        [{"id": "a", "color": "#000000", "stage": "walls", "dependsOn": ["b"]}, {**SLAB, "id": "b"}],  # forward dep
        [{**SLAB, "stage": "walls"}, {"id": "b", "color": "#000000", "stage": "ground", "dependsOn": ["slab"]}],
        [{**SLAB, "room": "attic"}],  # unknown room
        [{**SLAB, "size": {"x": 0, "y": 1, "z": 1}}],
    ],
)
def test_refuses_an_unsound_graph(parts):
    with pytest.raises(ValidationError):
        BuildObject.model_validate(obj(parts))
