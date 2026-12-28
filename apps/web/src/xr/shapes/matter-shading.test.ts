import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { BoxGeometry, BufferAttribute, MeshStandardMaterial } from 'three';
import { describe, expect, it } from 'vitest';
import { addMatter, MATTER, MATTER_ATTRIBUTE, splitGlass } from './matter-shading';
import { finish, rect, SolidBuilder } from './solid-builder';

describe('matter classes', () => {
  it('are the same numbers as in the Blender kit', () => {
    const kit = readFileSync(join(process.cwd(), '../../scripts/blender/real_kit.py'), 'utf8');
    const table = /^MATTER = \{([^}]*)\}/m.exec(kit)![1]!;
    const python = Object.fromEntries([...table.matchAll(/"(\w+)": (\d+)/g)].map((m) => [m[1], Number(m[2])]));
    expect(python).toEqual(MATTER);
  });

  it('splits the glass off a model and loses no triangle', () => {
    const g = new BoxGeometry(1, 1, 1);
    const matter = new Float32Array(24).fill(MATTER.steel);
    matter.fill(MATTER.glass, 0, 4); // one face of the box
    g.setAttribute(MATTER_ATTRIBUTE, new BufferAttribute(matter, 1));
    const [body, panes] = splitGlass(g);
    expect(panes!.index!.count).toBe(6);
    expect(body.index!.count).toBe(30);
    expect(panes!.getAttribute('normal').count).toBe(4);
    expect(splitGlass(new BoxGeometry())[1]).toBeNull();
  });

  it('gives each combination of options its own program', () => {
    const [a, b] = [new MeshStandardMaterial(), new MeshStandardMaterial()];
    addMatter(a, { metres: 12 });
    addMatter(b, { metres: 12, liveryOnly: true });
    const c = new MeshStandardMaterial();
    addMatter(c, { metres: [3, 40, 7] });
    expect(c.customProgramCacheKey()).toBe(a.customProgramCacheKey()); // one program for all sizes: a town would have a hundred to compile
    expect(a.customProgramCacheKey()).not.toBe(b.customProgramCacheKey());
  });
});

describe('solid builder', () => {
  it('turns every face of a beam, a pipe and a swept section outwards', () => {
    const f = finish('#808080', 'steel');
    const frames = [0, 2].map((x) => ({ x, z: 0, tx: 1, tz: 0, nx: 0, nz: 1 }));
    const solids = [
      (b: SolidBuilder) => b.beam([0, 0, 0], [1, 1, 0.3], 0.2, 0.1, f),
      (b: SolidBuilder) => b.pipe([[0, 0, 0], [0, 1, 0], [0.2, 2, 0]], 0.1, f, 12),
      (b: SolidBuilder) => b.sweep(frames, rect(-0.2, 0.2, 0, 0.5), f, true),
      (b: SolidBuilder) => b.sweep(frames, rect(-0.2, 0.2, 0, 0.5).reverse(), f, true),
    ];
    for (const make of solids) {
      const b = new SolidBuilder();
      make(b);
      const g = b.geometry();
      const p = g.getAttribute('position');
      const at = (i: number) => [p.getX(i), p.getY(i), p.getZ(i)] as const;
      let volume = 0; // positive when the triangles wind outwards
      for (let i = 0; i < g.index!.count; i += 3) {
        const [a, c, d] = [at(g.index!.getX(i)), at(g.index!.getX(i + 1)), at(g.index!.getX(i + 2))];
        volume += a[0] * (c[1] * d[2] - c[2] * d[1]) + a[1] * (c[2] * d[0] - c[0] * d[2]) + a[2] * (c[0] * d[1] - c[1] * d[0]);
      }
      expect(volume).toBeGreaterThan(0);
    }
  });
});
