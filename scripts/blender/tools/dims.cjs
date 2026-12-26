/* Size in metres and weight of models by matter:   node scripts/blender/tools/dims.cjs FILE.glb ...
   Sizes work on packed files too; the count by matter needs a file as built ($WORK/out), before `ship.sh`. */
const fs = require('fs'), path = require('path');
const NAMES = 'plain paint glass steel chrome rubber lamp cast cloth wood stone leaf screen livery room sprig bark brick batten rubble water tile board advert holo skin fur scale glow ashlar leather crystal'.split(' ');
for (const file of process.argv.slice(2)) {
  const b = fs.readFileSync(file), n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n).toString()), bin = b.subarray(28 + n);
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], by = {};
  for (const m of j.meshes) for (const p of m.primitives) {
    const a = j.accessors[p.attributes.POSITION];
    for (let i = 0; i < 3; i++) { const s = a.normalized ? 1 / 32767 : 1; lo[i] = Math.min(lo[i], a.min[i] * s); hi[i] = Math.max(hi[i], a.max[i] * s); }
    const q = j.accessors[p.attributes._MATTER], v = q && j.bufferViews[q.bufferView], x = j.accessors[p.indices], w = x && j.bufferViews[x.bufferView];
    if (!v || v.extensions || !x || q.componentType !== 5126) continue;
    const at = (q.byteOffset || 0) + (v.byteOffset || 0), ix = (x.byteOffset || 0) + (w.byteOffset || 0), wide = x.componentType === 5125 ? 4 : 2;
    for (let i = 0; i < x.count; i += 3) { const k = wide === 4 ? bin.readUInt32LE(ix + i * 4) : bin.readUInt16LE(ix + i * 2), c = NAMES[Math.round(bin.readFloatLE(at + k * (v.byteStride || 4)))]; by[c] = (by[c] || 0) + 1; }
  }
  const s = j.nodes.find((o) => o.scale)?.scale || [1, 1, 1];
  console.log(path.basename(file, '.glb').padEnd(26), hi.map((h, i) => ((h - lo[i]) * s[i]).toFixed(2)).join(' x '), 'm (x, up, z)', `${(b.length / 1e6).toFixed(2)} MB`, Object.entries(by).sort((a, c) => c[1] - a[1]).map(([k, c]) => `${k} ${c}`).join(', '));
}
