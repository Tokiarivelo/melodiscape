/**
 * IWSDK systems of the music world (03-world-engine-core tasks 4 and 5, requirement 5.2).
 *
 * One entity carries the `ClockComponent` (audio clock, spawn plan, current state, diorama root). `ClockSystem` runs
 * first each frame: it reads `t = clock.now()` once and stores `worldStateAt(plan, t)`. The view systems (terrain,
 * staff + notes, structures, fx) only read that state, so every layer shows the same instant and nothing depends on
 * frame deltas — pause and seek are exact.
 *
 * IWSDK 1.1.0 API checked against the installed typings: `createComponent(id, schema, description)`,
 * `createSystem(queries)`, `Types.Object`, `world.registerComponent`, `world.registerSystem(cls, { priority })`
 * (lower priority runs first), `entity.addComponent / getValue / setValue`, `system.cleanupFuncs`.
 */
import { cachedComponent } from '../component-cache';
import { createComponent, createSystem, Types, type Entity, type World } from '@iwsdk/core';
import { Color, DirectionalLight, Group, HemisphereLight, type Texture } from 'three';
import type { SpawnPlan } from '@/engine/spawn-plan';
import { worldStateAt, type WorldState } from '@/engine/world-state';
import { worldSpan } from '@/engine/city';
import { TONE_EXPOSURE } from '../constants';
import { anchorPlacement, cameraFar, cameraNear, rootScale, scaleStore, setWorldSpan, type ScaleMode } from '../scale';
import { hemisphereColors } from '../palette';
import { AIR, underOpenSky } from '../lighting/air';
import { installAirFog, syncAirFog } from '../lighting/air-fog';
import { LOOK } from '../lighting/look';
import { SunShadow, SUN_DIRECTION } from '../lighting/sun-shadow';
import { createComposer } from '../post/composer';
import { postBloom, renderPath, wrapRender } from '../post/render-path';
import { qualityStore } from '../quality-tier';
import { singlePassTransparent } from '../low-tier';
import { skyPanorama } from '../lighting/sky-panorama';
import { GLASS_LIGHT } from '../shapes/city-materials';
import { SUN_THROUGH } from '../shapes/matter-shading';
import { loadSkyEnvironment } from '../shapes/polished-materials';
import { EnvironmentView } from '../views/environment-view';
import { HorizonView } from '../views/horizon-view';
import { FxView } from '../views/fx-view';
import { SkyNotesView } from '../views/sky-notes-view';
import { StaffView } from '../views/staff-view';
import { StructureView } from '../views/structure-view';
import { cullTwins, twinCulling } from '../shapes/lod-twins';
import { WeatherView } from '../views/weather-view';
import { AmbienceView } from '../views/ambience-view';
import { RealmGlowView } from '../views/realm-glow-view';
import { TerrainView } from '../views/terrain-view';
import type { WorldView } from '../views/world-view';

/** The only time source of the world: `AudioClock.now()` from the player (tech.md rule 4). */
export interface WorldClock {
  now(): number;
  /** Present on the player's clock: the score player ("Play my edits") follows pauses and the playback rate. */
  isPlaying?(): boolean;
  rate?(): number;
  /** Called once per frame (the score player schedules its notes from it). */
  onFrame?(): void;
  /** Called once per frame with the time the shared world state is built from, so a camera can follow the very same instant. */
  onTime?(t: number): void;
}

export const ClockComponent = cachedComponent('mw-clock', () =>
  createComponent(
  'mw-clock',
  {
    clock: { type: Types.Object, default: null },
    plan: { type: Types.Object, default: null },
    state: { type: Types.Object, default: null },
    root: { type: Types.Object, default: null },
  },
  'Melodiscape audio clock, spawn plan, current world state and diorama root',
));

const CLOCK_PRIORITY = -100;
const PERF_LOG_INTERVAL_SEC = 1;
/** Hemisphere light (sky above, ground bounce below) at level 1: replaces the flat ambient 0.6 with the same average fill. */
export const BASE_HEMISPHERE = 0.8;
export const BASE_SUN = 1.2;
/**
 * Strength of the shared sky environment on PBR materials without their own `envMap` (15-render-quality task 2.2):
 * moderate, so lit buildings gain sky reflections and ambient fill without washing out the night worlds.
 */
export const BASE_ENVIRONMENT = 0.6;
/** Light level bounds: brighter scenes cost fill rate on a Quest, so the top stays modest. */
export const MIN_LIGHT_LEVEL = 0.5;
export const MAX_LIGHT_LEVEL = 1.5;

/** Bounds of a template's `fx.exposure` (also enforced by the schema). */
export const MIN_TEMPLATE_EXPOSURE = 0.5;
export const MAX_TEMPLATE_EXPOSURE = 2;

/** Renderer exposure for a template's `fx.exposure` (15-render-quality task 2.5): clamped, 1 when missing. Pure. */
export function templateExposure(exposure: number | undefined): number {
  const e = exposure !== undefined && Number.isFinite(exposure) ? exposure : 1;
  return TONE_EXPOSURE * Math.min(MAX_TEMPLATE_EXPOSURE, Math.max(MIN_TEMPLATE_EXPOSURE, e));
}

/** Intensities of the three light sources for a light level (clamped to `MIN..MAX_LIGHT_LEVEL`, 1 when not finite). Pure. */
export function lightIntensities(level: number): { hemisphere: number; sun: number; environment: number } {
  const k = Number.isFinite(level) ? Math.min(MAX_LIGHT_LEVEL, Math.max(MIN_LIGHT_LEVEL, level)) : 1;
  return { hemisphere: BASE_HEMISPHERE * k, sun: BASE_SUN * k, environment: BASE_ENVIRONMENT * k };
}

function read<T>(entity: Entity, key: 'clock' | 'plan' | 'state' | 'root'): T | null {
  return (entity.getValue(ClockComponent, key) as T | null) ?? null;
}

export class ClockSystem extends createSystem({ clocks: { required: [ClockComponent] } }) {
  private lastPlan: SpawnPlan | null = null;

  update(): void {
    for (const entity of this.queries.clocks.entities) {
      const clock = read<WorldClock>(entity, 'clock');
      const plan = read<SpawnPlan>(entity, 'plan');
      if (!clock || !plan) continue;
      clock.onFrame?.();
      const t = clock.now();
      clock.onTime?.(t);
      const state = read<WorldState>(entity, 'state');
      // Paused: same plan and t give the same state (worldStateAt is pure), so keep it and allocate nothing.
      if (state && state.t === t && this.lastPlan === plan) continue;
      this.lastPlan = plan;
      entity.setValue(ClockComponent, 'state', worldStateAt(plan, t));
    }
  }
}

/** Worlds kept while another page is shown (`MusicScene.setResting`): their views are neither built nor moved. */
const resting = new WeakSet<object>();

/**
 * A system that (re)builds one view when the plan changes and feeds it the shared state every frame. The view is a
 * child of the diorama root unless `worldFixed`: then it is a child of the scene (the environment around the user).
 */
function viewSystem(build: (plan: SpawnPlan) => WorldView, worldFixed = false) {
  return class extends createSystem({ clocks: { required: [ClockComponent] } }) {
    private view: WorldView | null = null;
    private viewPlan: SpawnPlan | null = null;

    init(): void {
      this.cleanupFuncs.push(() => this.release());
    }

    private release(): void {
      this.view?.object.removeFromParent();
      if (worldFixed) this.world.scene.fog = null;
      this.view?.dispose();
      this.view = null;
      this.viewPlan = null;
    }

    update(): void {
      if (resting.has(this.world)) return;
      for (const entity of this.queries.clocks.entities) {
        const plan = read<SpawnPlan>(entity, 'plan');
        const state = read<WorldState>(entity, 'state');
        const root = read<Group>(entity, 'root');
        if (!plan || !state || !root) continue;
        if (plan !== this.viewPlan) {
          this.release();
          this.view = build(plan);
          this.viewPlan = plan;
          (worldFixed ? this.world.scene : root).add(this.view.object);
          if (qualityStore.quality === 'low') singlePassTransparent(this.view.object); // headset tier: one draw call per glow
          if (worldFixed && this.view instanceof EnvironmentView) this.world.scene.fog = this.view.fog;
        }
        this.view?.update(state);
        return; // one music world per IWSDK world
      }
    }
  };
}

export const TerrainSystem = viewSystem((plan) => new TerrainView(plan));
export const StaffSystem = viewSystem((plan) => new StaffView(plan));
export const StructureSystem = viewSystem((plan) => new StructureView(plan));
export const FxSystem = viewSystem((plan) => new FxView(plan));
export const SkySystem = viewSystem((plan) => new SkyNotesView(plan));
export const RealmGlowSystem = viewSystem((plan) => new RealmGlowView(plan));
export const WeatherSystem = viewSystem((plan) => new WeatherView(plan), true);
export const AmbienceSystem = viewSystem((plan) => new AmbienceView(plan));
export const HorizonSystem = viewSystem((plan) => new HorizonView(plan), true);
export const EnvironmentSystem = viewSystem((plan) => new EnvironmentView(plan), true);

/** Snapshot of `renderer.info` (04-default-template requirement 7.3). */
export interface PerfSample {
  calls: number;
  triangles: number;
  geometries: number;
  textures: number;
}

export function perfSample(info: {
  render: { calls: number; triangles: number };
  memory: { geometries: number; textures: number };
}): PerfSample {
  return {
    calls: info.render.calls,
    triangles: info.render.triangles,
    geometries: info.memory.geometries,
    textures: info.memory.textures,
  };
}

/**
 * Diagnostic only (`?perf=1`): logs draw calls and triangles of the last rendered frame once per second. The interval
 * uses frame deltas because it schedules a log line, never a visual event.
 */
export class PerfSystem extends createSystem({}) {
  private elapsed = 0;

  update(delta: number): void {
    this.elapsed += delta;
    if (this.elapsed < PERF_LOG_INTERVAL_SEC) return;
    this.elapsed = 0;
    console.info(`[mw-perf] ${JSON.stringify(perfSample(this.renderer.info))}`);
  }
}

export interface MusicScene {
  /** The diorama group (plate centre at its origin, scaled to `DIORAMA_WIDTH_M`), child of `anchor`. */
  readonly root: Group;
  /** Unscaled transform of the diorama (position + yaw): moved by the VR tabletop placement (07-xr-mode). */
  readonly anchor: Group;
  readonly anchorEntity: Entity;
  setScene(plan: SpawnPlan, clock: WorldClock): void;
  /** Multiplies the scene lights (I4b); 1 = the template look. View-only. The renderer has no tone mapping, so no exposure. */
  setLightLevel(level: number): void;
  /** Table-top diorama or a world the viewer stands in (I7). View-only: the plan and the clock are untouched. */
  setScaleMode(mode: ScaleMode): void;
  /** Kept off the page (`world-keepalive.ts`): nothing is moved, shadowed or drawn until it is shown again. */
  setResting(on: boolean): void;
}

/** Registers the component and systems and creates the clock entity with the diorama root. */
export function installMusicSystems(world: World, options: { perfLog?: boolean } = {}): MusicScene {
  world.registerComponent(ClockComponent);
  world.registerSystem(ClockSystem, { priority: CLOCK_PRIORITY });
  world.registerSystem(TerrainSystem);
  world.registerSystem(StaffSystem);
  world.registerSystem(StructureSystem);
  world.registerSystem(FxSystem);
  world.registerSystem(SkySystem);
  world.registerSystem(RealmGlowSystem);
  world.registerSystem(WeatherSystem);
  world.registerSystem(AmbienceSystem);
  world.registerSystem(HorizonSystem);
  world.registerSystem(EnvironmentSystem);
  // The sky dome is far away: the default far plane would clip it.
  const applyFar = (mode: ScaleMode) => {
    world.camera.near = cameraNear(mode);
    world.camera.far = cameraFar(mode);
    world.camera.updateProjectionMatrix();
  };
  applyFar(scaleStore.mode);
  if (options.perfLog) world.registerSystem(PerfSystem);

  const anchor = new Group();
  anchor.name = 'music-world-anchor';
  const place = anchorPlacement(scaleStore.mode);
  anchor.position.set(place.x, place.y, place.z);
  let terrainSize = 12;
  const applyScale = () => root.scale.setScalar(rootScale(scaleStore.mode, terrainSize));
  const root = new Group();
  root.name = 'music-world';
  // Sky / ground hemisphere light (15-render-quality task 2.3); colours follow the palette in `setScene`.
  const hemisphere = new HemisphereLight(0xffffff, 0x808080, BASE_HEMISPHERE);
  root.add(hemisphere);
  const sun = new DirectionalLight(0xc9b8ff, BASE_SUN);
  root.add(sun);
  let level = 1;
  const palette = { sun: new Color(0xc9b8ff), sky: new Color(0xffffff), ground: new Color(0x808080) };
  /** Under a real sky the lamps of the scene are its sun and its sky; elsewhere they keep the colours of the palette. */
  const lightOfTheHour = (): void => {
    const i = lightIntensities(level);
    const share = i.sun / BASE_SUN;
    if (AIR.open) sunShadow.setSun(AIR.sunDir.value);
    else sunShadow.setSun(SUN_DIRECTION);
    sun.color.copy(AIR.open ? AIR.sun : palette.sun);
    sun.intensity = AIR.open ? AIR.sunPower * share : i.sun;
    hemisphere.color.copy(AIR.open ? AIR.fill : palette.sky);
    hemisphere.groundColor.copy(AIR.open ? AIR.ground : palette.ground);
    hemisphere.intensity = AIR.open ? AIR.fillPower * share : i.hemisphere;
    world.scene.environmentIntensity = i.environment;
    SUN_THROUGH.value = AIR.open && LOOK.leaves ? 1 : 0;
    syncAirFog(scaleStore.mode === 'immersive', GLASS_LIGHT.wet.value, scaleStore.fogBoost);
  };
  installAirFog();
  cullTwins(world.scene);
  // Development: `__mwTwins.on = false` draws every instance (scripts/cull-check.mjs compares the two pictures), `__mwLook` switches the terms of the look.
  if (process.env.NODE_ENV === 'development') Object.assign(globalThis, { __mwTwins: twinCulling, __mwLook: LOOK });
  // Post-process (AO, bloom, SMAA, vignette) in `high` outside XR, effects not reduced (15-render-quality task 3.2).
  const post = wrapRender(
    world.renderer,
    world.scene,
    world.camera,
    () =>
      renderPath({
        quality: qualityStore.quality,
        inXr: world.renderer.xr.isPresenting,
        reducedEffects: typeof document !== 'undefined' && document.documentElement.dataset.reduceEffects === 'true',
        resting: resting.has(world),
      }),
    () => createComposer(world.renderer, world.scene, world.camera),
  );
  // Sun shadows in `high` outside XR, refreshed at a bounded cadence (15-render-quality task 2.4).
  const sunShadow = new SunShadow(world.renderer, sun, root);
  world.registerSystem(
    class SunShadowSystem extends createSystem({}) {
      init(): void {
        this.cleanupFuncs.push(() => sunShadow.dispose(), () => post.dispose());
      }
      update(delta: number): void {
        if (resting.has(this.world)) return;
        sunShadow.lookFrom(this.world.camera);
        sunShadow.frame(delta, qualityStore.quality, this.world.renderer.xr.isPresenting);
      }
    },
  );
  anchor.add(root);
  // One environment for the whole scene: the same texture as the polished materials' reflections, or its fallback.
  world.scene.environmentIntensity = BASE_ENVIRONMENT;
  // By day and at sunset steel, paint and panes mirror a sky of that hour (computed here), at night the photographed one.
  let night: Texture | null = null;
  let hour: string | null = null;
  void loadSkyEnvironment().then((sky) => {
    night = sky;
    hour = null;
  });
  const skies = new Map<string, Texture>();
  world.registerSystem(
    class SkyMirrorSystem extends createSystem({}) {
      init(): void {
        this.cleanupFuncs.push(() => skies.forEach((sky) => sky.dispose()));
      }
      update(): void {
        lightOfTheHour();
        const time = GLASS_LIGHT.time;
        if (time === hour) return;
        hour = time;
        if (time !== 'night' && !skies.has(time)) skies.set(time, skyPanorama(time));
        const sky = time === 'night' ? night : skies.get(time)!;
        if (sky) this.world.scene.environment = sky;
      }
    },
  );
  scaleStore.subscribe((mode) => {
    applyFar(mode);
    applyScale();
    const at = anchorPlacement(mode);
    anchor.position.set(at.x, at.y, at.z);
    anchor.rotation.set(0, 0, 0);
  });
  const entity = world.createTransformEntity(anchor);
  entity.addComponent(ClockComponent, { root });

  return {
    root,
    anchor,
    anchorEntity: entity,
    setResting(on) {
      if (on) resting.add(world);
      else resting.delete(world);
    },
    setScaleMode(mode) {
      scaleStore.set(mode); // the subscription below does the work, so a mode set from VR input does the same
    },
    setLightLevel(next) {
      level = next;
      lightOfTheHour();
    },
    setScene(plan, clock) {
      terrainSize = plan.template.terrain.size;
      sunShadow.setTerrainSize(terrainSize);
      setWorldSpan(worldSpan(plan.template));
      applyScale();
      world.scene.background = new Color(plan.template.palette.background);
      world.renderer.toneMappingExposure = templateExposure(plan.template.fx.exposure);
      post.setBloom(postBloom(plan.template.fx));
      const hemi = hemisphereColors(plan.template.palette);
      palette.sky.copy(hemi.sky);
      palette.ground.copy(hemi.ground);
      AIR.open = underOpenSky(plan.template);
      lightOfTheHour();
      entity.setValue(ClockComponent, 'clock', clock);
      entity.setValue(ClockComponent, 'plan', plan);
      entity.setValue(ClockComponent, 'state', worldStateAt(plan, clock.now()));
    },
  };
}
