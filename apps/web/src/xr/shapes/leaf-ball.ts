/**
 * A bush seen from so far that it is a few pixels: a round of twenty triangles in the mean colour of its leaves, in place of fifteen hundred. For what is made of leaves and
 * has no portrait (`tree-cards.ts`).
 */
import { BufferAttribute, Color, IcosahedronGeometry, MeshStandardMaterial, type BufferGeometry } from 'three';
import { MATTER, MATTER_ATTRIBUTE } from './matter-shading';

/** What the picture of a sprig does to the colour of its card, on the whole (`matter-shading.ts`). */
const SPRIG = [0.92, 0.91, 0.7] as const;
/** From this share of leaves on, a thing is a bush. */
const LEAFY = 0.6;

/** The ball that fills the box of `geometry`, or `null` when it is not made of leaves. */
export function leafBall(geometry: BufferGeometry): BufferGeometry | null {
  const matter = geometry.getAttribute(MATTER_ATTRIBUTE);
  const color = geometry.getAttribute('color');
  const { index } = geometry;
  if (!matter || !color || !index) return null;
  const mean = new Color(0, 0, 0);
  let leaves = 0;
  for (let i = 0; i < index.count; i += 3) {
    const v = index.getX(i);
    if (Math.round(matter.getX(v)) !== MATTER.sprig) continue;
    mean.r += color.getX(v);
    mean.g += color.getY(v);
    mean.b += color.getZ(v);
    leaves += 1;
  }
  if (leaves * 3 < LEAFY * index.count) return null;
  mean.multiplyScalar(1 / leaves);
  if (!geometry.boundingBox) geometry.computeBoundingBox();
  const { min, max } = geometry.boundingBox!;
  const ball = new IcosahedronGeometry(0.5, 0);
  ball.deleteAttribute('uv');
  const normal = ball.getAttribute('position').clone(); // round, not faceted
  for (let i = 0; i < normal.count; i += 1) normal.setXYZ(i, normal.getX(i) * 2, normal.getY(i) * 2, normal.getZ(i) * 2);
  ball.setAttribute('normal', normal);
  const count = normal.count;
  ball.setAttribute('color', new BufferAttribute(Float32Array.from({ length: count * 3 }, (_, i) => [mean.r, mean.g, mean.b][i % 3]! * SPRIG[i % 3]!), 3));
  const fill = 0.92; // the crown does not reach the corners of its box
  ball.scale((max.x - min.x) * fill, (max.y - min.y) * fill, (max.z - min.z) * fill).translate((max.x + min.x) / 2, (max.y + min.y) / 2, (max.z + min.z) / 2);
  ball.setIndex(Array.from({ length: count }, (_, i) => i));
  return ball;
}

export const leafBallMaterial = (): MeshStandardMaterial => new MeshStandardMaterial({ vertexColors: true, roughness: 0.9, metalness: 0 });
