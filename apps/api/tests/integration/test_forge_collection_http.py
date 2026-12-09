"""`/api/forge/collection`: signed-in only, list, save, owner-only delete, contract errors (spec 18 task 9.2)."""

from tests.integration.test_accounts_http import _app, _client, sign_in
from tests.integration.test_http import LifespanManager

BODY = {"objectId": "lighthouse", "family": "build", "title": "A Light Kept", "songTitle": "Neon Nocturne", "seed": 7}


async def test_collection_round_trip_and_ownership() -> None:
    app = _app()
    async with _client(app) as ada, _client(app) as bob, _client(app) as anon, LifespanManager(ada):
        unsigned = await anon.get("/api/forge/collection")
        unsigned_post = await anon.post("/api/forge/collection", json=BODY)
        csrf = await sign_in(ada)
        bob_csrf = await sign_in(bob, "bob@example.com")
        no_csrf = await ada.post("/api/forge/collection", json=BODY)
        made = await ada.post("/api/forge/collection", json=BODY, headers={"X-CSRF-Token": csrf})
        bad = await ada.post(
            "/api/forge/collection", json={**BODY, "objectId": "avenger"}, headers={"X-CSRF-Token": csrf}
        )
        mine = (await ada.get("/api/forge/collection")).json()
        theirs = (await bob.get("/api/forge/collection")).json()
        kept_id = made.json()["id"]
        steal = await bob.delete(f"/api/forge/collection/{kept_id}", headers={"X-CSRF-Token": bob_csrf})
        deleted = await ada.delete(f"/api/forge/collection/{kept_id}", headers={"X-CSRF-Token": csrf})
        after = (await ada.get("/api/forge/collection")).json()
    assert unsigned.status_code == 401 and unsigned_post.status_code == 401
    assert no_csrf.status_code == 403
    assert made.status_code == 201, made.text
    assert made.json()["objectId"] == "lighthouse" and made.json()["rim"] == "#58f0a0"
    assert bad.status_code == 422
    assert mine["schema"] == "music-world.forge-collection.v1" and [o["id"] for o in mine["items"]] == [kept_id]
    assert theirs["items"] == []
    assert steal.status_code == 404 and deleted.status_code == 204 and after["items"] == []
