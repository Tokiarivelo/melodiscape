/**
 * City ground view (I39): blocks, streets, crossings, bridges, lake water and traffic lights of `engine/city.ts`. All of
 * it appears inside the radius the music has reached (`cityFront`), with a bright rim on the front line. Traffic lights
 * change with the beat: the two streets of a crossing alternate green, yellow, red.
 */
import {
  BoxGeometry,
  CanvasTexture,
  CylinderGeometry,
  Color,
  DoubleSide,
  Group,
  InstancedMesh,
  Material,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  PlaneGeometry,
  Quaternion,
  Vector3,
  type BufferGeometry,
} from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { bridgeBuilt } from '@/engine/bridges';
import { cityFront, cityOf, oldStreets, signalColor, wildParks, type City, type TrafficLight } from '@/engine/city';
import { templateIsCity, templateKeepsPlate } from '@/engine/town';
import { metroLines, metroLoop, type LoopLine } from '@/engine/transit';
import type { SpawnPlan } from '@/engine/spawn-plan';
import type { WorldState } from '@/engine/world-state';
import { buildBridgeGeometry } from '../shapes/bridge-geometry';
import { BridgeRecipePieces, bridgeSkipOf } from './bridge-recipe-pieces';
import { bridgeMaterial } from '../shapes/bridge-material';
import { underOpenSky } from '../lighting/air';
import { grass, type Grass } from '../shapes/grass';
import { WILD_PARK, buildCityGeometry, buildWaterGeometry, type CityTone } from '../shapes/city-geometry';
import { waterMaterial, syncWater } from '../shapes/water-material';
import { revealMaterial, setReveal } from '../shapes/reveal-material';
import { groundCatchesShadows, shadowCatcher } from '../lighting/shadow-catcher';
import { mountainMaterial } from '../shapes/great-range';
import { addMatter } from '../shapes/matter-shading';
import { buildRamparts } from '../shapes/rampart-geometry';
import { buildIsland } from '../shapes/coast-geometry';
import { buildTerritory, isDesertLook, type TerritorySign } from '../shapes/territory-geometry';
import { resolvePoleGeometry } from '../shapes/site-recipes';
import { DRAW_ORDER } from '../shapes/draw-order';
import { forestMeshes } from '../shapes/forest-cards';
import { drawByTiles } from '../shapes/tiled-mesh';
import { ShoreView } from './shore-view';
import { MatterSwarm, TOWN_METRE } from './matter-swarm';
import { StreetLamps } from './street-lamps';
import { qualityStore } from '../quality-tier';
import type { WorldView } from './world-view';

const COLORS = [new Color('#ff3b30'), new Color('#ffc233'), new Color('#35e06b')] as const;
const DARK = new Color('#2a1a1a');
const Y_AXIS = new Vector3(0, 1, 0);

/** Where the three lenses are (red, amber, green), how far ahead of the pole and how large, in units of the town. */
interface Lenses {
  readonly y: readonly [number, number, number];
  readonly z: number;
  readonly r: number;
}
/** On the model (`traffic_signal` in `scripts/blender/build_street.py`, `SIGNAL_LENS`): 3.62, 3.32 and 3.02 m up, 20 cm across. */
const MODEL_LENSES: Lenses = { y: [3.62 * TOWN_METRE, 3.32 * TOWN_METRE, 3.02 * TOWN_METRE], z: 0.336 * TOWN_METRE, r: 0.101 * TOWN_METRE };
/** On a pole the template draws from its own recipe (`SIGNAL_POLE_HEIGHT`). */
const RECIPE_LENSES: Lenses = { y: [0.305, 0.265, 0.225], z: 0.1, r: 0.014 };

/** The plain signal drawn until the model is there: pole, arm, head. */
function poleGeometry(low = false): BufferGeometry {
  const parts: BufferGeometry[] = [
    new CylinderGeometry(0.0022, 0.0026, 0.156, low ? 5 : 8).translate(0, 0.078, 0),
    new BoxGeometry(0.0012, 0.0012, 0.008).translate(0, 0.146, 0.004),
    new BoxGeometry(0.0125, 0.0385, 0.0056).translate(0, MODEL_LENSES.y[1], 0.0104),
    new BoxGeometry(0.0188, 0.0444, 0.0003).translate(0, MODEL_LENSES.y[1], 0.008),
  ];
  const out = mergeGeometries(parts.map((g) => (g.index ? g.toNonIndexed() : g))) ?? parts[0]!;
  for (const g of parts) g.dispose();
  return out;
}

/** One round lens facing along +z, at the height of the red one; the instance matrix moves the amber and green ones down. */
function lensGeometry({ y, z, r }: Lenses, low = false): BufferGeometry {
  return new CylinderGeometry(r, r, r * 0.4, low ? 5 : 20).rotateX(Math.PI / 2).translate(0, y[0], z);
}

/** Night palettes get a darker ground that leans toward the template's terrain color. */
function toneOf(plan: SpawnPlan): CityTone {
  const { background, terrain } = plan.template.palette;
  if (underOpenSky(plan.template)) return { gain: 1, tint: new Color(terrain), tintAmount: 0, ...(wildParks(plan.template) && { park: WILD_PARK }) }; // the light of the hour does the rest (`GROUND_LIGHT`): asphalt stays grey in a violet world
  const bg = new Color(background);
  const luminance = 0.2126 * bg.r + 0.7152 * bg.g + 0.0722 * bg.b;
  return { gain: luminance < 0.08 ? 0.62 : 1, tint: new Color(terrain), tintAmount: luminance < 0.08 ? 0.22 : 0.08 };
}

/** A sign board with its text, drawn once; null where there is no canvas (tests, workers). */
const SIGN_W = 512;
const SIGN_H = 192;

/** One canvas with every sign text on its own row (row `i` of `texts`), so all boards share one material and one draw call. */
function signAtlas(texts: readonly string[]): CanvasTexture | null {
  if (typeof document === 'undefined' || texts.length === 0) return null;
  const canvas = document.createElement('canvas');
  canvas.width = SIGN_W;
  canvas.height = SIGN_H * texts.length;
  const g = canvas.getContext('2d');
  if (!g) return null;
  texts.forEach((text, i) => {
    const y = i * SIGN_H;
    g.fillStyle = '#1f7a4d';
    g.fillRect(0, y, SIGN_W, SIGN_H);
    g.strokeStyle = '#e8f2e8';
    g.lineWidth = 10;
    g.strokeRect(8, y + 8, SIGN_W - 16, SIGN_H - 16);
    g.fillStyle = '#ffffff';
    g.font = 'bold 62px sans-serif';
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillText(text, SIGN_W / 2, y + 100);
  });
  return new CanvasTexture(canvas);
}

/** Every sign board in one geometry: a 1.5 × 0.56 board per sign, its UVs on the sign's row of the atlas. */
export function signBoardsGeometry(signs: readonly TerritorySign[], texts: readonly string[]): BufferGeometry | null {
  if (signs.length === 0) return null;
  const m = new Matrix4();
  const parts = signs.map((sign) => {
    const plane = new PlaneGeometry(1.5, 0.56);
    const row = texts.indexOf(sign.text);
    const uv = plane.getAttribute('uv');
    for (let k = 0; k < uv.count; k++) uv.setY(k, 1 - (row + 1) / texts.length + uv.getY(k) / texts.length);
    m.makeRotationY(Math.atan2(sign.nx, sign.nz)).setPosition(sign.x + sign.nx * 0.04, sign.y, sign.z + sign.nz * 0.04);
    return plane.applyMatrix4(m);
  });
  const merged = mergeGeometries(parts);
  for (const p of parts) p.dispose();
  return merged;
}

const loopsOf = (city: City, metro: boolean): LoopLine[] => {
  const loop = metro ? metroLoop(city) : null;
  return loop ? [loop] : [];
};

/** Metres of one unit for the drawing of the stones: twice too small would give gravel, true size melts away at the distance a wall is seen from. */
const RAMPART_METRES = 5.5;

export class CityView implements WorldView {
  readonly object = new Group();
  readonly city: City;
  private readonly ground: Mesh;
  private readonly water: Mesh;
  /** Blades round a walker, on the lawns of the town (open sky, `high`). */
  private readonly grass: Grass | null = null;
  /** The walls of the plan: each rises out of the ground when the music reaches it. */
  private readonly ramparts: { mesh: Mesh; radius: number }[] = [];
  /** Every bridge in the order it is built; the music reveals a growing part of it. */
  private readonly bridges: Mesh;
  private readonly noteTimes: readonly number[];
  private readonly bridgeIndices: number;
  /** Deck, towers and lamps the template draws from its own recipes: one instanced mesh each. */
  private readonly bridgePieces: BridgeRecipePieces;
  /** The signals, the nearest to the centre first. */
  private readonly lights: readonly TrafficLight[];
  /** Their model; `null` where the template draws its own pole, and at the headset tier (`poles`). */
  private readonly signals: MatterSwarm | null;
  /** What stands on the beaches of an island. */
  private shore: ShoreView | null = null;
  private readonly poles: InstancedMesh;
  /** Every lens of every signal in one mesh (one draw call): instance `k * lights + i` is lens `k` of signal `i`. */
  private readonly lamps: InstancedMesh;
  private readonly materials: Material[];
  private readonly tint = new Color();
  private lastT = Number.NaN;
  private readonly lanterns: StreetLamps;
  /** Mountains, roads out of the town, river and signs round the world (not on a plate world). */
  private readonly territory = new Group();
  private readonly territoryDisposables: { dispose(): void }[] = [];

  constructor(private readonly plan: SpawnPlan) {
    this.city = cityOf(plan.template, plan.seed);
    this.object.name = 'city';
    const groundMaterial = revealMaterial({ vertexColors: true }, true);
    const waterMat = waterMaterial({ vertexColors: true });
    const bridgeMat = bridgeMaterial();
    const poleMaterial = revealMaterial({ color: 0x3a3d45 });
    const lampMaterial = revealMaterial({ color: 0xffffff });
    poleMaterial.color.set(0x23252b);
    this.materials = [groundMaterial, waterMat, poleMaterial, lampMaterial, bridgeMat];
    const rails = [templateIsCity(plan.template) ? metroLines(this.city) : [], loopsOf(this.city, templateIsCity(plan.template))] as const;
    this.ground = new Mesh(buildCityGeometry(this.city, toneOf(plan), ...rails, true, oldStreets(plan.template)), groundMaterial);
    if (this.city.walls.length > 0) {
      const masonry = new MeshStandardMaterial({ vertexColors: true });
      addMatter(masonry, { metres: RAMPART_METRES });
      this.materials.push(masonry);
      for (const { radius, geometry } of buildRamparts(this.city, ...rails)) {
        const mesh = new Mesh(geometry, masonry);
        mesh.name = 'city:rampart';
        mesh.frustumCulled = false;
        mesh.castShadow = mesh.receiveShadow = true;
        this.ramparts.push({ mesh, radius });
        this.object.add(mesh);
      }
    }
    this.ground.name = 'city:ground';
    if (groundCatchesShadows(plan.template)) {
      // Same reveal radius as the streets: no shadow on ground the music has not revealed yet.
      const catcher = shadowCatcher(this.ground.geometry, { reveal: groundMaterial.userData.reveal });
      this.materials.push(catcher.material);
      this.ground.add(catcher);
    }
    this.bridges = new Mesh(buildBridgeGeometry(this.city, toneOf(plan), bridgeSkipOf(plan.template.recipes as never)), bridgeMat);
    this.bridges.name = 'city:bridges';
    const pieceMaterial = revealMaterial({ vertexColors: true });
    this.materials.push(pieceMaterial);
    this.bridgePieces = new BridgeRecipePieces(this.city, plan.template.recipes as never, pieceMaterial, plan.template.palette);
    this.bridgeIndices = this.bridges.geometry.index?.count ?? 0;
    this.noteTimes = plan.records.filter((r) => r.landAt >= 0).map((r) => r.landAt); // the template's own scenery landed before t = 0
    this.water = new Mesh(buildWaterGeometry(this.city, toneOf(plan)), waterMat);
    this.water.name = 'city:water';
    this.water.onBeforeRender = () => syncWater(waterMat);
    if (groundCatchesShadows(plan.template) && underOpenSky(plan.template)) {
      this.grass = grass([this.ground.geometry, this.water.geometry], { reveal: groundMaterial.userData.reveal, half: this.city.maxRadius * 1.25, wild: wildParks(plan.template) });
      this.ground.add(this.grass.mesh);
    }
    const n = oldStreets(plan.template) ? 0 : this.city.lights.length;
    const low = qualityStore.quality === 'low';
    const plainPole = poleGeometry(low);
    const pole = resolvePoleGeometry(plan.template.recipes as Parameters<typeof resolvePoleGeometry>[0], plainPole, plan.template.palette);
    const own = pole !== plainPole; // the template draws its own pole
    const lenses = own ? RECIPE_LENSES : MODEL_LENSES;
    this.lights = (oldStreets(plan.template) ? [] : [...this.city.lights]).sort((a, b) => a.key - b.key); // the first ones are those the town has reached
    this.signals = own || low ? null : new MatterSwarm(this.object, 'traffic_signal', Math.max(1, n));
    this.poles = new InstancedMesh(pole, poleMaterial, n);
    this.poles.visible = !this.signals;
    this.lamps = new InstancedMesh(lensGeometry(lenses, low), lampMaterial, 3 * n);
    const m = new Matrix4();
    const q = new Quaternion();
    const drop = new Matrix4();
    this.lights.forEach((light, i) => {
      q.setFromAxisAngle(Y_AXIS, light.facing);
      m.compose(new Vector3(light.x, 0.01, light.z), q, new Vector3(1, 1, 1));
      this.poles.setMatrixAt(i, m);
      this.signals?.place(i, light.x, 0.01, light.z, light.facing);
      for (let k = 0; k < 3; k += 1) {
        this.lamps.setMatrixAt(k * n + i, drop.makeTranslation(0, lenses.y[k]! - lenses.y[0], 0).premultiply(m));
        this.lamps.setColorAt(k * n + i, DARK);
      }
    });
    for (const mesh of [this.ground, this.water, this.bridges]) mesh.renderOrder = DRAW_ORDER.ground;
    drawByTiles(this.ground, groundMaterial, 5);
    for (const mesh of [this.ground, this.water, this.bridges, this.poles, this.lamps]) {
      mesh.frustumCulled = false;
      this.object.add(mesh);
    }
    for (const { mesh } of this.bridgePieces.meshes) this.object.add(mesh);
    this.lanterns = new StreetLamps(this.city, plan.durationSec, templateIsCity(plan.template));
    this.object.add(this.lanterns.object);
    if (!templateKeepsPlate(plan.template)) this.addTerritory();
  }

  private addTerritory(): void {
    const { background, terrain } = this.plan.template.palette;
    const { coast } = this.city;
    const low = qualityStore.quality === 'low';
    const t = coast ? buildIsland(coast, this.plan.seed, toneOf(this.plan), low) : buildTerritory(this.city, this.plan.seed, { terrain, background, old: oldStreets(this.plan.template) }, low);
    const solid = revealMaterial({ vertexColors: true, side: DoubleSide }, true);
    const wet = coast ? waterMaterial({ vertexColors: true, transparent: true }, true) : waterMaterial({ vertexColors: true, side: DoubleSide });
    const dry = !coast && isDesertLook(terrain);
    const rock = mountainMaterial(dry
      ? { forest: '#c79a62', meadow: '#d8b27a', rock: '#b98455', trees: 1, snow: 900, metres: 40, air: 1500 }
      : { forest: '#3d5530', meadow: '#7f8f4c', rock: '#8b857c', trees: 60, snow: 900, metres: 40, air: 3600, ...(coast ? { air: 4200, forest: '#3c6a2c', meadow: '#6c8f3e', cliff: 0.22, foot: '#7f9a5c' } : {}) });
    this.territoryDisposables.push(t.geometry, t.water, t.mountains, solid, wet, rock);
    for (const mesh of forestMeshes(t.forest, new Color('#8fb3c9'))) {
      this.territoryDisposables.push(mesh, mesh.geometry, mesh.material as Material);
      this.territory.add(mesh);
    }
    this.territory.name = 'city:territory';
    if (groundCatchesShadows(this.plan.template)) {
      const catcher = shadowCatcher(t.geometry);
      this.territoryDisposables.push(catcher.material);
      this.territory.add(catcher);
    }
    for (const [geometry, material] of [[t.geometry, solid], [t.mountains, rock], [t.water, wet]] as const) {
      const mesh = new Mesh(geometry, material);
      mesh.frustumCulled = false;
      mesh.renderOrder = material === rock ? DRAW_ORDER.heights : DRAW_ORDER.land;
      if (material === wet) mesh.onBeforeRender = () => syncWater(wet);
      else drawByTiles(mesh, material, 5);
      this.territory.add(mesh);
    }
    // All the signs in one mesh (one draw call), their texts on one atlas.
    const texts = [...new Set(t.signs.map((sign) => sign.text))];
    const atlas = texts.length ? signAtlas(texts) : null;
    const boards = atlas ? signBoardsGeometry(t.signs, texts) : null;
    if (atlas && boards) {
      const material = new MeshBasicMaterial({ map: atlas });
      this.territoryDisposables.push(atlas, boards, material);
      const mesh = new Mesh(boards, material);
      mesh.name = 'city:signs';
      this.territory.add(mesh);
    }
    this.object.add(this.territory);
    if (!coast) return;
    this.shore = new ShoreView(this.city, this.plan.seed);
    this.object.add(this.shore.object);
  }

  drawCalls(): number {
    return 8 + (this.grass ? 1 : 0) + this.ramparts.length + this.territory.children.length + (this.shore?.drawCalls() ?? 0); // ground, water, bridges, poles, lenses, three street-lamp meshes
  }

  update(state: WorldState): void {
    this.shore?.sync();
    if (state.t === this.lastT) {
      this.lanterns.sync(); // paused: the visitor may still walk
      this.signals?.sync();
      return;
    }
    this.lastT = state.t;
    this.grass?.setTime(state.t);
    const front = cityFront(this.city, state.t, this.plan.durationSec);
    // The river and its bridges reach beyond the plate: once the front is near the edge it goes on to the far bank, so nothing is cut.
    const max = this.city.maxRadius;
    const extra = (this.city.reach - 1.05 * max) * Math.min(1, Math.max(0, (front - 0.85 * max) / (0.2 * max)));
    const shown = front + Math.max(0, extra);
    for (const material of this.materials) if (material.userData.reveal) setReveal(material as MeshBasicMaterial, shown);
    for (const { mesh, radius } of this.ramparts) {
      const up = Math.min(1, Math.max(0, (shown - radius + 0.6) / 1.2));
      mesh.visible = up > 0;
      mesh.scale.y = up * up * (3 - 2 * up) || 1e-3;
    }
    // the music lays the bridges piece by piece: a growing part of the index buffer, whole triangles only
    this.bridges.geometry.setDrawRange(0, Math.floor((this.bridgeIndices * bridgeBuilt(this.noteTimes, state.t)) / 3) * 3);
    this.bridgePieces.update(bridgeBuilt(this.noteTimes, state.t));
    this.lanterns.update(state.t);
    const n = this.lights.length;
    if (this.signals) {
      const next = this.lights.findIndex((light) => light.key >= front);
      this.signals.count = next < 0 ? n : next;
      this.signals.sync();
    }
    this.lights.forEach((light, i) => {
      // Only the lens of the current colour shines: red on top, amber in the middle, green at the foot.
      const active: number = light.key < front ? signalColor(light.axis, state.t, light.phase) : -1;
      for (let k = 0; k < 3; k += 1) this.lamps.setColorAt(k * n + i, k === active ? this.tint.copy(COLORS[k]!).multiplyScalar(1.9) : this.tint.copy(COLORS[k]!).multiplyScalar(light.key < front ? 0.1 : 0));
    });
    if (this.lamps.instanceColor) this.lamps.instanceColor.needsUpdate = true;
  }

  dispose(): void {
    for (const mesh of [this.ground, this.water, this.bridges, this.poles, this.lamps]) mesh.geometry.dispose();
    for (const { mesh } of this.ramparts) mesh.geometry.dispose();
    for (const material of this.materials) material.dispose();
    for (const d of this.territoryDisposables) d.dispose();
    this.lanterns.dispose();
    this.grass?.dispose();
    this.signals?.dispose();
    this.shore?.dispose();
    this.bridgePieces.dispose();
  }
}
