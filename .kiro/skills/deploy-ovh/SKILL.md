---
name: deploy-ovh
description: Deploy Melodiscape to the OVHcloud instance with Docker Compose and Caddy HTTPS, run migrations, verify health, the demo song and VR on Quest, and roll back if needed. Use when the user asks to deploy, release, or update the public demo URL. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Deploy to OVHcloud

Rules: `infrastructure.md`. Deploying is outward-facing: **ask the user before running it**.

First deploy on a new instance (server, DNS, Docker, clone, `infra/.env`, cron): `infra/README.md` § Deploy.

## Before

1. `make check` passes locally (lint, types, tests, architecture check); the commit is pushed.
2. On the server, `infra/scripts/check-env.sh` prints `0 error(s)` (names only, never values; `deploy.sh` runs it
   too and stops on errors).
3. `DRY_RUN=1 DEPLOY_HOST=<user@host> make deploy` shows the commit and the server steps.
   A production build served locally (`next start -p 3105`): `node apps/web/scripts/csp-check.mjs` says what the security rule of the site would block (dev servers do not send it).

## Deploy

4. `DEPLOY_HOST=<user@host> DEPLOY_DOMAIN=<domain> [DEPLOY_REF=<sha>] make deploy` (runs `infra/deploy.sh`: ssh →
   checkout the pushed commit → check-env, disk → `docker compose build --pull` → `up -d`; the api runs
   `alembic upgrade head` before uvicorn → waits until every service is `healthy` → public `/api/ready`). It prints
   the previous commit for rollback.
   The GitHub workflow `.github/workflows/deploy.yml` does the same on every `v*` tag push (render
   `infra/.env` from the `production` environment, CI-side check, then `make deploy`); `workflow_dispatch` with
   input `ref` re-runs or rolls back without a new tag.
5. On failure it prints the unhealthy services, the last api/worker logs and the rollback command. Read the failed
   job's steps through the API (`gh api repos/.../actions/runs/<id>/jobs`): the run summary once reported success
   while the deploy job had failed.

## Secrets and environment

- Secrets cannot be read back. `make github-env` pushes the local file (`DRY_RUN=1` first): a development file
  poisons `production` (seen: `DOMAIN=localhost`, default `POSTGRES_PASSWORD`, local `CHIBI_GALLERY_DIR`), so fix
  a bad value by hand (`gh variable set` / `gh secret set --env production`), never by re-pushing the file.
- Rotating `POSTGRES_PASSWORD`: change the live database first (it keeps the password its volume was created
  with), then the secret, then deploy. Generate server-side into a 600 file, `ALTER USER …` over the container
  socket (no old password needed), verify TCP auth, pipe the file into `gh secret set` (values are never shown),
  wait ~2 min for secret propagation, dispatch the workflow, and only delete the file after `/api/ready` is ok.

## Verify

6. `curl -fsS https://<domain>/api/health` → status ok, postgres/redis/storage ok.
   Then the content checks: `GET /api/chibi/cast` lists the public characters (skill `chibi-gallery` if any are
   missing).
7. Open `https://<domain>/play/demo`: the pre-analysed demo song plays with the default look.
8. Upload a short royalty-free clip: analysis completes; director answers with the selected provider or falls back.
9. Quest Browser: Enter VR works on the public URL (valid Let's Encrypt certificate).

## Rollback

10. If any check fails: redeploy the previous commit (`DEPLOY_REF=<sha> make deploy`); migrations must be backward
    compatible for one version (never drop a column in the same release that stops using it).

Record the deployed commit, date and checks in `docs/handoff.md` (section 1).
