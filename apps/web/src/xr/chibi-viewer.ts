/**
 * Chibi gallery viewer: one GLB from the moderators' gallery on a studio stage (orbit, front/back/side views).
 * Rendered on demand: the view changes only when the pointer, a view button or a resize does, except while an animated
 * figure moves (`chibi-player`).
 */
import {
  Box3,
  Color,
  DirectionalLight,
  Float32BufferAttribute,
  Group,
  HemisphereLight,
  Mesh,
  MeshStandardMaterial,
  NeutralToneMapping,
  PCFShadowMap,
  PerspectiveCamera,
  PMREMGenerator,
  RingGeometry,
  Scene,
  Vector3,
  WebGLRenderer,
  type AnimationClip,
  type Material,
  type Object3D,
  type Texture,
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { duelPlace, reactionsOf, stepBack, type DuelPlace, type Reaction } from './chibi-duel';
import { ChibiEffects, EFFECT } from './chibi-effects';
import { ChibiPlayer, type ChibiMove } from './chibi-player';
import { FrameBudget } from './chibi-quality';
import { ChibiWardrobe, readWear, WEAR_SLOTS, type Outfit, type WearPack, type WearSlot } from './chibi-wardrobe';

export type { ChibiMove } from './chibi-player';

/** What one slot is given: the address of a file of pieces, `none`, or `own`; a colour (`#rrggbb`) for its main cloth. */
export interface DressChoice {
  from: string;
  colour: string | null;
}

export interface DressRequest {
  /** The file of pieces of the figure on stage: its measures. */
  own: string;
  slots: Partial<Record<WearSlot, DressChoice>>;
  /** The file whose hair goes on a skull that has none under its helmet. */
  hair: string | null;
}

export type ChibiSide = 'front' | 'three-quarter' | 'side' | 'back';

export interface ChibiViewerOptions {
  /** Reduced motion: no guard loop, no shake; a move plays only when asked. */
  calm?: boolean;
  /** The move being played, null between two moves. */
  onMove?(name: string | null): void;
}

export interface ChibiViewer {
  /** Loads `url` (same-origin, the session cookie goes with it), turned by `yawDeg` so its face looks at `front`. */
  show(url: string, yawDeg: number): Promise<boolean>;
  /** Puts an opponent in front of the figure, who takes the blows; null sends them away. Kept when another figure is shown. */
  setRival(url: string | null, yawDeg: number): Promise<boolean>;
  /** Dresses the figure on stage; null gives its own clothes back. False when a file could not be read. Forgotten when another figure is shown. */
  dress(request: DressRequest | null): Promise<boolean>;
  setSide(side: ChibiSide): void;
  /** The moves of the shown model (none for a still figurine). */
  moves(): ChibiMove[];
  play(name: string): void;
  /** Holds a move still at `seconds`, to look at one moment of it. */
  pose(name: string, seconds: number): void;
  /** 1 is the real speed; 0.3 a slow motion. */
  setSpeed(speed: number): void;
  /** Where the move on stage is, in seconds. */
  time(): number;
  /** Triangles of the shown model, or null. */
  triangles(): number | null;
  dispose(): void;
}

const DEG = Math.PI / 180;
const UP = new Vector3(0, 1, 0);
const SIDES: Readonly<Record<ChibiSide, number>> = { front: 0, 'three-quarter': 35, side: 90, back: 180 };
const BACKGROUND = new Color(0x1c1d22);
const NIGHT = new Color(0x05060a);
const GROUND = new Color(0x34363f);
/** The studio: room light, sky light, key lamp, rim lamp. They go down together when a power is played. */
const STUDIO = { room: 0.45, sky: 0.45, key: 1.75, rim: 1.1 } as const;
/** What is left of the studio when a move asks for the dark: the figure stays readable. */
const DARKEST = 0.26;
/** Steel lives on what it reflects: the room goes down less than the lamps. */
const DARKEST_ROOM = 0.55;
const SHADOW_MAP = 1024;
/** An animated figure needs room around it. */
const ACTION_ROOM = 1.55;
const MAX_STEP_S = 0.05;
/** Two figures need more room than one. */
const DUEL_ROOM = 1.3;
/** How fast the opponent and the ring go to their places, and how fast a push dies out (per second). */
const PLACE_RATE = 9;
const PUSH_RATE = 3.2;

/** A loaded figure: its place on the ring, its moves and its effects. */
interface Figure {
  root: Object3D;
  holder: Group;
  size: Vector3;
  triangles: number;
  player: ChibiPlayer | null;
  effects: ChibiEffects | null;
  wardrobe: ChibiWardrobe | null;
}

function bodyMeshes(root: Object3D): Mesh[] {
  const found: Mesh[] = [];
  root.traverse((node) => {
    if ((node as Mesh).isMesh && !EFFECT.test(node.name) && !EFFECT.test(node.parent?.name ?? '')) found.push(node as Mesh);
  });
  return found;
}

/** A disc of radius 1 that fades out: no edge of the stage to be seen. */
function groundGeometry(): RingGeometry {
  const geometry = new RingGeometry(0.001, 1, 72, 14);
  const position = geometry.attributes.position!;
  const colors = new Float32Array(position.count * 4);
  for (let i = 0; i < position.count; i++) {
    const r = Math.min(1, Math.hypot(position.getX(i), position.getY(i)));
    const edge = Math.min(1, (1 - r) / 0.7);
    colors.set([1, 1, 1, edge * edge * (3 - 2 * edge)], i * 4);
  }
  geometry.setAttribute('color', new Float32BufferAttribute(colors, 4));
  return geometry;
}

function disposeTree(root: Object3D): void {
  root.traverse((node) => {
    const mesh = node as Mesh;
    if (!mesh.isMesh) return;
    mesh.geometry.dispose();
    const materials: Material[] = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const material of materials) {
      for (const value of Object.values(material)) {
        if ((value as Texture | null)?.isTexture) (value as Texture).dispose();
      }
      material.dispose();
    }
  });
}

export function createChibiViewer(container: HTMLElement, { calm = false, onMove }: ChibiViewerOptions = {}): ChibiViewer {
  const renderer = new WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  renderer.toneMapping = NeutralToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.domElement.style.display = 'block';
  renderer.domElement.style.width = '100%';
  renderer.domElement.style.height = '100%';
  container.appendChild(renderer.domElement);

  const scene = new Scene();
  const background = BACKGROUND.clone();
  scene.background = background;
  const pmrem = new PMREMGenerator(renderer);
  const room = new RoomEnvironment();
  const environment = pmrem.fromScene(room, 0.04).texture;
  scene.environment = environment;
  const sky = new HemisphereLight(0xffffff, 0x303038, STUDIO.sky);
  const key = new DirectionalLight(0xfff6ea, STUDIO.key);
  key.castShadow = true;
  key.shadow.mapSize.set(SHADOW_MAP, SHADOW_MAP);
  key.shadow.radius = 4;
  const rim = new DirectionalLight(0xbfd4ff, STUDIO.rim);
  rim.position.set(-2, 2.5, -3);
  scene.add(sky, key, key.target, rim);
  const setStudio = (dark: number): void => {
    const left = 1 - (1 - DARKEST) * dark;
    scene.environmentIntensity = STUDIO.room * (1 - (1 - DARKEST_ROOM) * dark);
    sky.intensity = STUDIO.sky * left;
    key.intensity = STUDIO.key * left;
    rim.intensity = STUDIO.rim * left;
    background.lerpColors(BACKGROUND, NIGHT, dark);
  };
  setStudio(0);
  const groundMaterial = new MeshStandardMaterial({ color: GROUND, roughness: 0.95, transparent: true, vertexColors: true, depthWrite: false });
  const ground = new Mesh(groundGeometry(), groundMaterial);
  ground.receiveShadow = true;
  ground.renderOrder = -1;
  ground.rotation.x = -Math.PI / 2;
  const stage = new Group();
  stage.add(ground);
  scene.add(stage);

  const camera = new PerspectiveCamera(30, 1, 0.01, 100);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = false;
  controls.maxPolarAngle = 95 * DEG;

  /** Turned as a whole: a fight is seen from the side, an entrance from the front. */
  const ring = new Group();
  stage.add(ring);
  const loader = new GLTFLoader();
  let hero: Figure | null = null;
  let rival: Figure | null = null;
  let rivalFile: { url: string; yaw: number } | null = null;
  let place: DuelPlace = duelPlace(undefined);
  let reactions: Reaction[] = [];
  let push = 0;
  const centre = new Vector3();
  let homeY = 0;
  const budget = new FrameBudget();
  let speed = 1;
  let radius = 1;
  let request = 0;
  let rivalRequest = 0;
  let dressRequest = 0;
  /** Files of pieces already read, by address. */
  const packs = new Map<string, Promise<WearPack | null>>();
  let disposed = false;
  let frame = 0;
  let before = 0;
  let moving = false;

  /** Where the opponent and the ring are after `seconds` (Infinity: at once). Without an opponent the ring comes home. */
  const settle = (seconds: number): void => {
    const near = 1 - Math.exp(-PLACE_RATE * seconds);
    push *= Math.exp(-PUSH_RATE * Math.min(seconds, 10));
    ring.rotation.y += ((rival ? place.ring : 0) * DEG - ring.rotation.y) * near;
    if (!rival) {
      ring.position.multiplyScalar(1 - near);
      return;
    }
    const a = place.azimuth * DEG;
    const at = rival.holder.position;
    const far = place.distance + push;
    at.x += (Math.sin(a) * far - at.x) * near;
    at.z += (Math.cos(a) * far - at.z) * near;
    rival.holder.rotation.y = Math.atan2(-at.x, -at.z);
    centre.set(Math.sin(a), 0, Math.cos(a)).applyAxisAngle(UP, ring.rotation.y).multiplyScalar(-place.distance * place.middle);
    ring.position.lerp(centre, near);
  };

  /** Everything that goes with the hero's move; answers whether the opponent still moves. */
  const follow = (seconds: number): boolean => {
    const player = hero?.player;
    if (!hero || !player) return false;
    while (rival?.player && reactions.length > 0 && player.time >= reactions[0]!.t) {
      const next = reactions.shift()!;
      push = next.push;
      rival.player.play(rival.player.clip(next.move) ? next.move : 'hit');
    }
    hero.wardrobe?.update();
    const busy = rival?.player?.update(seconds) ?? false;
    if (rival?.player) rival.effects?.show(rival.player.current, rival.player.time);
    settle(seconds);
    setStudio(hero.effects?.show(player.current, player.time) ?? 0);
    const zoom = 1 / stepBack(player.clip(player.current), player.time);
    if (Math.abs(zoom - camera.zoom) > 1e-4) {
      camera.zoom = zoom;
      camera.updateProjectionMatrix();
    }
    return busy;
  };

  const render = (): void => {
    if (disposed || frame) return;
    frame = requestAnimationFrame((now) => {
      frame = 0;
      if (disposed) return;
      if (moving && hero?.player) {
        const passed = Math.max(0, (now - before) / 1000);
        const step = Math.min(MAX_STEP_S, passed) * speed;
        const alive = hero.player.update(step);
        moving = follow(step) || alive;
        const cut = budget.add(passed);
        if (cut === 'pixels') renderer.setPixelRatio(1);
        else if (cut === 'shadows') key.castShadow = false;
        const shake = hero.player.shake();
        stage.position.set(shake.x * radius, shake.y * radius, 0);
      }
      before = now;
      renderer.render(scene, camera);
      if (moving) render();
    });
  };
  controls.addEventListener('change', render);

  const resize = (): void => {
    const w = Math.max(1, container.clientWidth);
    const h = Math.max(1, container.clientHeight);
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    render();
  };
  const observer = new ResizeObserver(resize);
  observer.observe(container);
  resize();

  let side: ChibiSide = 'front';
  const setSide = (chosen: ChibiSide): void => {
    side = chosen;
    const a = SIDES[side] * DEG;
    // On a phone held upright the width is what is short.
    const room = Math.max(hero?.player ? ACTION_ROOM : 1.05, 1.15 / camera.aspect) * (rival ? DUEL_ROOM : 1);
    const distance = (radius / Math.sin((camera.fov * DEG) / 2)) * room;
    camera.position.set(Math.sin(a) * distance, controls.target.y + radius * 0.25, Math.cos(a) * distance);
    camera.near = distance / 100;
    camera.far = distance * 10;
    camera.updateProjectionMatrix();
    controls.update();
    render();
  };

  /** The opponent's part in a move of the hero. */
  const stageMove = (name: string): void => {
    const clip = hero?.player?.clip(name);
    place = duelPlace(clip);
    reactions = clip ? reactionsOf(clip) : [];
  };

  const start = (): void => {
    if (!moving) before = performance.now();
    moving = true;
    render();
  };

  const play = (name: string): void => {
    if (!hero?.player?.play(name)) return;
    if (calm) rival?.player?.rest();
    stageMove(name);
    start();
  };

  const pose = (name: string, seconds: number): void => {
    if (!hero?.player?.pose(name, seconds)) return;
    moving = false;
    stage.position.set(0, 0, 0);
    stageMove(name);
    const last = reactions.filter((r) => r.t <= seconds).at(-1);
    reactions = [];
    push = last ? last.push * Math.exp(-PUSH_RATE * (seconds - last.t)) : 0;
    const rested = push;
    settle(Infinity);
    push = rested;
    if (rival?.player) {
      const move = last ? (rival.player.clip(last.move) ? last.move : 'hit') : 'idle';
      const after = last ? seconds - last.t : 0;
      rival.player.pose(after < (rival.player.clip(move)?.duration ?? 0) ? move : 'idle', after);
      rival.effects?.show(rival.player.current, rival.player.time);
    }
    follow(0);
    render();
  };

  const load = async (url: string, yawDeg: number, isStale: () => boolean, asRival: boolean): Promise<Figure | null> => {
    let root: Object3D;
    let clips: AnimationClip[];
    try {
      const file = await loader.loadAsync(url);
      root = file.scene;
      clips = file.animations;
    } catch {
      return null;
    }
    if (isStale()) {
      disposeTree(root);
      return null;
    }
    root.rotation.y = yawDeg * DEG;
    root.updateMatrixWorld(true);
    const body = bodyMeshes(root);
    const box = new Box3();
    for (const mesh of body) box.expandByObject(mesh);
    const size = box.getSize(new Vector3());
    const centre = box.getCenter(new Vector3());
    root.position.set(-centre.x, -box.min.y, -centre.z);
    let count = 0;
    for (const mesh of body) {
      const index = mesh.geometry.index;
      count += (index ? index.count : mesh.geometry.attributes.position!.count) / 3;
      mesh.castShadow = mesh.receiveShadow = true;
    }
    const holder = new Group();
    holder.add(root);
    let player: ChibiPlayer | null = null;
    let effects: ChibiEffects | null = null;
    if (clips.length > 0) {
      // A bone or an effect takes the mesh out of the box it was loaded with.
      root.traverse((node) => (node.frustumCulled = false));
      player = new ChibiPlayer(root, clips, calm, asRival ? undefined : heroMoved);
      effects = new ChibiEffects(root, clips, size.y, !asRival);
      effects.show(null, 0);
    }
    return { root, holder, size, triangles: Math.round(count), player, effects, wardrobe: null };
  };

  const heroMoved = (name: string | null): void => {
    if (name === null) {
      reactions = [];
      place = duelPlace(undefined);
    }
    onMove?.(name);
  };

  const drop = (figure: Figure | null): void => {
    if (!figure) return;
    figure.wardrobe?.dispose();
    figure.player?.dispose();
    figure.effects?.dispose();
    ring.remove(figure.holder);
    disposeTree(figure.root);
  };

  const packAt = (url: string): Promise<WearPack | null> => {
    let pack = packs.get(url);
    if (!pack) {
      pack = loader.loadAsync(url).then(
        ({ scene: root }) => {
          const wear = readWear(root);
          root.updateMatrixWorld(true);
          return wear ? { wear, root } : null;
        },
        () => null,
      );
      packs.set(url, pack);
      // A file that failed may be asked again.
      void pack.then((p) => p ?? packs.delete(url));
    }
    return pack;
  };

  const dress = async (request: DressRequest | null): Promise<boolean> => {
    const mine = ++dressRequest;
    const on = hero;
    if (!on?.player) return false;
    if (!request) {
      on.wardrobe?.clear();
      if (on.effects) on.effects.armed = true;
      render();
      return true;
    }
    const files = new Set([request.own, ...(request.hair ? [request.hair] : [])]);
    for (const choice of Object.values(request.slots)) if (choice.from !== 'own' && choice.from !== 'none') files.add(choice.from);
    const read = new Map(await Promise.all([...files].map(async (url) => [url, await packAt(url)] as const)));
    if (disposed || mine !== dressRequest || on !== hero) return false;
    const own = read.get(request.own);
    if (!own) return false;
    on.wardrobe ??= new ChibiWardrobe(on.root, own.wear);
    const outfit: Outfit = {};
    let whole = true;
    for (const slot of WEAR_SLOTS) {
      const choice = request.slots[slot];
      if (!choice) continue;
      const from = choice.from === 'own' || choice.from === 'none' ? choice.from : read.get(choice.from);
      if (from) outfit[slot] = { from, colour: choice.colour };
      else whole = false;
    }
    on.wardrobe.dress(outfit, request.hair ? (read.get(request.hair) ?? null) : null);
    on.wardrobe.update();
    if (on.effects) on.effects.armed = (['prop_r', 'prop_l'] as const).every((s) => (outfit[s]?.from ?? 'own') === 'own');
    render();
    return whole;
  };

  const sendAway = (): void => {
    drop(rival);
    rival = null;
    push = 0;
  };

  const callRival = async (): Promise<boolean> => {
    const mine = ++rivalRequest;
    if (!rivalFile || !hero?.player) return false;
    const { url, yaw } = rivalFile;
    const stale = (): boolean => disposed || mine !== rivalRequest;
    const made = await load(url, yaw, stale, true);
    if (stale()) {
      if (made) drop(made);
      return false;
    }
    sendAway();
    if (!made?.player) {
      drop(made);
      setSide(side);
      return false;
    }
    rival = made;
    ring.add(made.holder);
    made.player.rest();
    const a = place.azimuth * DEG;
    made.holder.position.set(Math.sin(a) * place.distance, 0, Math.cos(a) * place.distance);
    settle(moving ? 0 : Infinity);
    setSide(side);
    if (!calm) start();
    return true;
  };

  return {
    async show(url, yawDeg) {
      const mine = ++request;
      const stale = (): boolean => disposed || mine !== request;
      const made = await load(url, yawDeg, stale, false);
      if (stale()) {
        if (made) drop(made);
        return false;
      }
      rivalRequest++;
      sendAway();
      drop(hero);
      hero = made;
      reactions = [];
      setStudio(0);
      moving = false;
      stage.position.set(0, 0, 0);
      ring.rotation.y = 0;
      ring.position.set(0, 0, 0);
      camera.zoom = 1;
      if (!made) {
        render();
        return false;
      }
      ring.add(made.holder);
      const { size, player } = made;
      radius = Math.max(size.x, size.y, size.z) * 0.6;
      ground.scale.setScalar(Math.max(size.x, size.z) * (player ? 5 : 2.4));
      const reach = size.y * (player ? 1.7 : 0.9);
      key.position.set(0.45, 1, 0.75).multiplyScalar(size.y * 2.2);
      key.target.position.set(0, size.y * 0.5, 0);
      Object.assign(key.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: size.y * 0.3, far: size.y * 5 });
      key.shadow.camera.updateProjectionMatrix();
      key.shadow.normalBias = 0.012 * size.y;
      homeY = size.y / 2;
      controls.target.set(0, homeY, 0);
      place = duelPlace(undefined);
      if (player && !calm) play((player.moves.find((m) => m.kind === 'entrance') ?? player.moves[0]!).name);
      setSide('front');
      if (rivalFile) void callRival();
      return true;
    },
    setRival(url, yawDeg) {
      rivalFile = url === null ? null : { url, yaw: yawDeg };
      if (url !== null) return callRival();
      rivalRequest++;
      sendAway();
      if (hero) setSide(side);
      if (hero?.player && !calm) start();
      return Promise.resolve(true);
    },
    dress,
    setSide,
    moves: () => hero?.player?.moves ?? [],
    play,
    pose,
    setSpeed(next) {
      speed = Math.min(2, Math.max(0.05, next));
    },
    time: () => hero?.player?.time ?? 0,
    triangles: () => hero?.triangles ?? null,
    dispose() {
      disposed = true;
      if (frame) cancelAnimationFrame(frame);
      observer.disconnect();
      controls.removeEventListener('change', render);
      controls.dispose();
      sendAway();
      drop(hero);
      hero = null;
      for (const pack of packs.values()) void pack.then((p) => p && disposeTree(p.root));
      packs.clear();
      ground.geometry.dispose();
      groundMaterial.dispose();
      environment.dispose();
      room.dispose();
      pmrem.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      renderer.domElement.remove();
    },
  };
}
