/**
 * Trees seen from far away: three crossed cards with the portrait of the real model (`public/textures/tree-cards.webp`, taken by
 * `scripts/blender/look/look.cjs --cards`, then `bleed.py`). Six triangles in place of twenty thousand, so a whole forest can stand on the mountains.
 */
import { afterItsOutline, SAME_PLACE } from './depth-first';
import { BufferGeometry, DoubleSide, Float32BufferAttribute, MeshStandardMaterial, SRGBColorSpace, TextureLoader, type Box3, type Texture } from 'three';

/** The portraits, left to right then bottom to top. */
export const TREE_CARDS = ['tree', 'tree_oak', 'tree_linden', 'tree_birch', 'tree_poplar', 'tree_willow', 'conifer', 'conifer_pine'] as const;
export const CARD_COLUMNS = 4;
export const CARD_ROWS = 2;
const URL = '/textures/tree-cards.webp';
const SHEETS = 3;

/** Crossed cards that fill `box` (base at its bottom), or `null` when the file has no portrait. */
export function cardGeometry(file: string, box: Box3): BufferGeometry | null {
  const cell = (TREE_CARDS as readonly string[]).indexOf(file);
  if (cell < 0) return null;
  const half = Math.max(box.max.x - box.min.x, box.max.z - box.min.z) / 2;
  const [cx, cz] = [(box.max.x + box.min.x) / 2, (box.max.z + box.min.z) / 2];
  const [u0, v0] = [(cell % CARD_COLUMNS) / CARD_COLUMNS, Math.floor(cell / CARD_COLUMNS) / CARD_ROWS];
  const position: number[] = [];
  const normal: number[] = [];
  const uv: number[] = [];
  const index: number[] = [];
  for (let i = 0; i < SHEETS; i += 1) {
    const a = (i * Math.PI) / SHEETS;
    for (const [s, t] of [[-1, 0], [1, 0], [1, 1], [-1, 1]] as const) {
      position.push(cx + Math.cos(a) * half * s, box.min.y + (box.max.y - box.min.y) * t, cz + Math.sin(a) * half * s);
      const n = [Math.cos(a) * s * 0.7, 0.35 + 0.6 * t, Math.sin(a) * s * 0.7]; // the light of a round crown, not of a flat sheet
      const long = Math.hypot(n[0]!, n[1]!, n[2]!);
      normal.push(n[0]! / long, n[1]! / long, n[2]! / long);
      uv.push(u0 + (s > 0 ? 1 : 0) / CARD_COLUMNS, v0 + t / CARD_ROWS);
    }
    index.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3);
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new Float32BufferAttribute(position, 3));
  g.setAttribute('normal', new Float32BufferAttribute(normal, 3));
  g.setAttribute('uv', new Float32BufferAttribute(uv, 2));
  g.setIndex(index);
  return g;
}

let portraits: Texture | null = null;
function portraitSheet(): Texture {
  if (!portraits) {
    portraits = new TextureLoader().load(URL);
    portraits.colorSpace = SRGBColorSpace;
    portraits.anisotropy = 4;
  }
  return portraits;
}

/** The outline of the portraits: drawn before their colour (`depth-first.ts`). */
export function cardOutline(): MeshStandardMaterial {
  const material = new MeshStandardMaterial({ map: portraitSheet(), side: DoubleSide, colorWrite: false, fog: false });
  material.onBeforeCompile = (shader) => {
    shader.vertexShader = SAME_PLACE + shader.vertexShader;
    shader.fragmentShader = 'uniform sampler2D map;\nvarying vec2 vMapUv;\nvoid main() { if (texture2D(map, vMapUv).a < 0.4) discard; gl_FragColor = vec4(1.0); }';
  };
  material.customProgramCacheKey = () => 'mw-tree-card-outline-v1';
  return material;
}

/** The colour of the portraits, where their outline is seen. */
export function cardMaterial(fog = true): MeshStandardMaterial {
  const material = afterItsOutline(new MeshStandardMaterial({ map: portraitSheet(), side: DoubleSide, roughness: 0.95, metalness: 0, fog }));
  material.onBeforeCompile = (shader) => {
    shader.vertexShader = SAME_PLACE + shader.vertexShader;
    shader.fragmentShader = shader.fragmentShader.replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n  normal = normalize(normalize(vNormal) * 0.75 + vec3(0.0, 0.0, 0.8)); // a crown shows the half that faces the viewer: dark against the sun, bright with it');
  };
  material.customProgramCacheKey = () => 'mw-tree-card-v3';
  return material;
}
