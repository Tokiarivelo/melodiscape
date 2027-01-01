---
name: design-system
description: The Melodiscape UI design system v2 (player-first, DaVinci Resolve and YouTube Music inspired) — app shell, transport dock, docked panels, three themes (neon, kiro with animated ghost, studio), tokens, primitives, states, motion, a11y and i18n rules — so every agent builds screens that look like one product. Use before creating or restyling any page or component in apps/web (library, player, store, editor, moderation, upload, auth), and when reviewing UI. Invoke automatically when this applies, without being asked, whatever the agent.
---

# Design system v2

> **Status:** v2 is the **target** (plan and checklist: `docs/ui-redesign.md`, decision: `docs/decisions/004-player-first-ui.md`).
> **Shipped (U1–U7, U9–U11):** tokens and three themes (`globals.css`), `features/theme` (cookie `mw_theme`, reduce effects),
> primitives in `components/ui/` (`Button`, `IconButton`, `Segmented`, `Badge`, `Skeleton`, `Icon` (lucide-react), `Ghost`,
> `Tabs`, `Panel`, `Slider`, `Drawer`, `Kbd`, `Popover`), the shell, library, persistent player, store browser, account menu.
> Use them as the model for the next ones: one file, token classes only, a test next to it. Proof scripts:
> `apps/web/scripts/{ui-check,a11y-check,keyboard-check,first-load-js}.mjs`.
> Until a phase of the plan ships, the code still follows **v1** (kept at the end of this file as "Shipped v1").
> New or restyled screens follow v2. When a phase ships, delete the matching v1 lines in the same commit.
> Rules: `frontend.md` (UI, a11y, i18n), `product.md` (default look of the 3D world, which is **not** styled here).

## Product idea

Melodiscape is a **music player whose artwork is a living 3D world**. So: the library is calm (YouTube Music), the tools are
dense and docked (DaVinci Resolve), the player is always there (persistent transport), and the world is the star.

## Principles

1. **Player first.** One persistent transport dock; music never stops when the user navigates.
2. **Art first.** The world (or its thumbnail) is the cover everywhere: rows, cards, dock, lock screen.
3. **Panels, not popovers.** Settings and tools live in docked, resizable panels; floating glass is only for transient
   things (menus, tooltips, toasts, cinema-mode controls over the 3D world).
4. **Dense where you edit, calm where you listen.** Library and player: 14–16 px, generous space. Editor and studio:
   12 px, tight, icon + label toolbars.
5. **One accent per theme**, used for the single primary action of a view and for the active item.
6. **Tokens only.** No hex, no `white/NN` in components: use semantic tokens (they change with the theme).
7. **Keyboard and screen reader first-class** (shortcuts map below). Visible focus in every theme.
8. **Motion explains, never decorates**, and respects `prefers-reduced-motion` and the "reduce effects" switch.
9. Dark only. **Responsive mobile is mandatory** for every screen, component and overlay (section "Responsive mobile" below): mobile first (`sm: md: lg:`), checked at 375, 768, 1280 px, no horizontal scroll, and the 3D world is never hidden by controls.
10. Text only through i18n (`useT`), en + fr + mg. Components from `components/ui/` before anything new.

## Responsive mobile (mandatory, every agent, every UI change)

Phones are a primary target, not an afterthought. Write the phone layout first, then add `sm:` / `md:` / `lg:`.

1. **The 3D world is the star: controls never cover it.** On a phone (390×844) the world must stay visible and readable
   with every overlay present. Budget: top overlays ≤ 2 rows (≈ 110 px), the transport dock ≤ 140 px, everything else
   collapses behind a button (`Plus`, a sheet, a drawer). Never stack three bars over the canvas.
2. **Never hard-code the dock height.** `DockFrame` publishes it as `--mw-dock-h` on `<html>`; overlays above the dock use
   `bottom-[calc(var(--mw-dock-h,5rem)+0.5rem)]`. Fixed `bottom-48`-style offsets are forbidden (they break when the dock wraps).
3. **Side panels become bottom sheets on phones** (`max-lg:inset-x-2 max-lg:bottom-2 max-lg:top-auto max-lg:h-[58%]`), and
   the stage above them shrinks (`max-lg:bottom-[calc(58%+0.5rem)]`) so the world stays in view. Never a panel covering > 60 % of the height.
4. **Dock on phones**: row 1 = cover + title + actions, row 2 = prev / play / next + timeline + time. Desktop-only
   controls (shuffle, repeat, volume, keyboard hints) are hidden below `sm` / `lg`.
5. **Touch**: targets ≥ 40–44 px, no hover-only affordance, `env(safe-area-inset-*)` on edge-anchored UI, `100dvh` not `100vh`.
6. **Text and rows**: titles `truncate` (with `title`), long credits on one truncated line, no horizontal scroll at 375 px
   (`scrollWidth === innerWidth`), forms in one column, grids `grid-cols-1 sm:grid-cols-2 lg:grid-cols-3`.
7. **One component instance per control.** Switch layouts with CSS classes, or with `useMediaQuery` (`lib/use-media-query.ts`,
   renders one instance) when a block moves in the DOM; never duplicate a block hidden with `hidden`.
8. **Prove it**: screenshot the touched screen at 390×844 (touch, `isMobile`) with the world loaded, look at the image, and
   fix what covers the world or overflows. `apps/web/scripts/ui-check.mjs` (375 / 768 / 1280) plus a phone-height shot for `/play/*`.

## Themes

`<html data-theme="neon|kiro|studio">`, saved in `localStorage` and a cookie (set before hydration, no flash).
Values live in `app/globals.css`; this table is the contract.

| Token | `neon` (default) | `kiro` | `studio` |
|---|---|---|---|
| `--mw-bg` page / viewer surround | `#07051a` | `#19161d` | `#17181a` |
| `--mw-surface` panels | `#0f0c26` | `#211d25` | `#28282e` |
| `--mw-surface-2` hover, raised | `#17133a` | `#28242e` | `#323239` |
| `--mw-border` | `#2a2552` | `#352f3d` | `#1d1d21` |
| `--mw-border-strong` | `#433b80` | `#4a464f` | `#45454d` |
| `--mw-text` | `#e8ecff` | `#f2f1f4` | `#e6e6ea` |
| `--mw-text-muted` | `#a7acd6` | `#a39fab` | `#a0a0a8` |
| `--mw-primary` (main action fill, active) | `#b04cff` | `#8e48ff` | `#c0392b` |
| `--mw-primary-text` (accent as text on a dark surface) | `#c98bff` | `#b58aff` | `#ff7a6b` |
| `--mw-primary-hover` | `#c274ff` | `#9f63ff` | `#d24a3c` |
| `--mw-on-primary` | `#0a0620` | `#ffffff` | `#ffffff` |
| `--mw-accent` (highlights, errors-adjacent) | `#ff4fd8` | `#b58aff` | `#f0a030` |
| `--mw-secondary` (info, tags) | `#22d3ee` | `#6f9ae0` | `#5aa0e0` |
| `--mw-danger` | `#ff5c7a` | `#f94359` | `#ff5a4d` |
| `--mw-focus` | `#ff4fd8` | `#9e61ff` | `#5aa0e0` |
| `--mw-ghost` (ghost body) | `#22d3ee` | `#ffffff` | `#e6e6ea` |

`kiro` values come from kiro.dev's published CSS; `studio` greys are sampled from a DaVinci Resolve 17 screenshot. Both are
approximations to retune by eye (studio primary darkened from `#e64b3d` so white text on it reaches 5.4:1). The accent as **text** always uses `--mw-primary-text` (a fill colour cannot be both dark enough for white text and light enough for text on the background). `node apps/web/scripts/a11y-check.mjs` (axe) checks every workspace in every theme. Contrast: text on `--mw-bg` / `--mw-surface` ≥ 4.5:1, controls ≥ 3:1 in all three themes.
Never hard-code a colour; a new role means a new token in all three themes **and** in this table.
Back-compat: `--mw-bg`, `--mw-primary`, `--mw-accent`, `--mw-secondary` keep their names (v1 code keeps working).

Other tokens: radii `--mw-r-sm 6px`, `--mw-r-md 10px`, `--mw-r-lg 16px`, `full`; spacing on a 4 px grid; elevation
`--mw-shadow-1/2`; motion `--mw-dur-fast 120ms`, `--mw-dur 200ms`, `--mw-dur-slow 400ms`, `--mw-ease cubic-bezier(.2,.8,.2,1)`;
z-index scale `dock 20 · drawer 30 · menu 40 · dialog 50 · toast 60`.

## Typography

System UI font stack (no web font). Sizes: page title 24/28 semibold, section 18/24 semibold, body 14/20 (library, player)
or 12/16 (editor, studio), meta 12/16 muted. Timecodes and BPM: `font-mono tabular-nums`. Titles truncate with `truncate`
and a `title` attribute; never wrap in rows.

## Layout: the app shell

`AppShell` (feature `shell`, mounted in `app/layout.tsx`); pages stay thin and only fill the **content** slot.

| Area | Content | Size |
|---|---|---|
| Top bar | rail toggle (hamburger, persisted `mw.shell.rail`), logo, search, "Add song" (primary), language (always visible), account (theme, reduce effects) | 56 px |
| Left rail | Library, Store, Create, Duel (+ Studio and Chibi for moderators), icon + label | 232 px; icons only at < 1280 px; hidden < 768 px |
| Content | the page (grid, list, 3D stage) | flexible |
| Right dock | tabs Up next / Lyrics / World / Analysis (player) or inspector (store, create) | 340 px, resizable 280–480, collapsible, size persisted |
| Transport dock | persistent player | 88 px (64 px mini on phones) |
| Phones (< 768 px) | bottom tab bar (56 px) above the mini player; dock content opens as a sheet | |

**Embed mode** (`?embed=pico`, `features/embed`, kept for the tab in `sessionStorage`; `?embed=none` leaves it): inside the
PICO app's window `<html data-embed="pico">` makes the page background transparent (the window material shows where the
world is not drawn) and the top bar drops the app name and its frame line (`data-shell-brand-name`, `data-shell-bar`),
which the window caption already shows. A new shell element that duplicates the PICO caption gets the same treatment in
`globals.css`; nothing else changes, so every layout rule above still holds in the window (1280×800 dp by default).

Workspace tabs (Library · Player · Store · Create · Studio) follow DaVinci Resolve's page bar: icon over a 12 px label, the
active one gets `--mw-primary` underline and text. The 3D canvas is one element, **reparented** between the Player stage
and the mini preview in the dock (a single WebGL context); overlays use `env(safe-area-inset-*)`.

## Components (all in `components/ui/`, one recipe each)

| Component | Recipe |
|---|---|
| `Button` primary | `h-10 rounded-full bg-[var(--mw-primary)] px-5 font-medium text-[var(--mw-on-primary)] hover:bg-[var(--mw-primary-hover)]`; **one per view** |
| `Button` secondary | `h-10 rounded-full border border-[var(--mw-border-strong)] px-4 hover:bg-[var(--mw-surface-2)]` |
| `Button` ghost / compact | no border, `h-8 px-3 text-sm`; destructive actions are secondary, never primary |
| `IconButton` | 40×40 (32×32 in dense panels), round, `aria-label` required, `Tooltip` with the shortcut |
| Transport play | 48 px round, `--mw-primary` fill (the only filled button in the dock) |
| `Slider` | 4 px track `--mw-border-strong`, fill `--mw-primary`, 12 px thumb visible on hover/focus, 24 px hit area; used for seek, volume, panel resize |
| `Tabs` | underline style, `role=tablist`, arrow keys, active `--mw-text` + 2 px `--mw-primary` bar |
| `Panel` / `PanelHeader` | `bg-[var(--mw-surface)] border border-[var(--mw-border)] rounded-[var(--mw-r-md)]`, header 36 px with title, actions right, optional one-line `description` (muted 12 px); editor field groups use the same look on a `fieldset` (`template-editor/components/fields/Section.tsx`) |
| `SongRow` | 56 px row: cover 40 px · title/artist · key · BPM · duration (mono); play button replaces the index on hover/focus |
| `SongCard` | square world thumbnail, title, meta, play button bottom-right on hover/focus |
| `Badge` / tag | `rounded-full bg-[var(--mw-surface-2)] px-2 py-0.5 text-xs`; tinted: primary, secondary, danger |
| `Segmented` | for view mode and list/grid toggles, `role=radiogroup` |
| Choice by portrait (`features/duel/components/FighterPick.tsx`) | for five names or more, in place of `Segmented`: `grid-cols-5`, a picture cropped on the figure, name of one word under it, `role=radiogroup` with arrows; chance is a last tile with the `shuffle` icon and says what it drew |
| `Dialog` / `Drawer` | focus trap, `Esc` closes, glass surface, drawer 480 px from the right (bottom sheet on phones) |
| `Menu` | glass, 8 px padding, items 36 px, shortcut hints right |
| `Tooltip` | 400 ms delay, also on keyboard focus, glass pill |
| `Toast` | bottom-centre above the dock, 4 s, `role=status` (errors `role=alert`, no auto-dismiss) |
| `Skeleton` | `bg-[var(--mw-surface-2)] animate-pulse` blocks with the real layout; none when reduced motion |
| `Field` | label above, `h-10 rounded-[var(--mw-r-sm)] border border-[var(--mw-border-strong)] bg-transparent px-3`, error text under it with `aria-describedby` |
| `Timecode` | `font-mono tabular-nums`, `m:ss`, `aria-label` spoken form |
| `Ghost` | SVG mascot, `mood` prop, colour `--mw-ghost`, see below |

Glass (`lib/glass.ts`) stays for transient surfaces over the 3D world; dense docks use `SURFACE_PANEL` (opaque `--mw-surface`).
Focus ring on every interactive element: `focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--mw-focus)]`.

## Bar over the world (`features/world-view`, task 2.106)

One row, in this order: **where I am** (Explore / Walk / Ride, one grouped pill, the active one filled), **what I ride** (family icon + name + chevron), **the view** (`sliders`), then **what I can do now**
(at most one filled button: Take the controls, Get in; Get off and Stand are glass). Everything else is in one of the two panels:

- **Vehicles** (`VehiclePanel`): by family (`lib/ride-groups.ts`: rail, road, air, float, water, tour); several of a kind = one row with numbers. Choosing closes the panel.
- **View and settings** (`ViewPanel`): camera, comfort, world (notes, sky and mood, objects as `PanelFold`), keys. A new setting goes here as `PanelSwitch`, `PANEL_ROW` or `PanelFold`, **never as a new button in the bar**.

`NavPanel` is glass under the bar, a bottom sheet of at most 46dvh on phones; one open at a time, `Esc` or a press outside closes it and `Esc` gives the focus back. Labels fold to icons below `lg` while riding (names stay for
screen readers). `data-nav-busy` on the bar (riding, or a panel open) hides what is less important: the City / Chibi / Object switch (from `sm`) and the replay of the tour. The keys show 9 s, then only in the panel.
Each action is there **once**: getting in and out in the bar, with its name; standing up under the thumb on a touch screen. A help line never names a key that does nothing here (`withoutKey`). On an upright phone the figures of a
vehicle stand over the stick, never on the vehicle. Check a change in the **real page**, riding, driving, walking, beside a vehicle, at 390×844, 844×390, 768, 1000 and 1440: the longest names (cable car, motor boat) and two actions at once are what breaks it.

## Timeline and transport

Thin progress line on the **top edge** of the dock (YouTube Music), expanding to a 24 px timeline on hover/focus: section
bands (colour per section index), an energy lane, chord ticks, a seek preview tooltip with the time, the playhead. Time
shown as `current / total` in mono. Keyboard seek ±5 s. In theme `kiro` the playhead is the ghost with a short note trail.
All timing reads the audio clock (`AudioContext.currentTime`); never `setTimeout` / `setInterval` for visuals.

## Ghost (theme `kiro`, optional in the others)

Own SVG drawing in the Kiro spirit (not Amazon's logo file). Moods: `idle` (float 3.2 s, blink every 4–7 s via CSS
animation delays), `listening` (eyes follow the pointer, pulse with the beat from the audio clock), `asleep` (paused: eyes
closed, small "z"), `happy` (end of song: bounce), `scared` (error: shiver), `loading` (peeks in from a corner). CSS
transforms only, no per-frame JS except the beat pulse in one `requestAnimationFrame`. `prefers-reduced-motion`: static pose.
`GhostGuide` (hints, empty states, alerts) uses `Ghost`; an alert ghost is `role="alert"` with the message as text.

## States and feedback

- Every list, form and panel has four visible states: **loading** (skeleton of the real layout), **empty** (ghost + one
  sentence + one action), **error** (`role="alert"` + retry), **success** (toast or inline).
- Async buttons are `disabled` + `aria-busy`; long jobs (analysis) show as a **row in the library** with progress.
- Errors map API codes with `t.error(code)`; add `errors.<CODE>` to every locale of the namespace.
- Never render user text as markup (`dangerouslySetInnerHTML` forbidden).

## Motion

Durations from tokens only. Panel open/close 200 ms, page content fade 150 ms, hover 120 ms, cinema-mode controls fade
300 ms after 3 s idle. Nothing loops except the ghost and the playing equaliser icon; both stop with reduced motion or
the "reduce effects" switch (account menu), which also disables blur and particles.

## Keyboard map

`Space` play/pause · `←/→` seek ±5 s (`Shift` ±15 s) · `↑/↓` volume · `M` mute · `N` / `P` next / previous · `S` shuffle ·
`R` repeat · `L` lyrics tab · `Q` queue tab · `F` fullscreen · `V` enter VR · `/` search · `G` then `L/S/C` go to Library / Store /
Create · `?` shortcut sheet. Shortcuts are ignored while typing in a field; each is also reachable with a button.

## Accessibility

Landmarks (`header`, `nav` with `aria-label`, `main`, `complementary` for the dock, the dock is `role="region"` named
"Player"), one `h1` per page, tabs and menus with arrow keys, live region for track changes ("Now playing: …"), seek and
volume sliders with `aria-valuetext` ("1 minute 5 seconds of 3 minutes"), touch targets ≥ 44 px on phones, images with `alt`
from i18n (decorative world thumbnails `alt=""` when the title is next to them), contrast per theme as above.

## i18n

New text → a key in `apps/web/src/i18n/messages/{en,fr,mg}/<namespace>.json`, new namespace → register in
`i18n/catalogs.ts`. `no-literal-text.test.ts` fails on literal JSX text. Variables like `{count}`, no concatenation.

## Checklist before you finish a UI change

- [ ] Only tokens, `components/ui/` primitives and the recipes above; no hex, no `white/NN`.
- [ ] Looks right in **all three themes** and at 375 / 768 / 1280 px; no horizontal scroll, no layout shift from the dock.
- [ ] **Mobile**: checked at 390×844 with the world loaded; no control or panel hides the 3D world (see "Responsive mobile"); overlays use `--mw-dock-h`, not fixed offsets.
- [ ] Loading, empty, error, success states exist; skeletons not spinners.
- [ ] Keyboard path, visible focus, labels, `aria-live` where the content changes on its own.
- [ ] Reduced motion and "reduce effects" honoured.
- [ ] en + fr + mg; `pnpm -C apps/web exec vitest run src/i18n` passes; tests for interactive components; `tsc`, `eslint` clean.
- [ ] Screenshots with `apps/web/scripts/ui-check.mjs` (or Playwright against `next dev` on 3125).
- [ ] This file and `docs/ui-redesign.md` updated in the same commit if a token, recipe or phase changed.

## Keeping it current

`globals.css` is the value source; this file is the contract. If shipped code and this file disagree, decide which is
right and fix the other in the same commit (v2 wins for new work).

---

# Shipped v1 (until each phase of `docs/ui-redesign.md` replaces it)

Single source for how the web UI looks **today**. It is extracted from the shipped code; when you change the look,
update this file in the same change (see "Keeping it current"). Rules: `frontend.md` (UI, a11y, i18n), `product.md`
(default look of the 3D world). The 3D world itself is data (templates), not styled here.

### Principles

1. Dark first: near-black blue page, translucent white surfaces, neon accents. No light theme.
2. The palette comes from CSS variables, never hard-coded hex in components.
3. Mobile first (`sm: md: lg:`), checked at 375, 768 and 1280 px. No horizontal scroll.
4. Text only through i18n (`useT`), never literal strings in `.tsx` (en, fr, mg catalogs).
5. Every control is keyboard reachable, labelled and shows a visible focus ring.
6. Reuse an existing component before adding a new one; copy the class recipe below, do not invent a variant.

### Tokens

Defined once in `apps/web/src/app/globals.css` (`:root`). Use them as `bg-[var(--mw-bg)]`, `text-[var(--mw-accent)]`…

| Token | Value | Use |
|---|---|---|
| `--mw-bg` | `#07051a` | page background, popovers that must hide the world |
| `--mw-primary` | `#b04cff` | the one filled call-to-action per view |
| `--mw-accent` | `#ff4fd8` | errors (`role="alert"`), focus outline, highlights |
| `--mw-secondary` | `#22d3ee` | informative tags, secondary highlights |
| body text | `#e8ecff` | set on `html, body`; do not override |

Neutral surfaces use white at low opacity: `bg-white/5` (card), `bg-white/10` (pill, hover), borders `border-white/10`
(card), `/20` (field), `/30` (button). Over the live 3D world use `bg-black/50`–`/70` + `backdrop-blur` + `text-white`.
Never add a new color; if a new role is needed, add a token in `globals.css` **and** here.

### Layout

- Page: `<main className="mx-auto flex min-h-dvh w-full max-w-5xl flex-col gap-4 p-4 sm:p-6">` (`max-w-3xl` and
  centered content for forms such as sign-in). Pages are thin: they only compose components from a feature barrel.
- Content grid: `grid gap-3 sm:grid-cols-2 lg:grid-cols-3`. Titles `text-2xl font-semibold`, card titles
  `font-semibold`, intro / helper text `text-sm opacity-80`, meta `text-xs opacity-80`.
- The 3D canvas is `fixed inset-0`; overlays are absolute children using `env(safe-area-inset-*)`. A page that mixes a
  form with a canvas needs `contain: layout paint` on the form section (the canvas would cover it otherwise).

### Components (class recipes)

Primary button (one per view):
`rounded-full bg-[var(--mw-primary)] px-4 py-2 font-medium text-black disabled:opacity-50`

Secondary button: `rounded-full border border-white/30 px-4 py-2 disabled:opacity-50` (compact: `px-3 py-1 text-sm`,
hover `hover:bg-white/10`).

Link styled as a button: same classes on `next/link`; plain text links use `underline`.

Card: `flex flex-col gap-2 rounded-lg border border-white/10 bg-white/5 p-3` containing a square preview
(`aspect-square w-full rounded`), title, meta line, tags, then actions pushed down with `mt-auto`.

Tag / pill: `rounded-full bg-white/10 px-2 py-0.5 text-xs`; tinted variants `bg-[var(--mw-accent)]/30` (featured) and
`bg-[var(--mw-secondary)]/30` (AI label).

Field (input, select, textarea): `rounded border border-white/20 bg-transparent px-2 py-1` (selects: options get
`className="bg-[var(--mw-bg)]"`); always a `<label>` (or `sr-only` label) tied by `htmlFor`.

Disclosure: `<details className="text-xs">` with `<summary className="cursor-pointer opacity-70">`.

Error: `<p role="alert" className="text-[var(--mw-accent)]">{t.error(code)}</p>`; status text `<p>` with no color;
empty state is a plain sentence (e.g. "Nothing to review."), loading is "Loading…" text — no spinners.

Overlay panel on the world: `rounded-lg border border-white/20 bg-black/70 p-4 text-sm text-white backdrop-blur`.

Navigation: small rounded bar `rounded-full bg-[var(--mw-bg)]/80 px-1 py-1`, links `rounded-full px-3 py-1 text-sm
hover:bg-white/10`, collapsing behind a ☰ button below `sm`.

Focus ring (add to every interactive element that is not a native default):
`focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--mw-accent)]`

### States and feedback

- Loading, empty, error and success are separate visible states of every list or form; async buttons are `disabled`
  while pending; destructive actions are secondary buttons (never the primary one).
- Errors map API codes to messages with `t.error(code)`; add `errors.<CODE>` to every locale of the namespace.
- Never render user text as markup (`dangerouslySetInnerHTML` is forbidden); show it as text.

### Accessibility

Landmarks (`main`, `nav` with `aria-label`), one `h1` per page, headings in order, `aria-expanded` / `aria-controls` on
disclosures, images with an `alt` from i18n, touch targets ≥ 40 px high on phones, contrast: light text on `--mw-bg`
only (the accent on `--mw-bg` is for short alerts, not paragraphs). Keyboard: space = play/pause, arrows = seek ±5 s.

### i18n

New text → a key in `apps/web/src/i18n/messages/{en,fr,mg}/<namespace>.json`, new namespace → register in
`i18n/catalogs.ts`. `no-literal-text.test.ts` fails on literal JSX text. Use `{count}`-style variables, no string
concatenation.

### Checklist before you finish a UI change

- [ ] Only tokens and the recipes above; no hex, no new color, no new font.
- [ ] 375 / 768 / 1280 px look right; no horizontal scroll; on a phone no control hides the 3D world.
- [ ] Labels, focus ring, keyboard path, `role="alert"` for errors.
- [ ] Texts in en + fr + mg; `pnpm -C apps/web exec vitest run src/i18n` passes.
- [ ] Tests for interactive components; `tsc` and `eslint` clean.
- [ ] For a visual change: screenshot with `apps/web/scripts/*-check.mjs` or Playwright against `next dev` (3125).

### Keeping it current

If you add a token, a reusable class recipe, or change an existing one, edit this file (tokens table or Components)
in the same commit, and keep `globals.css` as the value source. If a screen you are copying disagrees with this file,
the shipped component wins: fix the doc, not the screen, unless the task is to restyle it.

### Floating surfaces (glass)

Every panel, popover, dialog and floating pill uses `GLASS_PANEL` / `GLASS_PILL` from `apps/web/src/lib/glass.ts`
(translucent `--mw-bg`, `backdrop-blur-2xl`, saturated, iOS-like). Never restyle one with a local opaque background.
Scrollbars are global (thin, shown only while scrolling: `lib/scrollbar-autohide.ts` + `app/globals.css`).

