// @vitest-environment node
import { readFileSync } from 'node:fs';
import { Matrix4, Vector3, type Mesh, type Object3D } from 'three';
import { describe, expect, it } from 'vitest';
import { PROPELLERS, STANCE } from '@/engine/propellers';
import { modelLoader } from './model-parts';
import { DISC_DEEP, spinGlsl } from './spin';

/** The triangles of a shipped file: the corners, three by three. */
async function cornersOf(file: string): Promise<Vector3[]> {
  const bytes = readFileSync(`public/models/${file}.glb`);
  const buffer = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer;
  const { scene } = await new Promise<{ scene: Object3D }>((resolve, reject) => modelLoader().parse(buffer, '', resolve, reject));
  scene.updateMatrixWorld(true);
  const corners: Vector3[] = [];
  scene.traverse((o) => {
    const mesh = o as Mesh;
    if (!mesh.isMesh) return;
    const p = mesh.geometry.getAttribute('position');
    const index = mesh.geometry.index;
    const own = Array.from({ length: p.count }, (_, i) => new Vector3().fromBufferAttribute(p, i).applyMatrix4(mesh.matrixWorld));
    for (let i = 0; i < (index?.count ?? p.count); i += 1) corners.push(own[index ? index.getX(i) : i]!);
  });
  return corners;
}

describe('propellers that turn in their drawing', () => {
  it.each(Object.keys(PROPELLERS))('%s: each disc holds whole blades, and tears nothing of the engine or the wing', async (file) => {
    const level = new Matrix4().makeRotationZ(-(STANCE[file] ?? 0));
    const corners = await cornersOf(file);
    for (const { at, r } of PROPELLERS[file]!) {
      const hub = new Vector3(...at);
      const local = corners.map((p) => p.clone().sub(hub).applyMatrix4(level));
      const from = local.map((p) => Math.hypot(p.y, p.z));
      const turns = local.map((p, i) => p.x > -0.006 && p.x < r * DISC_DEEP && from[i]! < r * 1.006);
      const tips = Math.max(...from.filter((_, i) => turns[i]));
      expect(tips / r).toBeGreaterThan(0.97); // the tips are where the table says
      expect(tips / r).toBeLessThan(1.005);
      let torn = 0;
      for (let i = 0; i < corners.length; i += 3) {
        const three = [i, i + 1, i + 2];
        if (new Set(three.map((j) => turns[j])).size > 1 && three.some((j) => turns[j] && from[j]! > r * 0.2)) torn += 1;
      }
      expect(torn).toBe(0);
    }
  });

  it('writes one turn for each propeller, on the normals too, and nothing for a glider', () => {
    const spin = spinGlsl('plane_cargo', { unit: 0.1, from: [1, 2, 3] })!;
    expect(spin.glsl.match(/mwA = /g)).toHaveLength(4);
    expect(spin.normal.match(/objectNormal = mwV/g)).toHaveLength(4);
    expect(spin.glsl).toContain('transformed = vec3(0.52600, 0.24300, -0.80000) + mwV'); // the hub, in the units of the drawing
    expect(spinGlsl('plane_glider')).toBeUndefined();
  });
});
