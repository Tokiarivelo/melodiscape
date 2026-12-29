/**
 * One large fixed shape (the viaducts of a town and their stations) cut into square tiles, so that only those in the picture are drawn; from afar each is drawn without its
 * pieces finer than a pixel (rails, posts, bolts, the edges of beams), which would only flicker.
 */
import { detail } from '../detail';
import { Box3, BufferAttribute, BufferGeometry, Mesh, MeshBasicMaterial, Sphere, Vector3, type Material } from 'three';

/** The corners of the triangles of `geometry`, by the tile (`tiles` along its longer side) the first one stands in. */
function listsOf(geometry: BufferGeometry, tiles: number): number[][] {
  const position = geometry.getAttribute('position');
  geometry.computeBoundingBox();
  const { min, max } = geometry.boundingBox!;
  const side = Math.max(max.x - min.x, max.z - min.z) / tiles || 1;
  const count = geometry.index ? geometry.index.count : position.count;
  const at = (i: number): number => (geometry.index ? geometry.index.getX(i) : i);
  const lists = new Map<number, number[]>();
  for (let i = 0; i + 2 < count; i += 3) {
    const key = Math.floor((position.getX(at(i)) - min.x) / side) * 1000 + Math.floor((position.getZ(at(i)) - min.z) / side);
    let list = lists.get(key);
    if (!list) lists.set(key, (list = []));
    list.push(at(i), at(i + 1), at(i + 2));
  }
  return [...lists.values()];
}

const UNSEEN = new MeshBasicMaterial({ visible: false });
const TILE = 'mwTile';
/**
 * Has `mesh` (a whole town's ground, a range of mountains) drawn by tiles that share its vertices, so that what is behind the viewer is not worked out. The mesh keeps its
 * geometry for whoever reads it and draws nothing itself. To be called again when its geometry or its material changes.
 */
export function drawByTiles(mesh: Mesh, material: Material, tiles: number): void {
  for (const old of mesh.children.filter((o) => o.userData[TILE])) {
    (old as Mesh).geometry.dispose();
    old.removeFromParent();
  }
  const { geometry } = mesh;
  const position = geometry.getAttribute('position');
  mesh.material = UNSEEN;
  for (const list of position ? listsOf(geometry, tiles) : []) {
    const part = new BufferGeometry();
    for (const [name, a] of Object.entries(geometry.attributes)) part.setAttribute(name, a);
    part.setIndex(new BufferAttribute(position.count > 65535 ? Uint32Array.from(list) : Uint16Array.from(list), 1));
    const box = new Box3();
    for (const v of list) box.expandByPoint(centre.fromBufferAttribute(position, v));
    part.boundingBox = box;
    part.boundingSphere = box.getBoundingSphere(new Sphere());
    const tile = new Mesh(part, material);
    tile.name = mesh.name;
    tile.matrixAutoUpdate = false;
    tile.renderOrder = mesh.renderOrder;
    tile.receiveShadow = mesh.receiveShadow;
    tile.userData[TILE] = true;
    mesh.add(tile);
    geometry.addEventListener('dispose', () => part.dispose());
  }
}

/** The triangles of `geometry` by the tile their first corner stands in: the vertices of each tile, renumbered. */
export function tilesOf(geometry: BufferGeometry, tiles: number): BufferGeometry[] {
  return listsOf(geometry, tiles).map((list) => {
    const back = new Map<number, number>();
    const index = Uint32Array.from(list, (v) => {
      let to = back.get(v);
      if (to === undefined) back.set(v, (to = back.size));
      return to;
    });
    const tile = new BufferGeometry();
    for (const [name, a] of Object.entries(geometry.attributes)) {
      const data = new (a.array.constructor as new (n: number) => Float32Array)(back.size * a.itemSize);
      for (const [from, to] of back) for (let k = 0; k < a.itemSize; k += 1) data[to * a.itemSize + k] = a.array[from * a.itemSize + k]!;
      tile.setAttribute(name, new BufferAttribute(data, a.itemSize, a.normalized));
    }
    tile.setIndex(new BufferAttribute(index, 1));
    tile.computeBoundingBox();
    tile.computeBoundingSphere();
    return tile;
  });
}

/** The same corners shared by triangles that only repeat them (built shapes give each triangle its own three). */
export function welded({ attributes, index }: BufferGeometry): Uint32Array {
  const all = Object.values(attributes);
  const width = all.reduce((n, a) => n + a.itemSize, 0);
  const count = attributes.position!.count;
  const rows = new Int32Array(count * width); // each corner as whole numbers, to be compared fast
  let put = 0;
  for (const a of all) {
    for (let v = 0; v < count; v += 1) for (let k = 0; k < a.itemSize; k += 1) rows[v * width + put + k] = Math.round(a.array[v * a.itemSize + k]! * 1e4);
    put += a.itemSize;
  }
  const size = 2 ** Math.ceil(Math.log2(count * 2 + 2));
  const slots = new Int32Array(size).fill(-1);
  const same = new Uint32Array(count);
  for (let v = 0; v < count; v += 1) {
    let hash = 17;
    for (let k = 0; k < width; k += 1) hash = Math.imul(hash ^ rows[v * width + k]!, 0x9e3779b1) ^ (hash >>> 15);
    let slot = (hash ^ (hash >>> 13)) & (size - 1);
    for (; ; slot = (slot + 1) & (size - 1)) {
      const first = slots[slot]!;
      if (first < 0) {
        slots[slot] = v;
        same[v] = v;
        break;
      }
      let k = 0;
      while (k < width && rows[first * width + k] === rows[v * width + k]) k += 1;
      if (k === width) {
        same[v] = first;
        break;
      }
    }
  }
  return Uint32Array.from(index!.array, (v) => same[v]!);
}

/** For each triangle of `list`, how thick the separate piece it belongs to is: the second of the three sides of its box. */
export function thickness(list: Uint32Array, { array }: { readonly array: ArrayLike<number> }): Float32Array {
  const root = new Int32Array(array.length / 3).fill(-1);
  const find = (v: number): number => {
    let r = v;
    while (root[r]! >= 0) r = root[r]!;
    while (v !== r) {
      const next = root[v]!;
      root[v] = r;
      v = next;
    }
    return r;
  };
  for (let i = 0; i < list.length; i += 3) {
    for (const k of [1, 2]) {
      const [a, b] = [find(list[i]!), find(list[i + k]!)];
      if (a !== b) root[b] = a;
    }
  }
  const boxes = new Map<number, number[]>();
  for (const v of list) {
    const r = find(v);
    let box = boxes.get(r);
    if (!box) boxes.set(r, (box = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity]));
    for (let k = 0; k < 3; k += 1) {
      const x = array[v * 3 + k]!;
      if (x < box[k]!) box[k] = x;
      if (x > box[k + 3]!) box[k + 3] = x;
    }
  }
  const thick = new Map([...boxes].map(([r, b]) => [r, [b[3]! - b[0]!, b[4]! - b[1]!, b[5]! - b[2]!].sort((x, y) => x - y)[1]!]));
  return Float32Array.from({ length: list.length / 3 }, (_, i) => thick.get(find(list[i * 3]!))!);
}

/** Near to far, from the distance `from` on (units of the geometry, measured from its near side): a list made beforehand, or the full one without the pieces thinner than `thin`. */
export type LightLists = readonly ({ readonly from: number } & ({ readonly thin: number } | { readonly list: ArrayLike<number> }))[];

const centre = new Vector3();
const eye = new Vector3();

/** Gives `mesh` (its geometry has an index) lighter lists of triangles for the distance, chosen for each picture from where its camera is. */
export function lightenFar(mesh: Mesh, light: LightLists): void {
  const { geometry } = mesh;
  if (!geometry.boundingSphere) geometry.computeBoundingSphere();
  const full = geometry.index!.array;
  const thick = light.some((l) => 'thin' in l) ? thickness(welded(geometry), geometry.getAttribute('position')) : [];
  const all = Array.from(full);
  const lists = light.map((l) => {
    const start = all.length;
    if ('list' in l) for (let i = 0; i < l.list.length; i += 1) all.push(l.list[i]!);
    else for (let i = 0; i < thick.length; i += 1) if (thick[i]! >= l.thin) all.push(full[i * 3]!, full[i * 3 + 1]!, full[i * 3 + 2]!);
    return [start, all.length - start] as const;
  });
  geometry.setIndex(new BufferAttribute(Uint32Array.from(all), 1));
  geometry.setDrawRange(0, full.length);
  mesh.onBeforeRender = (_renderer, _scene, camera) => {
    const ball = geometry.boundingSphere!;
    centre.copy(ball.center).applyMatrix4(mesh.matrixWorld);
    const far = centre.distanceTo(eye.setFromMatrixPosition(camera.matrixWorld)) / mesh.matrixWorld.getMaxScaleOnAxis() - ball.radius;
    let level = lists.length;
    while (level > 0 && far <= light[level - 1]!.from * detail.whole) level -= 1;
    geometry.setDrawRange(...(level === 0 ? ([0, full.length] as const) : lists[level - 1]!));
  };
}

/** The meshes of a large fixed shape, `tiles` along its longer side; the caller adds and disposes of them. The geometry given is freed. */
export function tiledMeshes(geometry: BufferGeometry, material: Material, light: LightLists, tiles = 6): Mesh[] {
  const meshes = tilesOf(geometry, tiles).map((tile) => {
    const mesh = new Mesh(tile, material);
    mesh.matrixAutoUpdate = false; // (a caller that moves it says so)
    lightenFar(mesh, light);
    return mesh;
  });
  geometry.dispose();
  return meshes;
}
