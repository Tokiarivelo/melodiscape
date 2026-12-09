// 18-music-forge task 3.3.
import { describe, expect, it } from 'vitest';
import { InstancedMesh, LineSegments, Matrix4, Mesh } from 'three';
import { compileBuildTimeline } from '../../engine/forge/build';
import { cottage } from '../../engine/forge/cottage';
import { MUSIC_BOX_MECHANICS, musicBox } from '../../engine/forge/music-box';
import { createBuildView } from './build-view';

const house = cottage();
const empty = { durationSec: 120, beats: [], notes: [] };
const timeline = compileBuildTimeline(empty, house);

function scales(view: ReturnType<typeof createBuildView>): number[] {
  const out: number[] = [];
  const m = new Matrix4();
  for (const child of view.root.children) {
    if (!(child instanceof InstancedMesh)) continue;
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
    const view = createBuildView(house, timeline, empty);
    view.update(0);
    expect(scales(view).every((y) => y === 0)).toBe(true);
    view.update(120);
    expect(scales(view).every((y) => y > 0)).toBe(true);
    view.dispose();
  });

  it('cuts the front walls away while the rooms are furnished', () => {
    const view = createBuildView(house, timeline, empty);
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
    const view = createBuildView(house, timeline, empty);
    view.update(120);
    const out = await new GLTFExporter().parseAsync(view.root, { binary: true });
    const bytes = new Uint8Array(out as ArrayBuffer);
    expect(String.fromCharCode(...bytes.slice(0, 4))).toBe('glTF');
    view.dispose();
  });
});

describe('music box mechanics (tasks 8.1, 8.2)', () => {
  const box = musicBox();
  const beats = Array.from({ length: 240 }, (_, i) => i * 0.5);
  const notes = Array.from({ length: 40 }, (_, i) => ({ id: `n${i}`, time: 80 + i * 0.9, duration: i % 4 ? 0.3 : 1.2, midi: 55 + (i % 12), velocity: 0.8, stem: 'vocals' as const, chordId: null }));
  const analysis = { durationSec: 120, beats, notes };
  const tl = compileBuildTimeline(analysis, box);

  it('draws pins on the drum and plucks a tooth on its note', () => {
    const view = createBuildView(box, tl, analysis, MUSIC_BOX_MECHANICS);
    view.update(119);
    const drumFrame = view.root.children.find((c) => c.children.some((x) => x instanceof InstancedMesh));
    expect(drumFrame?.visible).toBe(true);
    const note = notes.find((n) => n.time > tl.runStart)!;
    view.update(note.time + 0.01);
    const teeth = box.parts.flatMap((p, i) => (p.id.startsWith('tooth_') ? [i] : []));
    const ys: number[] = [];
    const m = new Matrix4();
    for (const child of view.root.children) {
      if (!(child instanceof InstancedMesh)) continue;
      for (let k = 0; k < child.count; k++) {
        child.getMatrixAt(k, m);
        ys.push(m.elements[13]!);
      }
    }
    const lifted = teeth.filter((pi) => ys.some((y) => Math.abs(y - (box.parts[pi]!.position.y + 0.02 * 0.95)) < 0.002));
    expect(lifted.length).toBeGreaterThan(0);
    view.dispose();
  });

  it('shows guide lines in the exploded view and grows the cable in the wiring stage', () => {
    const view = createBuildView(box, tl, analysis, MUSIC_BOX_MECHANICS);
    const lines = view.root.children.find((c) => c instanceof LineSegments) as LineSegments;
    const parts = tl.stages.find((s) => s.id === 'parts')!;
    view.update(parts.end - 0.01);
    const at = lines.geometry.getAttribute('position').array as Float32Array;
    expect(at.some((v) => v !== 0)).toBe(true);
    view.update(119);
    expect((lines.geometry.getAttribute('position').array as Float32Array).every((v) => v === 0)).toBe(true);
    const cable = view.root.children.find((c) => c instanceof Mesh && !(c instanceof InstancedMesh)) as Mesh;
    const wiring = tl.stages.find((s) => s.id === 'wiring')!;
    view.update(wiring.start - 0.01);
    expect(cable.visible).toBe(false);
    view.update((wiring.start + wiring.end) / 2);
    const half = cable.geometry.drawRange.count;
    view.update(wiring.end);
    expect(cable.geometry.drawRange.count).toBeGreaterThan(half);
    expect(half).toBeGreaterThan(0);
    view.dispose();
  });
});
