---
inclusion: always
---

# Melodiscape — Agent rules (single source of truth)

Every agent (Kiro, Claude Code, Codex, Cursor, Gemini…) follows this file. `CLAUDE.md` and `AGENTS.md` only point
here. Never copy these rules elsewhere: edit `.kiro/` instead.

## Rule files

| File | Inclusion | Governs |
|---|---|---|
| `product.md` | always | Vision, default look, MVP scope, product rules |
| `tech.md` | always | Stack, non-negotiable engineering rules, LLM providers, perf budget |
| `env.md` | fileMatch `settings.py`, `.env.example`, `infra/**` | Core and accounts environment variables, which `.env.example` file gets what |
| `structure.md` | always | Monorepo layout, naming, schema pipeline |
| `coding-standards.md` | always | TypeScript and Python standards, errors, logging, security |
| `handoff.md` | always | Session start/end, handoff between agents, task ownership |
| `documentation.md` | always | Which doc to update for which change |
| `architecture.md` | fileMatch `apps/api/**` | Backend Clean Architecture, ports and adapters, jobs |
| `api-specs.md` | fileMatch `apps/api/music_world/*/interfaces/**` | FastAPI routes, errors, auth, uploads |
| `frontend.md` | fileMatch `apps/web/src/**` | Feature-first web structure, thin pages, state, UI |
| `xr-iwsdk.md` | fileMatch `apps/web/src/xr/**` | IWSDK / WebXR / Quest |
| `pico-android.md` | fileMatch `apps/pico/**` | PICO app: Kotlin, PICO Spatial SDK, WebView host, build on Linux |
| `ai-models.md` | fileMatch `apps/api/music_world/director/**` | Muse / Bedrock / mock director |
| `testing.md` | fileMatch tests | Unit, property-based and end-to-end tests |
| `infrastructure.md` | fileMatch `infra/**` | Docker Compose, Caddy, OVHcloud deployment |

Agents that do not load steering automatically must read the always-included files above, then the file-match file
for the area they touch.

## Skills (`.kiro/skills/`, also visible to Claude Code through `.claude/skills`)

**Skills are invoked automatically, by every agent, without the user asking.** Before the first edit of a task, match the
task to the table below; if a skill matches, load it (Claude Code: the Skill tool; Kiro: skill; any other agent: read
`.kiro/skills/<name>/SKILL.md`) and follow it. Several skills can apply: load each. A skill that does not apply costs
nothing; a missing one costs a rework. Do not wait for `/<name>`; the slash form is only a shortcut for the user.

| Skill | Use when |
|---|---|
| `start` | Beginning of every session, after a context reset, "what's next?" |
| `handoff` | End of session, context at ~70–80 %, change of agent |
| `design-system` | Before building or restyling any web UI: tokens, layout, component recipes, a11y, i18n, **responsive mobile (mandatory)** |
| `new-web-feature` | Adding a feature under `apps/web/src/features/` |
| `new-api-module` | Adding a backend bounded context or use case |
| `analysis-stage` | Adding or changing a music analysis stage |
| `llm-provider` | Adding or changing an LLM provider, prompts or the fallback chain |
| `shape-kind` | Adding a 3D shape kind or a ShapeRecipe op end to end |
| `forge-figurine` | Building or fixing a collectible forge figurine (spec 18): proportion data, faces, hair rooted on the skull, nothing floating (`make forge-check`), swaying cloth, spray-can paint, encore dance and powers |
| `chibi-reference-rebuild` | Rebuilding a private or original chibi collectible from mismatched front/rear references: rights/storage gate, normalized measurements, silhouette-first hood/cape/mask workflow, multi-view iteration and local-only verification |
| `realistic-objects` | **Making or remaking any 3D object of a world** (vehicle, building, plant, animal, furniture, advert): realism kits in headless Blender at true size, matters, rooms behind panes, levels of detail, tools to build, look, pack and wire, faults and cures, memory card of each family (read the closest first, write yours after) |
| `city-plan` | **Planning a town**: quarters, uneven streets, public buildings, no twin next to its twin, many types of buildings; adding a building, a shop or a kind of house; whenever a town looks repeated, empty or false (`engine/city-plan.ts`, `scripts/city/plan.sh`) |
| `world-landscape` | **Sky, sun, sunset, clouds, sea, lake, river, beach, mountains, hills, forests, fields, ramparts**, or any world that must look like a film: one air for everything (`lighting/air.ts`), baked clouds, range, water, look at the three hours |
| `pro-render` | **Any picture shown to someone**: light, film curve, true numbers of matters, table "what I see / why / cure", settings of the app, Blender and films, last checks |
| `blender-3d-models` | Modelling, previewing, budgeting and wiring an authored 3D model (animal, plant, prop, building) with headless Blender; the shared philosophy (real photos, shader detail sharp at every distance, Walk view shots fixed from what is seen); motion and natural colours |
| `world-base` | **Before any template work** (create, restyle, fix a world): the one base every template stands on — land, sea, air, sky, space; wide world, spots, one scale, one timing; fixes slabs, scattered objects, wrong sizes |
| `world-template` | Creating or checking a world template (incl. default look fidelity) |
| `motion-design` | Editing or rendering the demo video, designing any animation, transition, easing or duration (video, web UI, 3D world) |
| `video-scriptwriter` | Writing or auditing `docs/video-scenario.md`, a voice-over, a storyboard, the Devpost video or its description |
| `xr-verify` | Verifying any XR change in IWER and on a Quest, perf budget |
| `deploy-ovh` | Deploying to the OVHcloud instance |
| `review-change` | Reviewing a change before commit or PR |
| `chibi-figure` | Generating a chibi figure / figurine / printable mini from reference images (Blender). Six gates in order: usable sheet, **drawings reconciled before any 3D** (`morpho.panels`), shape in clay, pose fitted, every angle on one board, close-ups and files. Sheet prompts in `PROMPTS.md`, **a striking likeness of a person in `RESEMBLANCE.md`**, causes of a poor result in `DIAGNOSIS.md`, history in `LOG.md` (append after each one), older paths in `LEGACY.md` |
| `chibi-gallery` | Publishing and serving the moderators' gallery and the public song cast: source vs served folders, sync after pull, cast key and rights, verification. Use when chibis are missing in prod or locally, after a gallery pull, or before adding a generation |
| `chibi-animate` | Making a finished chibi move: shared skeleton, skin rules per part, stage entrance, combo, two powers, ultimate, hit, victory, effects with light, lightning, stone, illusions, lids and mouth, checks, buttons on `/chibi` |
| `chibi-cinema` | The cinema mode and films of a chibi: studio light, dark hollows, glow, matters, the full model's fine detail (`motion.detail`), a camera that films each move like a fighting game or an anime (shots, hit stop, ink frames, speed lines, slow motion, on twos, bars), storyboards and mp4 with free tools (`look/film.cjs`). Whenever a render looks flat or a shot, an impact or a video is asked for |
| `chibi-decor` | The place around a chibi: one stage set for each character, drawn after free photographs, modelled and lit in headless Blender, shown on `/chibi`, in the arena and in films. Whenever a figure stands in a void, or a background, a scenery or an environment is asked for; every new character gets one |
| `making-stage` | **A song that makes one thing in place of a city**: a chibi sculpted, painted, then fighting on the beats, or an object put together piece by piece on a great clock's movement, with a camera that turns; the choice City / Chibi / Object of the player (`features/making`), machines of separate pieces (`making_kit.py`), the page "L'atelier" |
| `chibi-skull` | Chibi head part: bare skull (cranium imagined under the hair, face, jaw, neck) on the grid sheet, lower face outline to a round chin, face panel's rows; helmet heads, ledges at the brow, jowl corners, bosses across the face (face width) |
| `chibi-hair` | Chibi head part: hair as its own shell on the skull (hairline all around, thickness by azimuth, thinning edge) |
| `chibi-hairline` | Chibi head part: where the hair ends all around (face panel column by column, profile hair mask), temples narrowed in front of the side hair, colour by class, bare-scalp check; skin in the hair, flaps at the temples |
| `chibi-ears` | Chibi head part: ears from the profile outline, standing off the head to the face panel's width |
| `chibi-eyes` | Chibi head part: eyes measured on the face panel, socket and eyeball relief |
| `chibi-mouth` | Chibi head part: lip line on both panels, lips as their own volume over the skin chord, lip outline from colour, vermilion roll, mouth-line groove and corner pits on a refined mesh |
| `chibi-torso` | Chibi body part: trunk from the full-figure panel (width per row, depth from the profile's chest, sloped shoulders) |
| `chibi-arm` | Chibi body part: arms as round-cone chains from inside the shoulder to the wrist |
| `chibi-hand` | Chibi body part: palm and five chunky fingers from the hand's blob |
| `chibi-fingers` | Chibi body part: three-phalanx fingers with a curl (open, relaxed, fist, pointing) |
| `chibi-leg` | Chibi body part: legs from the crotch to the ankle, the trousers' shape |
| `chibi-foot` | Chibi body part: shoes (upper, sole rim, toe forward) standing in the plinth |
| `chibi-clothes` | Chibi body part: garments as separate shells (vest, sleeves, trousers) |
| `chibi-garment-patterns` | Chibi garments cut from flat sewing patterns and folded on the body: shirt collar (stand, fall), shirt front, pullover V neck and ribs; download photos and patterns when the reference is unclear |

**Chibi rule (owner, 2026-12-24)**: no 3D before the sheet's panels have been compared with each other and redrawn on common rows, and before the
true angle of each is known: a tilted profile or three-quarter is detected (`morpho.tilt`, run on
every face of the sheet) and redrawn at the right angle first (`morpho.rectify`), and the model is compared with those straight views too; no
"done" before the model has been measured and looked at from every angle the sheet shows. **Every generation goes through TripoSR,
without exception (owner, 2026-12-25)**: it runs on the drawings before any modelling, its mesh guides the shape and depth, and the model is
compared with it at every angle before delivery (`chibi-figure` § 2, gate 0). **For every generation too (owner, 2026-12-25)**: the angle of
every view is detected; every view the sheet lacks is imagined as an image before the 3D; where the person looks, how, and how they stand (head turn,
tilt and lean, gaze of each eye, shoulders, hips, arms, feet) are read first, and the figure is set to that pose, or the image is drawn again straight.
All of it is written in `references/<gen>/brief.json`, and `morpho.brief` must pass before any modelling. **Resemblance (owner, 2026-12-30)**: when the picture
shows a person, the chibi must strike as that person and be as beautiful: read `chibi-figure/RESEMBLANCE.md`, write the five to seven signs that make them, measure the face on the picture at the picture's own angle and keep its shares
(only the eyes and the head grow), never keep the image model's face, and look at the model beside the photograph at the photograph's own camera (`morpho.photoangle`) at every round, not only at the end. The photograph never enters git. **Memory of the generations (owner, 2026-12-25)**: before any chibi work
read `chibi-figure/memory/README.md`, `RECIPE.md` (every step and command, from the picture to the arena; follow it) and `INDEX.md`, then the closest cards; after it, write or correct the generation's card and run `python3 ai/memory.py check` (a test fails without it). The part skills (`chibi-*`) say what a good
part is; the order of work is only in `chibi-figure` § 2.

## Custom agents (`.kiro/agents/`)

`audio-analyst` (Python analysis), `world-builder` (engine + XR), `ai-director` (LLM providers and prompts),
`reviewer` (read-only review). Delegate a task to the agent that owns its area; record ownership in `docs/handoff.md`.

## Workflow (every task)

Master plan and priorities (P0/P1/P2, cut line, token rules): `docs/roadmap.md` — read only the current phase.

1. **Start**: run the `start` skill (read `docs/handoff.md`, `git status --short`, take the first next action).
2. **One spec task at a time**: tasks come from `.kiro/specs/<spec>/tasks.md`. Read only the requirement and design
   sections the task cites.
3. **Implement** following the rule files of the touched area.
4. **Test** the touched area (see `testing.md`); all tests must pass before the task is ticked.
5. **Document** in the same change (see `documentation.md`).
6. **Tick** the task in `tasks.md`, then commit it right away without asking: one commit per task
   (`<spec>: <task number> <summary>`) on the phase branch (`phase-<id>-<slug>`, from the latest `main`; never commit on
   `main`). Commit everything that belongs to the change, always. If GPG signing fails, use
   `git -c commit.gpgsign=false commit`.
   When the last task of the phase is committed and tests pass, push the branch, open a PR to `main` and merge it (merge commit) without asking, then start the next phase
   (push command in `docs/handoff.md` § 1). A question that needs a human goes into `docs/open-questions.md` with the
   default applied, to be evaluated at the end; do not stop for it. If a commit is refused for signing, use the unsigned form above.
7. **Handoff**: run the `handoff` skill before stopping or switching agent.

## Absolute rules (summary — details in `tech.md`)

- Algorithms detect notes; LLMs only interpret. LLM output and templates are **data**, validated, never executed.
- No LLM call in the playback loop. The audio clock is the only time source. `worldStateAt(plan, t)` is pure.
- Secrets stay server-side. Never commit `.env`. Never log full lyrics.
- No GPL/AGPL dependency (repo is MIT). `.kiro/` is never git-ignored.
- All repository text (code, comments, docs for judges, commit messages) is in **English**. `PROJECT.md` stays French.
- Commits, PRs, issues and review comments never mention Claude, Claude Code or any AI agent: no
  `Co-Authored-By` trailer, no "Generated with" line, no agent attribution of any kind.
- Token budget (`docs/token-budget.md`): search then read a range, run only the touched tests, never open generated files,
  lockfiles or `docs/handoff-archive/`, edit instead of rewriting a file, `/clear` between tasks.
- **Never read** (every agent): `node_modules`, `.venv`, `.next`, `.data`, `docs/handoff-archive/`, lockfiles
  (`pnpm-lock.yaml`, `uv.lock`), generated files (`packages/schemas/*.schema.json`, `templates/generated/`,
  `bravura-outlines.ts`, baked forge fields `apps/web/public/forge/`), the demo analysis JSON files, audio/font binaries, `.env` files. Read the source instead
  (pydantic models, scripts). Enforced by `.claude/settings.json` (Claude Code) and `.cursorignore`, `.geminiignore`,
  `.codeiumignore`, `.aiderignore`; Codex, Kiro and others follow this rule. Keep all of them identical.
- Read large files by search + range, never whole. Do not open `docs/handoff-archive/` unless a task needs history.
