/* Where one can walk in each cabin, measured on the shipped files: `apps/web/src/engine/cabin-decks.json` (read by `engine/cabin-walk.ts`).
     node scripts/blender/tools/decks.mjs $PACK_MODULES [KIND ...] [--show]       every kind in about 20 s; run it again when a cabin or an eye has changed
   The file is cut in voxels of 8 x 5 x 8 cm. A cell is free where a body has a floor and headroom; what joins the place nearest the seat, by steps of 33 cm at most (a steep ship ladder), is the
   deck. Panes, seats and bulkheads are matter like the rest, so nobody walks through them. One character a cell: height of the eye, `.` where one cannot stand. */
import { createRequire } from 'node:module';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const ROOT = resolve(import.meta.dirname, '../../..');
const [modules, ...rest] = process.argv.slice(2);
const show = rest.includes('--show');
const only = rest.filter((a) => a !== '--show');
const need = createRequire(resolve(modules, 'x.js'));
const load = (name) => import(pathToFileURL(need.resolve(name)).href).then((m) => (m.default && Object.keys(m).length <= 2 ? { ...m.default, ...m } : m));
const { NodeIO } = await load('@gltf-transform/core');
const { ALL_EXTENSIONS } = await load('@gltf-transform/extensions');
const { MeshoptDecoder } = await load('meshoptimizer');
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const { RIDE_EYES } = await import(pathToFileURL(`${ROOT}/apps/web/src/engine/ride-seats.ts`).href);
const text = readFileSync(`${ROOT}/apps/web/src/xr/views/ride-cabins.ts`, 'utf8');
const files = Object.fromEntries([...text.matchAll(/^ {2}(\w+): \{\n {4}file: '(\w+)'/gm)].map((m) => [m[1], m[2]]));
/** The hollow of each cabin (`room`): one stays in it, not on the wings nor in the empty hull behind a bulkhead. */
const rooms = Object.fromEntries([...text.matchAll(/^ {2}(\w+): \{\n[\s\S]*?room: \{ min: (\[[^\]]+\]), max: (\[[^\]]+\])/gm)].map((m) => [m[1], [JSON.parse(m[2]), JSON.parse(m[3])]]));
/** Too small to stand up in, or nothing to hold on to: one stays in the seat. */
const SEATED = ['car', 'biplane', 'glider', 'heli', 'plane'];

const CELL = 0.08, RISE = 0.05, REACH = [13, 5], DOWN = 2.3, UP = 1.6;
const BODIES = [[0.17, 1.4], [0.09, 1.25]]; // half the width and the least headroom: upright, then sideways and bent in a narrow aisle
const KNEE = 0.3, STEP = 0.33, EYE = 1.65, HAIR = 0.24, START = 1.7, LEAST = 0.45;
const CODE = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz';

async function voxels(file, eye) {
  const doc = await io.read(`${ROOT}/apps/web/public/models/${file}.glb`);
  const lo = [eye[0] - REACH[0], eye[1] - DOWN, eye[2] - REACH[1]];
  const n = [Math.ceil((2 * REACH[0]) / CELL), Math.ceil((DOWN + UP) / RISE), Math.ceil((2 * REACH[1]) / CELL)];
  const size = [CELL, RISE, CELL];
  const grid = new Uint8Array(n[0] * n[1] * n[2]);
  for (const node of doc.getRoot().listNodes()) {
    const m = node.getWorldMatrix();
    for (const prim of node.getMesh()?.listPrimitives() ?? []) {
      const at = prim.getAttribute('POSITION'), index = prim.getIndices(), q = [0, 0, 0];
      const lod = prim.getAttribute('_LOD');
      const p = new Float32Array(at.getCount() * 3);
      for (let i = 0; i < at.getCount(); i += 1) {
        at.getElement(i, q);
        for (let k = 0; k < 3; k += 1) p[i * 3 + k] = m[k] * q[0] + m[4 + k] * q[1] + m[8 + k] * q[2] + m[12 + k];
      }
      const count = index ? index.getCount() : at.getCount();
      for (let i = 0; i < count; i += 3) {
        const [a, b, c] = [0, 1, 2].map((j) => (index ? index.getScalar(i + j) : i + j) * 3);
        if (lod && Math.round(lod.getScalar(a / 3)) === 3) continue; // a stand-in, drawn from afar only
        let out = false;
        for (let k = 0; k < 3; k += 1) if (Math.max(p[a + k], p[b + k], p[c + k]) < lo[k] || Math.min(p[a + k], p[b + k], p[c + k]) > lo[k] + n[k] * size[k]) out = true;
        if (out) continue;
        const long = Math.max(Math.hypot(p[a] - p[b], p[a + 1] - p[b + 1], p[a + 2] - p[b + 2]), Math.hypot(p[a] - p[c], p[a + 1] - p[c + 1], p[a + 2] - p[c + 2]), Math.hypot(p[b] - p[c], p[b + 1] - p[c + 1], p[b + 2] - p[c + 2]));
        const s = Math.max(1, Math.ceil(long / 0.04));
        for (let u = 0; u <= s; u += 1) {
          for (let v = 0; v <= s - u; v += 1) {
            let id = 0, inside = true;
            for (let k = 0; k < 3; k += 1) {
              const j = Math.floor((p[a + k] + ((p[b + k] - p[a + k]) * u + (p[c + k] - p[a + k]) * v) / s - lo[k]) / size[k]);
              if (j < 0 || j >= n[k]) { inside = false; break; }
              id = id * n[k] + j;
            }
            if (inside) grid[id] = 1;
          }
        }
      }
    }
  }
  return { grid, lo, n };
}

function deckOf({ grid, lo, n }, eye, [min, max], [BODY, HEAD]) {
  const [nx, ny, nz] = n;
  const solid = (i, j, k) => grid[(i * ny + j) * nz + k] === 1;
  const discs = [];
  for (let a = -3; a <= 3; a += 1) for (let b = -3; b <= 3; b += 1) if (Math.hypot(a, b) * CELL <= BODY) discs.push([a, b]);
  const [knee, head, top] = [KNEE, HEAD, EYE + HAIR].map((v) => Math.round(v / RISE));
  const spots = new Map(); // column -> [{ j: floor, up: free voxels over it }]
  const within = (i, axis) => lo[axis] + (i + 0.5) * CELL > min[axis] && lo[axis] + (i + 0.5) * CELL < max[axis];
  for (let i = 3; i < nx - 3; i += 1) {
    if (!within(i, 0)) continue;
    for (let k = 3; k < nz - 3; k += 1) {
      if (!within(k, 2)) continue;
      const list = [];
      for (let j = 0; j < ny - head; j += 1) {
        if (!solid(i, j, k) || solid(i, j + 1, k)) continue;
        let up = top;
        for (const [a, b] of discs) for (let h = knee; h < up; h += 1) if (j + h < ny && solid(i + a, j + h, k + b)) up = h;
        for (let h = 1; h < knee && up >= head; h += 1) if (solid(i, j + h, k)) up = 0;
        if (up >= head) list.push({ i, k, j, up });
      }
      if (list.length) spots.set(i * nz + k, list);
    }
  }
  const height = (s) => lo[1] + (s.j + 1) * RISE;
  const free = [...spots.values()].flat();
  const near = (s) => Math.hypot(lo[0] + (s.i + 0.5) * CELL - eye[0], lo[2] + (s.k + 0.5) * CELL - eye[2]);
  const from = free.filter((s) => near(s) < START && height(s) < eye[1] - 0.93 && // the floor, not the cushion of a seat
    height(s) + s.up * RISE > eye[1] - 0.1);
  const known = new Set();
  let best = [];
  for (const first of from) {
    if (known.has(first)) continue;
    known.add(first);
    const part = [first];
    for (let q = 0; q < part.length; q += 1) {
      const s = part[q];
      for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        for (const o of spots.get((s.i + a) * nz + s.k + b) ?? []) if (!known.has(o) && Math.abs(o.j - s.j) * RISE <= STEP + 1e-6) known.add(o), part.push(o);
      }
    }
    if (part.length > best.length) best = part;
  }
  if (best.length * CELL * CELL < LEAST) return null;
  const cell = new Map();
  for (const s of best) if (!cell.has(s.i * nz + s.k) || Math.abs(height(s) - eye[1] + 1.3) < Math.abs(height(cell.get(s.i * nz + s.k)) - eye[1] + 1.3)) cell.set(s.i * nz + s.k, s);
  const is = best.map((s) => s.i), ks = best.map((s) => s.k);
  const [i0, i1, k0, k1] = [is.reduce((a, b) => Math.min(a, b)), is.reduce((a, b) => Math.max(a, b)), ks.reduce((a, b) => Math.min(a, b)), ks.reduce((a, b) => Math.max(a, b))];
  const eyes = (s) => height(s) + Math.min(EYE, s.up * RISE - HAIR);
  const low = best.reduce((a, s) => Math.min(a, eyes(s)), 1e9);
  const rows = [];
  for (let k = k0; k <= k1; k += 1) {
    let row = '';
    for (let i = i0; i <= i1; i += 1) {
      const s = cell.get(i * nz + k);
      row += s ? CODE[Math.min(CODE.length - 1, Math.round((eyes(s) - low) / RISE))] : '.';
    }
    rows.push(row);
  }
  const r = (v) => Math.round(v * 1000) / 1000;
  return { x: r(lo[0] + (i0 + 0.5) * CELL), z: r(lo[2] + (k0 + 0.5) * CELL), y: r(low), rows };
}

const OUT = `${ROOT}/apps/web/src/engine/cabin-decks.json`;
const all = existsSync(OUT) ? JSON.parse(readFileSync(OUT, 'utf8')) : { cell: CELL, rise: RISE, decks: {} };
for (const [kind, eye] of Object.entries(RIDE_EYES)) {
  if (only.length && !only.includes(kind)) continue;
  const cut = SEATED.includes(kind) ? null : await voxels(files[kind], eye);
  const deck = cut && BODIES.reduce((found, body) => found ?? deckOf(cut, eye, rooms[kind], body), null);
  if (deck) all.decks[kind] = deck;
  else delete all.decks[kind];
  console.log(kind.padEnd(10), files[kind].padEnd(16), deck ? `${(deck.rows.join('').replace(/\./g, '').length * CELL * CELL).toFixed(1)} m2, ${(deck.rows[0].length * CELL).toFixed(1)} x ${(deck.rows.length * CELL).toFixed(1)} m` : 'seat only');
  if (show && deck) console.log(deck.rows.join('\n'));
}
all.decks = Object.fromEntries(Object.entries(all.decks).sort(([a], [b]) => (a < b ? -1 : 1)));
writeFileSync(OUT, `{ "cell": ${CELL}, "rise": ${RISE}, "decks": {\n${Object.entries(all.decks).map(([k, d]) => `  "${k}": { "x": ${d.x}, "z": ${d.z}, "y": ${d.y}, "rows": [\n${d.rows.map((r) => `    "${r}"`).join(',\n')}\n  ] }`).join(',\n')}\n} }\n`);
