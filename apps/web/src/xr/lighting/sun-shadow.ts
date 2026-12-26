/**
 * Soft sun shadows (15-render-quality requirement 6): only in the `high` tier and never in XR (the headset keeps the light
 * path, plan O4). Lit, opaque meshes of the diorama cast and receive, flagged unlit ones (city buildings) only cast; the unlit glow, staff and notes are untouched, and
 * `low` keeps the blob shadows of `structure-view.ts`. The shadow map is not redrawn every frame: it is refreshed at
 * most every `SHADOW_UPDATE_SEC` of render time, so structures that grow with the notes cost one shadow pass a few times
 * per second, not one per frame. Render cadence only: no world state depends on it (`worldStateAt` stays pure).
 */
import { PCFShadowMap, Vector3, type DirectionalLight, type Material, type Object3D, type WebGLRenderer } from 'three';
import type { RenderQuality } from '../quality-tier';
import { isShadowCatcher } from './shadow-catcher';

/** Shadow map resolution (one map, one extra depth pass at the cadence below). */
export const SHADOW_MAP_SIZE = 2048;
/** Longest wait between two shadow map refreshes, in seconds of render time. */
export const SHADOW_UPDATE_SEC = 0.25;
/** Share of the terrain size the shadow camera covers on each side of the centre. */
export const SHADOW_COVER = 0.6;
/** Sun direction in diorama space (same as the sun light before shadows: from the back left, high up). */
export const SUN_DIRECTION = new Vector3(-4, 10, 6).normalize();

/** Terrain sizes the shadow box accepts (diorama units); anything outside is clamped. */
export const MIN_TERRAIN_SIZE = 1;
export const MAX_TERRAIN_SIZE = 100_000;

/** Shadows only in `high`, outside XR. Pure. */
export function shadowsWanted(quality: RenderQuality, inXr: boolean): boolean {
  return quality === 'high' && !inXr;
}

/** Shadow camera box (diorama units) for a terrain size: half width and depth range around the sun. Pure. */
export function shadowBox(terrainSize: number): { half: number; distance: number; near: number; far: number } {
  const size = Number.isFinite(terrainSize) && terrainSize > 0 ? Math.min(MAX_TERRAIN_SIZE, Math.max(MIN_TERRAIN_SIZE, terrainSize)) : 12;
  const half = size * SHADOW_COVER;
  const distance = size; // the sun sits one terrain size away from the centre, along its direction
  return { half, distance, near: distance * 0.05, far: distance * 2.2 };
}

/**
 * `userData` flag of an opaque unlit mesh that still casts (city buildings: their window shader is unlit, so they never
 * pass `isShadowMaterial`, and without it a city shows no building shadow on its ground). Casts only: an unlit
 * material cannot show a shadow on itself.
 */
export const SHADOW_CASTER_FLAG = 'mwCastsShadow';

/** Flags `object` as a shadow caster for `SunShadow` (see `SHADOW_CASTER_FLAG`). */
export function markShadowCaster(object: Object3D): void {
  object.userData[SHADOW_CASTER_FLAG] = true;
}

/** True for an opaque lit material (it shades by the light, so a shadow on it is visible). */
export function isShadowMaterial(material: Material | Material[] | undefined): boolean {
  const list = Array.isArray(material) ? material : material ? [material] : [];
  return (
    list.length > 0 &&
    list.every((m) => {
      const lit = m as Material & { isMeshStandardMaterial?: boolean; isMeshLambertMaterial?: boolean; isMeshPhongMaterial?: boolean };
      return (lit.isMeshStandardMaterial || lit.isMeshLambertMaterial || lit.isMeshPhongMaterial) === true && !m.transparent;
    })
  );
}

type ShadowRenderer = Pick<WebGLRenderer, 'shadowMap'>;

/** Drives the renderer shadow map and the sun's shadow camera; `frame` is called once per rendered frame. */
export class SunShadow {
  private enabled = false;
  private sinceUpdate = Infinity;
  private terrainSize = 12;
  private readonly scale = new Vector3();
  private readonly direction = SUN_DIRECTION.clone();

  constructor(
    private readonly renderer: ShadowRenderer,
    private readonly sun: DirectionalLight,
    private readonly root: Object3D,
  ) {
    renderer.shadowMap.type = PCFShadowMap; // PCFSoftShadowMap is deprecated in three 0.185 (falls back to this)
    renderer.shadowMap.autoUpdate = false;
    sun.shadow.mapSize.set(SHADOW_MAP_SIZE, SHADOW_MAP_SIZE);
    sun.shadow.bias = -0.0005;
    sun.shadow.normalBias = 0.02;
    root.add(sun.target);
    this.placeSun();
  }

  get active(): boolean {
    return this.enabled;
  }

  /** New world: the sun and the shadow box follow the terrain size. */
  setTerrainSize(size: number): void {
    this.terrainSize = size;
    this.placeSun();
    this.sinceUpdate = Infinity;
  }

  /** The sun of the hour (`lighting/air.ts`). A sun on the horizon would throw endless shadows: never lower than 9 degrees. */
  setSun(direction: Vector3): void {
    this.direction.copy(direction);
    this.direction.y = Math.max(this.direction.y, 0.16);
    this.direction.normalize();
    this.placeSun();
  }

  frame(deltaSec: number, quality: RenderQuality, inXr: boolean): void {
    const want = shadowsWanted(quality, inXr);
    if (want !== this.enabled) {
      this.enabled = want;
      this.renderer.shadowMap.enabled = want;
      this.sun.castShadow = want;
      this.sinceUpdate = Infinity;
      if (!want) this.showCatchers(false);
    }
    if (!want) return;
    this.sinceUpdate += Number.isFinite(deltaSec) && deltaSec > 0 ? deltaSec : 0;
    if (this.sinceUpdate < SHADOW_UPDATE_SEC) return;
    this.sinceUpdate = 0;
    this.markCasters();
    this.fitCamera();
    this.renderer.shadowMap.needsUpdate = true;
  }

  dispose(): void {
    this.showCatchers(false);
    this.renderer.shadowMap.enabled = false;
    this.sun.castShadow = false;
    this.sun.shadow.dispose();
    this.sun.target.removeFromParent();
  }

  private placeSun(): void {
    const box = shadowBox(this.terrainSize);
    this.sun.position.copy(this.direction).multiplyScalar(box.distance);
    this.sun.target.position.set(0, 0, 0);
  }

  /** The shadow camera works in world units: the diorama scale (table-top or immersive) is applied here. */
  private fitCamera(): void {
    const box = shadowBox(this.terrainSize);
    const k = this.root.getWorldScale(this.scale).x || 1;
    const cam = this.sun.shadow.camera;
    cam.left = -box.half * k;
    cam.right = box.half * k;
    cam.top = box.half * k;
    cam.bottom = -box.half * k;
    cam.near = box.near * k;
    cam.far = box.far * k;
    cam.updateProjectionMatrix();
  }

  /** Shadow catchers draw nothing useful without a shadow map: hidden whenever shadows are off. */
  private showCatchers(on: boolean): void {
    this.root.traverse((o) => {
      if (isShadowCatcher(o)) o.visible = on;
    });
  }

  /** Objects appear and grow with the notes: flag every lit opaque mesh, cheap flag writes only. */
  private markCasters(): void {
    this.root.traverse((o) => {
      const mesh = o as Object3D & { isMesh?: boolean; material?: Material | Material[] };
      if (!mesh.isMesh) return;
      if (isShadowCatcher(mesh)) {
        mesh.visible = true; // receives only; hidden again when shadows go off
        return;
      }
      const lit = isShadowMaterial(mesh.material);
      const cast = lit || mesh.userData[SHADOW_CASTER_FLAG] === true;
      if (mesh.castShadow !== cast) mesh.castShadow = cast;
      if (mesh.receiveShadow !== lit) mesh.receiveShadow = lit;
    });
  }
}
