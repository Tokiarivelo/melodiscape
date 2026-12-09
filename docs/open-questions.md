# Open questions (to evaluate at the end)

Questions the agent could not settle alone while it kept going through the improvement phases. Each has the default
the agent applied, so nothing is blocked. Newest at the bottom; strike a line once answered.

| # | Phase | Question | Default applied |
|---|---|---|---|
| ~~1~~ | I8 | Asset sourcing for realistic objects: CC0 packs (Kenney, Quaternius, Poly Pizza), author-made, or generated? | nothing sourced; only the motion functions are built **Owner 2026-12-09: closed** — CC0 packs with a named source plus authored Blender models. |
| ~~2~~ | I8 | Is "very realistic" on Quest 3 = PBR mid-poly models with baked light and blob shadows (not photorealism)? | assumed yes **Owner 2026-12-09: yes** (PBR mid-poly, baked light, blob shadows). |
| ~~12~~ | I8 | The seven object kinds are procedural low-poly shapes with baked colors, moving along seeded paths. Good enough, or wait for authored GLB models? | procedural kept, lighting and GLB left for later **Owner 2026-12-09: closed** — authored GLB models replaced the shapes where they exist. |
| ~~3~~ | I9 | Sampled instrument tone (needs a CC0 sample set) instead of the synthesized tone? | synthesized tone **Owner 2026-12-09: keep the synthesized tone.** |
| ~~4~~ | I9 | Should "Play my edits" honor mute / solo per line? | yes (proposed in the spec) **Owner 2026-12-09: yes** (built: `use-note-edits.ts`). |
| ~~5~~ | I10 | Upload duration guard: keep the 30 minute refusal, or remove it (the 25 MB limit already applies)? | 30 minute guard kept **Owner 2026-12-09: keep the 30-minute refusal.** |
| ~~6~~ | I10 | R2: create the bucket and the API token, then seed the three public songs with `--only`? | needs the human **Owner 2026-12-09: yes, at deploy time** (roadmap 8.1–8.3). |
| ~~7~~ | I10 | The Eric Clapton recording is all rights reserved: keep it in the local catalog only (`is_public=false`)? | local only, refused on remote stores **Owner 2026-12-09: yes, local only.** |
| ~~8~~ | I13 | Whisper model size: `base` (default), `tiny` (faster, worse) or `small` (slower, better)? Is the first model download (about 150 MB) acceptable on the deployed worker? | `base` **Owner 2026-12-09: `base`, weights baked into the API image** (`api.Dockerfile`, `HF_HOME=/opt/models/huggingface`). |
| ~~9~~ | I13 | Online lyrics lookup sends artist, title and duration to lrclib.net: add a line to the upload notice? | documented in `docs/improvements/i13-auto-lyrics.md` only **Owner 2026-12-09: yes** — sentence added to `upload.dataNote` (en, fr, mg). |
| ~~10~~ | I11 | Beyond 5 minutes the world plays generic notes (one per beat from the song's own pitch classes): is that the wanted look? | as described **Owner 2026-12-09: yes.** |
| ~~11~~ | I10 | Notes were filtered harder (overtones, one voice for vocals and bass, chroma check); on Machine 36 % of notes went with no gain in the in-key proxy. Listen and say which songs sound wrong. | filters kept **Owner 2026-12-09: filters kept**; the owner listens to Machine once. |
| ~~13~~ | I19 | `neon-nocturne` is `flat` to keep the reference image; should the default template also be `polished`? | flat (one word to change) **Owner 2026-12-09: keep `flat`.** |
| ~~14~~ | I19 | Quest 3 frame rate of lit PBR materials is unmeasured (IWER only): acceptable? | polished by default, `flat` as the fallback **Owner 2026-12-09: accepted for now**; measured in the first Quest or PICO session. |
| ~~15~~ | I21 | Models come from CC0 packs and look different from the procedural shapes; keep this style, or look for others? Anchor, coral, jellyfish, octopus, crab, clouds still have no model. | kept; remaining kinds procedural **Owner 2026-12-09: keep the style**; missing sea kinds modelled with `blender-3d-models` when the reef is next touched. |
| ~~16~~ | I44 | Request for downloaded house/texture/architecture packs: only CC0 assets are allowed (MIT repo) and none are downloaded without a source list. Procedural variants were added instead (9 building types, 18 facade colours). | procedural now; CC0 packs only with a named source **Owner 2026-12-09: closed** — CC0 with a named source only (`tech.md`). |
| ~~17~~ | I44 | The Blender-like object editor is a large feature: spec `12-object-editor` written, not started. Priority against the deploy and submission work (deadline 2026-12-04)? | after the human tasks of the roadmap **Owner 2026-12-09: closed** — spec 12 phases 1–9 shipped. |
| ~~18~~ | L13 | Spec 14 task 8.3 (crossing rule and lights on free roads): cars only circle the ring roads and the spokes carry no vehicle, so no two vehicle paths ever cross and a rule or a light would be decoration. Add cars on the spokes (out-and-back routes) so that a rule and honest lights have something to govern? | nothing added; no lights on free roads **Resolved in L15: done (spec 14 8.3, 8.4, 8.7).** |
| ~~19~~ | L13 | Task 8.4 (slightly curved streets on hamlet and island): every part of the grid code assumes axis-aligned streets (`streetGrid`, blocks, lots, `onStreet`, bridges, traffic, walk map). Worth a rewrite of that model, or keep the curved look to the free plans? | grid plans stay straight; free plans carry the curves **Resolved in L15: done (spec 14 8.3, 8.4, 8.7).** |
| ~~20~~ | L13 | Task 8.7 (houses that are not boxes): Blender models for the plan houses; each is a modelling session. Wanted before the 2026-12-04 deadline? | houses stay boxes with facade variety **Resolved in L15: done (spec 14 8.3, 8.4, 8.7).** |
| ~~21~~ | UI | Redesign cut line (`docs/ui-redesign.md` § 6): only tokens + themes + Kiro ghost + library home + light shell before the 2026-12-04 deadline, the rest after. The Kiro ghost is our own drawing, not Amazon's logo file. | **Owner 2026-12-04: approved.** |
| ~~22~~ | UI | The default world (`/play/demo`, no `?template`) renders as a green walled city in `template-thumbs.mjs` (2026-12-03), not as `neon-nocturne` (reference image `assets/reference-image-original.png`). So `public/templates/neon-nocturne.webp`, the demo cover in the library, cannot be fixed by regenerating it. Is the default look broken by the base-plan work, or is the demo choosing another template (AI choice, saved choice)? World-engine owner to check with the `world-template` skill. | **Resolved 2026-12-04:** the dome world and the photographic sky (on by default) applied to the plate template, and the town engine treated it as a literal city. Now `templateIsCity` is false for `neon-nocturne` (buildings back in its zones), `world-host` never takes the dome for it, `weather-view` keeps its gradient sky. City tests use `templates/default/test-city.ts`. |
| ~~23~~ | UI | First-load JS of `/` is 255 KB gzip (target 200, `docs/ui-redesign.md` U11). Left: React + Next (~70 KB), all three locales' catalogs (~54 KB; loading only the active one saves ~36 KB but touches every `useT`), zod schemas of the store row. Worth the i18n refactor, or relax the target to 260 KB? | **Owner 2026-12-04: leave it** (255 KB). |
| ~~24~~ | UI | View mode as a segmented control (U5): Explore and Walk are two toggles and the Walk button is also the pegman you drag onto the world. A segmented control would drop that gesture. Keep the toggles? | **Owner 2026-12-04: keep the toggles.** |
| ~~25~~ | M02 | Enable `BLENDER_ALLOW_SCRIPTS` in production? Blender Python scripts are user code; they run only in the bwrap jail, but a kernel escape would reach the host (ADR 005). | off (`false`) **Owner 2026-12-09: keep off in production**; revisit with a separate sandbox VM. |
| ~~26~~ | R12 | KTX2 textures (15-render-quality 4.1b): install an encoder (`toktx` from KTX-Software or `basisu`, Apache-2.0) on the build machine and serve the Basis transcoder, or keep JPG until textures grow? Today 20 × 512² JPG ≈ 28 MB GPU memory, under the 256 MB cap. | answered 2026-12-08: do it now — `basisu` v1.60 installed, KTX2 + JPG fallback shipped (R16, design § KTX2 surface textures) |
| 27 | P1 | PICO gate G1: is there a teammate resident in an eligible country (US, Canada except Quebec, EU/EEA, UK, Switzerland, Türkiye) who registers the team, and who submits and receives prizes? Without one the entry is not valid (`docs/pico-migration-plan.md` § 1) | port work continues (it also serves the web and Quest builds); nothing submitted **Owner 2026-12-09: human action** (see proposed answer). |
| 28 | P1 | PICO gate G2: do the official rules accept a native PICO app whose main window hosts the web app in a WebView (option 1), and pre-existing work ported after 2026-11-18? | assumed yes for a port (press coverage); option 2 (baked world, native renderer) if not; ask on the PICO Developer Discord **Owner 2026-12-09: human action** (see proposed answer). |
| ~~29~~ | P3 | Living City in VR at `low` while the town plays: 120 draw calls for both eyes after batching the models (was 170; IWER, no multiview). The rest is fixed scenery and VR chrome. Does the PICO WebView expose `OCULUS_multiview` (halves it), or do we cut scenery (staff glows, weather, environment) at `low`? (`16-pico-port/design.md` § Batched models at the low tier) | **Owner 2026-12-09: wait for the PICO emulator or headset (task 3.1); no scenery cut before.** |
| 30 | F2 | Owner asked (2026-12-09) for a famous Avengers character as a miniature 3D figurine. Marvel characters are third-party trademarks and copyrighted designs: shipping one in an MIT repo, a public demo or a hackathon entry risks a takedown and disqualification. Use an original armoured hero in the same chibi figurine style instead, or keep a fan figurine local only (never committed, never deployed)? | original characters only (spec 18 requirement 4.1); an original armoured hero figurine is planned for phase 2 |
| 31 | F5 | The forge director is a deterministic mood mock (`forge/domain/plan.py`, no spend). Put Muse / Bedrock behind the same `music-world.forge-plan.v1` contract (prompt, cache, spend cap, mock fallback), or keep the mock? | mock only; the contract is ready for a model |

## Proposed answers (agent, 2026-12-09)

**Applied 2026-12-09:** the owner accepted every proposal. Rows 8 and 9 were changed in the code; 27 and 28 stay open as
human actions. Kept below as the record of the reasons.

| # | Proposed answer | Why |
|---|---|---|
| 1 | **Close: both** — CC0 packs with a named source (`public/models`, 131 GLB) plus authored Blender models (skill `blender-3d-models`) | Both paths shipped after the question (I19–I21, spec 13); *no change* |
| 2 | **Yes** — PBR mid-poly, baked light, blob shadows | It is what shipped (I8c, I19) and what the Quest budget allows; *no change* |
| 3 | **Keep the synthesized tone** | A CC0 sample set adds MBs to every load and a licence to track; the tone is only an editing aid; *no change* |
| 4 | **Yes** (already built: `use-note-edits.ts` honours mute and solo) | *no change* |
| 5 | **Keep the 30-minute refusal** | 25 MB can still hold hours of low-bitrate MP3; decoding those costs worker time for 5 analysed minutes; *no change* |
| 6 | **Yes, when deploying** (human: bucket + token, then `--only`) | Needs the account; part of roadmap 8.1–8.3 |
| 7 | **Yes, local only** | All rights reserved: never on a public store; *no change* |
| 8 | **`base`, download at image build** | `tiny` misses too many words, `small` is ~2× slower on CPU; baking the ~150 MB download into the worker image (like the Demucs weights layer) removes the first-run wait; *change: Dockerfile layer* |
| 9 | **Yes, add one sentence to the upload notice** (en, fr, mg) | Artist, title and duration leave the server; the upload already discloses the Muse call in the same place; *change: `upload.dataNote`* |
| 10 | **Yes** | Keeps long songs alive without analysing them; the upload intro already says so; *no change* |
| 11 | **Keep the filters; owner listens to Machine once** | Only a human ear can judge; no regression in the in-key proxy; *no change* |
| 12 | **Close: authored GLB models replaced the shapes where they exist** | Shipped in I19–I21 and spec 13; *no change* |
| 13 | **Keep `flat`** | The default must match the reference image (`product.md`); `polished` stays one word away for other templates; *no change* |
| 14 | **Accept for now; measure on the first Quest or PICO session** | `flat` is the fallback and tier `low` exists; nothing to decide without a headset |
| 15 | **Keep the style; model the missing sea kinds with `blender-3d-models` when the reef is next touched** | One look per world; the skill exists now |
| 16 | **Close: CC0 with a named source only** (rule already in `tech.md`) | *no change* |
| 17 | **Close: done** (spec 12 phases 1–9 shipped) | *no change* |
| 25 | **Keep off in production** | User code + a shared host: one kernel escape reaches everything; `.blend` import works without scripts; revisit with a separate sandbox VM |
| 27 | **Human only** — name the eligible teammate, or stop the PICO entry | Without one the entry is invalid; the port still helps the web and Quest builds |
| 28 | **Ask on the PICO Developer Discord before P4** (one message, link the plan § 1) | The rule text is ambiguous; asking costs nothing; option 2 is weeks of work |
