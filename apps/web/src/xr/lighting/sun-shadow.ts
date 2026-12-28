/**
 * Soft sun shadows (15-render-quality requirement 6): only in the `high` tier and never in XR (the headset keeps the light
 * path, plan O4). Lit, opaque meshes of the diorama cast and receive, flagged unlit ones (city buildings) only cast; the unlit glow, staff and notes are untouched, and
 * `low` keeps the blob shadows of `structure-view.ts`. The shadow map is not redrawn every frame: it is refreshed at
 * most every `SHADOW_UPDATE_SEC` of render time, so structures that grow with the notes cost one shadow pass a few times
 * per second, not one per frame. Render cadence only: no world state depends on it (`worldStateAt` stays pure).
 *
 * The map is fitted round the viewer (`shadowFocus`): a walker gets a small box in front of them, with sharp shadows
 * wherever they go in the town; from high up the box opens to the whole plate. Only what can throw a shadow into the box is
 * drawn in the map (`shadowField`, read by `lod-twins.ts`).
 */
import { DoubleSide, Matrix4, PCFShadowMap, Vector3, type DirectionalLight, type Material, type Object3D, type WebGLRenderer } from 'three';
import type { RenderQuality } from '../quality-tier';
import { AIR } from './air';
import { LOOK } from './look';
import { isShadowCatcher } from './shadow-catcher';

/** Shadow map resolution (one map, one extra depth pass at the cadence below). */
export const SHADOW_MAP_SIZE = 2048;
/** The same on a graphics card that takes very large textures: twice as sharp for the same triangles. */
export const SHADOW_MAP_SIZE_LARGE = 4096;
const LARGE_FROM = 16384;
/** Half width (metres) of the box round somebody who walks: 110 m of town in front of the eye. */
export const WALK_SHADOW_HALF_M = 55;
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

export interface ShadowView {
  /** Half width of the box that covers the whole plate, world metres. */
  readonly full: number;
  /** The eye, metres: height above the ground, place on it. */
  readonly height: number;
  readonly x: number;
  readonly z: number;
  /** Where it looks (unit vector). */
  readonly dx: number;
  readonly dy: number;
  readonly dz: number;
}

/** Where the shadow box stands and how wide it is, for an eye: small and just ahead for a walker, wide round the point looked at from high up. Pure. */
export function shadowFocus({ full, height, x, z, dx, dy, dz }: ShadowView): { half: number; x: number; z: number } {
  const up = Math.max(0, height - 8);
  const half = Math.min(full, WALK_SHADOW_HALF_M + up * 2.2);
  const flat = Math.hypot(dx, dz);
  if (flat < 1e-4) return { half, x, z };
  const walker = 0.55 * half;
  const hit = dy < -0.02 ? (height / -dy) * flat : Infinity; // where the look meets the ground
  const high = Math.min(1, up / 30);
  const ahead = walker + (Math.min(2 * half, Math.max(0.3 * half, hit)) - walker) * high;
  return { half, x: x + (dx / flat) * ahead, z: z + (dz / flat) * ahead };
}

/** World to the shadow map's own cube, for what is drawn in it (`null`: everything casts); `version` changes each time the map is to be drawn again; `on`: there are shadows. */
export const shadowField: { on: boolean; matrix: Matrix4 | null; version: number } = { on: false, matrix: null, version: 0 };

/** `userData` flag of a mesh that throws no shadow though its matter could: another one does it for it (`lod-twins.ts`). */
export const NO_SHADOW_FLAG = 'mwNoShadow';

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

type ShadowRenderer = Pick<WebGLRenderer, 'shadowMap'> & { readonly capabilities?: { readonly maxTextureSize: number } };

/** Drives the renderer shadow map and the sun's shadow camera; `frame` is called once per rendered frame. */
export class SunShadow {
  private enabled = false;
  private sinceUpdate = Infinity;
  private terrainSize = 12;
  private readonly scale = new Vector3();
  private readonly direction = SUN_DIRECTION.clone();
  private readonly wanted = new Vector3();
  private readonly size: number;
  /** The eye of the last picture, world. */
  private readonly eye = new Vector3();
  private readonly gaze = new Vector3(0, 0, -1);
  private viewed = false;
  private readonly field = new Matrix4();
  private readonly right = new Vector3();
  private readonly top = new Vector3();
  private readonly centre = new Vector3();

  constructor(
    private readonly renderer: ShadowRenderer,
    private readonly sun: DirectionalLight,
    private readonly root: Object3D,
  ) {
    renderer.shadowMap.type = PCFShadowMap; // PCFSoftShadowMap is deprecated in three 0.185 (falls back to this)
    renderer.shadowMap.autoUpdate = false;
    this.size = (renderer.capabilities?.maxTextureSize ?? 0) >= LARGE_FROM ? SHADOW_MAP_SIZE_LARGE : SHADOW_MAP_SIZE;
    sun.shadow.mapSize.set(this.size, this.size);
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
    const to = this.wanted.copy(direction);
    to.y = Math.max(to.y, 0.16);
    to.normalize();
    if (to.distanceToSquared(this.direction) < 1e-10) return; // called at each picture: the box stays where it was fitted
    this.direction.copy(to);
    this.placeSun();
    this.sinceUpdate = Infinity;
  }

  /** The camera of the picture to come: the box follows it. */
  lookFrom(camera: Object3D): void {
    this.eye.setFromMatrixPosition(camera.matrixWorld);
    const e = camera.matrixWorld.elements;
    this.gaze.set(-e[8]!, -e[9]!, -e[10]!).normalize();
    this.viewed = true;
  }

  frame(deltaSec: number, quality: RenderQuality, inXr: boolean): void {
    const want = shadowsWanted(quality, inXr);
    if (want !== this.enabled) {
      this.enabled = want;
      this.renderer.shadowMap.enabled = want;
      this.sun.castShadow = want;
      shadowField.on = want;
      this.sinceUpdate = Infinity;
      if (!want) {
        this.showCatchers(false);
        shadowField.matrix = null;
      }
    }
    if (!want) return;
    this.sinceUpdate += Number.isFinite(deltaSec) && deltaSec > 0 ? deltaSec : 0;
    if (this.sinceUpdate < SHADOW_UPDATE_SEC) return;
    this.sinceUpdate = 0;
    this.markCasters();
    this.fitCamera();
    shadowField.version += 1;
    this.renderer.shadowMap.needsUpdate = true;
  }

  dispose(): void {
    this.showCatchers(false);
    this.renderer.shadowMap.enabled = false;
    this.sun.castShadow = false;
    shadowField.on = false;
    shadowField.matrix = null;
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
    this.root.updateWorldMatrix(true, false);
    const k = this.root.getWorldScale(this.scale).x || 1;
    const cam = this.sun.shadow.camera;
    let half = box.half * k;
    const follow = LOOK.shadow && this.viewed && half > WALK_SHADOW_HALF_M;
    const centre = this.centre.set(0, 0, 0);
    if (follow) {
      const ground = this.root.localToWorld(this.scale.set(0, 0, 0)).y;
      const full = this.size > SHADOW_MAP_SIZE ? half * 1.6 : half; // a larger map reaches the edge of the town
      const at = shadowFocus({ full, height: this.eye.y - ground, x: this.eye.x, z: this.eye.z, dx: this.gaze.x, dy: this.gaze.y, dz: this.gaze.z });
      half = at.half;
      // The box moves by whole points of the map, or the edges of the shadows would crawl at each step.
      const point = (2 * half) / this.size;
      this.right.set(this.direction.z, 0, -this.direction.x).normalize();
      this.top.crossVectors(this.direction, this.right).normalize();
      centre.set(at.x, ground, at.z);
      for (const axis of [this.right, this.top]) {
        const d = centre.dot(axis);
        centre.addScaledVector(axis, Math.round(d / point) * point - d);
      }
      this.root.worldToLocal(centre);
    }
    this.sun.target.position.copy(centre);
    this.sun.position.copy(this.direction).multiplyScalar(box.distance).add(centre);
    cam.left = -half;
    cam.right = half;
    cam.top = half;
    cam.bottom = -half;
    cam.near = box.near * k;
    cam.far = box.far * k;
    cam.updateProjectionMatrix();
    // A finer map needs less room between a thing and its shadow: nothing floats.
    const point = (2 * half) / this.size;
    this.sun.shadow.bias = follow ? -Math.min(0.0005, (0.6 * point) / (cam.far - cam.near)) : -0.0005;
    this.sun.shadow.normalBias = follow ? Math.min(0.06, point * 1.6) : 0.02;
    this.sun.shadow.radius = follow ? 1.8 : 1;
    if (!LOOK.shadow) {
      shadowField.matrix = null;
      return;
    }
    this.sun.updateWorldMatrix(true, false);
    this.sun.target.updateWorldMatrix(true, false);
    cam.position.setFromMatrixPosition(this.sun.matrixWorld);
    cam.lookAt(this.scale.setFromMatrixPosition(this.sun.target.matrixWorld));
    cam.updateMatrixWorld();
    this.field.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);
    shadowField.matrix = this.field;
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
      const cast = (lit || mesh.userData[SHADOW_CASTER_FLAG] === true) && mesh.userData[NO_SHADOW_FLAG] !== true;
      if (mesh.castShadow !== cast) mesh.castShadow = cast;
      if (mesh.receiveShadow !== lit) mesh.receiveShadow = lit;
      // A car has no floor and a crown no back: with the back faces only (three's habit) the sun shone through them, on the ground.
      if (cast && LOOK.shadow && AIR.open) for (const m of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) if (m) m.shadowSide ??= DoubleSide;
    });
  }
}
