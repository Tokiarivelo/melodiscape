/** The page `look.cjs` photographs: a model of `/models` with the very materials of the app, on a ground, in the light of a time of day. */
import { AgXToneMapping, Box3, Color, DirectionalLight, HemisphereLight, InstancedMesh, Matrix4, Mesh, MeshStandardMaterial, PCFShadowMap, PerspectiveCamera, PlaneGeometry, Scene, Vector3, WebGLRenderer, type Texture } from 'three';
import { buildCity } from '../../../apps/web/src/engine/city';
import { cableCar, cablePoint, metroLines } from '../../../apps/web/src/engine/transit';
import { TransitView } from '../../../apps/web/src/xr/views/transit-view';
import { GLASS_LIGHT, authoredBuildingMaterial } from '../../../apps/web/src/xr/shapes/city-materials';
import { skyPanorama } from '../../../apps/web/src/xr/lighting/sky-panorama';
import { addMatter, glassMaterial, hasMatter, splitGlass } from '../../../apps/web/src/xr/shapes/matter-shading';
import { CURVED_BUILDING_MODELS, fitBuildingModel, isNaturalModel, loadModelFile, MODELS } from '../../../apps/web/src/xr/shapes/model-catalog';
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

async function draw(file: string, time: keyof typeof LIGHTS, dir: [number, number, number], zoom: number, aim: [number, number, number], livery: string): Promise<string> {
  if (file === '@transit') return transit(time, dir as unknown as number[]);
  const { scene, sky } = await stage(time, 0);
  const raw = await loadModelFile(file);
  if (!raw) throw new Error(`no model ${file}`);
  const kind = Object.keys(MODELS).find((k) => MODELS[k]!.file === file) ?? `recipe:${file}`;
  const building = file.startsWith('city_');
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
    material = new MeshStandardMaterial({ vertexColors: true });
    addMatter(material, { metres: 1, liveryOnly: true });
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
Object.assign(window, { draw });
