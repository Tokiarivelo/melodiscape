import type { Locale } from './config';
import enAuth from './messages/en/auth.json';
import enCommon from './messages/en/common.json';
import enDirector from './messages/en/director.json';
import enDuel from './messages/en/duel.json';
import enEditor from './messages/en/editor.json';
import enForge from './messages/en/forge.json';
import enLibrary from './messages/en/library.json';
import enMaking from './messages/en/making.json';
import enMaps from './messages/en/maps.json';
import enChibi from './messages/en/chibi.json';
import enModeration from './messages/en/moderation.json';
import enPlayer from './messages/en/player.json';
import enShell from './messages/en/shell.json';
import enStore from './messages/en/store.json';
import enTheme from './messages/en/theme.json';
import enUpload from './messages/en/upload.json';
import enWorld from './messages/en/world.json';
import enXr from './messages/en/xr.json';
import frAuth from './messages/fr/auth.json';
import frCommon from './messages/fr/common.json';
import frDirector from './messages/fr/director.json';
import frDuel from './messages/fr/duel.json';
import frEditor from './messages/fr/editor.json';
import frForge from './messages/fr/forge.json';
import frLibrary from './messages/fr/library.json';
import frMaking from './messages/fr/making.json';
import frMaps from './messages/fr/maps.json';
import frChibi from './messages/fr/chibi.json';
import frModeration from './messages/fr/moderation.json';
import frPlayer from './messages/fr/player.json';
import frShell from './messages/fr/shell.json';
import frStore from './messages/fr/store.json';
import frTheme from './messages/fr/theme.json';
import frUpload from './messages/fr/upload.json';
import frWorld from './messages/fr/world.json';
import frXr from './messages/fr/xr.json';
import mgAuth from './messages/mg/auth.json';
import mgCommon from './messages/mg/common.json';
import mgDirector from './messages/mg/director.json';
import mgDuel from './messages/mg/duel.json';
import mgEditor from './messages/mg/editor.json';
import mgForge from './messages/mg/forge.json';
import mgLibrary from './messages/mg/library.json';
import mgMaking from './messages/mg/making.json';
import mgMaps from './messages/mg/maps.json';
import mgChibi from './messages/mg/chibi.json';
import mgModeration from './messages/mg/moderation.json';
import mgPlayer from './messages/mg/player.json';
import mgShell from './messages/mg/shell.json';
import mgStore from './messages/mg/store.json';
import mgTheme from './messages/mg/theme.json';
import mgUpload from './messages/mg/upload.json';
import mgWorld from './messages/mg/world.json';
import mgXr from './messages/mg/xr.json';

const en = {
  common: enCommon,
  upload: enUpload,
  player: enPlayer,
  world: enWorld,
  auth: enAuth,
  store: enStore,
  director: enDirector,
  duel: enDuel,
  editor: enEditor,
  maps: enMaps,
  making: enMaking,
  moderation: enModeration,
  chibi: enChibi,
  xr: enXr,
  theme: enTheme,
    library: enLibrary,
    shell: enShell,
  forge: enForge,
};

export type Namespace = keyof typeof en;
/** Typed keys: a key that is not in the `en` catalog of that namespace is a TypeScript error. */
export type MessageKey<N extends Namespace> = Extract<keyof (typeof en)[N], string>;
export type Catalog = { [N in Namespace]: Record<MessageKey<N>, string> };

/** Every locale must provide every key of `en` (a missing key is a compile error; the parity test checks the rest). */
export const CATALOGS: Record<Locale, Catalog> = {
  en,
  fr: {
    common: frCommon,
    upload: frUpload,
    player: frPlayer,
    world: frWorld,
    auth: frAuth,
    store: frStore,
    director: frDirector,
    duel: frDuel,
    editor: frEditor,
    maps: frMaps,
    making: frMaking,
  moderation: frModeration,
  chibi: frChibi,
    xr: frXr,
    theme: frTheme,
    library: frLibrary,
    shell: frShell,
    forge: frForge,
  },
  mg: {
    common: mgCommon,
    upload: mgUpload,
    player: mgPlayer,
    world: mgWorld,
    auth: mgAuth,
    store: mgStore,
    director: mgDirector,
    duel: mgDuel,
    editor: mgEditor,
    maps: mgMaps,
    making: mgMaking,
  moderation: mgModeration,
  chibi: mgChibi,
    xr: mgXr,
    theme: mgTheme,
    library: mgLibrary,
    shell: mgShell,
    forge: mgForge,
  },
};
