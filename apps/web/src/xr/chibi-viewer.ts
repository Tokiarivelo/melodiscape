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
  ShadowMaterial,
  Vector2,
  Vector3,
  WebGLRenderer,
  type AnimationClip,
  type Bone,
  type Material,
  type Object3D,
  type Texture,
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { filmAt, framingAt, inkBlows, shotsOf, type Shot, type Stage } from './chibi-camera';
import { BODY_LAYER, ChibiCinema } from './chibi-cinema';
import { ChibiDetail } from './chibi-cinema-detail';
import { cinemaBackdrop, CinemaMatter, cinemaStudio, cinemaUniforms, WORKSHOP } from './chibi-cinema-look';
import { duelPlace, reactionsOf, stepBack, type DuelPlace, type Reaction } from './chibi-duel';
import { ChibiEffects, EFFECT } from './chibi-effects';
import { ChibiPlayer, type ChibiMove } from './chibi-player';
import { FrameBudget } from './chibi-quality';
import { ChibiSet, SET_REACH } from './chibi-set';
import { FightEffects } from './fight/fight-effects';
import { fightParts, keepLevel, readFight } from './fight/fight-file';
import { BASIS_TRANSCODER_PATH } from './textures/surface-texture';
import { ChibiWardrobe, readWear, WEAR_SLOTS, type Outfit, type WearPack, type WearSlot } from './chibi-wardrobe';

import { ChibiGround } from './chibi-ground';
import { CHIBI_LENGTH, CHIBI_STAGES, chapterAt, makingPlan, type MakingAnalysis, type MakingPlan } from '../engine/making/plan';
import { makingShots, makingViewAt, type MakingShot } from '../engine/making/camera';
import { programme, turnAt, type Turn } from '../engine/making/programme';
import { Clockwork } from './making/clockwork';
import { AFTERGLOW_S, ChibiGenesis } from './making/genesis';
import { NOT_MAKING } from './making/matter';
import { factsOf } from './making/run-time';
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
  /** The device is too slow for the cinema mode: it was left. */
  onCinemaLost?(): void;
}

export interface ChibiViewer {
  /** Loads `url` (same-origin, the session cookie goes with it), turned by `yawDeg` so its face looks at `front`. `detailUrl`: the fine detail of the full model, read in the cinema mode only. */
  show(url: string, yawDeg: number, detailUrl?: string | null): Promise<boolean>;
  /** Puts an opponent in front of the figure, who takes the blows; null sends them away. Kept when another figure is shown. */
  setRival(url: string | null, yawDeg: number, detailUrl?: string | null): Promise<boolean>;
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
  /** Studio light, soft shadows, dark hollows, glow, and a camera that films each move (not in reduced motion); false for the plain picture. A drag of the pointer takes the camera back until the next move. */
  setCinema(on: boolean): void;
  /** The place around the figure (a file of the skill `chibi-decor`); null for the plain studio. Kept when another figure is shown. False when it could not be read. */
  setPlace(url: string | null): Promise<boolean>;
  /** 12 drawings in a second for the moves, as in a Japanese animated film; false for one in every picture. */
  setTwos(on: boolean): void;
  /** Stops the clock of the page and goes on by `seconds`, then draws unless told not to: a film is recorded picture by picture. */
  advance(seconds: number, drawn?: boolean): void;
  /** Done when the fine detail asked for is on the figures. */
  detailed(): Promise<void>;
  /** Where the move on stage is, in seconds. */
  time(): number;
  /** Gives the figure on stage to a song: it is made with its first part (`engine/making`), then plays its moves with the rest. From then on the page's clock is the
   * song's, told by `at`; null gives the figure back to its buttons. False when the figure has no moves. */
  perform(song: MakingAnalysis | null): boolean;
  /** Shows the moment `t` of the song, wherever it was before. */
  at(t: number): void;
  /** What is going on at the moment shown: a chapter of the making or a move, and how far into it, 0-1. */
  performing(): { chapter: string | null; share: number; move: string | null };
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
const CINEMA_GROUND = new Color(0x2b2d36);
/** The top of a plinth is not a mirror. */
const PLINTH_ROUGHNESS = 0.75;
const RIM_LIGHT = 0xbfd4ff;
const BACK_LIGHT = 0xffd9b8;
/** The studio: room light, sky light, key lamp, rim lamp. They go down together when a power is played. */
const STUDIO = { room: 0.45, sky: 0.45, key: 1.75, rim: 1.1 } as const;
/** The same in the cinema mode: its panels are in the room, the key lamp is made of several, `back` answers the rim lamp from the other side. */
const CINEMA_STUDIO = { room: 0.95, sky: 0, key: 2.5, rim: 1.6, back: 0.9, darkest: 0.5 } as const;
/** Where the lamps of the large key lamp stand around its middle, in shares of its distance: a shadow soft far from what throws it. */
const KEY_SPREAD: readonly (readonly [number, number, number])[] = [[0.13, 0.05, -0.1], [-0.13, 0.07, 0.06], [0.02, -0.12, 0.06]];
/** How far a hollow is looked for, in heights of the figure. */
const HOLLOW_REACH = 0.13;
/** Threads of a weave in the height of a figure. */
const THREADS = 380;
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
/** How long the camera takes to give the view back, how long the ink stays, drawings a second. */
const GIVE_BACK_S = 0.8;
const INK_S = 0.085;
const TWOS = 12;
const HOME_FOV = 30;
/** A jump of the song's time larger than this is not a picture that came late. */
const JUMP_S = 0.4;
/** Seconds the camera of a making is left to the user after they moved it. */
const LEFT_TO_USER_MS = 6000;
/** The light that hides the last cut: how fast it comes and goes. */
const FLASH_IN_S = 0.22;
const FLASH_OUT_S = 0.75;
/** Where the eyes are between the head's joint and the top of the figure. */
const FACE_IN_HEAD = 0.42;

/** A loaded figure: its place on the ring, its moves and its effects. */
interface Figure {
  root: Object3D;
  holder: Group;
  size: Vector3;
  triangles: number;
  player: ChibiPlayer | null;
  effects: ChibiEffects | FightEffects | null;
  wardrobe: ChibiWardrobe | null;
  /** What the camera follows: the head's joint, the face from it, the point the whole body goes with. */
  head: Object3D | null;
  mover: Object3D | null;
  faceUp: number;
  detailUrl: string | null;
  detail: Promise<ChibiDetail | null> | null;
  /** The fine detail while it is on the figure. */
  laid: ChibiDetail | null;
  /** The clothes asked for, put on again when the points of the figure change under them. */
  worn: DressRequest | null;
  /** The plinth, shown only while the figure is made; null for a still figurine, which keeps its own. */
  ground: ChibiGround | null;
}

function bodyMeshes(root: Object3D): Mesh[] {
  const found: Mesh[] = [];
  root.traverse((node) => {
    if ((node as Mesh).isMesh && !EFFECT.test(node.name) && !EFFECT.test(node.parent?.name ?? '')) found.push(node as Mesh);
  });
  return found;
}

function jointNamed(root: Object3D, name: string): Object3D | null {
  let found: Object3D | null = null;
  root.traverse((node) => {
    if ((node as Bone).isBone && node.name === name) found = node;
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

export function createChibiViewer(container: HTMLElement, { calm = false, onMove, onCinemaLost }: ChibiViewerOptions = {}): ChibiViewer {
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
  const rim = new DirectionalLight(RIM_LIGHT, STUDIO.rim);
  rim.position.set(-2, 2.5, -3);
  scene.add(sky, key, key.target, rim);
  /** What the cinema mode adds; null in the plain picture. */
  let cinema: { film: ChibiCinema; matter: CinemaMatter; studio: Texture; backdrop: Texture; workshop: Texture; soft: DirectionalLight[]; back: DirectionalLight } | null = null;
  const told = cinemaUniforms();
  const tint = new Color();
  /** The place around the figure, and the shadows on its floor. */
  let setting: ChibiSet | null = null;
  let placeRequest = 0;
  const cast = new ShadowMaterial({ opacity: 0.5, transparent: true, depthWrite: false });
  let darkness = 0;
  const setStudio = (dark: number): void => {
    darkness = dark;
    const left = 1 - (1 - (cinema ? CINEMA_STUDIO.darkest : DARKEST)) * dark;
    const level = cinema ? CINEMA_STUDIO : STUDIO;
    scene.environmentIntensity = level.room * (1 - (1 - DARKEST_ROOM) * dark);
    sky.intensity = level.sky * left;
    rim.intensity = level.rim * left;
    key.intensity = level.key * left;
    key.color.setHex(cinema ? 0xfffaf5 : 0xfff6ea);
    rim.color.setHex(RIM_LIGHT);
    cinema?.back.color.setHex(BACK_LIGHT);
    if (setting) {
      // The figure is lit by where it is.
      const { key: a, rim: b, back: c } = setting.told.lamps;
      if (a) key.color.lerp(tint.setRGB(...a), 0.7);
      if (b) rim.color.lerp(tint.setRGB(...b), 0.85);
      if (c) cinema?.back.color.lerp(tint.setRGB(...c), 0.85);
      setting.dim(dark);
    }
    if (cinema) {
      key.intensity /= KEY_SPREAD.length;
      for (const lamp of cinema.soft) {
        lamp.intensity = key.intensity;
        lamp.color.copy(key.color);
      }
      cinema.back.intensity = CINEMA_STUDIO.back * left;
      scene.backgroundIntensity = 1 - 0.8 * dark;
    }
    background.lerpColors(BACKGROUND, NIGHT, dark);
  };
  setStudio(0);
  const groundMaterial = new MeshStandardMaterial({ color: GROUND, roughness: 0.95, transparent: true, vertexColors: true, depthWrite: false });
  const ground = new Mesh<RingGeometry, Material>(groundGeometry(), groundMaterial);
  ground.receiveShadow = true;
  ground.renderOrder = -1;
  ground.rotation.x = -Math.PI / 2;
  const stage = new Group();
  stage.add(ground);
  scene.add(stage);

  const camera = new PerspectiveCamera(HOME_FOV, 1, 0.01, 100);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = false;
  controls.maxPolarAngle = 95 * DEG;

  /** Turned as a whole: a fight is seen from the side, an entrance from the front. */
  const ring = new Group();
  stage.add(ring);
  const pictures = new KTX2Loader().setTranscoderPath(BASIS_TRANSCODER_PATH).detectSupport(renderer); // the fight versions
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).setKTX2Loader(pictures); // the figures of the stand-alone pages are packed
  let hero: Figure | null = null;
  let rival: Figure | null = null;
  let rivalFile: { url: string; yaw: number; detail: string | null } | null = null;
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
  /** The clock of the page is stopped: `advance` draws. */
  let recording = false;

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

  /** The film being shot: null when the view is the user's. */
  let film: { clip: AnimationClip; shots: Shot[]; inks: number[]; inkFor: number; last: number } | null = null;
  /** The user's own view, given back after the move. */
  const home = { eye: new Vector3(), look: new Vector3(), left: 0, eyeFrom: new Vector3(), lookFrom: new Vector3(), fovFrom: HOME_FOV };
  const looked = new Vector3();
  const aim = new Vector2(0.5, 0.5);
  const live = new Vector3();
  let twos = false;

  /** The song the figure is made and moved by. */
  let song: {
    analysis: MakingAnalysis;
    plan: MakingPlan;
    shots: MakingShot[];
    clock: Clockwork;
    genesis: ChibiGenesis;
    turns: Turn[];
    turn: Turn | null;
    /** The time shown, and whether the figure is still being made then; null before the first picture. */
    shown: number | null;
    making: boolean;
    /** The turn of the camera that ends in front of the figure. */
    offset: number;
    freeUntil: number;
    /** The time for what is in the air, which outlives the making. */
    afterglow: { value: number };
  } | null = null;

  const standingAt = (figure: Figure): Stage => {
    const h = figure.size.y;
    const hero_ = new Vector3();
    (figure.mover ?? figure.holder).getWorldPosition(hero_).setY(0);
    const face = hero_.clone().setY(0.66 * h);
    // The face is followed, not nailed to the middle of the picture: a head that moves must be seen to move.
    const top = figure.head ? figure.head.getWorldPosition(live).y + figure.faceUp / FACE_IN_HEAD : h;
    if (figure.head) face.lerp(figure.head.getWorldPosition(live).add(new Vector3(0, figure.faceUp, 0)), 0.8);
    const foe = rival?.holder.getWorldPosition(new Vector3()) ?? null;
    return { height: h, hero: hero_, face, top, front: ring.rotation.y, foe, aspect: camera.aspect };
  };

  const lens = (fov: number): void => {
    camera.fov = fov;
    camera.zoom = 1;
    camera.updateProjectionMatrix();
  };

  /** Puts the camera where the shot wants it; `passed`: real seconds since the last picture. */
  const shoot = (passed: number): void => {
    if (!cinema) return;
    const print = { bars: 0, lines: 0, ink: 0, drawing: 0, centre: aim };
    if (film && hero?.player) {
      const t = hero.player.time;
      const stage = standingAt(hero);
      const at = framingAt(film.shots, film.clip, t, stage);
      if (at) {
        camera.position.copy(at.eye);
        looked.copy(at.look);
        camera.lookAt(at.look);
        camera.rotateZ(at.roll);
        lens(at.fov);
        if (rival) rival.holder.visible = !at.alone;
        camera.updateMatrixWorld();
        live.copy(stage.foe && !at.alone ? stage.foe : stage.hero).setY(0.5 * stage.height).project(camera);
        aim.set(live.x / 2 + 0.5, live.y / 2 + 0.5);
      }
      const marks = filmAt(film.clip, t);
      if (film.inks.some((b) => b > film!.last && b <= t)) film.inkFor = INK_S;
      film.last = t;
      Object.assign(print, { bars: marks.bars, lines: marks.lines, ink: film.inkFor > 0 ? 1 : 0, drawing: Math.floor(t * TWOS) });
      film.inkFor = Math.max(0, film.inkFor - passed);
    } else if (home.left > 0) {
      home.left = Math.max(0, home.left - passed);
      const k = 1 - home.left / GIVE_BACK_S;
      const near = k * k * (3 - 2 * k);
      camera.position.lerpVectors(home.eyeFrom, home.eye, near);
      looked.lerpVectors(home.lookFrom, home.look, near);
      camera.lookAt(looked);
      lens(home.fovFrom + (HOME_FOV - home.fovFrom) * near);
    }
    cinema.film.print(print);
  };

  /** Films a move of the hero; null gives the view back. */
  const direct = (clip: AnimationClip | null): void => {
    if (clip && cinema && !calm) {
      if (!film && home.left <= 0) {
        home.eye.copy(camera.position);
        home.look.copy(controls.target);
      }
      home.left = 0;
      film = { clip, shots: shotsOf(clip), inks: inkBlows(clip), inkFor: 0, last: -1 };
      return;
    }
    if (rival) rival.holder.visible = true;
    if (!film) return;
    film = null;
    home.left = GIVE_BACK_S;
    home.eyeFrom.copy(camera.position);
    home.lookFrom.copy(looked);
    home.fovFrom = camera.fov;
  };
  /** The user takes the camera: from where it is, with their own lens. */
  const takeOver = (): void => {
    if (song?.making) {
      song.freeUntil = performance.now() + LEFT_TO_USER_MS;
      return;
    }
    if (!film && home.left <= 0) return;
    film = null;
    home.left = 0;
    if (rival) rival.holder.visible = true;
    const nearer = Math.tan((camera.fov * DEG) / 2) / Math.tan((HOME_FOV * DEG) / 2);
    camera.position.sub(looked).multiplyScalar(nearer).add(looked);
    controls.target.copy(looked);
    lens(HOME_FOV);
  };

  /** The figure stands on the floor, its light on the ground with it. */
  const stand = (figure: Figure | null): void => {
    if (!figure?.ground) return;
    figure.root.updateMatrixWorld(true);
    figure.holder.position.y = -figure.ground.update();
    figure.effects?.stand(figure.ground.drop, figure.size.y);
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
    stand(hero);
    stand(rival);
    setStudio(hero.effects?.show(player.current, player.time) ?? 0);
    const zoom = film || home.left > 0 ? 1 : 1 / stepBack(player.clip(player.current), player.time);
    if (Math.abs(zoom - camera.zoom) > 1e-4) {
      camera.zoom = zoom;
      camera.updateProjectionMatrix();
    }
    return busy;
  };

  /** Bodies and floor have hollows, effects have none. */
  const adopt = (root: Object3D): void => {
    if (!cinema) return;
    for (const mesh of bodyMeshes(root)) mesh.layers.enable(BODY_LAYER);
    for (const figure of [hero, rival]) if (figure?.effects) figure.effects.film.value = 1;
    cinema.matter.adopt(root);
  };

  /** The place takes the height of the figure that stands in it, and its floor takes the shadows. */
  const settlePlace = (): void => {
    ground.material = setting ? cast : groundMaterial;
    if (!setting || !hero) return;
    setting.fit(hero.size.y);
    setting.film(cinema !== null);
    camera.far = Math.max(camera.far, SET_REACH * hero.size.y);
    camera.updateProjectionMatrix();
    resize();
  };

  /** Reads the fine detail of a figure and lays it on; again and again without harm. */
  const refine = async (figure: Figure | null): Promise<void> => {
    if (!cinema || !figure?.detailUrl || (song?.making && figure === hero)) return;
    const mode = cinema;
    figure.detail ??= ChibiDetail.load(figure.detailUrl);
    const detail = await figure.detail;
    if (!detail || disposed || mode !== cinema || (figure !== hero && figure !== rival) || (song?.making && figure === hero)) return;
    figure.wardrobe?.clear();
    detail.putOn(figure.root);
    figure.laid = detail;
    adopt(figure.root);
    if (figure.worn) await dress(figure.worn);
    render();
  };
  /** The figure as its file has it, at once: the making takes its shapes and matters over, and would be painted from the start with the detail still on it. */
  const bare = (figure: Figure): void => {
    figure.laid?.takeOff();
    figure.laid = null;
  };
  const coarsen = (figure: Figure | null): void => {
    const detail = figure?.detail;
    if (!figure || !detail) return;
    figure.detail = null;
    figure.laid = null;
    void detail.then((d) => {
      if (!d) return;
      if (figure === hero || figure === rival) figure.wardrobe?.clear();
      d.dispose();
      if (!disposed && figure === hero && figure.worn) void dress(figure.worn);
      render();
    });
  };

  /** Lamps, shadows and floor for a figure of this height. */
  const placeLamps = (height: number, reach: number): void => {
    const lamps = cinema ? [key, ...cinema.soft] : [key];
    lamps.forEach((lamp, i) => {
      lamp.position.set(0.45, 1, 0.75);
      if (cinema) lamp.position.set(-0.62, 0.95, 0.85).add(centre.fromArray(KEY_SPREAD[i]!));
      lamp.position.multiplyScalar(height * 2.2);
      lamp.target.position.set(0, height * 0.5, 0);
      Object.assign(lamp.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: height * 0.3, far: height * 5 });
      lamp.shadow.camera.updateProjectionMatrix();
      lamp.shadow.normalBias = 0.012 * height;
    });
    told.uThread.value = THREADS / height;
  };
  const relight = (): void => {
    if (hero) placeLamps(hero.size.y, hero.size.y * (hero.player ? 1.7 : 0.9));
  };

  const setCinema = (on: boolean): void => {
    if (disposed || on === (cinema !== null)) return;
    if (cinema) {
      const { film, matter, studio, backdrop, workshop, soft, back } = cinema;
      direct(null);
      if (home.left > 0) {
        home.left = 0;
        camera.position.copy(home.eye);
        controls.target.copy(home.look);
        lens(HOME_FOV);
        controls.update();
      }
      cinema = null;
      matter.release();
      coarsen(hero);
      coarsen(rival);
      for (const figure of [hero, rival]) if (figure?.effects) figure.effects.film.value = 0;
      film.dispose();
      studio.dispose();
      backdrop.dispose();
      workshop.dispose();
      for (const lamp of [...soft, back]) {
        scene.remove(lamp, lamp.target);
        lamp.dispose();
      }
      rim.position.set(-2, 2.5, -3);
      scene.environment = environment;
      scene.background = background;
      scene.backgroundIntensity = 1;
      groundMaterial.roughness = 0.95;
      groundMaterial.color.copy(GROUND);
    } else {
      const set = cinemaStudio();
      const studio = pmrem.fromScene(set, 0.015).texture;
      disposeTree(set);
      const lamp = (): DirectionalLight => {
        const made = new DirectionalLight(key.color, 0);
        made.castShadow = key.castShadow;
        made.shadow.mapSize.copy(key.shadow.mapSize);
        made.shadow.radius = key.shadow.radius;
        return made;
      };
      const back = new DirectionalLight(BACK_LIGHT, 0);
      back.position.set(2.6, 1.8, -2.6);
      rim.position.set(-2.6, 2.2, -2.6);
      cinema = { film: new ChibiCinema(renderer, told), matter: new CinemaMatter(told), studio, backdrop: cinemaBackdrop(), workshop: cinemaBackdrop(96, WORKSHOP.paper), soft: KEY_SPREAD.slice(1).map(lamp), back };
      scene.add(back);
      for (const one of cinema.soft) scene.add(one, one.target);
      scene.environment = studio;
      scene.background = song?.making ? cinema.workshop : cinema.backdrop;
      groundMaterial.roughness = 1;
      groundMaterial.color.copy(CINEMA_GROUND);
      adopt(ground);
      for (const figure of [hero, rival]) {
        if (figure) adopt(figure.root);
        void refine(figure);
      }
    }
    relight();
    settlePlace();
    setStudio(darkness);
    resize();
  };

  const draw = (): void => {
    if (cinema) cinema.film.render(scene, camera, HOLLOW_REACH * (hero?.size.y ?? 1));
    else renderer.render(scene, camera);
  };

  /** The figure goes back to its first wire, or is given whole. */
  const makeOrGive = (making: boolean): void => {
    if (!song || !hero?.player || !hero.ground) return;
    const { genesis, clock } = song;
    song.making = making;
    if (cinema) scene.background = making ? cinema.workshop : cinema.backdrop;
    clock.group.visible = making;
    ground.visible = !making;
    if (setting) setting.group.visible = !making;
    if (rival) rival.holder.visible = !making;
    hero.ground.standing = making;
    hero.wardrobe?.clear();
    if (making) {
      film = null;
      home.left = 0;
      hero.player.freeze();
      hero.effects?.show(null, 0);
      setStudio(0);
      stage.position.set(0, 0, 0);
      ring.position.set(0, 0, 0);
      ring.rotation.y = 0;
      bare(hero);
      genesis.lend();
    } else {
      genesis.release();
      told.uMaking.value = NOT_MAKING;
      setStudio(0);
      hero.holder.rotation.y = 0;
      setSide('front');
      void refine(hero);
    }
    stand(hero);
    adopt(hero.root);
    placeLamps(hero.size.y, hero.size.y * (making ? 2 : 1.7));
  };

  /** The camera of the making at `t`. */
  const filmMaking = (t: number): void => {
    if (!song || !hero) return;
    const h = hero.size.y;
    const { shots, genesis, offset, plan } = song;
    // Reduced motion: one view, still, in front.
    const at = calm ? { az: 0, el: 8, away: 3.4, fov: HOME_FOV, look: 0.48, work: 0, roll: 0 } : makingViewAt(shots, t);
    genesis.workAt(t, looked);
    looked.applyAxisAngle(UP, hero.holder.rotation.y);
    looked.set(looked.x * at.work, at.look + (looked.y - at.look) * at.work, looked.z * at.work).multiplyScalar(h);
    if (performance.now() < song.freeUntil) return;
    const a = (at.az + (calm ? 0 : offset)) * DEG + (calm ? hero.holder.rotation.y : 0);
    const e = at.el * DEG;
    // On a phone held upright the width is what is short.
    const away = at.away * h * Math.max(1, 0.86 / camera.aspect);
    camera.position.set(looked.x + Math.sin(a) * Math.cos(e) * away, Math.max(0.03 * h, looked.y + Math.sin(e) * away), looked.z + Math.cos(a) * Math.cos(e) * away);
    camera.lookAt(looked);
    camera.rotateZ(at.roll * DEG);
    lens(at.fov);
    controls.target.copy(looked);
    const flash = calm ? 0 : Math.max(0, 1 - (plan.madeAt - t) / FLASH_IN_S);
    cinema?.film.print({ bars: 0, lines: 0, ink: 0, drawing: 0, centre: aim.set(0.5, 0.5), flash: flash * flash });
  };

  /** Shows the moves of the song at `t`; `passed` seconds after the last picture, or from anywhere. */
  const moveTo = (t: number, passed: number): void => {
    if (!song || !hero?.player) return;
    const { turns, plan, genesis } = song;
    const now = calm ? null : turnAt(turns, t);
    const goOn = (seconds: number): void => {
      for (let left = seconds; left > 1e-6; left -= MAX_STEP_S) step(Math.min(MAX_STEP_S, left));
    };
    const jumped = passed < 0 || passed > JUMP_S;
    if (now && (jumped || now.turn !== song.turn)) {
      song.turn = now.turn;
      if (jumped) ring.position.set(0, 0, 0);
      play(now.turn.name);
      moving = true;
      goOn(now.seconds);
    } else if (!now && (jumped || (song.turn && hero.player.current === song.turn.name))) {
      song.turn = null;
      if (!calm) hero.player.rest();
      moving = !calm;
      follow(0);
      shoot(jumped ? GIVE_BACK_S : passed);
    } else {
      if (!calm) moving = true;
      goOn(passed);
    }
    const since = t - plan.madeAt;
    genesis.group.visible = since < AFTERGLOW_S;
    if (cinema && since < FLASH_OUT_S && !calm) cinema.film.flash((1 - since / FLASH_OUT_S) ** 2);
  };

  const at = (t: number): void => {
    if (!song || !hero || disposed) return;
    const now = performance.now();
    if (song.shown !== null && t > song.shown && t - song.shown < JUMP_S && !recording) spare((now - before) / 1000);
    before = now;
    const making = t < song.plan.madeAt;
    const first = song.shown === null || making !== song.making;
    const passed = first ? NaN : t - song.shown!;
    if (first) makeOrGive(making);
    song.shown = t;
    if (making) {
      told.uMaking.value = t;
      song.clock.update(t, t / song.plan.madeAt, song.plan.beats);
      song.genesis.group.visible = true;
      song.genesis.update(t);
      hero.holder.rotation.y = song.clock.table.rotation.y;
      // The lamps of the workshop go down with the varnish: the figure opens its eyes in its own light.
      const { start, end } = song.plan.stages.at(-1)!;
      const lit = 1 - Math.min(1, Math.max(0, (t - start) / (end - start)));
      if (cinema) {
        scene.backgroundIntensity = 0.2 + 0.8 * lit;
        scene.environmentIntensity = CINEMA_STUDIO.room * (1 + 0.35 * lit);
      }
      filmMaking(t);
    } else {
      moveTo(t, first ? -1 : passed);
    }
    // What is in the air goes on after the figure is made.
    song.afterglow.value = t;
    draw();
  };

  const perform = (analysis: MakingAnalysis | null): boolean => {
    if (song) {
      const { clock, genesis } = song;
      if (song.making) makeOrGive(false);
      if (hero && cinema) cinema.matter.forget(hero.root);
      song = null;
      genesis.dispose();
      clock.dispose();
      ground.visible = true;
      if (setting) setting.group.visible = true;
      if (hero) adopt(hero.root);
      hero?.player?.rest();
      if (hero?.player && !calm) start();
      render();
    }
    if (!analysis || !hero?.player || !hero.ground) return false;
    const { player, holder, root, size } = hero;
    if (frame) cancelAnimationFrame(frame);
    frame = 0;
    moving = false;
    hero.wardrobe?.clear();
    bare(hero);
    player.freeze();
    hero.ground.standing = true;
    holder.rotation.y = 0;
    stand(hero);
    const plan = makingPlan(analysis, CHIBI_STAGES, CHIBI_LENGTH);
    const clock = new Clockwork();
    clock.group.scale.setScalar(size.y);
    const afterglow = { value: 0 };
    const genesis = new ChibiGenesis({ meshes: bodyMeshes(root), holder, height: size.y, plan, time: told.uMaking, air: afterglow });
    holder.add(genesis.group);
    stage.add(clock.group);
    const shots = makingShots(plan);
    clock.update(plan.madeAt, 1, plan.beats);
    const facts = player.moves.map((m) => factsOf(m, player.clip(m.name)!, cinema !== null && !calm));
    song = {
      analysis,
      plan,
      shots,
      clock,
      genesis,
      turns: programme(facts, analysis, plan.madeAt),
      turn: null,
      shown: null,
      making: false,
      offset: clock.table.rotation.y / DEG - makingViewAt(shots, plan.madeAt).az,
      freeUntil: 0,
      afterglow,
    };
    genesis.release();
    adopt(clock.group);
    adopt(genesis.group);
    at(0);
    return true;
  };

  /** Everything goes on by `passed` real seconds. */
  const step = (passed: number): void => {
    if (!moving || !hero?.player) return;
    setting?.update(Math.min(MAX_STEP_S, passed));
    const pace = film && hero.player.current === film.clip.name ? filmAt(film.clip, hero.player.time).pace : 1;
    const seconds = Math.min(MAX_STEP_S, passed) * speed * pace;
    hero.player.drawings = cinema && twos ? TWOS : 0;
    const alive = hero.player.update(seconds);
    moving = follow(seconds) || alive;
    const shake = hero.player.shake();
    stage.position.set(shake.x * radius, shake.y * radius, 0);
    shoot(Math.min(MAX_STEP_S, passed));
  };

  /** Too slow a device loses pixels, then the cinema mode, then the shadows. */
  const spare = (passed: number): void => {
    const cut = budget.add(passed);
    if (cut === 'pixels') {
      renderer.setPixelRatio(1);
      resize();
    } else if (cut === 'cinema' && cinema) {
      setCinema(false);
      onCinemaLost?.();
    } else if (cut === 'shadows') key.castShadow = false;
  };

  /** The stage is on the screen: scrolled away, a figure that moves by itself waits. */
  let inSight = true;
  const render = (): void => {
    if (disposed || frame || recording || !inSight) return;
    frame = requestAnimationFrame((now) => {
      frame = 0;
      if (disposed) return;
      if (song) {
        // The song moves the figure; here a view that was turned or a window that grew is drawn again.
        draw();
        return;
      }
      if (moving && hero?.player) {
        const passed = Math.max(0, (now - before) / 1000);
        step(passed);
        spare(passed);
      }
      before = now;
      draw();
      if (moving) render();
    });
  };
  controls.addEventListener('start', takeOver);
  controls.addEventListener('change', render);

  const resize = (): void => {
    const w = Math.max(1, container.clientWidth);
    const h = Math.max(1, container.clientHeight);
    renderer.setSize(w, h, false);
    cinema?.film.setSize(w, h, renderer.getPixelRatio());
    setting?.sharpen((h * renderer.getPixelRatio()) / 2);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    render();
  };
  const observer = new ResizeObserver(resize);
  observer.observe(container);
  const sight =
    typeof IntersectionObserver === 'undefined'
      ? null
      : new IntersectionObserver((entries) => {
          const on = entries.at(-1)?.isIntersecting ?? true;
          if (on === inSight || disposed) return;
          inSight = on;
          before = performance.now(); // the time out of sight is not played
          render();
        });
  sight?.observe(container);
  resize();

  let side: ChibiSide = 'front';
  const setSide = (chosen: ChibiSide): void => {
    side = chosen;
    film = null;
    home.left = 0;
    if (camera.fov !== HOME_FOV) lens(HOME_FOV);
    controls.target.set(0, homeY, 0);
    const a = SIDES[side] * DEG;
    // On a phone held upright the width is what is short.
    const room = Math.max(hero?.player ? ACTION_ROOM : 1.05, 1.15 / camera.aspect) * (rival ? DUEL_ROOM : 1);
    const distance = (radius / Math.sin((camera.fov * DEG) / 2)) * room;
    camera.position.set(Math.sin(a) * distance, controls.target.y + radius * 0.25, Math.cos(a) * distance);
    camera.near = distance / 100;
    camera.far = Math.max(distance * 10, setting ? SET_REACH * (hero?.size.y ?? 1) : 0);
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
    if (song) return;
    if (!moving) before = performance.now();
    moving = true;
    render();
  };

  /** The guard is not filmed: the view is the user's. */
  const filmed = (name: string): void => {
    const move = hero?.player?.moves.find((m) => m.name === name);
    direct(move && move.kind !== 'idle' ? (hero?.player?.clip(name) ?? null) : null);
  };

  const play = (name: string): void => {
    if (!hero?.player?.play(name)) return;
    if (calm) rival?.player?.rest();
    stageMove(name);
    filmed(name);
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
    filmed(name);
    shoot(film ? 0 : GIVE_BACK_S);
    render();
  };

  const load = async (url: string, yawDeg: number, detailUrl: string | null, isStale: () => boolean, asRival: boolean): Promise<Figure | null> => {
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
    const told = readFight(root.userData);
    const fight = told && fightParts(root);
    if (fight) keepLevel(fight, 0);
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
      // A flat lacquered top sends the lamp straight into the eye behind the figure: a white disc.
      const matter = mesh.material as MeshStandardMaterial;
      if (/plinth|base/.test(mesh.name) && matter.roughness < PLINTH_ROUGHNESS) {
        mesh.material = matter.clone();
        (mesh.material as MeshStandardMaterial).roughness = PLINTH_ROUGHNESS;
        (mesh.material as MeshStandardMaterial).name = 'plinth';
      }
    }
    const holder = new Group();
    holder.add(root);
    holder.updateMatrixWorld(true);
    const head = jointNamed(root, 'head');
    const faceUp = head ? FACE_IN_HEAD * (size.y - head.getWorldPosition(new Vector3()).y) : 0;
    const ground = clips.length > 0 ? new ChibiGround(root, size.y) : null;
    let player: ChibiPlayer | null = null;
    let effects: ChibiEffects | FightEffects | null = null;
    if (clips.length > 0) {
      // A bone or an effect takes the mesh out of the box it was loaded with.
      root.traverse((node) => (node.frustumCulled = false));
      player = new ChibiPlayer(root, clips, calm, asRival ? undefined : heroMoved);
      effects = told && fight ? new FightEffects(root, fight, told, clips, size.y, asRival ? 0 : undefined) : new ChibiEffects(root, clips, size.y, !asRival);
      effects.show(null, 0);
    }
    return { root, holder, size, triangles: Math.round(count), player, effects, wardrobe: null, head, mover: jointNamed(root, 'mover'), faceUp, detailUrl, detail: null, laid: null, worn: null, ground };
  };

  const heroMoved = (name: string | null): void => {
    if (name === null) {
      reactions = [];
      place = duelPlace(undefined);
      direct(null);
    }
    onMove?.(name);
  };

  const drop = (figure: Figure | null): void => {
    if (!figure) return;
    figure.wardrobe?.dispose();
    cinema?.matter.forget(figure.root);
    coarsen(figure);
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
    on.worn = request;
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
    adopt(on.root);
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
    const { url, yaw, detail } = rivalFile;
    const stale = (): boolean => disposed || mine !== rivalRequest;
    const made = await load(url, yaw, detail, stale, true);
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
    adopt(made.root);
    void refine(made);
    ring.add(made.holder);
    made.player.rest();
    stand(made);
    const a = place.azimuth * DEG;
    made.holder.position.set(Math.sin(a) * place.distance, 0, Math.cos(a) * place.distance);
    settle(moving ? 0 : Infinity);
    setSide(side);
    if (!calm) start();
    return true;
  };

  return {
    async show(url, yawDeg, detailUrl = null) {
      const mine = ++request;
      const stale = (): boolean => disposed || mine !== request;
      const made = await load(url, yawDeg, detailUrl, stale, false);
      if (stale()) {
        if (made) drop(made);
        return false;
      }
      rivalRequest++;
      perform(null);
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
      relight();
      settlePlace();
      adopt(made.root);
      void refine(made);
      homeY = size.y / 2;
      controls.target.set(0, homeY, 0);
      place = duelPlace(undefined);
      setSide('front');
      stand(made);
      if (player && !calm) play((player.moves.find((m) => m.kind === 'entrance') ?? player.moves[0]!).name);
      if (rivalFile) void callRival();
      return true;
    },
    setRival(url, yawDeg, detailUrl = null) {
      rivalFile = url === null ? null : { url, yaw: yawDeg, detail: detailUrl };
      if (url !== null) return callRival();
      rivalRequest++;
      sendAway();
      if (hero) setSide(side);
      if (hero?.player && !calm) start();
      return Promise.resolve(true);
    },
    dress,
    async setPlace(url) {
      const mine = ++placeRequest;
      const made = url === null ? null : await ChibiSet.load(url, loader);
      if (disposed || mine !== placeRequest) {
        made?.dispose();
        return false;
      }
      setting?.dispose();
      setting = made;
      if (made) stage.add(made.group);
      settlePlace();
      setStudio(darkness);
      render();
      return url === null || made !== null;
    },
    setCinema,
    setTwos(on) {
      twos = on;
    },
    perform,
    at,
    performing() {
      if (!song || song.shown === null) return { chapter: null, share: 0, move: null };
      if (!song.making) return { chapter: null, share: 1, move: hero?.player?.current ?? null };
      const { index, share } = chapterAt(song.plan, song.shown);
      return { chapter: song.plan.stages[index]!.id, share, move: null };
    },
    advance(seconds, drawn = true) {
      recording = true;
      step(seconds);
      if (drawn) draw();
    },
    async detailed() {
      await Promise.all([refine(hero), refine(rival)]);
    },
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
      perform(null);
      setCinema(false);
      disposed = true;
      if (frame) cancelAnimationFrame(frame);
      observer.disconnect();
      sight?.disconnect();
      controls.removeEventListener('change', render);
      controls.removeEventListener('start', takeOver);
      controls.dispose();
      sendAway();
      drop(hero);
      hero = null;
      for (const pack of packs.values()) void pack.then((p) => p && disposeTree(p.root));
      packs.clear();
      pictures.dispose();
      ground.geometry.dispose();
      groundMaterial.dispose();
      cast.dispose();
      setting?.dispose();
      environment.dispose();
      room.dispose();
      pmrem.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      renderer.domElement.remove();
    },
  };
}
