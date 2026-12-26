/** Where the points of a figure are when it stands as it was modelled, whatever its file did to pack them. Lengths in heights of the figure, its feet at 0. */
import { Matrix4, Vector3, type BufferAttribute, type InterleavedBufferAttribute, type Mesh, type Object3D, type SkinnedMesh } from 'three';

/** Takes a point of the mesh as the file has it to its place on the figure at rest. The figure must stand in the pose it was modelled in, its matrices up to date. */
export function restOf(mesh: Mesh, holder: Object3D, height: number): Matrix4 {
  const own = new Matrix4().copy(holder.matrixWorld).invert();
  const skin = mesh as SkinnedMesh;
  if (skin.isSkinnedMesh) {
    const joint = skin.geometry.attributes.skinIndex!.getX(0);
    own.multiply(skin.skeleton.bones[joint]!.matrixWorld).multiply(skin.skeleton.boneInverses[joint]!).multiply(skin.bindMatrix);
  } else own.multiply(mesh.matrixWorld);
  return new Matrix4().makeScale(1 / height, 1 / height, 1 / height).multiply(own);
}

export interface Sample {
  p: Vector3;
  n: Vector3;
  mesh: number;
  vertex: number;
}

type Attribute = BufferAttribute | InterleavedBufferAttribute;

/**
 * `count` points spread over the skin of the meshes, as many on a large triangle as on many small ones. `random` gives numbers from 0 to 1.
 */
export function scatter(meshes: readonly { mesh: Mesh; rest: Matrix4 }[], count: number, random: () => number): Sample[] {
  const areas: number[] = [];
  const where: [number, number][] = [];
  const at = [new Vector3(), new Vector3(), new Vector3()];
  const side = new Vector3();
  const other = new Vector3();
  let sum = 0;
  const corner = (index: Attribute | null, i: number): number => (index ? index.getX(i) : i);
  meshes.forEach(({ mesh, rest }, m) => {
    const place = mesh.geometry.attributes.position as Attribute;
    const index = mesh.geometry.index;
    const triangles = Math.floor((index ? index.count : place.count) / 3);
    // One triangle in a few is enough to know where the skin is.
    const step = Math.max(1, Math.floor(triangles / 4000));
    for (let t = 0; t < triangles; t += step) {
      for (let k = 0; k < 3; k++) at[k]!.fromBufferAttribute(place, corner(index, 3 * t + k)).applyMatrix4(rest);
      const area = side.subVectors(at[1]!, at[0]!).cross(other.subVectors(at[2]!, at[0]!)).length() * step;
      sum += area;
      areas.push(sum);
      where.push([m, t]);
    }
  });
  if (sum <= 0) return [];
  return Array.from({ length: count }, (_, i) => {
    const wanted = ((i + random()) / count) * sum;
    let lo = 0;
    let hi = areas.length - 1;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (areas[mid]! < wanted) lo = mid + 1;
      else hi = mid;
    }
    const [m, t] = where[lo]!;
    const { mesh, rest } = meshes[m]!;
    const { position, normal } = mesh.geometry.attributes as Record<string, Attribute>;
    const index = mesh.geometry.index;
    const v = [0, 1, 2].map((k) => corner(index, 3 * t + k));
    const u = random();
    const w = random() * (1 - u);
    const p = new Vector3();
    v.forEach((one, k) => p.addScaledVector(side.fromBufferAttribute(position!, one).applyMatrix4(rest), [1 - u - w, u, w][k]!));
    const n = normal ? new Vector3().fromBufferAttribute(normal, v[0]!).transformDirection(rest) : new Vector3(0, 1, 0);
    return { p, n, mesh: m, vertex: v[0]! };
  });
}

/** `count` of the points, as far as can be from each other, the first at `first`. */
export function apart(points: readonly Sample[], count: number, first = 0): Sample[] {
  if (points.length === 0) return [];
  const kept = [points[first % points.length]!];
  const far = points.map((q) => q.p.distanceToSquared(kept[0]!.p));
  while (kept.length < Math.min(count, points.length)) {
    let best = 0;
    for (let i = 1; i < far.length; i++) if (far[i]! > far[best]!) best = i;
    const next = points[best]!;
    kept.push(next);
    points.forEach((q, i) => (far[i] = Math.min(far[i]!, q.p.distanceToSquared(next.p))));
  }
  return kept;
}
