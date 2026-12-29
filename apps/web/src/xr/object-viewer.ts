/**
 * A small stand-alone 3D viewer for one authored model (object viewer page): the model on a plain ground disc, with the
 * materials it wears in the world (car paint shader, building window shader, polished PBR with the sky reflection), an
 * orbit camera and fixed views of each side. Framework free: the React page mounts it on a container and drives it.
 *
 * Light by design: no world, no music, no animation loop. A frame is drawn only when the camera moves, the model or the
 * paint changes, or the canvas is resized.
 */
import {
  Box3,
  CircleGeometry,
  Color,
  DirectionalLight,
  HemisphereLight,
  InstancedMesh,
  Matrix4,
  Mesh,
  MeshStandardMaterial,
  PerspectiveCamera,
  Scene,
  Vector3,
  WebGLRenderer,
  type BufferGeometry,
  type Material,
} from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { kindOfFile } from './object-catalog';
import { authoredBuildingMaterial } from './shapes/city-materials';
import {
  AUTHORED_BUILDING_SIZE,
  CURVED_BUILDING_MODELS,
  fitBuildingModel,
  isNaturalModel,
  loadModelFile,
  MODELS,
} from './shapes/model-catalog';
import { matterBuilding } from './shapes/matter-building';
import { hasMatter } from './shapes/matter-shading';
import { skyPanorama } from './lighting/sky-panorama';
import { applySky, loadSkyEnvironment, polishedMaterial } from './shapes/polished-materials';

export type ViewerSide = 'front' | 'back' | 'left' | 'right' | 'top' | 'three-quarter';

export interface ObjectViewer {
  /** Shows a model file (`car_sedan`); false when it cannot load. A newer call wins over a pending one. */
  show(file: string): Promise<boolean>;
  /** Body paint of a car (linear RGB 0..1); other models ignore it. */
  setPaint(rgb: readonly [number, number, number]): void;
  /** Puts the camera in front of one side of the model. */
  setSide(side: ViewerSide): void;
  /** Triangle count and size (metres, x y z) of the model shown, or null. */
  stats(): { triangles: number; size: [number, number, number] } | null;
  dispose(): void;
}

// The same gains as the structure view (`structure-view.ts`), so a model looks as bright as in the world.
const POLISH_GAIN = 1.9;
const NATURAL_GAIN = 1.5;
const POLISH_REFLECTION = 2.2;
/** A building is shown at the width of a city lot, its height from its usual proportions (`AUTHORED_BUILDING_SIZE`). */
const BUILDING_WIDTH_M = 20;
const BACKGROUND = new Color('#1b2030');
const GROUND = new Color('#3a3d45');
const DEG = Math.PI / 180;

/** Direction from the model to the camera for each side, before the model's own front is applied (front = +z). */
const SIDES: Readonly<Record<ViewerSide, readonly [number, number, number]>> = {
  front: [0, 0.18, 1],
  back: [0, 0.18, -1],
  left: [-1, 0.18, 0],
  right: [1, 0.18, 0],
  top: [0, 1, 0.001],
  'three-quarter': [0.8, 0.45, 1],
};

interface Shown {
  readonly mesh: InstancedMesh;
  readonly material: Material;
  readonly geometry: BufferGeometry;
  readonly isCar: boolean;
  /** Front of the model: +z (cars, buildings) or +x (models built nose toward +x). */
  readonly front: 'x' | 'z';
}

export function createObjectViewer(container: HTMLElement): ObjectViewer {
  const renderer = new WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  container.appendChild(renderer.domElement);
  renderer.domElement.style.display = 'block';
  renderer.domElement.style.width = '100%';
  renderer.domElement.style.height = '100%';

  const scene = new Scene();
  scene.background = BACKGROUND;
  const camera = new PerspectiveCamera(35, 1, 0.05, 2000);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = false; // no animation loop: the view moves only while the pointer does
  controls.maxPolarAngle = 89 * DEG;

  scene.add(new HemisphereLight(0xdfe8ff, 0x30343c, 1.3));
  const sun = new DirectionalLight(0xffffff, 2.4);
  sun.position.set(3, 6, 4);
  scene.add(sun);
  const groundMaterial = new MeshStandardMaterial({ color: GROUND, roughness: 0.92 });
  const ground = new Mesh(new CircleGeometry(1, 64), groundMaterial);
  ground.rotation.x = -Math.PI / 2;
  scene.add(ground);

  let sky: Awaited<ReturnType<typeof loadSkyEnvironment>> = null;
  let shown: Shown | null = null;
  let paint: readonly [number, number, number] = [0.62, 0.64, 0.68];
  let request = 0;
  let disposed = false;
  let frame = 0;

  const render = (): void => {
    if (disposed || frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      if (!disposed) renderer.render(scene, camera);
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

  void loadSkyEnvironment().then((texture) => {
    sky = texture;
    if (!texture || disposed || !shown) return;
    if ((shown.material as MeshStandardMaterial).isMeshStandardMaterial) applySky(shown.material as MeshStandardMaterial, texture);
    render();
  });

  const box = new Box3();
  const size = new Vector3();
  const centre = new Vector3();

  const colourOf = (kind: string, isCar: boolean, out: Color): Color => {
    if (isCar) return out.setRGB(paint[0], paint[1], paint[2]);
    if (kind === 'building') return out.setRGB(1, 1, 1);
    const gain = isNaturalModel(kind) ? NATURAL_GAIN : POLISH_GAIN;
    return out.setRGB(gain, gain, gain);
  };

  const setSide = (side: ViewerSide): void => {
    if (!shown) return;
    const d = SIDES[side];
    // models built nose toward +x: their front is +x, so every side turns a quarter
    const dir = shown.front === 'x' ? new Vector3(d[2], d[1], -d[0]) : new Vector3(d[0], d[1], d[2]);
    const radius = size.length() * 0.5; // bounding sphere of the box: the whole model stays in view from any side
    const distance = radius / Math.sin((camera.fov * DEG) / 2) * 1.05;
    controls.target.copy(centre);
    camera.position.copy(centre).addScaledVector(dir.normalize(), distance);
    camera.near = Math.max(0.01, distance / 200);
    camera.far = distance * 50;
    camera.updateProjectionMatrix();
    controls.minDistance = radius * 0.6;
    controls.maxDistance = distance * 6;
    controls.update();
    render();
  };

  const clear = (): void => {
    if (!shown) return;
    scene.remove(shown.mesh);
    shown.mesh.dispose();
    shown.material.dispose();
    shown.geometry.dispose();
    shown = null;
  };

  return {
    async show(file) {
      const mine = ++request;
      const raw = await loadModelFile(file);
      if (disposed || mine !== request) return false;
      if (!raw) {
        clear();
        render();
        return false;
      }
      clear();
      const kind = kindOfFile(file);
      const isCar = kind === 'car';
      const building = kind === 'building';
      const made = building && hasMatter(raw) ? matterBuilding(raw, { value: 0 }) : null;
      const geometry = made ? made.layers[0]!.geometry : building ? fitBuildingModel(raw) : raw.clone();
      if (!building) {
        // base on the ground, centred
        geometry.computeBoundingBox();
        const b = geometry.boundingBox!;
        geometry.translate(-(b.min.x + b.max.x) / 2, -b.min.y, -(b.min.z + b.max.z) / 2);
      }
      const material = made
        ? (made.layers[0]!.material as MeshStandardMaterial)
        : building
        ? authoredBuildingMaterial(CURVED_BUILDING_MODELS.has(file))
        : polishedMaterial(kind, geometry.hasAttribute('color'), sky, POLISH_REFLECTION);
      const mesh = new InstancedMesh(geometry, material, 1);
      const scale = made ? new Vector3(made.side, made.height, made.side) : building ? buildingScale(file) : new Vector3(1, 1, 1);
      mesh.setMatrixAt(0, new Matrix4().makeScale(scale.x, scale.y, scale.z));
      mesh.setColorAt(0, colourOf(kind, isCar, new Color()));
      mesh.frustumCulled = false;
      scene.add(mesh);
      for (const layer of made?.layers.slice(1) ?? []) { // its leaves, its panes
        const more = new InstancedMesh(layer.geometry, layer.material, 1);
        more.setMatrixAt(0, new Matrix4().makeScale(scale.x, scale.y, scale.z));
        more.frustumCulled = false;
        mesh.add(more); // goes away with it
      }
      const front = building || isCar || MODELS[kind]?.forward === 'z' ? 'z' : 'x';
      shown = { mesh, material, geometry, isCar, front };
      geometry.computeBoundingBox();
      box.copy(geometry.boundingBox!).applyMatrix4(new Matrix4().makeScale(scale.x, scale.y, scale.z));
      box.getSize(size);
      box.getCenter(centre);
      ground.scale.setScalar(Math.max(size.x, size.z) * 2.2);
      setSide('three-quarter');
      return true;
    },
    setPaint(rgb) {
      paint = rgb;
      if (!shown?.isCar) return;
      shown.mesh.setColorAt(0, new Color(rgb[0], rgb[1], rgb[2]));
      shown.mesh.instanceColor!.needsUpdate = true;
      render();
    },
    setSide,
    stats() {
      if (!shown) return null;
      const g = shown.geometry;
      const triangles = (g.index ? g.index.count : g.getAttribute('position').count) / 3;
      return { triangles, size: [size.x, size.y, size.z] };
    },
    dispose() {
      disposed = true;
      if (frame) cancelAnimationFrame(frame);
      observer.disconnect();
      controls.dispose();
      clear();
      ground.geometry.dispose();
      groundMaterial.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    },
  };
}

/** Instance scale of a building model (fitted to a unit box): a lot's width, its usual height. */
function buildingScale(file: string): Vector3 {
  const s = AUTHORED_BUILDING_SIZE[file];
  const aspect = s ? (s.minAspect + s.maxAspect) / 2 : 2;
  return new Vector3(BUILDING_WIDTH_M, BUILDING_WIDTH_M * aspect, BUILDING_WIDTH_M);
}
