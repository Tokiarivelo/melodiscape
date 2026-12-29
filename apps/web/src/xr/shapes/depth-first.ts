/**
 * Leaves and other surfaces with holes, drawn in two steps: first their outline alone, holes cut, into the depth and not into the picture; then their colour, worked out only
 * where they are seen. A program that cuts holes (`discard`) makes a graphics card work out every leaf behind every other leaf, and the walls behind them.
 */
import { EqualDepth, InstancedMesh, type Material } from 'three';
import { NO_SHADOW_FLAG } from '../lighting/sun-shadow';
import { DRAW_ORDER } from './draw-order';

/** GLSL: both steps must find the very same depth. */
export const SAME_PLACE = 'invariant gl_Position;\n';

/** Set on the colour of a surface whose outline is already in the depth. */
export function afterItsOutline<M extends Material>(material: M): M {
  material.depthFunc = EqualDepth;
  material.depthWrite = false;
  return material;
}

/** Has the instances of `mesh` drawn first with `outline`: the same buffers, the same count, at the same place. It goes away with the mesh. */
export function depthFirst(mesh: InstancedMesh, outline: Material): InstancedMesh {
  const first = new InstancedMesh(mesh.geometry, outline, 0);
  first.instanceMatrix = mesh.instanceMatrix;
  Object.defineProperty(first, 'count', { get: () => mesh.count, set: () => undefined });
  first.name = `${mesh.name}:outline`;
  first.boundingSphere = mesh.boundingSphere;
  first.frustumCulled = mesh.frustumCulled;
  first.matrixAutoUpdate = false;
  first.renderOrder = mesh.renderOrder;
  mesh.renderOrder += DRAW_ORDER.colour;
  first.userData[NO_SHADOW_FLAG] = true;
  mesh.add(first);
  mesh.addEventListener('dispose', () => {
    outline.dispose();
    first.dispose();
  });
  return first;
}
