import { BoxGeometry, BufferAttribute, BufferGeometry, EqualDepth, InstancedMesh, Matrix4, MeshBasicMaterial, MeshStandardMaterial, type WebGLProgramParametersWithUniforms, type WebGLRenderer } from 'three';
import { describe, expect, it } from 'vitest';
import { afterItsOutline, depthFirst } from './depth-first';
import { matterBuilding } from './matter-building';
import { MATTER, MATTER_ATTRIBUTE, ROOM_ATTRIBUTE, splitCuts } from './matter-shading';

/** `[brick, sprig, glass]` triangles of their own corners. */
const model = (...counts: readonly [number, number, number]): BufferGeometry => {
  const matters = [MATTER.brick, MATTER.sprig, MATTER.glass].flatMap((m, k) => Array.from({ length: counts[k]! * 3 }, () => m));
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(Float32Array.from({ length: matters.length * 3 }, (_, i) => Math.sin(i * 7)), 3));
  g.setAttribute('normal', new BufferAttribute(Float32Array.from({ length: matters.length * 3 }, (_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  g.setAttribute(ROOM_ATTRIBUTE, new BufferAttribute(new Float32Array(matters.length * 2), 2));
  g.setAttribute(MATTER_ATTRIBUTE, new BufferAttribute(Uint8Array.from(matters), 1));
  g.setIndex(matters.map((_, i) => i));
  return g;
};
/** The programs a material asks for, before three.js completes them. */
const programOf = (material: MeshStandardMaterial): { vertexShader: string; fragmentShader: string } => {
  const chunks = ['common', 'color_fragment', 'roughnessmap_fragment', 'normal_fragment_maps', 'emissivemap_fragment'].map((c) => `#include <${c}>`).join('\n');
  const shader = { uniforms: {}, vertexShader: '#include <begin_vertex>', fragmentShader: chunks } as unknown as WebGLProgramParametersWithUniforms;
  material.onBeforeCompile(shader, null as unknown as WebGLRenderer);
  return shader;
};

describe('surfaces with holes', () => {
  it('are taken off the walls, each triangle once; a model of leaves stays whole', () => {
    const [solid, holed] = splitCuts(model(6, 2, 0));
    expect([solid!.index!.count, holed!.index!.count]).toEqual([18, 6]);
    expect(splitCuts(model(6, 0, 0))[1]).toBeNull();
    const tree = model(1, 9, 0);
    expect(splitCuts(tree)).toEqual([null, tree]);
  });

  it('only the outline of the leaves cuts holes: with `discard`, a graphics card works out every hidden pixel', () => {
    const { layers } = matterBuilding(model(6, 2, 1), { value: 0 });
    expect(layers).toHaveLength(3);
    const [walls, leaves] = layers;
    expect(programOf(walls!.material as MeshStandardMaterial).fragmentShader).not.toContain('discard');
    expect(programOf(leaves!.material as MeshStandardMaterial).fragmentShader).not.toContain('discard');
    expect(programOf(leaves!.outline as MeshStandardMaterial).fragmentShader).toContain('discard');
    expect((leaves!.outline as MeshStandardMaterial).colorWrite).toBe(false);
    for (const m of [leaves!.outline, leaves!.material]) expect(programOf(m as MeshStandardMaterial).vertexShader).toContain('invariant gl_Position');
  });

  it('the outline has the instances of the colour, whenever they change, and goes away with them', () => {
    const colour = afterItsOutline(new MeshBasicMaterial());
    expect(colour).toMatchObject({ depthWrite: false, depthFunc: EqualDepth });
    const mesh = new InstancedMesh(new BoxGeometry(), colour, 8);
    mesh.setMatrixAt(0, new Matrix4().makeTranslation(1, 2, 3));
    const outline = depthFirst(mesh, new MeshBasicMaterial());
    expect(outline.renderOrder).toBeLessThan(mesh.renderOrder);
    mesh.count = 3;
    expect(outline.count).toBe(3);
    expect(outline.instanceMatrix).toBe(mesh.instanceMatrix);
    let freed = 0;
    (outline.material as MeshBasicMaterial).addEventListener('dispose', () => (freed += 1));
    mesh.dispose();
    expect(freed).toBe(1);
  });
});
