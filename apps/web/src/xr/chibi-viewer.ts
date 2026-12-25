/**
 * Chibi gallery viewer: one GLB from the moderators' gallery on a studio stage (orbit, front/back/side views).
 * Rendered on demand: the view changes only when the pointer, a view button or a resize does, except while an animated
 * figure moves (`chibi-player`).
 */
import {
  Box3,
  CircleGeometry,
  Color,
  DirectionalLight,
  Group,
  HemisphereLight,
  Mesh,
  MeshStandardMaterial,
  PerspectiveCamera,
  PMREMGenerator,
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
import { ChibiPlayer, type ChibiMove } from './chibi-player';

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
  /** Triangles of the shown model, or null. */
  triangles(): number | null;
  dispose(): void;
}

const DEG = Math.PI / 180;
const SIDES: Readonly<Record<ChibiSide, number>> = { front: 0, 'three-quarter': 35, side: 90, back: 180 };
const BACKGROUND = new Color(0x1c1d22);
const GROUND = new Color(0x2a2c33);
/** Effects of a move are separate meshes named `fx_...`: they do not count in the figure's size or triangles. */
const EFFECT = /^fx_/;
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
  renderer.domElement.style.display = 'block';
  renderer.domElement.style.width = '100%';
  renderer.domElement.style.height = '100%';
  container.appendChild(renderer.domElement);

  const scene = new Scene();
  scene.background = BACKGROUND;
  const pmrem = new PMREMGenerator(renderer);
  const room = new RoomEnvironment();
  const environment = pmrem.fromScene(room, 0.04).texture;
  scene.environment = environment;
  scene.add(new HemisphereLight(0xffffff, 0x303038, 0.6));
  const key = new DirectionalLight(0xffffff, 1.6);
  key.position.set(2, 4, 3);
  scene.add(key);
  const groundMaterial = new MeshStandardMaterial({ color: GROUND, roughness: 0.95 });
  const ground = new Mesh(new CircleGeometry(1, 64), groundMaterial);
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
        moving = player.update(Math.min(MAX_STEP_S, Math.max(0, (now - before) / 1000)));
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
    const distance = (radius / Math.sin((camera.fov * DEG) / 2)) * (player ? ACTION_ROOM : 1.05);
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

  const clear = (): void => {
    player?.dispose();
    player = null;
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
      ground.scale.setScalar(Math.max(size.x, size.z) * 1.6);
      controls.target.set(0, size.y / 2, 0);
      if (clips.length > 0) {
        // A bone or an effect takes the mesh out of the box it was loaded with.
        root.traverse((node) => (node.frustumCulled = false));
        player = new ChibiPlayer(root, clips, calm, onMove);
        const entrance = player.moves.find((m) => m.kind === 'entrance');
        if (!calm) play(entrance?.name ?? player.moves[0]!.name);
      }
      setSide('front');
      return true;
    },
    setSide,
    moves: () => player?.moves ?? [],
    play,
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
