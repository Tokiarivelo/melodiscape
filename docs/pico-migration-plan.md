# Migration plan: from the AWS / Kiro hackathon to PICO Space Program "Build with AI"

**Date:** 2026-12-07 · **Status:** Phase P1 under way (spec `.kiro/specs/16-pico-port/`, ADR 007); human gates G1–G4 open · **Deadline:** 2027-02-01, 12:00 Pacific (to confirm)

Devpost: https://pico-space-program.devpost.com (the rules page refuses automated reads; § 2 comes from press coverage
and one entrant's README, **the official rules must be read by a human** before step 2 starts).

## 1. Gates (before any code)

| # | Gate | Why | Owner |
|---|---|---|---|
| G1 | **Eligibility** (registration form, 2026-12-07): a resident of a non-eligible country (Madagascar) registers with country "Other" and can join a team **if at least one team member resides in an eligible country** (US, Canada except Quebec, EU/EEA, UK, Switzerland, Türkiye; Devpost lists a few more European countries). Find that teammate and read in the rules who submits for the team and who receives prizes (reported: the representative must be eligible, prizes go to eligible members only) | Without an eligible teammate the entry is not valid | Human |
| G2 | Read the official rules (eligibility, IP, pre-existing work, other hackathons, AI use, WebView/web apps) and paste the relevant parts into `docs/open-questions.md` | Secondary sources only so far | Human |
| G3 | PICO developer account, PICO Developer Discord, December AI credits | Required to submit | Human |
| G4 | Disk space: the laptop is ~97 % full (`docs/optimization.md`). Android Studio, SDK 35, the PICO emulator image need roughly 15–25 GB | The emulator cannot be installed otherwise | Human |
| G5 | `npm i -g @picoxr/pico-cli` (1.0.0 installed 2026-12-07), `pico-cli setup --agent-tool claude-code --region row` done. **Blocked on Linux**: `primer-cli env setup` (PICO_HOME, PICO SDK, Android SDK) answers "Env setup is only supported on macOS and Windows", and `pico-cli emulator doctor` reports "Platform: unsupported". Needs a Windows or macOS machine (the emulator needs hardware virtualization: no VM). **2026-12-07: deferred to the end of the render work**: the Mac at hand has only 10 GB free. Cheapest route: build the APK on Linux (Gradle and the Android SDK run there) and rent a bare-metal Apple silicon Mac mini (Scaleway, about €0.22/h, 24 h minimum, about €5 a session) only for emulator sessions; shared Mac plans without admin rights (MacinCloud pay-as-you-go) cannot install the toolchain. **Decision: Windows on an external USB SSD** booted on the laptop; options compared in `docs/pico-machine-options.md`. **2026-12-08: the build half is done on Linux**: `pico-cli project create` (template 6.3, SDK 6.3.4 from public Maven) and `./gradlew assembleDebug` work; `apps/pico/` builds with `make pico-apk`. Only the emulator, install and screenshots still need the Windows SSD | Toolchain proof | Human (machine) + Agent |
| G6 | Spike (§ 4): WebGL2 performance and WebXR support of the PICO OS 6 WebView / browser in the emulator; the APK to test is `make pico-apk` (spec 16 task 1.3) | Decides the architecture | Agent on the human's Windows/Mac machine |

## 2. What the competition asks (as reported)

| Topic | Rule |
|---|---|
| Period | 2026-11-18 → 2027-02-01 noon Pacific; judging 02-01 → 02-15; winners ~02-25; finale in San Jose (up to 20 finalists) |
| Tracks | **A: native Android, Kotlin, PICO Spatial SDK** (1st $10k, 2nd $5k, 3rd–10th $1k) · **B: Unity / C#** (1st $5k, 2nd $2k, 3rd–10th $1k) |
| Bonus | Best Use of Frontier Models, Best Use of Agentic Workflow, Best Mobile App Port, Best XR App Port ($1.5k / $1k each); Most Viral on Social (4 × $500, public post tagging PICO + hashtag) |
| Ports | Existing apps may be ported from mobile or another XR platform, **if the port is built after 2026-11-18** |
| Deliverables | GitHub repo (private: add `picospaceprogram-judge` read-only), installable **APK** (GitHub Release, unchanged until results), testing instructions, YouTube video **< 3 min captured on PICO OS or the PICO emulator**, Devpost form (AI tools and models used, track, bonus categories) |
| Judging (25 % each) | Innovation and creativity (use of PICO spatial features: multi-window layouts, passthrough, hand and eye input, scene understanding) · spatial experience design · technical implementation · polish and presentation |
| Forbidden | Unreleased PICO tools or features |
| Not mentioned | WebXR, web apps, PWA: no track names them, so a plain web URL is **not** a valid entry |

## 3. Recommendation

**Enter track A (Kotlin + PICO Spatial SDK) as an XR and mobile port of Music World**, and also target the four bonus
categories. The fit is strong:

- *Best XR App Port / Mobile App Port*: Music World already runs on the web, phones and Quest (WebXR).
- *Frontier Models / Agentic Workflow*: the AI World Director (LLM output as validated data) and the documented multi-agent
  workflow (`.kiro/` steering, skills, custom agents, handoff) are real and were already demonstrated.
- *Spatial design*: a **diorama on the table in passthrough** with a **multi-window layout** around it (library, transport,
  lyrics, world editor) is exactly what the judges list.

Unity (track B) would mean rewriting the engine in C#: lower prizes, more work, nothing reused. Rejected.

## 4. Target architecture (decided by spike G6)

`engine/` stays pure TypeScript and is reused as is. New app: `apps/pico/` (Kotlin, Android Studio, PICO Spatial SDK).

| Part | Option 1 (preferred if the spike passes) | Option 2 (fallback) |
|---|---|---|
| Panels (library, player, lyrics, editor) | Native spatial windows hosting WebViews of the existing Next.js routes (phone layout already done) | Same |
| 3D world | WebView panel / volume running the current Three.js renderer outside XR (`low` tier), driven by the audio clock in the WebView | Native renderer from the PICO Spatial SDK fed by a **baked world** (GLB per song + a compact timeline of reveals exported by the engine at build time); playback reads the audio clock natively |
| Spatial input | Hand / eye input mapped to the existing navigation commands (`NavigationCommands`) through a JS bridge | Native input on the native scene |
| Passthrough | Transparent background behind the diorama | Native passthrough |
| Backend | Public API on OVH (`deploy-ovh`), demo songs bundled in the APK so judges can test offline | Same |

Spike G6 checks: WebGL2 in the WebView, fps of the default and Living City worlds at `low`, audio clock (`AudioContext`)
in the WebView, JS bridge latency, transparent WebView over passthrough, WebXR in the PICO browser (only for the web
version, not the entry).

## 5. What to migrate and change

### Repository and docs

| Item | Change |
|---|---|
| `docs/hackathon-submission.md`, `docs/submission.md`, `docs/judges-checklist.md` | Move to `docs/submissions/aws-kiro/` (history, untouched) |
| New `docs/pico-submission.md` | Every Devpost field of the new form (pitch, story, built with, AI tools and models, track, bonus, testing instructions, video text) |
| `README.md` | New hero: PICO entry, APK install (`pico-cli app install`), emulator steps; web and Quest as "also runs on" |
| `PROJECT.md` (French) | Vision and platforms: PICO OS 6 first, web and Quest kept |
| `.kiro/steering/product.md` | MVP scope: APK on PICO OS 6, diorama in passthrough, spatial windows |
| `.kiro/steering/tech.md` | Stack (Kotlin, PICO Spatial SDK, pico-cli, emulator), PICO perf budget (§ 6), proprietary SDK never committed (fetched by script, like the entrant's SpatialAdapter patch) |
| `.kiro/steering/structure.md` | `apps/pico/` layout, naming, build outputs git-ignored |
| New steering `pico-android.md` (fileMatch `apps/pico/**`) | Kotlin rules, SDK usage, bridge contract, tests |
| Skills | New `pico-verify` (emulator install, launch, screenshots, fps); `xr-verify` stays for web/Quest; `video-scriptwriter` and `motion-design` reused for the new video |
| `docs/roadmap.md` | New phases P1–P6 below; AWS phases marked done |
| `docs/video-scenario.md` | New < 3 min scenario captured in the emulator; the AWS video stays as history |
| `KIRO_USAGE.md` | Keep (agentic workflow evidence for the bonus), add the Claude Code side |
| ADR `docs/decisions/006-pico-port.md` | Track A, architecture option, what is reused |
| `docs/open-questions.md` | G1–G2 answers, rules not covered by press |

### Code

| Area | Change |
|---|---|
| `apps/pico/` (new) | Android project, spatial windows, WebView hosts, JS bridge, bundled demo assets, APK signing (release key outside git) |
| Web app | A `pico` embed mode (no app shell, transparent background, bridge events), feature-detected, no PICO code in `engine/` |
| `xr/world-host.ts` | Dev IWER fakes a Quest user agent: keep it dev-only; add a PICO profile only if the browser path is used |
| LLM providers | No change needed for eligibility; document the frontier models used (Bedrock / Muse / Claude) for the bonus. Bedrock keys stay server-side |
| CI | Build the APK in GitHub Actions and attach it to a Release (unchanged until results) |
| Licences | PICO SDK and SpatialAdapter are proprietary: fetched by script, never committed; `THIRD_PARTY` note |

### Disclosure

Music World predates 2026-11-18. The entry is the **port** (everything in `apps/pico/`, the embed mode, the spatial
design), built after that date; the git history proves it. Say so in the Devpost story, like the AWS disclosure did.

## 6. Optimization to do (re-ordered for the headset)

PICO 4 Ultra class hardware (XR2 Gen 2, as Quest 3) runs the WebView at headset resolution: today's numbers do not fit.

| # | Work | Target | Source |
|---|---|---|---|
| O1 | Restore and enforce a PICO budget (suspended Quest budget in `tech.md`) | ≥ 72 fps, < 100 draw calls, < 500 k triangles drawn in the default view | **Done at `low` (P2, 2026-12-08)**: `make pico-budget`; Living City 96 calls / 473 k (was 109 / 8.54 M). fps on device: P3 |
| O2 | Instance caps and LOD for town models, horizon impostors, merged static decor | 10× fewer triangles in Living City | **Done (P2)**: model LOD (QEM, 300 triangles), lighter horizon, mountains, lamps (18× fewer); spec 16 design.md § Headset tier cuts |
| O3 | Spec 15 phase 1 (done: tiers, fps probe, phone toolbar) is reused: the embed runs `low` unless the probe keeps `high` | DPR ≤ 1.25 in panels | `quality-tier.ts` |
| O4 | Spec 15 phase 2 kept but trimmed: tone mapping + one environment (cheap); **no shadow map** on the headset | Visible, lit world at no frame cost | spec 15 |
| O5 | Spec 15 phase 3 (post-process) only for the web desktop; skipped in the APK | — | spec 15 |
| O6 | Bundle: the IWSDK + three chunk is 1.5 MB gzip; bundle the web build in the APK (no network on first frame) | First world < 5 s in the emulator | `docs/optimization.md` |
| O7 | Memory: textures under 256 MB, dispose on panel close; one WebGL context | No WebView crash | spec 15 req. 9 |
| O8 | Disk: clear `.next`, old Docker images before installing the Android toolchain | G4 | `docs/optimization.md` |

## 7. Phases until 2027-02-01 (~8 weeks)

| Phase | Weeks | Content | Done when |
|---|---|---|---|
| P0 | 1 (Dec 7–13) | Gates G1–G6, finish spec 15 task 1.4, ADR | Spike verdict written, track confirmed |
| P1 | 2 | `apps/pico/` skeleton, spatial windows with WebViews, embed mode, bridge | APK installs and plays the demo song in the emulator |
| P2 | 3–4 | Optimization O1–O4, O6–O7 on the headset path | Budget met in the emulator for default and Living City |
| P3 | 5 | Spatial design: diorama in passthrough, hand / eye navigation, window layout | Walkthrough recorded |
| P4 | 6 | Director in the APK (frontier models), editor window, polish | Feature freeze (Jan 18) |
| P5 | 7 | CI APK release, docs, `pico-submission.md`, testing instructions, offline demo | Judges can install and test without help |
| P6 | 8 | Video (< 3 min, emulator), social post, submit by **Jan 30** (two days margin) | Submitted |

## 8. Risks

| Risk | Mitigation |
|---|---|
| G1 fails (country) | Stop; keep the web roadmap |
| The PICO toolchain and emulator do not run on Linux (confirmed G5) | Build and test on a Windows or macOS machine; keep the web, engine and docs work on Linux; an APK can still be built on Linux with Gradle once the SDK artefacts are known, but not tested without the emulator or a headset |
| WebView too slow or no WebGL2 | Option 2 (baked world, native renderer); start it as soon as the spike fails |
| Rules exclude WebView-based apps | Option 2 again; ask on the PICO Discord early |
| Unreleased PICO features used by mistake | Only SDK versions published on the PICO developer site; pin them |
| Two competitions at once (rules on other hackathons) | Check G2; the AWS entry is already submitted |
| Spec 15 phases 2–4 compete for time | Only O4 is kept before the deadline; the rest waits |

## 9. Renaming: Music World → Melodiscape

New repository: `github.com/Tokiarivelo/melodiscape` (the old `Tokiarivelo/-music-world` stays as an archive).
Inventory on 2026-12-07 (tracked text files, generated files excluded): "Music World" 112 hits in 83 files,
`music-world` 240 in 133, `music_world` 882 in 259, `MusicWorld` 80 in 22, `mw_` / `mw.` prefixes 92 in about 50.

Rule: **rename what people read, keep what data and running systems depend on.** A key or id renamed without a
migration loses users' choices, drafts or stored templates.

### Rename now (phase R02, one commit per row group)

| What | Where | Note |
|---|---|---|
| Product name in UI text | `apps/web/src/i18n/messages/{en,fr,mg}/*.json`, page `<title>`, `manifest`, metadata, Open Graph | "Melodiscape" in all three languages (a name, not translated) |
| Docs for people | `README.md`, `PROJECT.md` (French), `docs/*.md` (not `handoff-archive/`, not `submissions/aws-kiro/`), `KIRO_USAGE.md` | Old repo and AWS entry keep their name as history |
| Agent rules and skills | `.kiro/steering/*.md`, `.kiro/skills/*/SKILL.md`, `.kiro/agents/*`, `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` | Titles "Music World — …" → "Melodiscape — …" |
| Repository URLs | README badges, `docs/github-secrets-config.md`, `deploy-ovh` skill, the animated icon raw URL, CI workflows | `Tokiarivelo/-music-world` → `Tokiarivelo/melodiscape`; GitHub environments and secrets must be recreated on the new repo (human) |
| Package display names | `package.json` `name` (`@music-world/web` → `@melodiscape/web`, `@music-world/schemas` → `@melodiscape/schemas`), `pyproject.toml` project name | Imports of `@music-world/schemas` change with it (one commit, `make schemas`, tests) |
| Video and brand files | `video/out/music-world-demo.mp4` name in scripts, brand icon alt text | Old video stays on YouTube |
| Docker service and container names | `music-world-api`, `music-world-web`, compose project name | Only with a planned redeploy (`deploy-ovh`), see below |
| React component and class names | `MusicWorld*` (22 files) | Optional, cosmetic; only where touched anyway |

### Keep (renaming would break data or deployments)

| What | Why | If renamed one day |
|---|---|---|
| JSON schema ids `music-world.<kind>.v1` (template, shape, analysis, edits, session, project, job, store…) | Stored templates, analyses and API contracts carry them; the director and the store validate them | Accept both prefixes for one version, write the new one, migrate stored rows |
| Browser storage keys `music-world.*` (`renderQuality`, drafts, settings) and cookie `mw_theme`, `mw.*` keys | Users would lose their choices and editor drafts | Read old key, write new key, delete old (one-shot migration in the store) |
| Python package `apps/api/music_world` | 882 imports, Alembic migrations, job names in Redis | Not worth it before the deadline |
| S3 bucket `music-world`, key name `music-world-dev`, server path `/music-world` on OVH, cron file `infra/cron/music-world.cron` | Live data and the running server | New bucket + copy, or keep: invisible to users |
| Postgres database and role names | Live data | Keep |
| Docker Compose project name `music-world` (`infra/docker-compose.yml`) and cache ids `music-world-pnpm`, `music-world-next` | The project name prefixes the volumes (Postgres data, storage): renaming it starts on empty volumes | Keep |
| Local folder `~/Documents/Projects/music_world_project` | Agent memory and paths are keyed on it | Keep (or move and accept a fresh agent memory) |

### Progress (2026-12-07)

- Done: UI text en/fr/mg, page title, API title, featured author, director prompts, XR panel, steering, skills, agents,
  docs (PR #5); packages `melodiscape` (root), `@melodiscape/web`, `@melodiscape/schemas`, Python project `melodiscape`
  (import package still `music_world`), web Dockerfile filter, repository URLs in docs and the video credits (PR #13).
- Left: GitHub environment and secrets are done; Docker service names with a planned redeploy; domain question.

### Order

1. Push `main` to the new repository, make it the default remote, archive the old one (human, GitHub settings).
2. Recreate GitHub environments and secrets on `melodiscape` (`docs/github-secrets-config.md`), check CI is green.
3. "Rename now" rows above, docs and UI first, packages second; Docker names only with the next deploy.
4. `grep -ri "music world\|music-world"` on human-facing files is empty except the "Keep" list and history.
5. Domain name and public URL: decide in `docs/open-questions.md` (default: keep the current URL, add a Melodiscape
   domain later).
