"""`PUT /api/projects/{id}/layout`: the owner's edited layout, validated against the template (spec 17)."""

import json
from pathlib import Path

from tests.integration.test_accounts_http import _app, _client, sign_in
from tests.integration.test_http import LifespanManager
from tests.integration.test_project_edits_http import _upload

CITY = json.loads(
    (Path(__file__).parents[2] / "music_world/templates/infrastructure/featured/living-city.json").read_text()
)
EDIT = {"sequence": [{"kind": "tree", "weight": 4, "district": "edge"}], "seed": 42}


async def test_owner_saves_a_layout_others_get_404_and_nonsense_is_422() -> None:
    app = _app()
    async with _client(app) as ada, _client(app) as bob, _client(app) as anon, LifespanManager(ada):
        csrf = await sign_in(ada)
        bob_csrf = await sign_in(bob, "bob@example.com")
        url = f"/api/projects/{await _upload(ada, csrf)}/layout"
        body = {"template": CITY, "plan": "citadel", "layout": EDIT}

        saved = await ada.put(url, json=body, headers={"X-CSRF-Token": csrf})
        assert saved.status_code == 200, saved.text
        assert saved.json()["edited"] is True and saved.json()["layout"]["seed"] == 42
        assert saved.json()["layout"]["sequence"][0]["district"] == "edge"

        assert (await anon.put(url, json=body)).status_code == 401
        assert (await bob.put(url, json=body, headers={"X-CSRF-Token": bob_csrf})).status_code == 404
        bad = {**body, "layout": {"sequence": [{"kind": "recipe:kraken"}]}}
        assert (await ada.put(url, json=bad, headers={"X-CSRF-Token": csrf})).status_code == 422
