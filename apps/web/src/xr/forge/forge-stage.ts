/**
 * The forge stage (spec 18): a pedestal under studio lights where a song carves a block into a figure. Framework free:
 * the page mounts it on a container and calls `update(t)` with the audio clock time on every frame; the stage never
 * keeps its own time (requirement 1.5).
 */
import {
  PointLight,
  BoxGeometry,
  BufferAttribute,
  BufferGeometry,
  Color,
  CylinderGeometry,
  DirectionalLight,
  Fog,
  Group,
  HemisphereLight,
  Mesh,
  MeshStandardMaterial,
  PerspectiveCamera,
  Scene,
  Vector2,
  Vector3,
  WebGLRenderer,
  type ShaderMaterial,
} from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { meshCarved } from '../../engine/forge/mesh-carved';
import type { ForgeField } from '../../engine/forge/field';
import { stageLighting } from '../../engine/forge/lighting';
import { forgeStateAt } from '../../engine/forge/state';
import type { ForgeState, ForgeTimeline } from '../../engine/forge/types';
import type { RenderQuality } from '../quality-tier';
import type { NetMesh } from '../../engine/forge/surface-nets';
import type { Build } from '@/templates/generated';
import type { BuildTimeline } from '../../engine/forge/build';
import { createBuildView, type BuildView } from './build-view';
import { buildPrintMesh, encodeStl, PRINT_SIZE_MM, type TriMesh } from '../../engine/forge/print';
import type { MachineMechanics } from '../../engine/forge/mechanics';
import type { ForgeAnalysis } from '../../engine/forge/types';
import { createChipsView, type ChipsView } from './chips-view';
import { readHands, scaleLimits, startHandling, stepHandling, type FrameLike, type HandlingState } from './handling';
import { DESKTOP_PLACEMENT, tabletopPlacement, type ForgeFamilyKind, type TabletopPlacement } from './tabletop';
import { createMesher, type Mesher } from './mesher';
import { createPaintMaterial, paintFront, SWAY_ENCORE, SWAY_IDLE, type PaintUniforms } from './paint-material';
import { createPowers } from './powers';
import { performanceAt, performerFromModelUrl, turnShareOf, type PerformerId } from '@/engine/forge/performance';
import { buildColorMap, createSprayCan, sweepOf, type ColorMap, type SprayCan } from './spray-can';
import { STONE_LOOK, createSculptMaterial, disposeSculptMaterial, setCarve } from './sculpt-material';

/** Height of the block on the stage, scene units (the pedestal top is at y = 0). */
export const BLOCK_HEIGHT = 1;
/** The block falls from this height above the pedestal. */
export const DROP_HEIGHT = 1.2;
const BACKGROUND = new Color('#0e1512');
const PEDESTAL = new Color('#2c2a27');
const RIM = new Color('#58f0a0');
const DEG = Math.PI / 180;
const RIM_INTENSITY = 2.4;
const UNDER_INTENSITY = 2.2;

export interface ForgeStage {
  /** Shows a baked object with its timeline and, for the paint stage, its authored model; replaces the previous one. */
  setMaking(field: ForgeField, timeline: ForgeTimeline, modelUrl?: string | null): void;
  /** Shows a house or a machine built part by part (`music-world.build.v1`); replaces the previous making. */
  setBuild(object: Build, timeline: BuildTimeline, analysis: ForgeAnalysis, mechanics?: MachineMechanics): void;
  /** State of the making at audio time `t`, then one frame. */
  update(t: number): ForgeState | null;
  setQuality(quality: RenderQuality): void;
  /** PNG of the current frame (data URL). */
  snapshot(): string;
  /** The finished object as a binary glTF: the painted model, the carved stone, or the built parts. */
  exportGlb(): Promise<ArrayBuffer>;
  /**
   * The finished object as a binary STL for a 3D printer (task 12.2): the carved figurine (watertight) or the built
   * parts, millimetres, Z up, at the family's print size. `null` before an object is shown.
   */
  exportStl(family: ForgeFamilyKind): ArrayBuffer | null;
  /** Colour of the rim light, the under-light and the sculpt's rim (`#rrggbb`), from the forge plan. */
  setRim(hex: string): void;
  /**
   * Runs `frame` once per display frame, in the page and inside a headset (the XR session's frames; the page's
   * `requestAnimationFrame` stops while presenting). `null` stops it.
   */
  setLoop(frame: (() => void) | null): void;
  /** Enters a WebXR session with the pedestal on a table at arm's length (task 9.4); resolves when it has started. */
  enterXr(mode: XrMode, family: ForgeFamilyKind): Promise<void>;
  /** Ends the session, if any (the desktop view comes back). */
  exitXr(): Promise<void>;
  dispose(): void;
}

/** Height of the block above the pedestal for a state: it falls with the drop ease and lies still afterwards. */
export type XrMode = 'immersive-vr' | 'immersive-ar';

/** The best session the browser offers: passthrough (`immersive-ar`) first, else VR; null without WebXR. */
export async function bestXrMode(xr: XRSystem | undefined = typeof navigator === 'undefined' ? undefined : navigator.xr): Promise<XrMode | null> {
  if (!xr) return null;
  for (const mode of ['immersive-ar', 'immersive-vr'] as const) {
    if (await xr.isSessionSupported(mode).catch(() => false)) return mode;
  }
  return null;
}

export function blockLift(state: ForgeState): number {
  return (1 - state.blockDrop) * DROP_HEIGHT;
}

/** The block is shown from its drop on. */
export function blockVisible(state: ForgeState): boolean {
  return state.lastEvent !== null;
}

/** The authored model replaces the carved surface once the fine pass is done (decision 008). */
export function modelShown(state: ForgeState, modelReady: boolean): boolean {
  return modelReady && state.fine >= 1;
}

export function createForgeStage(container: HTMLElement, quality: RenderQuality): ForgeStage {
  // Alpha lets passthrough show behind the stage in `immersive-ar`; the page keeps its opaque background.
  const renderer = new WebGLRenderer({ antialias: true, alpha: true });
  renderer.xr.enabled = true;
  renderer.xr.setReferenceSpaceType('local-floor');
  container.appendChild(renderer.domElement);
  Object.assign(renderer.domElement.style, { display: 'block', width: '100%', height: '100%' });
  let tier = quality;
  const fitPixelRatio = (): void => renderer.setPixelRatio(Math.min(tier === 'high' ? 2 : 1.25, window.devicePixelRatio || 1));
  fitPixelRatio();

  const scene = new Scene();
  scene.background = BACKGROUND;
  const fog = new Fog(BACKGROUND, 6, 14);
  scene.fog = fog;
  const camera = new PerspectiveCamera(35, 1, 0.05, 50);
  camera.position.set(2.2, 1.4, 3.2);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(0, BLOCK_HEIGHT * 0.5, 0);
  controls.maxPolarAngle = 88 * DEG;
  controls.minDistance = 1.2;
  controls.maxDistance = 8;
  controls.update();

  scene.add(new HemisphereLight(0xdfe8ff, 0x302c28, 1.1));
  const key = new DirectionalLight(0xfff1dd, 2.2);
  key.position.set(2.5, 4, 3);
  scene.add(key);
  const rim = new DirectionalLight(RIM, RIM_INTENSITY);
  rim.position.set(-3, 2, -3);
  scene.add(rim);
  // Under-light from the pedestal, in the rim colour: the last light of the Light stage.
  const under = new PointLight(RIM, 0, 3, 1.5);
  under.position.set(0.4, 0.15, 0.9);
  // Pedestal, object and under-light move and scale together on the VR table (task 9.4).
  const stageRoot = new Group();
  scene.add(stageRoot);
  stageRoot.add(under);

  const pedestalMaterial = new MeshStandardMaterial({ color: PEDESTAL, roughness: 0.85 });
  const pedestal = new Mesh(new CylinderGeometry(0.95, 1.05, 0.3, 64), pedestalMaterial);
  pedestal.position.y = -0.15;
  stageRoot.add(pedestal);

  const figure = new Group();
  stageRoot.add(figure);
  const place = (p: TabletopPlacement): void => {
    stageRoot.scale.setScalar(p.scale);
    stageRoot.position.set(p.x, p.y, p.z);
  };
  let session: XRSession | null = null;
  // Handling in the headset (task 12.3): grab, turn, two-hand scale of the whole stage.
  let handling: HandlingState | null = null;
  let limits = { min: 1, max: 1 };
  let lastHandled = 0;
  const handle = (): void => {
    const frame = renderer.xr.getFrame();
    const base = renderer.xr.getReferenceSpace();
    if (!session || !handling || !frame || !base) return;
    const now = performance.now();
    const dt = lastHandled ? Math.min((now - lastHandled) / 1000, 0.1) : 0;
    lastHandled = now;
    handling = stepHandling(handling, readHands(frame as unknown as FrameLike, base, session.inputSources), dt, limits);
    const p = handling.pose;
    stageRoot.position.set(p.x, p.y, p.z);
    stageRoot.rotation.y = p.yaw;
    stageRoot.scale.setScalar(p.scale);
  };
  const leaveXr = (): void => {
    session = null;
    handling = null;
    lastHandled = 0;
    stageRoot.rotation.y = 0;
    place(DESKTOP_PLACEMENT);
    scene.background = BACKGROUND;
    scene.fog = fog;
    controls.enabled = true;
  };
  // Carve space: the baked field's model units, scaled and centred on the pedestal.
  const carveRoot = new Group();
  // The performer carries the figure's encore (hops, twirls, leans) about the centre of its base.
  const performer = new Group();
  figure.add(performer);
  performer.add(carveRoot);
  const powers = createPowers();
  stageRoot.add(powers.root);
  let performerId: PerformerId | null = null;
  let chipsView: ChipsView | null = null;
  let model: {
    root: Group;
    uniforms: PaintUniforms;
    spray: SprayCan;
    colors: ColorMap;
    minY: number;
    height: number;
    center: { x: number; y: number };
    radius: number;
    dispose(): void;
  } | null = null;
  let making = 0;
  let build: BuildView | null = null;
  let buildObject: Build | null = null;
  const loader = new GLTFLoader();
  let sculpt: { mesh: Mesh; material: ShaderMaterial; field: ForgeField } | null = null;
  // Tier `low`: the carved field meshed in a worker (decision 008).
  const netMaterial = new MeshStandardMaterial({ color: STONE_LOOK.stone, roughness: 0.9 });
  const net = new Mesh(new BufferGeometry(), netMaterial);
  let mesher: Mesher | null = null;
  const showNet = (m: NetMesh): void => {
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(m.positions, 3));
    g.setAttribute('normal', new BufferAttribute(m.normals, 3));
    g.setIndex(new BufferAttribute(m.indices, 1));
    net.geometry.dispose();
    net.geometry = g;
  };
  const applyTier = (): void => {
    if (!sculpt) return;
    sculpt.mesh.visible = tier === 'high';
    net.visible = tier === 'low';
    if (tier === 'low' && !mesher) mesher = createMesher(sculpt.field, showNet);
  };
  let timeline: ForgeTimeline | null = null;
  const cameraLocal = new Vector3();

  const clearSculpt = (): void => {
    mesher?.dispose();
    mesher = null;
    making += 1;
    if (build) {
      figure.remove(build.root);
      build.dispose();
      build = null;
      buildObject = null;
    }
    if (model) {
      carveRoot.remove(model.root, model.spray.root);
      model.dispose();
      model = null;
    }
    if (chipsView) {
      carveRoot.remove(chipsView.root);
      chipsView.dispose();
      chipsView = null;
    }
    if (!sculpt) return;
    carveRoot.remove(sculpt.mesh, net);
    net.geometry.dispose();
    net.geometry = new BufferGeometry();
    sculpt.mesh.geometry.dispose();
    disposeSculptMaterial(sculpt.material);
    sculpt = null;
  };

  const resize = (): void => {
    const w = Math.max(1, container.clientWidth);
    const h = Math.max(1, container.clientHeight);
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  };
  const observer = new ResizeObserver(resize);
  observer.observe(container);
  resize();

  return {
    setMaking(field, tl, modelUrl = null) {
      clearSculpt();
      performerId = performerFromModelUrl(modelUrl);
      const mine = making;
      if (modelUrl) {
        void loader.loadAsync(modelUrl).then((gltf) => {
          if (mine !== making) return;
          const meshes: Mesh[] = [];
          gltf.scene.traverse((o) => {
            if ((o as Mesh).isMesh) meshes.push(o as Mesh);
          });
          const { block } = field.meta;
          const center = { x: (block.min[0] + block.max[0]) / 2, y: (block.min[2] + block.max[2]) / 2 };
          const minY = block.min[1];
          const height = block.max[1] - block.min[1];
          const radius = Math.max(block.max[0] - block.min[0], block.max[2] - block.min[2]) / 2;
          const { material, uniforms } = createPaintMaterial(minY, height, STONE_LOOK.stone, new Vector2(center.x, center.y));
          const colors = buildColorMap(meshes[0]!.geometry, minY, height, center);
          const spray = createSprayCan();
          carveRoot.add(spray.root);
          for (const m of meshes) m.material = material;
          gltf.scene.visible = false;
          carveRoot.add(gltf.scene);
          model = {
            root: gltf.scene,
            uniforms,
            spray,
            colors,
            minY,
            height,
            center,
            radius: radius + 0.0,
            dispose: () => {
              for (const m of meshes) m.geometry.dispose();
              material.dispose();
              spray.dispose();
            },
          };
        });
      }
      timeline = tl;
      const { block } = field.meta;
      const size = block.max.map((v, i) => v - block.min[i]!) as [number, number, number];
      const geometry = new BoxGeometry(size[0] + 0.004, size[1] + 0.004, size[2] + 0.004);
      geometry.translate((block.min[0] + block.max[0]) / 2, (block.min[1] + block.max[1]) / 2, (block.min[2] + block.max[2]) / 2);
      const material = createSculptMaterial(field);
      const mesh = new Mesh(geometry, material);
      const scale = BLOCK_HEIGHT / size[1];
      carveRoot.scale.setScalar(scale);
      // Centre the block on the pedestal, its base on the top.
      carveRoot.position.set(
        -((block.min[0] + block.max[0]) / 2) * scale,
        -block.min[1] * scale,
        -((block.min[2] + block.max[2]) / 2) * scale,
      );
      carveRoot.add(mesh, net);
      chipsView = createChipsView(field, tl, STONE_LOOK.stone, tier);
      carveRoot.add(chipsView.root);
      sculpt = { mesh, material, field };
      applyTier();
    },
    setBuild(object, tl, analysis, mechanics) {
      clearSculpt();
      performerId = null;
      timeline = tl;
      build = createBuildView(object, tl, analysis, mechanics);
      buildObject = object;
      figure.add(build.root);
    },
    update(t) {
      handle();
      if (!timeline) {
        renderer.render(scene, camera);
        return null;
      }
      const state = forgeStateAt(timeline, t);
      figure.visible = build !== null || blockVisible(state);
      figure.position.y = build ? 0 : blockLift(state);
      build?.update(t);
      const lights = stageLighting(state, turnShareOf(timeline));
      rim.intensity = RIM_INTENSITY * lights.rim;
      under.intensity = UNDER_INTENSITY * lights.under;
      figure.rotation.y = lights.turn;
      const handOver = modelShown(state, model !== null);
      if (model) {
        model.root.visible = handOver;
        model.uniforms.uPaint.value = paintFront(state.paint);
        model.uniforms.uSweep.value = sweepOf(state.paint);
        model.spray.update(handOver ? state.paint : 0, model.colors, model.minY, model.height, model.center, model.radius);
        model.uniforms.uGlow.value = lights.glow;
        model.uniforms.uSwayT.value = t;
      }
      // The encore: once the turntable is done and while the song goes on, the figure performs and sends its powers.
      const encore = model && performerId && handOver ? performanceAt(performerId, timeline, t) : null;
      const pose = encore?.pose;
      performer.position.y = pose?.lift ?? 0;
      performer.rotation.set(pose?.pitch ?? 0, pose?.yaw ?? 0, pose?.roll ?? 0, 'YXZ');
      const squash = pose?.squash ?? 1;
      performer.scale.set(1 / Math.sqrt(squash), squash, 1 / Math.sqrt(squash));
      powers.update(performerId, encore);
      if (model) model.uniforms.uSwayAmp.value = SWAY_IDLE + (SWAY_ENCORE - SWAY_IDLE) * (encore?.envelope ?? 0);
      if (sculpt) {
        sculpt.mesh.visible = tier === 'high' && !handOver;
        net.visible = tier === 'low' && !handOver;
        setCarve(sculpt.material, state.rough, state.fine);
        sculpt.mesh.updateMatrixWorld(true);
        cameraLocal.copy(camera.position);
        sculpt.mesh.worldToLocal(cameraLocal);
        sculpt.material.uniforms.uCameraLocal!.value.copy(cameraLocal);
        mesher?.request(state.rough, state.fine, performance.now());
        chipsView?.update(t, state);
      }
      controls.update();
      renderer.render(scene, camera);
      return state;
    },
    snapshot() {
      renderer.render(scene, camera);
      return renderer.domElement.toDataURL('image/png');
    },
    async exportGlb() {
      const out = new Group();
      if (build) {
        build.update(timeline?.durationSec ?? 0);
        out.add(build.root.clone());
      } else if (model) {
        out.add(model.root.clone());
        out.children[0]!.visible = true;
      } else if (sculpt) {
        // The finished carving, meshed at full resolution.
        const m = meshCarved(sculpt.field, 1, 1, 1);
        const g = new BufferGeometry();
        g.setAttribute('position', new BufferAttribute(m.positions, 3));
        g.setAttribute('normal', new BufferAttribute(m.normals, 3));
        g.setIndex(new BufferAttribute(m.indices, 1));
        out.add(new Mesh(g, new MeshStandardMaterial({ color: STONE_LOOK.stone, roughness: 0.9 })));
      }
      const result = await new GLTFExporter().parseAsync(out, { binary: true });
      return result as ArrayBuffer;
    },
    exportStl(family) {
      let mesh: TriMesh | null = null;
      if (buildObject) mesh = buildPrintMesh(buildObject);
      else if (sculpt) {
        const net = meshCarved(sculpt.field, 1, 1, 1);
        mesh = { positions: net.positions, indices: net.indices };
      }
      return mesh ? encodeStl([mesh], { sizeMm: PRINT_SIZE_MM[family], fit: family === 'sculpt' ? 'height' : 'width' }) : null;
    },
    setRim(hex) {
      rim.color.set(hex);
      under.color.set(hex);
      sculpt?.material.uniforms.uRimColor!.value.set(hex);
    },
    setLoop(frame) {
      void renderer.setAnimationLoop(frame);
    },
    async enterXr(mode, family) {
      const xr = navigator.xr;
      if (!xr || session) return;
      const next = await xr.requestSession(mode, { optionalFeatures: ['local-floor'] });
      session = next;
      next.addEventListener('end', leaveXr, { once: true });
      const table = tabletopPlacement(family, BLOCK_HEIGHT);
      place(table);
      handling = startHandling(table);
      limits = scaleLimits(family, BLOCK_HEIGHT);
      controls.enabled = false;
      if (mode === 'immersive-ar') {
        // Passthrough: the room is the background, no fog.
        scene.background = null;
        scene.fog = null;
      }
      await renderer.xr.setSession(next);
    },
    async exitXr() {
      await session?.end();
    },
    setQuality(next) {
      tier = next;
      if (tier === 'high') {
        mesher?.dispose();
        mesher = null;
      }
      applyTier();
      fitPixelRatio();
      resize();
    },
    dispose() {
      renderer.setAnimationLoop(null);
      void session?.end().catch(() => undefined);
      observer.disconnect();
      controls.dispose();
      clearSculpt();
      net.geometry.dispose();
      netMaterial.dispose();
      powers.dispose();
      pedestal.geometry.dispose();
      pedestalMaterial.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    },
  };
}
