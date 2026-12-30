import { Float32BufferAttribute, RingGeometry } from 'three';

/** A disc of radius 1 whose colour fades out at its edge: no end of the stage to be seen, no edge to a shadow. For a material with `vertexColors` and `transparent`. */
export function softDisc(around = 72, rings = 14): RingGeometry {
  const geometry = new RingGeometry(0.001, 1, around, rings);
  const position = geometry.attributes.position!;
  const colors = new Float32Array(position.count * 4);
  for (let i = 0; i < position.count; i++) {
    const r = Math.min(1, Math.hypot(position.getX(i), position.getY(i)));
    const edge = Math.min(1, (1 - r) / 0.7);
    colors.set([1, 1, 1, edge * edge * (3 - 2 * edge)], i * 4);
  }
  geometry.setAttribute('color', new Float32BufferAttribute(colors, 4));
  return geometry;
}
