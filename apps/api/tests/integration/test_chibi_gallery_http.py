"""`/api/admin/chibi`: moderators only (404 otherwise), manifest-listed files only, private caching."""

import json
from pathlib import Path

from music_world.schemas.chibi_gallery import ChibiCast, ChibiGallery
from tests.integration.test_accounts_http import _app, _client, sign_in
from tests.integration.test_http import LifespanManager

MOD = "mod@example.com"
GLB = b"glTF\x02\x00\x00\x00"


def _gallery(root: Path) -> Path:
    gen = root / "gen8-boy"
    (gen / "v2").mkdir(parents=True)
    (gen / "v2" / "boy.glb").write_bytes(GLB)
    (gen / "v2" / "compare.png").write_bytes(b"\x89PNG")
    (gen / "v2" / "wear.glb").write_bytes(GLB)
    (gen / "v2" / "detail.glb").write_bytes(GLB)
    (gen / "v2" / "set.glb").write_bytes(GLB)
    (gen / "v2" / "fight.glb").write_bytes(GLB)
    (gen / "v2" / "moves.glb").write_bytes(GLB)
    (gen / "v2" / "secret.png").write_bytes(b"\x89PNG")  # on disk but not listed: never served
    manifest = {
        "number": 8,
        "title": "Curly-haired toddler",
        "date": "2026-12-14",
        "method": "TripoSR + Blender correction",
        "rights": "Private likeness",
        "versions": [
            {
                "id": "v2",
                "label": "v2 delivered",
                "model": "boy.glb",
                "yaw": -90,
                "images": [{"file": "compare.png", "caption": "Sheet vs model"}, {"file": "gone.png", "caption": "x"}],
                "metrics": [{"label": "IoU", "value": "0.891"}],
                "detail": "detail.glb",
                "place": "set.glb",
                "fight": "fight.glb",
                "moves": "moves.glb",
                "wear": {
                    "file": "wear.glb",
                    "items": [
                        {"slot": "shoes", "title": "Boots", "title_fr": "Bottes"},
                        {"slot": "hat", "title": "Straw hat"},
                        {"slot": "tail", "title": "Unknown slot"},
                        "not an item",
                    ],
                },
            }
        ],
    }
    (gen / "manifest.json").write_text(json.dumps(manifest))
    lost = root / "gen7-lost"
    lost.mkdir()
    (lost / "manifest.json").write_text(json.dumps({"number": 7, "title": "Files elsewhere", "versions": []}))
    (root / "broken").mkdir()
    (root / "broken" / "manifest.json").write_text("{not json")
    return root


async def test_routes_are_404_for_anyone_but_a_moderator(tmp_path: Path) -> None:
    root = _gallery(tmp_path)
    paths = ["/api/admin/chibi", "/api/admin/chibi/gen8-boy/v2/boy.glb"]
    results = []
    async with _client(_app(chibi_gallery_dir=str(root))) as c, LifespanManager(c):  # no moderator configured
        await sign_in(c, MOD)
        results += [(await c.get(p)).status_code for p in paths]
    app = _app(moderator_emails=MOD, chibi_gallery_dir=str(root))
    async with _client(app) as anon, _client(app) as ada, LifespanManager(anon):
        await sign_in(ada)
        for client in (anon, ada):
            results += [(await client.get(p)).status_code for p in paths]
    assert set(results) == {404}


async def test_moderator_lists_generations_and_gets_listed_files_only(tmp_path: Path) -> None:
    root = _gallery(tmp_path)
    app = _app(moderator_emails=MOD, chibi_gallery_dir=str(root))
    async with _client(app) as mod, LifespanManager(mod):
        await sign_in(mod, MOD)
        listed = await mod.get("/api/admin/chibi")
        model = await mod.get("/api/admin/chibi/gen8-boy/v2/boy.glb")
        unlisted = await mod.get("/api/admin/chibi/gen8-boy/v2/secret.png")
        manifest = await mod.get("/api/admin/chibi/gen8-boy/v2/manifest.json")
        escape = await mod.get("/api/admin/chibi/gen8-boy/v2/..%2F..%2Fmanifest.json")
        hidden = await mod.get("/api/admin/chibi/gen8-boy/v2/.boy.glb")
    gallery = ChibiGallery.model_validate(listed.json())
    assert [g.number for g in gallery.generations] == [7, 8]  # the broken manifest is skipped
    lost, boy = gallery.generations
    assert (lost.files_available, boy.files_available) == (False, True)
    version = boy.versions[0]
    assert version.model_url == "/api/admin/chibi/gen8-boy/v2/boy.glb" and version.yaw == -90
    assert [i.caption for i in version.images] == ["Sheet vs model"]  # a missing file is dropped
    assert (model.status_code, model.content, model.headers["content-type"]) == (200, GLB, "model/gltf-binary")
    assert model.headers["cache-control"] == "private, no-store"
    assert {unlisted.status_code, manifest.status_code, escape.status_code, hidden.status_code} == {404}


async def test_no_gallery_folder_means_404_even_for_a_moderator(tmp_path: Path) -> None:
    for folder in ("", str(tmp_path / "missing")):
        app = _app(moderator_emails=MOD, chibi_gallery_dir=folder)
        async with _client(app) as mod, LifespanManager(mod):
            await sign_in(mod, MOD)
            listed = await mod.get("/api/admin/chibi")
        if folder:
            assert listed.json() == {"generations": []}
        else:
            assert listed.status_code == 404


async def test_clothes_are_listed_by_known_slot_and_served(tmp_path: Path) -> None:
    app = _app(moderator_emails=MOD, chibi_gallery_dir=str(_gallery(tmp_path)))
    async with _client(app) as mod, LifespanManager(mod):
        await sign_in(mod, MOD)
        version = (await mod.get("/api/admin/chibi")).json()["generations"][1]["versions"][0]
        served = await mod.get(version["wearUrl"])
    assert version["wearItems"] == [
        {"slot": "hat", "title": "Straw hat", "titleFr": "Straw hat"},
        {"slot": "shoes", "title": "Boots", "titleFr": "Bottes"},
    ]
    assert (served.status_code, served.headers["content-type"]) == (200, "model/gltf-binary")


async def test_the_detail_the_place_and_the_fight_version_are_listed_and_served(tmp_path: Path) -> None:
    app = _app(moderator_emails=MOD, chibi_gallery_dir=str(_gallery(tmp_path)))
    async with _client(app) as mod, LifespanManager(mod):
        await sign_in(mod, MOD)
        version = (await mod.get("/api/admin/chibi")).json()["generations"][1]["versions"][0]
        served = await mod.get(version["detailUrl"])
        place = await mod.get(version["placeUrl"])
        fight = await mod.get(version["fightUrl"])
        moves = await mod.get(version["movesUrl"])
    assert version["detailUrl"] == "/api/admin/chibi/gen8-boy/v2/detail.glb"
    assert version["placeUrl"] == "/api/admin/chibi/gen8-boy/v2/set.glb"
    assert (served.status_code, served.content) == (200, GLB)
    assert (place.status_code, place.content) == (200, GLB)
    assert (fight.status_code, fight.content) == (200, GLB)
    assert (moves.status_code, moves.content) == (200, GLB)


async def test_anyone_gets_the_cast_and_nothing_else_of_the_gallery(tmp_path: Path) -> None:
    root = _gallery(tmp_path)
    gen = root / "gen9-keeper"
    (gen / "anim").mkdir(parents=True)
    for name in ("keeper.glb", "detail.glb", "fight.glb", "moves.glb", "portrait.webp", "notes.png"):
        (gen / "anim" / name).write_bytes(GLB)
    version = {
        "id": "anim",
        "model": "keeper.glb",
        "detail": "detail.glb",
        "fight": "fight.glb",
        "moves": "moves.glb",
        "images": [{"file": "notes.png", "caption": "x"}],
    }
    cast = {"version": "anim", "portrait": "portrait.webp"}
    told = {"number": 9, "title": "The keeper", "versions": [version], "cast": cast}
    (gen / "manifest.json").write_text(json.dumps(told))
    async with _client(_app(chibi_gallery_dir=str(root))) as c, LifespanManager(c):
        listed = ChibiCast.model_validate((await c.get("/api/chibi/cast")).json())
        [keeper] = listed.members
        assert (keeper.id, keeper.title, keeper.place_url) == ("gen9-keeper", "The keeper", None)
        assert keeper.model_url
        got = await c.get(keeper.model_url)
        assert got.content == GLB and got.headers["cache-control"].startswith("public")
        assert keeper.fight_url and (await c.get(keeper.fight_url)).content == GLB
        assert keeper.moves_url and (await c.get(keeper.moves_url)).content == GLB
        assert keeper.portrait_url and (await c.get(keeper.portrait_url)).status_code == 200
        # The private figure, and what the cast does not list, stay unknown.
        for path in ("gen8-boy/boy.glb", "gen9-keeper/notes.png", "gen9-keeper/manifest.json", "nobody/keeper.glb"):
            assert (await c.get(f"/api/chibi/cast/{path}")).status_code == 404


async def test_a_character_of_the_duel_alone_shows_its_light_version_and_nothing_more(tmp_path: Path) -> None:
    root = _gallery(tmp_path)
    manifest = root / "gen8-boy" / "manifest.json"
    told = json.loads(manifest.read_text())
    told["cast"] = {"version": "v2", "only": "duel", "name": "The boy"}
    manifest.write_text(json.dumps(told))
    async with _client(_app(chibi_gallery_dir=str(root))) as c, LifespanManager(c):
        [boy] = ChibiCast.model_validate((await c.get("/api/chibi/cast")).json()).members
        assert (boy.title, boy.model_url, boy.detail_url) == ("The boy", None, None)
        for url in (boy.fight_url, boy.moves_url, boy.place_url):
            assert url and (await c.get(url)).content == GLB
        for name in ("boy.glb", "detail.glb", "wear.glb", "compare.png"):
            assert (await c.get(f"/api/chibi/cast/gen8-boy/{name}")).status_code == 404


def test_the_committed_cast_sings_with_original_characters_only() -> None:
    """The owner opened five more to the duel alone (2027-01-01, spec 20 requirement 4.1): they never make a song."""
    folder = Path(__file__).parents[2] / "chibi-gallery"
    duel_only = set()
    for manifest in folder.glob("*/manifest.json"):
        told = json.loads(manifest.read_text(encoding="utf-8"))
        if "cast" not in told:
            continue
        if told["cast"].get("only") == "duel":
            duel_only.add(manifest.parent.name)
        else:
            assert told["rights"].startswith("Original Melodiscape character"), manifest.parent.name
    assert duel_only == {"gen3-thor", "gen5-self", "gen14-sakamanga", "gen15-landy", "gen16-tany"}
