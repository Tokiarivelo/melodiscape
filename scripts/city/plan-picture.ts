/**
 * Draws the plan of a planned city seen from above, to judge it before the 3D: `scripts/city/plan.sh OUT.png [SEED] [TEMPLATE]`.
 * One colour a quarter, one shade a building type, a number of storeys on the towers; and the figures on the console.
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { BUILDING_TYPES } from '../../apps/web/src/engine/building-types';
import { cityOf, type Lot } from '../../apps/web/src/engine/city';
import { halfSizes, METRES } from '../../apps/web/src/engine/city-plan';

const [out, seedArg, id] = [process.argv[2]!, process.argv[3], process.argv[4] ?? 'living-city'];
const template = JSON.parse(readFileSync(`apps/api/music_world/templates/infrastructure/featured/${id}.json`, 'utf8'));
const city = cityOf(template, Number(seedArg ?? 7));
const R = (city.coast ? city.coast.outer : city.limit) * 1.06;
const px = 1600 / (2 * R);
const X = (v: number): string => ((v + R) * px).toFixed(1);
const rect = (x: number, z: number, hx: number, hz: number, style: string, title = ''): string => `<rect x="${X(x - hx)}" y="${X(z - hz)}" width="${(2 * hx * px).toFixed(1)}" height="${(2 * hz * px).toFixed(1)}" ${style}>${title ? `<title>${title}</title>` : ''}</rect>`;
const ZONES: Record<string, string> = { downtown: '#c9d3e6', commercial: '#eadfb9', oldtown: '#e6c9b4', residential: '#d8d6cf', terrace: '#e2cfd0', suburb: '#d3e0bd', garden: '#d6e8d0', works: '#d5cbd9' };
const svg: string[] = [`<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1600"><rect width="1600" height="1600" fill="#9cc3dc"/><circle cx="800" cy="800" r="${(city.limit * px).toFixed(0)}" fill="#6d7076"/>`];
for (const b of city.blocks) svg.push(rect((b.x0 + b.x1) / 2, (b.z0 + b.z1) / 2, (b.x1 - b.x0) / 2 - city.streetHalf, (b.z1 - b.z0) / 2 - city.streetHalf, `fill="${b.zoo ? '#f0b95a' : b.park ? '#8fc07a' : ZONES[b.zone ?? 'residential']}"`));
for (const g of city.gardens) svg.push(`<circle cx="${X(g.x)}" cy="${X(g.z)}" r="${(0.09 * px).toFixed(1)}" fill="#4f8a45"/>`);
if (city.coast) {
  const line = (r: Float32Array, style: string): string => `<path d="M${[...r].map((v, i) => { const a = (i / r.length) * Math.PI * 2; return `${X(Math.cos(a) * v)} ${X(Math.sin(a) * v)}`; }).join('L')}Z" ${style}/>`;
  svg.splice(1, 0, line(city.coast.shore, 'fill="#ecdcae" stroke="#fff" stroke-width="3"'), line(city.coast.back, 'fill="#9fbd7c"'));
  svg[0] = svg[0]!.replace(/<circle.*$/, '');
  for (const p of city.coast.peaks) svg.push(`<circle cx="${X(p.x)}" cy="${X(p.z)}" r="${(p.r * px).toFixed(0)}" fill="#5e7f4e" fill-opacity="0.6"/>`);
  for (const p of city.paths) svg.push(`<path d="M${p.pts.map(([x, z]) => `${X(x)} ${X(z)}`).join('L')}Z" fill="none" stroke="#43454e" stroke-width="${(p.half * 2 * px).toFixed(1)}"/>`);
}
const count = new Map<string, number>();
for (const lot of city.lots as readonly Lot[]) {
  const t = BUILDING_TYPES[lot.variant]!;
  count.set(t.model, (count.get(t.model) ?? 0) + 1);
  const [hx, hz] = halfSizes(lot);
  svg.push(rect(lot.x, lot.z, hx, hz, `fill="hsl(${(lot.variant * 47) % 360} 45% ${t.h > 60 ? 38 : 55}%)" stroke="#222" stroke-width="1"`, t.model));
  const f = [Math.sin(lot.yaw), Math.cos(lot.yaw)];
  svg.push(`<circle cx="${X(lot.x + f[0]! * hx * 0.8)}" cy="${X(lot.z + f[1]! * hz * 0.8)}" r="2" fill="#fff"/><text x="${X(lot.x)}" y="${X(lot.z)}" font-size="11" text-anchor="middle" fill="#fff">${lot.variant}</text>`);
}
svg.push('</svg>');
writeFileSync(out.replace(/\.png$/, '.svg'), svg.join('\n'));
let near = Infinity;
let twins = 0;
city.lots.forEach((a, i) => city.lots.forEach((b, j) => {
  if (j <= i || a.variant !== b.variant) return;
  const d = Math.hypot(a.x - b.x, a.z - b.z) * METRES;
  near = Math.min(near, d);
  if (d < 90) twins += 1;
}));
console.log(`${city.lots.length} buildings of ${count.size} types (${BUILDING_TYPES.length} known), ${city.gardens.length} trees, ${city.blocks.length} blocks, ${city.blocks.filter((b) => b.park).length} parks; nearest twins ${near.toFixed(0)} m, pairs of twins under 90 m: ${twins}`);
console.log([...count].sort((a, b) => b[1] - a[1]).map(([m, n]) => `${m} ${n}`).join(', '));
console.log('missing: ' + (BUILDING_TYPES.filter((t) => !count.has(t.model)).map((t) => t.model).join(', ') || 'none'));
