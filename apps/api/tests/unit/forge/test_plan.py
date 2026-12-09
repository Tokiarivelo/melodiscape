"""18-music-forge task 5.1: the forge director is deterministic, valid and follows the mood."""

from types import SimpleNamespace

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from hypothesis import given
from hypothesis import strategies as st

from music_world.forge.domain.plan import OBJECTS, choose_forge_plan
from music_world.forge.interfaces import http as forge_http
from music_world.schemas.forge import SongSummary
from music_world.shared.container import build_forge
from music_world.shared.http import install_error_handlers

songs = st.builds(
    lambda d, t, m, e: SongSummary.model_validate({"durationSec": d, "tempoBpm": t, "minor": m, "energy": e}),
    st.floats(1, 3600),
    st.floats(0, 400),
    st.booleans(),
    st.floats(0, 1),
)


@given(songs, st.sampled_from(["any", "sculpt", "build", "assemble"]))
def test_same_song_same_plan_and_object_of_its_family(song, family):
    plan = choose_forge_plan(song, family)
    assert plan == choose_forge_plan(song, family)
    assert plan.object_id in OBJECTS[plan.family]
    if family != "any":
        assert plan.family == family


def test_mood_picks_the_family():
    calm_minor = SongSummary(duration_sec=200, tempo_bpm=70, minor=True, energy=0.15)
    fast_loud = SongSummary(duration_sec=200, tempo_bpm=140, minor=False, energy=0.8)
    plan = choose_forge_plan(calm_minor)
    assert (plan.family, plan.object_id, plan.block_material) == ("sculpt", "iron-warden", "ice")
    assert choose_forge_plan(fast_loud).family == "assemble"


async def test_route_returns_a_plan_and_refuses_a_bad_summary():
    app = FastAPI()
    app.include_router(forge_http.router)
    install_error_handlers(app)
    app.state.container = SimpleNamespace(forge=build_forge())
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        ok = await client.post(
            "/api/forge/plan", json={"song": {"durationSec": 180, "tempoBpm": 96, "minor": True, "energy": 0.4}}
        )
        assert ok.status_code == 200
        body = ok.json()
        assert body["schema"] == "music-world.forge-plan.v1" and body["objectId"] == "iron-warden"
        bad = await client.post("/api/forge/plan", json={"song": {"durationSec": -1, "tempoBpm": 96, "energy": 2}})
        assert bad.status_code == 422
