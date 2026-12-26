import { Bone, BufferAttribute, BufferGeometry, Mesh, MeshStandardMaterial, Object3D, Skeleton, SkinnedMesh } from 'three';
import { describe, expect, it } from 'vitest';
import { cutGeometry, readDetail } from './chibi-cinema-detail';
import { CinemaMatter, cinemaUniforms, matterOf } from './chibi-cinema-look';

describe('matterOf', () => {
  it('reads the matter in the name of the material, and leaves the unknown alone', () => {
    expect(matterOf('toyskin').through).toBe(1);
    expect(matterOf('cotton_blue').weave).toBe(1);
    expect(matterOf('toyeye').veil).toBeGreaterThan(0.5);
    expect(matterOf('gold')).toMatchObject({ through: 0, weave: 0, rough: null });
  });
});

describe('CinemaMatter', () => {
  it('gives every material back as it was', () => {
    const material = new MeshStandardMaterial({ name: 'skin', roughness: 0.8 });
    const { onBeforeCompile, customProgramCacheKey } = material;
    const root = new Object3D().add(new Mesh(new BufferGeometry(), material));
    const matter = new CinemaMatter(cinemaUniforms());
    matter.adopt(root);
    matter.adopt(root);
    expect([material.roughness, material.onBeforeCompile === onBeforeCompile]).toEqual([0.5, false]);
    matter.release();
    expect([material.roughness, material.onBeforeCompile === onBeforeCompile, material.customProgramCacheKey === customProgramCacheKey]).toEqual([0.8, true, true]);
  });

  it('puts its lines in the shader where the renderer has its own', () => {
    const material = new MeshStandardMaterial({ name: 'cotton' });
    const bone = new Bone();
    const mesh = new SkinnedMesh(new BufferGeometry(), material);
    mesh.bind(new Skeleton([bone]));
    new CinemaMatter(cinemaUniforms()).adopt(mesh);
    const chunks = ['color_fragment', 'normal_fragment_maps', 'aomap_fragment'];
    const shader = { uniforms: {} as Record<string, unknown>, vertexShader: '#include <begin_vertex>', fragmentShader: chunks.map((c) => `#include <${c}>`).join('\n') };
    material.onBeforeCompile(shader as never, null as never);
    expect(Object.keys(shader.uniforms)).toEqual(expect.arrayContaining(['uHollow', 'uMatter', 'uPacked', 'uThread']));
    expect(shader.vertexShader).toContain('vRest = position');
    for (const c of chunks) expect(shader.fragmentShader.split(`#include <${c}>`)[1]!.trim()).not.toMatch(/^#include/);
  });
});

/** Two points cut into three, and two pictures of one byte. */
function file(points = 2): ArrayBuffer {
  const bin = new Uint8Array(32);
  bin.set(new Uint8Array(new Uint16Array([0, 1, 1]).buffer), 0);
  bin.set(new Uint8Array(new Uint16Array([0, 0, 65535, 0, 0, 65535]).buffer), 8);
  bin.set(new Uint8Array(new Uint16Array([0, 1, 2]).buffer), 20);
  const view = (byteOffset: number, byteLength: number) => ({ buffer: 0, byteOffset, byteLength });
  const told = { size: 1, parts: [{ name: 'head', points, old: 0, uv: 1, index: 2 }], normal: 3, colour: 4 };
  let json = JSON.stringify({ bufferViews: [view(0, 6), view(8, 12), view(20, 6), view(28, 1), view(29, 1)], scenes: [{ extras: { detail: told } }] });
  json = json.padEnd(Math.ceil(json.length / 4) * 4);
  const out = new Uint8Array(28 + json.length + bin.length);
  new DataView(out.buffer).setUint32(0, 0x46546c67, true);
  new DataView(out.buffer).setUint32(12, json.length, true);
  out.set(new TextEncoder().encode(json), 20);
  out.set(bin, 28 + json.length);
  return out.buffer;
}

describe('the fine detail', () => {
  it('cuts a part along its seams and keeps its packing', () => {
    const { parts } = readDetail(file())!;
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(new Int16Array([1, 2, 3, 4, 5, 6]), 3, true));
    const cut = cutGeometry(geometry, parts[0]!)!;
    const place = cut.getAttribute('position');
    expect([place.count, place.normalized, [...place.array]]).toEqual([3, true, [1, 2, 3, 4, 5, 6, 4, 5, 6]]);
    expect([cut.getAttribute('uv').getX(1), cut.getAttribute('uv').getY(2)]).toEqual([1, 1]);
  });

  it('refuses another file, and a part it was not made for', () => {
    expect(readDetail(new ArrayBuffer(8))).toBeNull();
    expect(readDetail(new TextEncoder().encode('{"not": "a model, only a page of text"}').buffer)).toBeNull();
    const geometry = new BufferGeometry().setAttribute('position', new BufferAttribute(new Float32Array(9), 3));
    expect(cutGeometry(geometry, readDetail(file())!.parts[0]!)).toBeNull();
  });
});
