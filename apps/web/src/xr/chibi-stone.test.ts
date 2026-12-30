import { FrontSide, ShaderLib, Vector2, type WebGLProgramParametersWithUniforms, type WebGLRenderer } from 'three';
import { describe, expect, it } from 'vitest';
import { stoneMaterial, stonePixels } from './chibi-stone';

describe('stonePixels', () => {
  it('is the same picture every time, flat on average, and repeats without a seam', () => {
    const side = 32;
    const a = stonePixels(side);
    expect(a).toEqual(stonePixels(side));
    let lean = 0;
    for (let i = 0; i < a.length; i += 4) lean += a[i]! - 127.5;
    expect(Math.abs(lean / (side * side))).toBeLessThan(1);
    const step = (x: number, y: number) => Math.abs(a[(y * side + x) * 4 + 2]! - a[(y * side + ((x + 1) % side)) * 4 + 2]!);
    const mean = (x: number) => Array.from({ length: side }, (_, y) => step(x, y)).reduce((s, v) => s + v, 0) / side;
    expect(mean(side - 1)).toBeLessThan(3 * mean(side / 2) + 6);
  });
});

describe('stoneMaterial', () => {
  it('is a real lit material whose every hook is still in the shader of three', () => {
    const fade = { value: 1 };
    const material = stoneMaterial(1, { value: new Vector2(1, 1) }, fade);
    const { vertexShader, fragmentShader } = ShaderLib.standard;
    const shader = { uniforms: {}, vertexShader, fragmentShader } as unknown as WebGLProgramParametersWithUniforms;
    material.onBeforeCompile(shader, null as unknown as WebGLRenderer);
    expect(material.side).toBe(FrontSide);
    expect(material.transparent).toBe(false);
    expect(shader.vertexShader).toContain('vStone = transformed');
    for (const mark of ['vHigh < 0.0', 'gMoss = gRock', 'roughnessFactor = clamp', 'normal = normalize(normal - normalize(normalMatrix', 'gGlow * vColor.rgb * 3.2']) expect(shader.fragmentShader).toContain(mark);
    expect((shader.uniforms as Record<string, unknown>).uFade).toBe(fade);
  });
});
