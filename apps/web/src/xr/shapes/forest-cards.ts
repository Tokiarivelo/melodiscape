/** A forest far away: one draw call a species, six triangles a tree (`tree-cards.ts`). */
import { Box3, Color, InstancedMesh, Matrix4, Quaternion, Vector3 } from 'three';
import { cardGeometry, cardMaterial } from './tree-cards';
import type { ForestTree } from './territory-geometry';

/** Species of a mountain wood, the share of each and its width for one of height. */
const SPECIES = [
  { file: 'conifer', upTo: 0.74, wide: 0.47 },
  { file: 'conifer_pine', upTo: 0.8, wide: 0.6 },
  { file: 'tree_linden', upTo: 0.92, wide: 0.66 },
  { file: 'tree_birch', upTo: 1, wide: 0.5 },
] as const;

const UP = new Vector3(0, 1, 0);

export function forestMeshes(trees: readonly ForestTree[], haze: Color): InstancedMesh[] {
  const at = new Matrix4();
  const turn = new Quaternion();
  const color = new Color();
  const out: InstancedMesh[] = [];
  let from = 0;
  for (const { file, upTo, wide } of SPECIES) {
    const mine = trees.filter((t) => t.pick >= from && t.pick < upTo);
    from = upTo;
    if (mine.length === 0) continue;
    const mesh = new InstancedMesh(cardGeometry(file, new Box3(new Vector3(-0.5, 0, -0.5), new Vector3(0.5, 1, 0.5)))!, cardMaterial(false), mine.length);
    mesh.name = `forest:${file}`;
    mesh.frustumCulled = false;
    mine.forEach((t, i) => {
      const w = t.tall * wide * (0.85 + 0.3 * ((t.pick * 97) % 1));
      mesh.setMatrixAt(i, at.compose(new Vector3(t.x, t.y, t.z), turn.setFromAxisAngle(UP, t.pick * 613), new Vector3(w, t.tall, w)));
      mesh.setColorAt(i, color.setScalar(0.52 + 0.3 * ((t.pick * 41) % 1)).lerp(haze, t.haze * 0.12));
    });
    out.push(mesh);
  }
  return out;
}
