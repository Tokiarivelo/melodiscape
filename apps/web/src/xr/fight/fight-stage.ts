/**
 * The stage of a duel: two fighters and one place, seen from the side. It draws a `DuelState` and knows nothing of who wrote it. All it needs is made, compiled and sent to the graphics
 * card before the first picture is shown (`warm`): a blow never waits for anything. Everything is given back by `dispose`.
 */
import {
  Color,
  DirectionalLight,
  Group,
  HemisphereLight,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  NeutralToneMapping,
  PCFShadowMap,
  PerspectiveCamera,
  PMREMGenerator,
  Scene,
  ShadowMaterial,
  WebGLRenderer,
  type Material,
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { DUEL_FOV, framed, sideView, type SideView } from '../../engine/duel/side-view';
import type { Shot } from '../../engine/duel/fight-camera';
import type { DuelState, FighterFacts, FighterState, Pair } from '../../engine/duel/types';
import { ChibiSet, SET_REACH } from '../chibi-set';
import { deviceOf, type DeviceGrade } from '../device-grade';
import { disposeTree } from '../dispose-tree';
import { softDisc } from '../soft-disc';
import { BASIS_TRANSCODER_PATH } from '../textures/surface-texture';
import { Fighter } from './fighter';
import { fightQuality, type FightQuality } from './fight-quality';
import { FightRatio, LATE_MS } from './fight-ratio';
import { FightRuin } from './fight-ruin';
import { FightSparks } from './fight-sparks';
import { FightZones } from './fight-zones';
import { PictureLoop } from './picture-loop';

export interface FighterSource {
  readonly url: string;
  /** Degrees that make its face look at us. */
  readonly yaw: number;
  /** The file of its short moves; without it only its great moves can be shown. */
  readonly moves?: string | null;
}

export interface FightStageOptions {
  /** The grade to draw for, in place of the one read from the device. */
  grade?: DeviceGrade | null;
}

export interface FightStage {
  /** Loads both fighters and their place, and makes everything ready; what their files say of their moves, or null when a fighter could not be read. A place that fails leaves the plain studio. */
  load(fighters: Pair<FighterSource>, place: string | null): Promise<Pair<FighterFacts> | null>;
  /** Draws `now()` at every picture, until `still` or `dispose`. */
  run(now: () => DuelState): void;
  /** Draws one state and stops there; drawn again when the window changes. `gone`: seconds since the one before, for a film made picture by picture. */
  still(state: DuelState, gone?: number): void;
  /** Pixels of the page kept for the controls and the gauges: both fighters stay in what is left. */
  reserve(edges: Edges): void;
  dispose(): void;
}
export interface Edges {
  readonly top: number;
  readonly right: number;
  readonly bottom: number;
  readonly left: number;
}

/** What the stage is worth, written on its element (`data-duel`) when `duel:tell` is sent to it: for the measuring script; nothing of it leaves the page. */
export interface FightTold extends FightQuality {
  readonly gpu: string;
  readonly grade: DeviceGrade;
  readonly ratio: number;
  /** The most seen in one picture since the start. */
  readonly triangles: number;
  readonly calls: number;
  /** Triangles of one body. */
  readonly body: number;
  /** Pictures shown and pictures that came late, by what both fighters did; how many times the size of the picture changed. */
  readonly pictures: Readonly<Record<string, readonly [shown: number, late: number]>>;
  readonly resized: number;
}

/** The light of the gallery (`chibi-viewer.ts`), so that a fighter looks the same in both. */
const STUDIO = { room: 0.45, sky: 0.45, key: 1.75, rim: 1.1, back: 0.7 } as const;
const DARKEST = 0.26;
const DARKEST_ROOM = 0.55;
const BACKGROUND = 0x1c1d22;
const GROUND = 0x34363f;
const KEY_LIGHT = 0xfff6ea;
const RIM_LIGHT = 0xbfd4ff;
/** Radius of the spot under a fighter without shadows, and how much it hides; both in heights. */
const SPOT = { radius: 0.42, dark: 0.55, gone: 0.9 } as const;
/** Where moves are looked at while everything is made ready, in shares of their length. */
const WARM = [0.25, 0.5] as const;
/** Moves during which the size of the picture may change, and how fast the camera follows (share of the way in a second, about). */
const CALM: ReadonlySet<string> = new Set(['idle', 'ready', 'walk', 'walk_back', 'victory']);
const FOLLOWS = 14;
const SHOT_FOLLOWS = 7;
/** Somebody who flies is followed at once. */
const CAUGHT: ReadonlySet<string> = new Set(['down', 'slam', 'spun', 'bounce', 'flung', 'floored']);
const DEG = Math.PI / 180;
/** Black above and below in a shot that tells, share of the height each. */
const BARS = 0.075;
const LYING = 0.62;
const ease = (from: number, to: number, share: number): number => from + (to - from) * share;
/** A picture later than this is a page that was hidden. */
const HIDDEN_MS = 1500;

function gpuOf(renderer: WebGLRenderer): string {
  const gl = renderer.getContext();
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  return String((info && gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) ?? '');
}

export function createFightStage(container: HTMLElement, { grade: asked = null }: FightStageOptions = {}): FightStage {
  const renderer = new WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  const gpu = gpuOf(renderer);
  const grade = asked ?? deviceOf(gpu).grade;
  const quality = fightQuality(grade);
  renderer.toneMapping = NeutralToneMapping;
  renderer.shadowMap.enabled = quality.shadows > 0;
  renderer.shadowMap.type = PCFShadowMap;
  Object.assign(renderer.domElement.style, { display: 'block', width: '100%', height: '100%', visibility: 'hidden' });
  container.appendChild(renderer.domElement);

  const bars = ['top', 'bottom'].map((side) => {
    const bar = document.createElement('div');
    Object.assign(bar.style, { position: 'absolute', left: '0', right: '0', [side]: '0', height: `${100 * BARS}%`, background: '#000', transformOrigin: side, transform: 'scaleY(0)', pointerEvents: 'none' });
    container.appendChild(bar);
    return bar;
  });
  let barred = 0;
  const screens = (shot: Shot | null): void => {
    const wanted = Math.round((shot?.bars ?? 0) * 200) / 200;
    if (wanted === barred) return;
    barred = wanted;
    for (const bar of bars) bar.style.transform = `scaleY(${wanted})`;
  };

  const scene = new Scene();
  scene.background = new Color(BACKGROUND);
  const pmrem = new PMREMGenerator(renderer);
  const room = new RoomEnvironment();
  const environment = pmrem.fromScene(room, 0.04);
  scene.environment = environment.texture;
  room.dispose();
  pmrem.dispose();
  const sky = new HemisphereLight(0xffffff, 0x303038);
  const key = new DirectionalLight(KEY_LIGHT);
  const rim = new DirectionalLight(RIM_LIGHT);
  rim.position.set(-2, 2.5, -3);
  key.castShadow = quality.shadows > 0;
  key.shadow.mapSize.setScalar(Math.max(1, quality.shadows));
  key.shadow.radius = 3;
  scene.add(sky, key, key.target, rim);

  const disc = softDisc(48, 8);
  const plain = new MeshStandardMaterial({ color: GROUND, roughness: 0.95, transparent: true, vertexColors: true, depthWrite: false });
  const cast = new ShadowMaterial({ opacity: 0.5, transparent: true, depthWrite: false });
  const ground = new Mesh<typeof disc, Material>(disc, plain);
  ground.rotation.x = -Math.PI / 2;
  ground.renderOrder = -1;
  ground.receiveShadow = true;
  scene.add(ground);
  const spots = [0, 1].map(() => {
    const spot = new Mesh(disc, new MeshBasicMaterial({ color: 0x000000, transparent: true, vertexColors: true, depthWrite: false, toneMapped: false }));
    spot.rotation.x = -Math.PI / 2;
    spot.renderOrder = -0.9;
    spot.visible = false;
    scene.add(spot);
    return spot;
  });
  const ring = new Group();
  const sparks = new FightSparks();
  const zones = new FightZones();
  const ruin = new FightRuin(quality.shadows > 0 ? undefined : 8);
  scene.add(ring, ruin.group, sparks.mesh, zones.group);
  const camera = new PerspectiveCamera(DUEL_FOV, 1, 0.05, 100);
  const pictures = new KTX2Loader().setTranscoderPath(BASIS_TRANSCODER_PATH).detectSupport(renderer);
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).setKTX2Loader(pictures);

  let fighters: Pair<Fighter> | null = null;
  let place: ChibiSet | null = null;
  let height = 1;
  let request = 0;
  let disposed = false;
  let before = 0;
  let now: (() => DuelState) | null = null;
  let last: DuelState | null = null;
  let pixels = new FightRatio({ screen: 1, points: 1, grade });
  /** What the camera looks at: it follows a fighter who comes out behind the other one, it does not jump. */
  let looked: { left: number; right: number; high: number } | null = null;
  /** Where the camera is: it melts from one shot to the next. */
  let filmed: (SideView & { readonly roll: number; readonly cut: number }) | null = null;
  const most = { triangles: 0, calls: 0 };
  let resized = 0;
  let edges: Edges = { top: 0, right: 0, bottom: 0, left: 0 };
  /** Width of what is left for a height of 1. */
  let free = 1;
  const paced = new Map<string, [number, number]>();

  const tell = (): void => {
    const told: FightTold = { ...quality, gpu, grade, ratio: renderer.getPixelRatio(), ...most, body: fighters?.[0].triangles() ?? 0, pictures: Object.fromEntries(paced), resized };
    container.dataset.duel = JSON.stringify(told);
  };
  container.addEventListener('duel:tell', tell);

  const light = (dark: number): void => {
    const left = 1 - (1 - DARKEST) * dark;
    scene.environmentIntensity = STUDIO.room * (1 - (1 - DARKEST_ROOM) * dark);
    sky.intensity = STUDIO.sky * left;
    key.intensity = STUDIO.key * left;
    rim.intensity = STUDIO.rim * left;
    place?.dim(dark);
  };

  /** `gone`: seconds since the picture before; null for a picture alone. */
  const draw = (state: DuelState, gone: number | null = null): void => {
    if (!fighters) return;
    last = state;
    let dark = 0;
    fighters.forEach((fighter, i) => {
      dark = Math.max(dark, fighter.show(state.fighters[i]!, height));
      const spot = spots[i]!;
      if (quality.shadows > 0) return;
      const high = Math.max(0, fighter.over.y / height - 0.3);
      const left = Math.max(0, 1 - high / SPOT.gone);
      spot.position.set(fighter.over.x, 0.004 * height, fighter.over.z);
      spot.scale.setScalar(SPOT.radius * height * (1 + 0.4 * high));
      spot.material.opacity = SPOT.dark * left;
      spot.visible = left > 0;
    });
    light(dark);
    const [a, b] = state.fighters;
    // Somebody who lies takes more room.
    const [first, second] = a.x <= b.x ? [a, b] : [b, a];
    const wanted = { left: first.x - (CAUGHT.has(first.move) ? LYING : 0), right: second.x + (CAUGHT.has(second.move) ? LYING : 0), high: Math.max(a.y, b.y) };
    const near = gone === null || !looked ? 1 : 1 - Math.exp(-FOLLOWS * gone);
    looked = { left: ease(looked?.left ?? 0, wanted.left, near), right: ease(looked?.right ?? 0, wanted.right, near), high: ease(looked?.high ?? 0, wanted.high, near) };
    const plain = sideView(looked.left, looked.right, free, looked.high);
    const { shot } = state;
    const asked = shot ? framed(plain, shot, shot.share, free) : plain;
    const melts = gone !== null && filmed && !(shot && shot.cut > 0 && shot.cut !== filmed.cut);
    const way = melts ? 1 - Math.exp(-(shot && shot.share === 1 && !state.fighters.some((f) => CAUGHT.has(f.move)) ? SHOT_FOLLOWS : FOLLOWS) * gone) : 1;
    const mixed = (from: SideView['eye'], end: SideView['eye']): SideView['eye'] => [ease(from[0], end[0], way), ease(from[1], end[1], way), ease(from[2], end[2], way)];
    filmed = { eye: mixed(filmed?.eye ?? asked.eye, asked.eye), look: mixed(filmed?.look ?? asked.look, asked.look), roll: ease(filmed?.roll ?? 0, shot?.roll ?? 0, way), cut: shot?.cut ?? 0 };
    const { eye, look } = filmed;
    const { x, y } = state.shake;
    camera.position.set((eye[0] + x) * height, (eye[1] + y) * height, eye[2] * height);
    camera.lookAt((look[0] + x) * height, (look[1] + y) * height, look[2] * height);
    camera.rotateZ(filmed.roll * DEG);
    screens(shot);
    sparks.show(state.spark, height, camera);
    zones.show(state.zones, height);
    ruin.show(state, camera);
    renderer.render(scene, camera);
    const { triangles, calls } = renderer.info.render;
    most.triangles = Math.max(triangles, most.triangles);
    most.calls = Math.max(calls, most.calls);
  };

  const resize = (): void => {
    const w = Math.max(1, container.clientWidth);
    const h = Math.max(1, container.clientHeight);
    renderer.setSize(w, h, false);
    place?.sharpen((h * renderer.getPixelRatio()) / 2);
    camera.aspect = w / h;
    // The angle told by `side-view.ts` is that of the free part; the whole page sees more, and its middle is elsewhere.
    const [wide, high] = [Math.max(0.3 * w, w - edges.left - edges.right), Math.max(0.3 * h, h - edges.top - edges.bottom)];
    free = wide / high;
    camera.fov = (360 / Math.PI) * Math.atan((Math.tan((DUEL_FOV * Math.PI) / 360) * h) / high);
    camera.setViewOffset(w, h, (edges.right - edges.left) / 2, (edges.bottom - edges.top) / 2, w, h);
    camera.updateProjectionMatrix();
    if (last && !now) draw(last);
  };
  const sharpen = (ratio: number): void => {
    renderer.setPixelRatio(ratio);
    resized++;
    resize();
  };
  const size = new ResizeObserver(() => {
    const points = container.clientWidth * container.clientHeight;
    if (points <= 0) return;
    pixels = new FightRatio({ screen: window.devicePixelRatio, points, grade, last: last ? pixels.ratio : null });
    sharpen(pixels.ratio);
  });
  size.observe(container);

  /** Told by the picture before: it is the one that took the time. */
  const count = (gone: number): void => {
    if (!last) return;
    const doing = last.fighters.map((f) => f.move).join('+');
    const row = paced.get(doing) ?? [0, 0];
    row[0]++;
    if (gone > LATE_MS) row[1]++;
    paced.set(doing, row);
  };

  const loop = new PictureLoop((at) => {
    if (disposed || !now) return false;
    const state = now();
    const gone = at - before;
    before = at;
    if (gone > 0 && gone < HIDDEN_MS) {
      place?.update(gone / 1000);
      count(gone);
      if (last?.fighters.some((f) => !CALM.has(f.move))) pixels.frame(gone);
    }
    // Another size of picture is asked of the card between two exchanges only.
    if (state.fighters.every((f) => CALM.has(f.move))) {
      const wanted = pixels.rest();
      if (wanted !== null) sharpen(wanted);
    }
    draw(state, gone / 1000);
    return true;
  });

  const clear = (): void => {
    fighters?.forEach((f) => f.dispose());
    fighters = null;
    place?.dispose();
    place = null;
    looked = filmed = null;
    last = null;
    now = null;
  };

  /** Shows every move once behind the curtain: programs compiled, points and pictures on the card. */
  const warm = async (pair: Pair<Fighter>): Promise<void> => {
    for (const fighter of pair) for (const picture of fighter.pictures()) renderer.initTexture(picture);
    await renderer.compileAsync(scene, camera);
    const stand = (x: number, turn: number): Omit<FighterState, 'move' | 't' | 'y'> => ({ from: null, mix: 1, x, turn });
    const names = new Set(pair.flatMap((f) => f.great));
    for (const move of names) {
      for (const share of WARM) {
        if (disposed || fighters !== pair) return;
        const at = pair.map((f, i) => ({ ...stand(i ? 0.6 : -0.6, i ? -90 : 90), y: 0, move, t: share * (f.facts.moves.find((m) => m.name === move)?.seconds ?? 0) }));
        draw({ fighters: [at[0]!, at[1]!], shake: { x: 0, y: 0 }, spark: { kind: 'struck', x: 0, y: 0.5, age: 0.05, power: 0.5 }, shot: null, ruins: [{ x: 0, power: 0.8, age: 0.1, seed: 0.3 }], heaps: [[], []] });
      }
      await new Promise((next) => setTimeout(next)); // arch-allow: timer — lets the page breathe while loading, before the fight has a time
    }
    last = null;
    most.triangles = most.calls = 0;
  };

  const settle = (): void => {
    height = fighters ? Math.max(fighters[0].height, fighters[1].height) : 1;
    ground.scale.setScalar(6 * height);
    ground.position.y = 0;
    ground.material = place ? cast : plain;
    ground.visible = !place || quality.shadows > 0;
    camera.near = 0.2 * height;
    camera.far = SET_REACH * height;
    key.position.set(0.45, 1, 0.75).multiplyScalar(height * 2.6);
    key.target.position.set(0, 0.5 * height, 0);
    const reach = 1.6 * height;
    Object.assign(key.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 0.3 * height, far: 6 * height });
    key.shadow.camera.updateProjectionMatrix();
    key.shadow.normalBias = 0.012 * height;
    key.color.setHex(KEY_LIGHT);
    rim.color.setHex(RIM_LIGHT);
    ruin.fit(height, place?.told.ground ?? null, place?.told.name);
    if (!place) return;
    place.fit(height);
    // A fighter is lit by where it is.
    const { key: from, rim: edge } = place.told.lamps;
    if (from) key.color.lerp(new Color(...from), 0.7);
    if (edge) rim.color.lerp(new Color(...edge), 0.85);
  };

  return {
    async load(sources, placeUrl) {
      const mine = ++request;
      loop.stop();
      renderer.domElement.style.visibility = 'hidden';
      clear();
      const [a, b, set] = await Promise.all([
        Fighter.load(sources[0].url, sources[0].yaw, loader, quality, sources[0].moves),
        Fighter.load(sources[1].url, sources[1].yaw, loader, quality, sources[1].moves),
        placeUrl ? ChibiSet.load(placeUrl, loader) : null,
      ]);
      if (disposed || mine !== request || !a || !b) {
        a?.dispose();
        b?.dispose();
        set?.dispose();
        return null;
      }
      const pair: Pair<Fighter> = [a, b];
      fighters = pair;
      place = set;
      ring.add(a.holder, b.holder);
      if (place) scene.add(place.group);
      settle();
      resize();
      await warm(pair);
      if (disposed || mine !== request) return null;
      renderer.domElement.style.visibility = 'visible';
      return [a.facts, b.facts];
    },
    run(next) {
      if (disposed) return;
      now = next;
      before = performance.now();
      loop.start();
    },
    still(state, gone) {
      now = null;
      loop.stop();
      if (!disposed) draw(state, gone ?? null);
    },
    reserve(next) {
      edges = next;
      if (!disposed) resize();
    },
    dispose() {
      if (disposed) return;
      disposed = true;
      loop.stop();
      size.disconnect();
      container.removeEventListener('duel:tell', tell);
      clear();
      disc.dispose();
      sparks.dispose();
      ruin.dispose();
      zones.dispose();
      for (const matter of [plain, cast, ...spots.map((s) => s.material)]) matter.dispose();
      key.dispose();
      sky.dispose();
      rim.dispose();
      environment.dispose();
      pictures.dispose();
      disposeTree(scene);
      renderer.dispose();
      renderer.forceContextLoss();
      renderer.domElement.remove();
      for (const bar of bars) bar.remove();
      delete container.dataset.duel;
    },
  };
}
