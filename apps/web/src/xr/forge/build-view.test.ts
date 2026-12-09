// 18-music-forge task 3.3.
import { describe, expect, it } from 'vitest';
import { Matrix4, type InstancedMesh } from 'three';
import { compileBuildTimeline } from '../../engine/forge/build';
import { cottage } from '../../engine/forge/cottage';
import { createBuildView } from './build-view';

const house = cottage();
const timeline = compileBuildTimeline({ durationSec: 120, beats: [], notes: [] }, house);

function scales(view: ReturnType<typeof createBuildView>): number[] {
  const out: number[] = [];
  const m = new Matrix4();
  for (const child of view.root.children as InstancedMesh[]) {
    for (let i = 0; i < child.count; i++) {
      child.getMatrixAt(i, m);
      const e = m.elements;
      out.push(Math.hypot(e[4]!, e[5]!, e[6]!)); // length of the y column: the y scale
    }
  }
  return out;
}

describe('build view (task 3.3)', () => {
  it('shows nothing before the first part and the whole house at the end', () => {
    const view = createBuildView(house, timeline, []);
    view.update(0);
    expect(scales(view).every((y) => y === 0)).toBe(true);
    view.update(120);
    expect(scales(view).every((y) => y > 0)).toBe(true);
    view.dispose();
  });

  it('cuts the front walls away while the rooms are furnished', () => {
    const view = createBuildView(house, timeline, []);
    const furniture = timeline.stages.find((s) => s.id === 'furniture')!;
    view.update(furniture.start + 0.1);
    const hidden = scales(view).filter((y) => y === 0).length;
    const cut = house.parts.filter((p) => p.cutaway).length;
    expect(hidden).toBeGreaterThanOrEqual(cut);
    view.dispose();
  });
});

describe('GLB export of a build (task 6.1)', () => {
  it('exports the finished parts as a binary glTF', async () => {
    const { GLTFExporter } = await import('three/examples/jsm/exporters/GLTFExporter.js');
    const view = createBuildView(house, timeline, []);
    view.update(120);
    const out = await new GLTFExporter().parseAsync(view.root, { binary: true });
    const bytes = new Uint8Array(out as ArrayBuffer);
    expect(String.fromCharCode(...bytes.slice(0, 4))).toBe('glTF');
    view.dispose();
  });
});
