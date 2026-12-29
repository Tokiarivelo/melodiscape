/** A forest far away: six triangles a tree (`tree-cards.ts`), one draw call for a species and a side of the town, drawn when the camera looks that way. */
import { Box3, Color, InstancedMesh, Matrix4, Quaternion, Vector3 } from 'three';
import { DRAW_ORDER } from './draw-order';
import { depthFirst } from './depth-first';
import { cardGeometry, cardMaterial, cardOutline } from './tree-cards';
import type { ForestTree } from './territory-geometry';

/** Species of a mountain wood, the share of each and its width for one of height. */
const SPECIES = [
  { file: 'conifer', upTo: 0.74, wide: 0.47 },
  { file: 'conifer_pine', upTo: 0.8, wide: 0.6 },
  { file: 'tree_linden', upTo: 0.92, wide: 0.66 },
  { file: 'tree_birch', upTo: 1, wide: 0.5 },
] as const;

const UP = new Vector3(0, 1, 0);

/** The species that stand for a kind of tree on the light tier: one draw call each. */
const STAND_INS: Readonly<Record<string, readonly { readonly file: string; readonly wide: number }[]>> = {
  tree: [{ file: 'tree_linden', wide: 0.66 }, { file: 'tree_oak', wide: 0.8 }],
  conifer: [{ file: 'conifer', wide: 0.47 }],
};

/** The trees of `placed` (its first `count` instances: foot and height) as portraits of real ones, `null` for what has no portrait. */
export function portraitTrees(kind: string, placed: InstancedMesh, count: number): InstancedMesh[] | null {
  const species = STAND_INS[kind];
  if (!species) return null;
  const at = new Matrix4();
  const [foot, turn, size] = [new Vector3(), new Quaternion(), new Vector3()];
  const color = new Color();
  return species.map(({ file, wide }, n) => {
    const mine = Array.from({ length: count }, (_, i) => i).filter((i) => i % species.length === n);
    const mesh = new InstancedMesh(cardGeometry(file, new Box3(new Vector3(-0.5, 0, -0.5), new Vector3(0.5, 1, 0.5)))!, cardMaterial(), mine.length);
    mesh.name = `horizon:${file}:card`;
    mesh.frustumCulled = false;
    mine.forEach((i, k) => {
      placed.getMatrixAt(i, at);
      at.decompose(foot, turn, size);
      const w = size.y * wide * (0.85 + 0.3 * ((i * 0.618) % 1)); // the portrait keeps its own shape
      mesh.setMatrixAt(k, at.compose(foot, turn, size.set(w, size.y, w)));
      mesh.setColorAt(k, color.setScalar(0.56 + 0.26 * ((i * 0.377) % 1)));
    });
    mesh.renderOrder = DRAW_ORDER.woods;
    depthFirst(mesh, cardOutline());
    return mesh;
  });
}

/** Sides of the town a wood is cut into, and how many trees make a side worth a draw call. */
const SIDES = 12;
const WORTH = 300;

export function forestMeshes(trees: readonly ForestTree[], haze: Color): InstancedMesh[] {
  const at = new Matrix4();
  const turn = new Quaternion();
  const color = new Color();
  const out: InstancedMesh[] = [];
  let from = 0;
  for (const { file, upTo, wide } of SPECIES) {
    const all = trees.filter((t) => t.pick >= from && t.pick < upTo);
    from = upTo;
    if (all.length === 0) continue;
    const sides = Math.min(SIDES, Math.max(1, Math.floor(all.length / WORTH)));
    const wood: ForestTree[][] = Array.from({ length: sides }, () => []);
    for (const t of all) wood[Math.min(sides - 1, Math.floor((Math.atan2(t.z, t.x) / (2 * Math.PI) + 0.5) * sides))]!.push(t);
    const geometry = cardGeometry(file, new Box3(new Vector3(-0.5, 0, -0.5), new Vector3(0.5, 1, 0.5)))!;
    const material = cardMaterial(false);
    const outline = cardOutline();
    for (const mine of wood) {
      if (mine.length === 0) continue;
      const mesh = new InstancedMesh(geometry, material, mine.length);
      mesh.name = `forest:${file}`;
      mesh.renderOrder = DRAW_ORDER.woods;
      mine.forEach((t, i) => {
        const w = t.tall * wide * (0.85 + 0.3 * ((t.pick * 97) % 1));
        mesh.setMatrixAt(i, at.compose(new Vector3(t.x, t.y, t.z), turn.setFromAxisAngle(UP, t.pick * 613), new Vector3(w, t.tall, w)));
        mesh.setColorAt(i, color.setScalar(0.52 + 0.3 * ((t.pick * 41) % 1)).lerp(haze, t.haze * 0.12));
      });
      mesh.computeBoundingSphere();
      depthFirst(mesh, outline);
      out.push(mesh);
    }
  }
  return out;
}
