---
name: chibi-gallery
description: Publish and serve the moderators' chibi gallery (/chibi page) and the public song cast (characters anyone may play a song with). Use whenever chibis are missing in prod or locally, after a git pull that touched the gallery, when adding a generation to the cast or the gallery, when the rights (licensed, likeness, third-party) of a figure are in doubt, or when the repository grows because of 3D models. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Chibi gallery and cast

The gallery is the served view of generations built by the `chibi-figure` skill: the `/chibi` page (moderators only)
and the public cast (`MakingStage`, "L'atelier": a song makes one of these characters move). Generation itself stays
in `chibi-figure`; everything about publishing, serving and syncing lives here.

## The two folders (source vs served — the confusion to avoid)

- **Source of truth, committed**: `apps/api/chibi-gallery/<generation>/manifest.json` plus the files it lists.
  It ships inside the API image at `/app/chibi-gallery` (the Dockerfile copies `apps/api/`).
- **Served folder** = `CHIBI_GALLERY_DIR`, read live on every request (syncing files needs no restart):
  - local dev: `apps/api/.data/chibi-gallery` (`apps/api/.env`; the API runs with CWD `apps/api`);
  - production: `/app/chibi-gallery` (the `infra/.env.example` default; never a `.data/...` path, which does not
    exist in the image).
- `git pull` never syncs the served folder. `scripts/chibi/build_gallery.py` mirrors into every folder an API reads
  (`api_gallery_dirs()`: environment, `apps/api/.env`, running API processes) — **but only generations it rebuilt**;
  a generation whose sources are missing on this machine prints "kept as it is" and is never mirrored.
  `scripts/chibi/gallery_version.py` adds one version to every folder and prunes uncommitted versions to `--keep`.

## Publishing checklist

1. `rights` in the manifest decides: an original character ships; a licensed character, a private likeness or a
   third-party look never enters the cast (moderators' gallery at most — see `chibi-figure` § 0). One exception, by the
   owner's own word for each figure (spec 20, rule 4.1): `"only": "duel"`, below.
2. Cast (public song characters, `GET /api/chibi/cast`): add next to `"versions"`
   `"cast": {"version": "anim", "portrait": "portrait.webp"}`; it needs an `anim` version with its model file and
   the portrait file present. The use case keeps only generations with `cast_version` set.
   `"only": "duel", "name": "Thor"` beside them (`DUEL_ONLY` in `build_gallery.py`): open to `/duel` alone. The API then
   serves the light version, moves, set and portrait, never the full model (404), and no song may be given to it.
3. Moderators page (`GET /api/admin/chibi`, 404 for everyone else): needs `MODERATOR_EMAILS` set and a signed-in
   moderator; it lists every generation with a readable manifest.
4. Verify: `curl …/api/chibi/cast` (public, member ids), the admin route as a moderator, and after any pull or
   deploy that the served folder holds the new generations.

## Missing chibis — diagnose in this order

1. Which surface: cast empty but gallery full → the `cast` key or the rights, not the folders (this skill §
   Publishing). Both empty → the served folder.
2. Served folder stale or wrong: compare the generation dirs of the source and the served folder; copy the missing
   generation dirs over (mirror semantics: never delete from the target what holds more files there), or rerun
   `build_gallery.py`. In production read `CHIBI_GALLERY_DIR` from the server `.env` and the GitHub `production`
   variable: a `.data/...` value is a local-dev value pushed by `make github-env` — set `/app/chibi-gallery` and
   redeploy (skill `deploy-ovh`).

## Keep the repository small

- **One copy of each heavy file**: a source in `chibi-figure/references/` whose bytes are those of a gallery file is a
  relative link to it (every path still opens; the real file is the gallery's, because the API image ships it). After
  adding or rebuilding a generation run `python3 scripts/chibi/dedupe_references.py`, then commit; `--check` only
  reports. A tool that writes a model through such a link writes the gallery file: that is the wanted result.
- Git holds finals plus the latest versions (`gallery_version.py --keep`); work in progress stays in
  `~/chibi-private` or `.data/` (ignored). Heavy `.glb` files belong in object storage later, served beside the
  manifests — never rewrite history to fix the size.
