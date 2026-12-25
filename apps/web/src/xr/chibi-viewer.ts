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
import { ChibiEffects, EFFECT } from './chibi-effects';
import { ChibiPlayer, type ChibiMove } from './chibi-player';
import { FrameBudget } from './chibi-quality';

export type { ChibiMove } from './chibi-player';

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

  const holder = new Group();
  stage.add(holder);
  const loader = new GLTFLoader();
  let shown: Object3D | null = null;
  let tris: number | null = null;
  let player: ChibiPlayer | null = null;
  let effects: ChibiEffects | null = null;
  const budget = new FrameBudget();
  let speed = 1;
  let radius = 1;
  let request = 0;
  let disposed = false;
  let frame = 0;
  let before = 0;
  let moving = false;

  const render = (): void => {
    if (disposed || frame) return;
    frame = requestAnimationFrame((now) => {
      frame = 0;
      if (disposed) return;
      if (moving && player) {
        const passed = Math.max(0, (now - before) / 1000);
        moving = player.update(Math.min(MAX_STEP_S, passed) * speed);
        setStudio(effects?.show(player.current, player.time) ?? 0);
        const step = budget.add(passed);
        if (step === 'pixels') renderer.setPixelRatio(1);
        else if (step === 'shadows') key.castShadow = false;
        const shake = player.shake();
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

  const setSide = (side: ChibiSide): void => {
    const a = SIDES[side] * DEG;
    // On a phone held upright the width is what is short.
    const room = Math.max(player ? ACTION_ROOM : 1.05, 1.15 / camera.aspect);
    const distance = (radius / Math.sin((camera.fov * DEG) / 2)) * room;
    camera.position.set(Math.sin(a) * distance, controls.target.y + radius * 0.25, Math.cos(a) * distance);
    camera.near = distance / 100;
    camera.far = distance * 10;
    camera.updateProjectionMatrix();
    controls.update();
    render();
  };

  const play = (name: string): void => {
    if (!player?.play(name)) return;
    if (!moving) before = performance.now();
    moving = true;
    render();
  };

  const pose = (name: string, seconds: number): void => {
    if (!player?.pose(name, seconds)) return;
    moving = false;
    stage.position.set(0, 0, 0);
    setStudio(effects?.show(name, seconds) ?? 0);
    render();
  };

  const clear = (): void => {
    player?.dispose();
    player = null;
    effects?.dispose();
    effects = null;
    setStudio(0);
    moving = false;
    stage.position.set(0, 0, 0);
    if (!shown) return;
    holder.remove(shown);
    disposeTree(shown);
    shown = null;
    tris = null;
  };

  return {
    async show(url, yawDeg) {
      const mine = ++request;
      let root: Object3D | null = null;
      let clips: AnimationClip[] = [];
      try {
        const file = await loader.loadAsync(url);
        root = file.scene;
        clips = file.animations;
      } catch {
        root = null;
      }
      if (disposed || mine !== request) {
        if (root) disposeTree(root);
        return false;
      }
      clear();
      if (!root) {
        render();
        return false;
      }
      root.rotation.y = yawDeg * DEG;
      root.updateMatrixWorld(true);
      const body = bodyMeshes(root);
      const box = new Box3();
      for (const mesh of body) box.expandByObject(mesh);
      const size = box.getSize(new Vector3());
      const centre = box.getCenter(new Vector3());
      root.position.set(-centre.x, -box.min.y, -centre.z);
      holder.add(root);
      shown = root;
      let count = 0;
      for (const mesh of body) {
        const index = mesh.geometry.index;
        count += (index ? index.count : mesh.geometry.attributes.position!.count) / 3;
      }
      tris = Math.round(count);
      radius = Math.max(size.x, size.y, size.z) * 0.6;
      ground.scale.setScalar(Math.max(size.x, size.z) * (clips.length > 0 ? 4 : 2.4));
      const reach = size.y * (clips.length > 0 ? 1.5 : 0.9);
      key.position.set(0.45, 1, 0.75).multiplyScalar(size.y * 2.2);
      key.target.position.set(0, size.y * 0.5, 0);
      Object.assign(key.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: size.y * 0.3, far: size.y * 5 });
      key.shadow.camera.updateProjectionMatrix();
      key.shadow.normalBias = 0.012 * size.y;
      for (const mesh of body) mesh.castShadow = mesh.receiveShadow = true;
      controls.target.set(0, size.y / 2, 0);
      if (clips.length > 0) {
        // A bone or an effect takes the mesh out of the box it was loaded with.
        root.traverse((node) => (node.frustumCulled = false));
        player = new ChibiPlayer(root, clips, calm, onMove);
        effects = new ChibiEffects(root, clips, size.y);
        const entrance = player.moves.find((m) => m.kind === 'entrance');
        if (!calm) play(entrance?.name ?? player.moves[0]!.name);
      }
      setSide('front');
      return true;
    },
    setSide,
    moves: () => player?.moves ?? [],
    play,
    pose,
    setSpeed(next) {
      speed = Math.min(2, Math.max(0.05, next));
    },
    time: () => player?.time ?? 0,
    triangles: () => tris,
    dispose() {
      disposed = true;
      if (frame) cancelAnimationFrame(frame);
      observer.disconnect();
      controls.removeEventListener('change', render);
      controls.dispose();
      clear();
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
