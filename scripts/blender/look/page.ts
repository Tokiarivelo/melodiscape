/** The page `look.cjs` photographs: a model of `/models` with the very materials of the app, on a ground, in the light of a time of day. */
import { AgXToneMapping, BackSide, Box3, Color, DirectionalLight, DoubleSide, FloatType, FrontSide, Group, HemisphereLight, InstancedMesh, Matrix4, Mesh, MeshStandardMaterial, OrthographicCamera, PCFShadowMap, PerspectiveCamera, PlaneGeometry, Scene, ShaderMaterial, SphereGeometry, Vector3, WebGLRenderer, WebGLRenderTarget, type Texture } from 'three';
import { crowdItemsOf, crowdPosesAt } from '../../../apps/web/src/engine/crowd';
import { buildSpawnPlan } from '../../../apps/web/src/engine/spawn-plan';
import { worldStateAt } from '../../../apps/web/src/engine/world-state';
import { EnvironmentView } from '../../../apps/web/src/xr/views/environment-view';
import { StructureView } from '../../../apps/web/src/xr/views/structure-view';
import { HorizonView } from '../../../apps/web/src/xr/views/horizon-view';
import { SunShadow } from '../../../apps/web/src/xr/lighting/sun-shadow';
import { worldSpan } from '../../../apps/web/src/engine/city';
import { WeatherView } from '../../../apps/web/src/xr/views/weather-view';
import { weatherStore } from '../../../apps/web/src/xr/weather-store';
import { anchorPlacement, rootScale, scaleStore, setWorldSpan } from '../../../apps/web/src/xr/scale';
import { buildCity, CITY_FOOTPRINT, cityOf, templateHasCity } from '../../../apps/web/src/engine/city';
import { funfairLayout } from '../../../apps/web/src/engine/funfair';
import { zooLayout } from '../../../apps/web/src/engine/zoo';
import { cableCar, cablePoint, metroLines } from '../../../apps/web/src/engine/transit';
import { TransitView } from '../../../apps/web/src/xr/views/transit-view';
import { RideCockpit } from '../../../apps/web/src/xr/views/ride-cockpit';
import { RIDE_CABINS, type CabinKind } from '../../../apps/web/src/xr/views/ride-cabins';
import { setRidden } from '../../../apps/web/src/xr/views/ridden';
import { fleetOf } from '../../../apps/web/src/engine/fleet';
import { deckOf, getUp } from '../../../apps/web/src/engine/cabin-walk';
import { filmClear, motionOf, rideRoutes } from '../../../apps/web/src/engine/ride';
import { cabinPoint, RIDE_EYES } from '../../../apps/web/src/engine/ride-seats';
import { RIDE_SHOTS } from '../../../apps/web/src/engine/ride-shots';
import { streetTrafficOf } from '../../../apps/web/src/engine/traffic';
import { templateIsCity } from '../../../apps/web/src/engine/town';
import { podCraft, tourOf, tourRoutes } from '../../../apps/web/src/engine/tour';
import { GLASS_LIGHT, authoredBuildingMaterial } from '../../../apps/web/src/xr/shapes/city-materials';
import { AIR, setAir, skyDomeUniforms, SKY_DOME_FRAGMENT, SKY_DOME_VERTEX } from '../../../apps/web/src/xr/lighting/air';
import { rangeGeometry, mountainMaterial, syncAirLight } from '../../../apps/web/src/xr/shapes/great-range';
import { setWaterAir, syncWater, waterMaterial } from '../../../apps/web/src/xr/shapes/water-material';
import { skyPanorama } from '../../../apps/web/src/xr/lighting/sky-panorama';
import { addMatter, glassMaterial, hasMatter, leafShadowMaterial, LOD_ATTRIBUTE, ROOM_ATTRIBUTE, splitGlass } from '../../../apps/web/src/xr/shapes/matter-shading';
import { CURVED_BUILDING_MODELS, fitBuildingModel, isNaturalModel, loadModelFile, MODELS } from '../../../apps/web/src/xr/shapes/model-catalog';
import { CARD_COLUMNS, CARD_ROWS, TREE_CARDS } from '../../../apps/web/src/xr/shapes/tree-cards';
import { lodGeometries } from '../../../apps/web/src/xr/shapes/lod-twins';
import { loadSkyEnvironment, polishedMaterial } from '../../../apps/web/src/xr/shapes/polished-materials';

const LIGHTS = {
  day: { sun: 0xfff1dc, power: 3.2, sky: 0xcfe0ff, ground: 0x6b6256, fill: 0.9, back: 0x9fb9d6, night: 0 },
  sunset: { sun: 0xffa562, power: 2.6, sky: 0x8a86c4, ground: 0x4a3a35, fill: 0.7, back: 0xc77f62, night: 0.35 },
  night: { sun: 0xc9b8ff, power: 0.9, sky: 0x46507a, ground: 0x20202a, fill: 0.7, back: 0x10131f, night: 1 },
} as const;
const renderer = new WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = PCFShadowMap;
renderer.toneMapping = AgXToneMapping;
document.body.append(renderer.domElement);

function shoot(scene: Scene, camera: PerspectiveCamera): void {
  renderer.setPixelRatio(1);
  renderer.setSize(innerWidth, innerHeight);
  renderer.render(scene, camera);
}

/** Ground, sky light and a sun with its shadow, for an object `long` metres long. */
function light(scene: Scene, time: keyof typeof LIGHTS, long: number): void {
  const look = LIGHTS[time];
  const ground = new Mesh(new PlaneGeometry(long * 30, long * 30).rotateX(-Math.PI / 2), new MeshStandardMaterial({ color: time === 'night' ? 0x30323c : 0x8f8c86, roughness: 0.95 }));
  ground.receiveShadow = true;
  scene.add(ground, new HemisphereLight(look.sky, look.ground, look.fill));
  const sun = new DirectionalLight(look.sun, look.power);
  sun.name = 'sun';
  sun.position.set(0.55, time === 'sunset' ? 0.35 : 0.9, 0.75).multiplyScalar(long * 3);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -long, right: long, top: long, bottom: -long, near: 0.01, far: long * 8 });
  sun.shadow.bias = -0.0006;
  sun.shadow.normalBias = long * 0.002;
  scene.add(sun);
}

/** An empty scene under the sky of a time of day; with its lights when `long` > 0. */
async function stage(time: keyof typeof LIGHTS, long: number): Promise<{ scene: Scene; sky: Texture | null }> {
  const look = LIGHTS[time];
  const scene = new Scene();
  scene.background = new Color(look.back);
  const sky = time === 'night' ? await loadSkyEnvironment() : skyPanorama(time);
  scene.environment = sky;
  scene.environmentIntensity = time === 'night' ? 1.6 : 0.75;
  GLASS_LIGHT.night.value = look.night;
  GLASS_LIGHT.sun.value = time === 'night' ? 0 : 1;
  if (long > 0) light(scene, time, long);
  return { scene, sky };
}

/** `@transit`: the metro and the cable car of a city as the world draws them, looked at from a place given in plate units. */
let world: Promise<TransitView> | null = null;
async function transit(time: keyof typeof LIGHTS, eye: number[]): Promise<string> {
  const city = buildCity(7, 84, false, 4);
  world ??= (async () => {
    const view = new TransitView(city, { metro: true });
    await Promise.all(['metro_head', 'metro_car', 'cable_cabin'].map((f) => loadModelFile(f)));
    await new Promise((r) => setTimeout(r, 300));
    return view;
  })();
  const view = await world;
  const { scene } = await stage(time, 1.2);
  scene.add(view.object);
  const [kind, u, off, y, au, aoff, ay, t] = eye as [number, number, number, number, number, number, number, number];
  view.update(t);
  const k = city.transitScale;
  let at: (s: number, o: number, h: number) => Vector3;
  if (kind === 9) {
    const car = cableCar(city)!;
    at = (s, o, h) => {
      const p = cablePoint(car, s < 0 ? car.length + s : s);
      return new Vector3(p.x - p.tz * o * k, car.height + h * k, p.z + p.tx * o * k);
    };
  } else {
    const line = metroLines(city)[kind]!;
    const c = line.stations[0]!;
    at = (s, o, h) => (line.axis === 'x' ? new Vector3(c + s, (line.height + h) * k, line.at + o * k) : new Vector3(line.at + o * k, (line.height + h) * k, c + s));
  }
  const camera = new PerspectiveCamera(42, innerWidth / innerHeight, 0.002, 200);
  camera.position.copy(at(u, off, y));
  camera.lookAt(at(au, aoff, ay));
  const focus = at(au, aoff, ay);
  const sun = scene.getObjectByName('sun') as DirectionalLight;
  sun.position.add(focus);
  sun.target.position.copy(focus);
  scene.add(sun.target);
  view.object.traverse((o) => { o.castShadow = !o.name.endsWith('glass'); o.receiveShadow = true; });
  shoot(scene, camera);
  const parts = view.object.children.filter((o) => o.visible).map((o) => `${o.name} ${Math.round((o as Mesh).geometry.index ? (o as Mesh).geometry.index!.count / 3000 : (o as Mesh).geometry.getAttribute("position").count / 3000)}k`);
  return `transit, scale ${k}, ${parts.join(', ')}`;
}

/** `@sky`: the dome alone over a still lake, to judge clouds and colours. `@sky=COVER:AZIMUTH,HEIGHT,FOV` (degrees, 0 = towards the sun). */
async function drawSky(time: keyof typeof LIGHTS, eye: number[], cover: number): Promise<string> {
  const scene = new Scene(), [az = 0, up = 12, fov = 60] = eye, e = ((time === 'sunset' ? 5 : time === 'night' ? 30 : 38) * Math.PI) / 180;
  const sun = new Vector3(0, Math.sin(e), -Math.cos(e));
  for (let i = 0; i < 60; i += 1) { setAir(time, sun, cover, 0, 0, 0); await new Promise((r) => setTimeout(r, 40)); }
  const dome = new Mesh(new SphereGeometry(3000, 64, 32), new ShaderMaterial({ vertexShader: SKY_DOME_VERTEX, fragmentShader: SKY_DOME_FRAGMENT, uniforms: skyDomeUniforms(), side: BackSide, toneMapped: false }));
  const wet = waterMaterial({ color: 0x9fd0d8 }), lake = new Mesh(new PlaneGeometry(400, 400).rotateX(-Math.PI / 2).scale(1, 1, 1), wet);
  lake.scale.setScalar(10);
  lake.position.y = -3;
  setWaterAir(true);
  syncWater(wet);
  syncAirLight();
  const range = new Mesh(rangeGeometry(7, { height: 34, sharp: 0.9, inner: 56, outer: 194 }), mountainMaterial({ forest: '#33472b', meadow: '#7d8a4a', rock: '#8b857c', trees: 9, snow: 15, metres: 45, air: 1500 }));
  range.scale.setScalar(7);
  range.position.y = -3.5;
  scene.add(dome, lake, range);
  const camera = new PerspectiveCamera(fov, innerWidth / innerHeight, 0.1, 5000), a = (az * Math.PI) / 180, u = (up * Math.PI) / 180;
  camera.lookAt(Math.sin(a) * Math.cos(u), Math.sin(u), -Math.cos(a) * Math.cos(u));
  shoot(scene, camera);
  return `sky ${time}, cover ${cover}`;
}

/** `@seat=KIND:YAW,PITCH,FOV,X,Y,Z:T`: the inside of a vehicle as its traveller sees it (`ride-cockpit.ts`): the head turned (degrees, + = to the
 * right, + = up), the eye moved X forward, Y up, Z right (metres). It stands on a plain at the height of its eye. */
const cockpit = new RideCockpit();
async function seat(time: keyof typeof LIGHTS, [yaw = 0, pitch = -5, fov = 62, x = 0, y = 0, z = 0]: number[], kind: CabinKind, t: number): Promise<string> {
  const { scene } = await stage(time, 6);
  const sun = new Vector3(0.45, time === 'sunset' ? 0.22 : 0.75, 0.55).normalize();
  for (let i = 0; i < 60; i += 1) setAir(time, sun, 0.3, 0, 0, 0);
  AIR.open = true;
  scene.add(new Mesh(new SphereGeometry(900, 48, 24), new ShaderMaterial({ vertexShader: SKY_DOME_VERTEX, fragmentShader: SKY_DOME_FRAGMENT, uniforms: skyDomeUniforms(), side: BackSide, toneMapped: false, depthWrite: false })));
  const lamp = scene.getObjectByName('sun') as DirectionalLight;
  lamp.position.copy(sun).multiplyScalar(18);
  const at = { x: 0, y: 1.9, z: 0, hx: 1, hz: 0, bend: 0.06, speed: 0.6, alt: 137, climb: 1.4, roll: 0.10, pitch: 0.04 };
  cockpit.prepare(kind);
  for (let i = 0; i < 100 && !cockpit.ready(kind); i += 1) await new Promise((r) => setTimeout(r, 100));
  await new Promise((r) => setTimeout(r, 400));
  cockpit.update(kind, at, 1, t);
  scene.add(cockpit.object);
  const camera = new PerspectiveCamera(fov, innerWidth / innerHeight, 0.02, 2000);
  const e = RIDE_EYES[kind]; // the cabin leans about the eye: the place one stands at leans with it
  const o = cabinPoint({ x: at.x, y: at.y, z: at.z, hx: 1, hz: 0 }, [e[0] + x, e[1] + y, e[2] + z], 1, { pitch: at.pitch, roll: at.roll, about: e });
  camera.position.set(o.x - e[0], o.y - e[1], o.z - e[2]);
  const a = (yaw * Math.PI) / 180, p = (pitch * Math.PI) / 180;
  camera.lookAt(camera.position.x + Math.cos(a) * Math.cos(p), camera.position.y + Math.sin(p), camera.position.z + Math.sin(a) * Math.cos(p));
  shoot(scene, camera);
  AIR.open = false;
  return `seat ${kind}: ${renderer.info.render.triangles} triangles`;
}

/** `@town=ID/ROUTE/SHOT:YAW,PITCH:T`: the same world from a vehicle: `seat` (the head turned by yaw and pitch, degrees) or a shot of `engine/ride-shots.ts`. */
function ride(root: Group, plan: ReturnType<typeof buildSpawnPlan>, routeId: string, shotName: string, [yaw = 0, pitch = 0]: number[], t: number, camera: PerspectiveCamera): void {
  const line = templateHasCity(plan.template) ? null : tourOf(plan.template);
  const city = line ? null : cityOf(plan.template, plan.seed);
  const fleet = city && fleetOf(city, plan.template, plan.seed);
  const routes = city && fleet ? rideRoutes(city, templateIsCity(plan.template), streetTrafficOf(plan), [...fleet.aircraft, ...fleet.boats]) : tourRoutes(line!);
  const route = routes.find((r) => r.id === routeId);
  if (!route?.cabin) throw new Error(`no ride ${routeId}: ${routes.map((r) => r.id).join(' ')}`);
  const { kind, metre, at, body } = route.cabin;
  const seat = route.at(t);
  const shot = RIDE_SHOTS[kind].find((s) => s.name === shotName && shotName !== 'seat');
  const inside = shot?.inside ?? true;
  root.add(cockpit.object);
  cockpit.update(inside || RIDE_CABINS[kind].always ? kind : null, { ...seat, ...motionOf(route, t) }, metre, t, inside ? metre * root.scale.x : 0);
  setRidden(inside || RIDE_CABINS[kind].always ? body : null);
  if (shot && !shot.inside && city && !filmClear(city, route.cabin, shot, t, t + 8)) console.log(`${routeId}/${shotName}: hidden at ${t} s, the film shows the seat instead`);
  const put = (p: { x: number; y: number; z: number }): Vector3 => root.localToWorld(new Vector3(p.x, p.y, p.z));
  if (shot) {
    const place = at(t);
    camera.position.copy(put(cabinPoint(place, shot.eye[0], metre)));
    camera.lookAt(put(cabinPoint(place, shot.at[0], metre)));
    return;
  }
  const a = Math.atan2(seat.hz, seat.hx) + (yaw * Math.PI) / 180;
  const p = ((pitch - RIDE_CABINS[kind].gaze) * Math.PI) / 180;
  camera.position.copy(put(seat));
  camera.lookAt(camera.position.x + Math.cos(a) * Math.cos(p), camera.position.y + Math.sin(p), camera.position.z + Math.sin(a) * Math.cos(p));
  camera.rotateZ(-(seat.roll ?? 0) * 0.55);
}

/** `@town`: a whole world of the store, built by a made-up song, as the app draws it in the Walk view. Eye and aim in plate units. */
let townId = '';
let town: Promise<{ root: Group; views: { object: import('three').Object3D; update(s: ReturnType<typeof worldStateAt>): void }[]; plan: ReturnType<typeof buildSpawnPlan>; scene: Scene; sun: DirectionalLight; shadow: SunShadow; hemi: HemisphereLight }> | null = null;
async function drawTown(time: keyof typeof LIGHTS, eye: number[], spec: string, t: number): Promise<string> {
  const [id = '', routeId = '', shotName = 'seat'] = spec.split('/');
  if (townId !== id) town = null; // another world
  townId = id;
  town ??= (async () => {
    scaleStore.set('immersive');
    const template = await (await fetch(`/template/${id}.json`)).json();
    const notes = Array.from({ length: 1400 }, (_, i) => ({ id: `n${i}`, time: i * 0.04, duration: 0.3, midi: 30 + ((i * 37) % 62), velocity: 0.35 + 0.6 * ((i * 17) % 10) / 10, stem: (['bass', 'other', 'vocals', 'drums'] as const)[i % 4], chordId: null }));
    const plan = buildSpawnPlan({ durationSec: 60, tempoBpm: 120, beats: Array.from({ length: 120 }, (_, i) => i / 2), chords: [], energy: [], notes } as never, template, 1);
    const scene = new Scene();
    const root = new Group();
    const s = rootScale('immersive', template.terrain.size);
    const at = anchorPlacement('immersive');
    root.scale.setScalar(s);
    root.position.set(at.x, at.y, at.z);
    const hemi = new HemisphereLight(0xffffff, 0x808080, 0.8);
    const sun = new DirectionalLight(0xc9b8ff, 1.2);
    root.add(hemi, sun);
    scene.add(root);
    weatherStore.patch({ time, mode: 'clear' } as never);
    const structures = new StructureView(plan), weather = new WeatherView(plan), environment = new EnvironmentView(plan), horizon = new HorizonView(plan);
    const shadow = new SunShadow(renderer, sun, root);
    shadow.setTerrainSize(template.terrain.size);
    setWorldSpan(worldSpan(template));
    root.add(structures.object);
    scene.add(weather.object, environment.object, horizon.object);
    scene.fog = environment.fog;
    const views = [weather, structures, environment, horizon];
    const state = worldStateAt(plan, t);
    for (const v of views) v.update(state); // asks for the picture of the sky
    for (let i = 0; i < 40; i += 1) {
      await new Promise((r) => setTimeout(r, 120));
    }
    for (const v of views) v.update(state);
    return { root, views, plan, scene, sun, shadow, hemi };
  })();
  const { root, views, plan, scene, sun, shadow, hemi } = await town;
  weatherStore.patch({ time, mode: 'clear' } as never);
  const camera = new PerspectiveCamera(60, innerWidth / innerHeight, 0.15, 3600);
  const [x, y, z, ax, ay, az] = eye as [number, number, number, number, number, number];
  camera.position.copy(root.localToWorld(new Vector3(x, y, z)));
  camera.lookAt(root.localToWorld(new Vector3(ax, ay, az)));
  setRidden(null);
  cockpit.object.removeFromParent();
  if (shotName === 'follow') { // somebody or something of the street, looked at from beside it
    const [, kind = '', n = '0'] = /^(\w+?)-(\d+)$/.exec(routeId) ?? [];
    const metre = (CITY_FOOTPRINT.car! * (cityOf(plan.template, plan.seed)?.propScale ?? 1)) / 4.4; // a car is 4.4 m long
    const poses = crowdPosesAt(plan, crowdItemsOf(plan, () => 0.3), t); // where things fly or swim; those over the cap of their kind are put away far below
    const thing = worldStateAt(plan, t).structures.filter((q) => (q.kind === `recipe:${kind}` || q.kind === kind) && (poses.get(q.index)?.y ?? 0) > -1)[Number(n)]; // a plant, a dragon: the n-th that shows
    const moved = thing && poses.get(thing.index);
    const at = moved ?? (thing ? { ...thing.position, yaw: thing.yaw } : streetTrafficOf(plan).poseAt(kind as 'bicycle', Number(n), t));
    if (!at) throw new Error(`${routeId} is not there at ${t} s`);
    const [ahead = 3, up = 1.6, side = 3] = eye;
    const c = Math.cos(at.yaw), d = Math.sin(at.yaw);
    camera.position.copy(root.localToWorld(new Vector3(at.x + (c * ahead - d * side) * metre, at.y + up * metre, at.z + (-d * ahead - c * side) * metre)));
    camera.lookAt(root.localToWorld(new Vector3(at.x, at.y + 0.9 * metre, at.z)));
  } else if (shotName === 'estate') { // the zoo or the funfair, from its gate: eye and aim = aside, up, inward (metres)
    const city = cityOf(plan.template, plan.seed);
    const estate = routeId === 'zoo' ? city?.zoo : city?.funfair;
    if (!estate) throw new Error(`no ${routeId} in ${id}`);
    const gate = (routeId === 'zoo' ? zooLayout : funfairLayout)(estate).find((i) => i.kind.endsWith('_gate'))!;
    const c = Math.cos(gate.yaw), d = Math.sin(gate.yaw);
    const put = (aside: number, up: number, inward: number): Vector3 => root.localToWorld(new Vector3(gate.x + (c * aside - d * inward) * 0.04, up * 0.04, gate.z + (-d * aside - c * inward) * 0.04));
    camera.position.copy(put(x, y, z));
    camera.lookAt(put(ax, ay, az));
  } else if (routeId) {
    const line = templateHasCity(plan.template) ? null : tourOf(plan.template);
    const kind = line ? podCraft(line, Number(routeId.split('-')[1])).cabin : routeId.startsWith('metro') || routeId.startsWith('loop') ? 'train' : (routeId.replace(/-\d+$/, '') as CabinKind);
    if (kind in RIDE_CABINS) cockpit.prepare(kind); // (an unknown route is named below, with those there are)
    for (let i = 0; i < 200 && !cockpit.ready(kind); i += 1) await new Promise((r) => setTimeout(r, 100));
    await new Promise((r) => setTimeout(r, 2500)); // the people aboard
    ride(root, plan, routeId, shotName, eye, t, camera);
  }
  scene.environment = time === 'night' ? await loadSkyEnvironment() : skyPanorama(time);
  scene.environmentIntensity = 0.6;
  scene.add(camera);
  for (let i = 0; i < 3; i += 1) { // the second picture has the levels of detail of its own camera
    const state = worldStateAt(plan, t);
    for (const v of views) v.update(state);
    if (AIR.open) { // as `lightOfTheHour` in the app
      shadow.setSun(AIR.sunDir.value);
      sun.color.copy(AIR.sun);
      sun.intensity = AIR.sunPower;
      hemi.color.copy(AIR.fill);
      hemi.groundColor.copy(AIR.ground);
      hemi.intensity = AIR.fillPower;
    }
    shadow.frame(1, 'high', false);
    shoot(scene, camera);
  }
  const near: string[] = [];
  root.traverse((o) => {
    const m = o as InstancedMesh;
    if (!m.isInstancedMesh || !/:(near|mid|far)$/.test(m.name) || !m.visible) return;
    const p = new Matrix4();
    for (let i = 0; i < m.count; i += 1) {
      m.getMatrixAt(i, p);
      const d = Math.hypot(p.elements[12]! - x, p.elements[14]! - z);
      if (d < 6) near.push(`${m.name.replace('structures:', '')}@${p.elements[12]!.toFixed(1)},${p.elements[14]!.toFixed(1)}`);
    }
  });
  const heavy: [number, string][] = [];
  scene.traverse((o) => {
    const m = o as InstancedMesh;
    const g = m.geometry;
    if (!g || !m.visible || (m.material as { visible?: boolean }).visible === false) return;
    heavy.push([((g.index ? g.index.count : g.getAttribute('position').count) / 3) * (m.isInstancedMesh ? m.count : 1), `${m.name || m.parent?.name}x${m.isInstancedMesh ? m.count : 1}`]);
  });
  heavy.sort((a, b) => b[0] - a[0]);
  (globalThis as { NEAR?: string }).NEAR = near.join(' '); // what stands within six units, for a doubt
  return `${heavy.slice(0, 14).map(([n, name]) => `${name} ${Math.round(n / 1000)}k`).join(', ')}\n${id}: ${renderer.info.render.triangles} triangles, ${renderer.info.render.calls} calls, ${root.scale.x} m a unit`;
}

async function draw(file: string, time: keyof typeof LIGHTS, dir: [number, number, number], zoom: number, aim: [number, number, number], livery: string): Promise<string> {
  if (file.startsWith('@sky')) return drawSky(time, dir as unknown as number[], Number(file.slice(5)) || 0.3);
  if (file.startsWith('@deck=')) { // on foot in the cabin: yaw, pitch, fov, then the place, metres forward and to the right in the frame of the file
    const kind = file.slice(6) as CabinKind;
    const [yaw = 0, pitch = 0, fov = 72, x = 0, z = 0] = dir as unknown as number[];
    const eye = RIDE_EYES[kind], at = getUp(deckOf(kind)!, [x, 0, z]); // the nearest place where one can stand
    return seat(time, [yaw, pitch, fov, at[0] - eye[0], at[1] - eye[1], at[2] - eye[2]], kind, zoom);
  }
  if (file.startsWith('@seat=')) return seat(time, dir as unknown as number[], file.slice(6) as CabinKind, zoom);
  if (file.startsWith('@town=')) return drawTown(time, dir as unknown as number[], file.slice(6), zoom);
  if (file === '@transit') return transit(time, dir as unknown as number[]);
  const { scene, sky } = await stage(time, 0);
  const [name, level = '0'] = file.split('~'); // NAME~2: the model as drawn from afar
  file = name!;
  const whole = await loadModelFile(file);
  if (!whole) throw new Error(`no model ${file}`);
  const raw = whole.hasAttribute(LOD_ATTRIBUTE) ? lodGeometries(whole)[Number(level)]! : whole;
  const kind = Object.keys(MODELS).find((k) => MODELS[k]!.file === file) ?? `recipe:${file}`;
  const building = file.startsWith('city_') && !hasMatter(raw);
  const g = raw.clone();
  g.computeBoundingBox();
  const box = g.boundingBox!.clone();
  g.translate(-(box.min.x + box.max.x) / 2, -box.min.y, -(box.min.z + box.max.z) / 2);
  const size = box.getSize(new Vector3());
  const long = Math.max(size.x, size.y, size.z);
  const [body, panes] = building ? [fitBuildingModel(raw), null] : splitGlass(g);
  let material;
  if (building) material = authoredBuildingMaterial(CURVED_BUILDING_MODELS.has(file));
  else if (hasMatter(g)) {
    material = new MeshStandardMaterial({ vertexColors: true, side: g.hasAttribute(ROOM_ATTRIBUTE) ? DoubleSide : FrontSide });
    addMatter(material, { metres: 1, liveryOnly: true, rooms: g.hasAttribute(ROOM_ATTRIBUTE), time: { value: 8 } });
  } else {
    material = polishedMaterial(kind, g.hasAttribute('color'), sky, 1);
  }
  const paint = hasMatter(g) ? new Color(livery) : new Color().setScalar(kind.startsWith('car') ? 1 : isNaturalModel(kind) ? 1.5 : 1.9);
  if (kind.startsWith('car')) paint.set(livery);
  const side = Math.max(size.x, size.z);
  const add = (geometry: typeof g, m: typeof material, cast: boolean): void => {
    const mesh = new InstancedMesh(geometry, m!, 1);
    mesh.setMatrixAt(0, building ? new Matrix4().makeScale(side, size.y, side) : new Matrix4());
    mesh.setColorAt(0, paint);
    mesh.castShadow = cast;
    if (g.hasAttribute(ROOM_ATTRIBUTE)) mesh.customDepthMaterial = leafShadowMaterial();
    mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    scene.add(mesh);
  };
  add(body, material, true);
  if (panes) add(panes, glassMaterial(sky) as never, false);
  light(scene, time, long);
  const camera = new PerspectiveCamera(30, innerWidth / innerHeight, long / 500, long * 100);
  const at = new Vector3(aim[0] * size.x, aim[1] * size.y, aim[2] * size.z);
  const radius = size.length() / 2 / zoom;
  camera.position.copy(at).addScaledVector(new Vector3(...dir).normalize(), (radius / Math.sin((15 * Math.PI) / 180)) * 0.78);
  camera.lookAt(at);
  shoot(scene, camera);
  return `${file} ${Math.round((g.index ? g.index.count : g.getAttribute('position').count) / 3)} triangles, ${size.toArray().map((v) => v.toFixed(2)).join(' x ')}`;
}
/** The portraits of the trees (`tree-cards.ts`): each seen level from the side in an even light, as a colour to be lit later. */
async function cards(cell: number): Promise<string> {
  const over = 3;
  const canvas = document.createElement('canvas');
  [canvas.width, canvas.height] = [cell * CARD_COLUMNS, cell * CARD_ROWS];
  const out = canvas.getContext('2d')!;
  GLASS_LIGHT.night.value = 1; // no glow of its own
  for (const [n, file] of TREE_CARDS.entries()) {
    const g = (await loadModelFile(file))!.clone();
    g.computeBoundingBox();
    const box = g.boundingBox!;
    const half = Math.max(box.max.x - box.min.x, box.max.z - box.min.z) / 2;
    const high = box.max.y - box.min.y;
    g.translate(-(box.min.x + box.max.x) / 2, -box.min.y, -(box.min.z + box.max.z) / 2);
    const material = new MeshStandardMaterial({ vertexColors: true, side: DoubleSide });
    addMatter(material, { metres: 1, rooms: true });
    const scene = new Scene();
    const mesh = new InstancedMesh(g, material, 1);
    mesh.setMatrixAt(0, new Matrix4());
    mesh.frustumCulled = false;
    scene.add(mesh, new HemisphereLight(0xffffff, 0x9a9a9a, Math.PI));
    const pad = 1.03;
    const camera = new OrthographicCamera(-half * pad, half * pad, high * 1.02, 0, 0.1, 200);
    camera.position.set(0, 0, 80);
    const size = cell * over;
    const target = new WebGLRenderTarget(size, size, { type: FloatType });
    renderer.setRenderTarget(target);
    renderer.setClearColor(0x000000, 0);
    renderer.clear();
    renderer.render(scene, camera);
    const px = new Float32Array(size * size * 4);
    renderer.readRenderTargetPixels(target, 0, 0, size, size, px);
    renderer.setRenderTarget(null);
    const small = new Float32Array(cell * cell * 4);
    for (let y = 0; y < cell; y += 1) for (let x = 0; x < cell; x += 1) {
      const sum = [0, 0, 0, 0];
      for (let j = 0; j < over; j += 1) for (let i = 0; i < over; i += 1) {
        const at = ((y * over + j) * size + x * over + i) * 4;
        if (px[at + 3]! > 0.5) for (let k = 0; k < 4; k += 1) sum[k]! += k < 3 ? px[at + k]! : 1;
      }
      const to = ((cell - 1 - y) * cell + x) * 4;
      if (sum[3]) small.set([sum[0]! / sum[3], sum[1]! / sum[3], sum[2]! / sum[3], sum[3] / (over * over)], to);
    }
    for (let pass = 0; pass < 10; pass += 1) { // the colour goes on past the edge: no dark rim when the picture is made smaller
      const old = small.slice();
      for (let i = 0; i < cell * cell; i += 1) {
        if (old[i * 4]! + old[i * 4 + 1]! > 0) continue;
        const near = [i - 1, i + 1, i - cell, i + cell].filter((q) => q >= 0 && q < cell * cell && old[q * 4]! + old[q * 4 + 1]! > 0);
        if (near.length) for (let k = 0; k < 3; k += 1) small[i * 4 + k] = near.reduce((v, q) => v + old[q * 4 + k]!, 0) / near.length;
      }
    }
    const image = out.createImageData(cell, cell);
    for (let i = 0; i < cell * cell; i += 1) {
      for (let k = 0; k < 3; k += 1) { const v = Math.min(1, small[i * 4 + k]!); image.data[i * 4 + k] = 255 * (v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055); }
      const edge = i % cell === 0 || i % cell === cell - 1 || i < cell;
      image.data[i * 4 + 3] = edge ? 0 : Math.max(1, Math.min(255, small[i * 4 + 3]! * 1.35 * 255)); // 1, not 0: the encoder keeps the colour
    }
    out.putImageData(image, (n % CARD_COLUMNS) * cell, (CARD_ROWS - 1 - Math.floor(n / CARD_COLUMNS)) * cell);
  }
  return canvas.toDataURL('image/webp', 0.9);
}
Object.assign(window, { draw, cards });
