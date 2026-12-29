/**
 * One object made by a song: a clock from its spring to its dome, a villa from its foundations, a car from its axles. The stage is the open movement of a
 * great clock, the camera never stops turning (`engine/making/camera.ts`); the light is the cinema mode's. The page tells the time of the song.
 */
import { Color, DirectionalLight, Mesh, NeutralToneMapping, PCFShadowMap, PerspectiveCamera, PMREMGenerator, Scene, SpotLight, Vector2, Vector3, WebGLRenderer } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { openAt, openingsOf, showStages, type AssemblyKind, type Opening } from '../engine/making/assembly';
import { makingShots, makingViewAt, TURN, type MakingShot } from '../engine/making/camera';
import { ROAD_VEHICLES, roundAt } from '../engine/making/mechanics';
import { chapterAt, makingPlan, OBJECT_LENGTH, pulseAt, type MakingAnalysis, type MakingPlan } from '../engine/making/plan';
import { BODY_LAYER, ChibiCinema } from './chibi-cinema';
import { cinemaBackdrop, CinemaMatter, cinemaStudio, cinemaUniforms, WORKSHOP } from './chibi-cinema-look';
import { FrameBudget } from './chibi-quality';
import { MachineAssembly, workAt, type Assembly } from './making/assembly';
import { Clockwork, TABLE } from './making/clockwork';
import { CutAssembly } from './making/cut';
import { GLASS_LIGHT } from './shapes/city-materials';
import { hasMatter, STEP_ATTRIBUTE } from './shapes/matter-shading';
import { loadModelFile } from './shapes/model-catalog';

/** `machine`: the address of a file of separate pieces; the others: the name of a model of the worlds. */
export type MakingObject = ({ readonly kind: 'machine'; readonly url: string } | { readonly kind: AssemblyKind; readonly model: string; readonly paint?: string }) & {
  /** Degrees from +z to the side to be seen last, seen from above, from z to x. */
  readonly front?: number;
  /** Folder of the models, when it is not the web app's own. */
  readonly base?: string;
};

export interface MachineViewer {
  /** False when the file cannot be read. */
  show(object: MakingObject, song: MakingAnalysis): Promise<boolean>;
  /** Shows the moment `t` of the song, wherever it was before. */
  at(t: number): void;
  performing(): { chapter: string | null; share: number };
  dispose(): void;
}

const DEG = Math.PI / 180;
const FLASH_IN_S = 0.2;
const FLASH_OUT_S = 0.9;
const LEFT_TO_USER_MS = 6000;
const JUMP_S = 0.4;
const KEY_SPREAD: readonly (readonly [number, number, number])[] = [[0.13, 0.05, -0.1], [-0.13, 0.07, 0.06], [0.02, -0.12, 0.06]];
/** A thing this much wider than high shows better from a little further. */
const REACH = 0.62;
const CLOSER = 0.75;
/** Degrees the camera goes to each side of a thing that is made. */
const SWING = 48;
/** What the picture holds of the part worked on, from its middle to the top of the picture, as shares of half of its diagonal: at the nearest, at the farthest. */
const HOLDS = [0.62, 0.92] as const;
const SHADOW = 1.7;
const FILL = 0.9;
/** Once made, all of the thing is in the picture: the picture for one of the thing, each way. */
const WHOLE = 1.3;

export function createMachineViewer(container: HTMLElement, { calm = false }: { calm?: boolean } = {}): MachineViewer {
  const renderer = new WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  renderer.toneMapping = NeutralToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  Object.assign(renderer.domElement.style, { display: 'block', width: '100%', height: '100%' });
  container.appendChild(renderer.domElement);
  const scene = new Scene();
  const pmrem = new PMREMGenerator(renderer);
  const room = cinemaStudio(WORKSHOP.walls);
  const environment = pmrem.fromScene(room, 0.015).texture;
  room.traverse((node) => {
    const mesh = node as Mesh;
    if (!mesh.isMesh) return;
    mesh.geometry.dispose();
    (mesh.material as { dispose(): void }).dispose();
  });
  pmrem.dispose();
  scene.environment = environment;
  const backdrop = cinemaBackdrop(96, WORKSHOP.paper);
  scene.background = backdrop;
  const told = cinemaUniforms();
  let film: ChibiCinema | null = new ChibiCinema(renderer, told);
  const matter = new CinemaMatter(told);

  const lamps = KEY_SPREAD.map(() => {
    const lamp = new DirectionalLight(0xfffaf5, 1);
    lamp.castShadow = true;
    lamp.shadow.mapSize.set(1024, 1024);
    lamp.shadow.radius = 4;
    lamp.shadow.normalBias = 0.008;
    Object.assign(lamp.shadow.camera, { left: -SHADOW, right: SHADOW, top: SHADOW, bottom: -SHADOW, near: 0.4, far: 8 });
    scene.add(lamp, lamp.target);
    return lamp;
  });
  const rim = new DirectionalLight(0xbfd4ff, 1.6);
  rim.position.set(-2.6, 2.2, -2.6);
  const back = new DirectionalLight(0xffd9b8, 0.9);
  back.position.set(2.6, 1.8, -2.6);
  // A beam from above that comes with each beat once the thing is made.
  const beam = new SpotLight(new Color(1, 0.82, 0.6), 0, 6, 0.42, 0.9, 1.2);
  beam.position.set(0, 3.4, 0.4);
  // A lamp by the camera: whatever side is looked at is never the dark one.
  const fill = new DirectionalLight(0xf2f5ff, FILL);
  scene.add(rim, back, fill, fill.target, beam, beam.target);

  /** The key lamps look at what is worked on, and their shadows are as fine as it is small. */
  const light = (at: Vector3, share: number): void => {
    lamps.forEach((lamp, i) => {
      const [x, y, z] = KEY_SPREAD[i]!;
      lamp.position.set(-0.62 + x, 0.95 + y, 0.85 + z).multiplyScalar(3).add(at);
      lamp.target.position.copy(at);
      const reach = SHADOW * share;
      if (Math.abs(lamp.shadow.camera.right - reach) < 1e-4) return;
      Object.assign(lamp.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach });
      lamp.shadow.camera.updateProjectionMatrix();
    });
  };
  const floor = new Vector3(0, 0.3, 0);

  const camera = new PerspectiveCamera(30, 1, 0.01, 60);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = false;
  controls.maxPolarAngle = 94 * DEG;
  controls.enablePan = false;
  let freeUntil = 0;
  controls.addEventListener('start', () => (freeUntil = Infinity));
  controls.addEventListener('end', () => (freeUntil = performance.now() + LEFT_TO_USER_MS));

  let play: {
    assembly: Assembly;
    clock: Clockwork;
    plan: MakingPlan;
    openings: readonly Opening[];
    shots: MakingShot[];
    after: MakingShot[];
    middle: Vector3;
    building: boolean;
    front: number;
    /** Turn of the camera that ends in front of the thing. */
    offset: number;
  } | null = null;
  const air = { value: 0 };
  const night = GLASS_LIGHT.night.value;
  const looked = new Vector3();
  const aim = new Vector2(0.5, 0.5);
  const budget = new FrameBudget();
  let shown: number | null = null;
  let before = 0;
  let request = 0;
  let disposed = false;

  const draw = (): void => {
    if (film) film.render(scene, camera, 0.09);
    else renderer.render(scene, camera);
  };
  const resize = (): void => {
    const w = Math.max(1, container.clientWidth);
    const h = Math.max(1, container.clientHeight);
    renderer.setSize(w, h, false);
    film?.setSize(w, h, renderer.getPixelRatio());
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    if (shown !== null) at(shown);
  };

  const spare = (passed: number): void => {
    const cut = budget.add(passed);
    if (cut === 'pixels') {
      renderer.setPixelRatio(1);
      resize();
    } else if (cut === 'cinema' && film) {
      matter.release();
      film.dispose();
      film = null;
    } else if (cut === 'shadows') for (const lamp of lamps) lamp.castShadow = false;
  };

  const forget = (): void => {
    if (!play) return;
    matter.release();
    play.assembly.dispose();
    play.clock.dispose();
    play = null;
    shown = null;
  };

  const bodies = (on: boolean): void => {
    play?.assembly.group.traverse((node) => {
      const mesh = node as Mesh;
      if (!mesh.isMesh || !mesh.castShadow) return;
      if (on) mesh.layers.enable(BODY_LAYER);
      else mesh.layers.disable(BODY_LAYER);
    });
  };

  const shoot = (t: number): void => {
    if (!play) return;
    const { plan, shots, after, assembly, middle, openings } = play;
    const making = t < plan.madeAt;
    const v = calm ? { az: 25, el: 10, away: 3.4, fov: 30, look: 0.45, work: 0, roll: 0 } : makingViewAt(making ? shots : after, t);
    const focus = making ? (assembly.focus?.(t) ?? null) : null;
    workAt(assembly.marks, t, looked, focus?.middle ?? middle);
    // The work turns with the table.
    looked.applyAxisAngle(camera.up, play.clock.table.rotation.y);
    const work = making ? v.work : 0;
    const look = making ? v.look : 0.5 + 0.3 * (v.look - 0.5);
    if (focus) {
      const turned = focus.middle.clone().applyAxisAngle(camera.up, play.clock.table.rotation.y);
      // All that is worked on stays in the picture: the eye follows the work half of the way only.
      looked.lerp(turned, 1 - 0.55 * work);
      light(turned, Math.min(1, 1.6 * focus.reach / SHADOW + 0.06));
    } else {
      looked.set(looked.x * work, look * assembly.size.y * (1 - work) + looked.y * work, looked.z * work);
      light(floor, 1);
    }
    if (performance.now() >= freeUntil) {
      // While it is made the camera goes round; once made it stays on the good side, to and fro, and the table brings the rest.
      const table = play.clock.table.rotation.y;
      const a = making ? (focus ? table + (play.front + roundAt(t / plan.madeAt)) * DEG : (v.az + play.offset) * DEG) : table + (play.front + SWING * Math.sin((t - plan.madeAt) * 0.23) + 0.6 * (v.az - TURN * t)) * DEG;
      const e = v.el * DEG;
      const reach = Math.max(1, REACH * Math.hypot(assembly.size.x, assembly.size.z) + 0.25) * CLOSER * (1 + 0.4 * openAt(openings, t));
      const far = v.away * (work > 0.5 ? 1 : reach) * Math.max(1, 0.95 / camera.aspect);
      const lens = Math.tan((v.fov * DEG) / 2);
      // A small part of a large thing fills the picture as the whole does: the shot only chooses how much air is left round it.
      const held = focus && focus.reach * Math.max(1, 1.45 / camera.aspect) * (HOLDS[0] + (HOLDS[1] - HOLDS[0]) * Math.min(1, Math.max(0, (v.away * lens - 0.35) / 0.55)));
      const away = held ? held / lens : making ? far : Math.max(far, (Math.max(WHOLE * assembly.size.y, (WHOLE * Math.max(assembly.size.x, assembly.size.z)) / camera.aspect) * (1 + 0.55 * openAt(openings, t))) / (2 * Math.tan((v.fov * DEG) / 2)));
      camera.position.set(looked.x + Math.sin(a) * Math.cos(e) * away, Math.max(0.03, looked.y + Math.sin(e) * away), looked.z + Math.cos(a) * Math.cos(e) * away);
      camera.lookAt(looked);
      camera.rotateZ(v.roll * DEG);
      if (camera.fov !== v.fov) {
        camera.fov = v.fov;
        camera.updateProjectionMatrix();
      }
      controls.target.copy(looked);
    }
    fill.position.copy(camera.position).addScaledVector(camera.up, 0.35 * camera.position.distanceTo(looked));
    fill.target.position.copy(looked);
    const since = t - plan.madeAt;
    const flash = calm ? 0 : since < 0 ? Math.max(0, 1 + since / FLASH_IN_S) : Math.max(0, 1 - since / FLASH_OUT_S);
    film?.print({ bars: 0, lines: 0, ink: 0, drawing: 0, centre: aim, flash: 0.65 * flash * flash });
  };

  const at = (t: number): void => {
    if (!play || disposed) return;
    const now = performance.now();
    if (shown !== null && t > shown && t - shown < JUMP_S) spare((now - before) / 1000);
    before = now;
    const { assembly, clock, plan, building } = play;
    shown = t;
    air.value = t;
    clock.update(t, Math.min(1, t / plan.madeAt), plan.beats);
    assembly.group.rotation.y = clock.table.rotation.y;
    assembly.update(t);
    bodies(assembly.whole || !building);
    const since = Math.max(0, t - plan.madeAt);
    const done = Math.min(1, since / 2.5);
    const beat = calm ? 0 : pulseAt(plan.beats, t);
    // A house is lit from inside once made: the studio goes down for it.
    const bears = assembly.glare?.(t) ?? 1;
    const left = bears * (building ? 1 - 0.55 * done : 1);
    GLASS_LIGHT.night.value = building ? 0.12 + done * (0.68 + 0.2 * beat) : 0.35 + 0.5 * done;
    for (const lamp of lamps) lamp.intensity = (2.5 / lamps.length) * left;
    fill.intensity = FILL * left;
    scene.environmentIntensity = 0.95 * Math.sqrt(bears) * (building ? 1 - 0.45 * done : 1);
    beam.intensity = done * beat * (building ? 1.5 : 0.9);
    shoot(t);
    draw();
  };

  const show = async (object: MakingObject, song: MakingAnalysis): Promise<boolean> => {
    const mine = ++request;
    let assembly: Assembly;
    try {
      if (object.kind === 'machine') assembly = new MachineAssembly((await new GLTFLoader().loadAsync(object.url)).scene);
      else {
        const model = await loadModelFile(object.model, object.base);
        if (!model || !hasMatter(model)) return false;
        if (disposed || mine !== request) return false;
        const vehicle = object.kind === 'vehicle' ? ROAD_VEHICLES[object.model] : undefined;
        const file = vehicle ? await loadModelFile(vehicle.gear, object.base ?? '/making') : null;
        if (disposed || mine !== request) return false;
        const gear = vehicle && file?.hasAttribute(STEP_ATTRIBUTE) ? { vehicle, file } : null;
        assembly = new CutAssembly(model.index ? model : mergeVertices(model, 1e-5), object.kind, object.paint ? new Color(object.paint) : null, gear);
      }
    } catch {
      return false;
    }
    if (disposed || mine !== request) {
      assembly.dispose();
      return false;
    }
    forget();
    const plan = makingPlan(song, assembly.chapters, OBJECT_LENGTH);
    const openings = calm ? [] : openingsOf(song, plan);
    assembly.learn(plan, openings, air);
    const clock = new Clockwork(Math.min(0.86, Math.max(TABLE, 0.5 * Math.hypot(assembly.size.x, assembly.size.z) + 0.03)));
    scene.add(clock.group, assembly.group);
    matter.adopt(clock.group);
    assembly.group.traverse((node) => {
      const mesh = node as Mesh;
      if (mesh.isMesh && mesh.castShadow) matter.adopt(mesh);
    });
    clock.group.traverse((node) => {
      if ((node as Mesh).isMesh) node.layers.enable(BODY_LAYER);
    });
    const after: MakingPlan = { ...plan, stages: showStages(song, plan) };
    const shots = makingShots(plan);
    const front = object.front ?? 0;
    clock.update(plan.madeAt, 1, plan.beats);
    const offset = clock.table.rotation.y / DEG + front - makingViewAt(shots, plan.madeAt - 0.01).az;
    play = { front, offset, assembly, clock, plan, openings, shots, after: makingShots(after), middle: new Vector3(0, assembly.size.y / 2, 0), building: object.kind === 'building' };
    clock.spread(Math.max(1, 0.8 / camera.aspect));
    at(0);
    return true;
  };

  const observer = new ResizeObserver(resize);
  observer.observe(container);
  resize();

  return {
    show,
    at,
    performing: () => {
      if (!play || shown === null) return { chapter: null, share: 0 };
      if (shown >= play.plan.madeAt) return { chapter: null, share: 1 };
      const { index, share } = chapterAt(play.plan, shown);
      return { chapter: play.plan.stages[index]!.id, share };
    },
    dispose: () => {
      disposed = true;
      observer.disconnect();
      forget();
      GLASS_LIGHT.night.value = night;
      controls.dispose();
      film?.dispose();
      environment.dispose();
      backdrop.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    },
  };
}
