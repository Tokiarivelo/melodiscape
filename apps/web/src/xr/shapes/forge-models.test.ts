// @vitest-environment node
import { describe, expect, it } from 'vitest';
import { catalogObjects, recipeFor } from '@/features/template-editor/lib/object-catalog';
import { cottage } from '@/engine/forge/cottage';
import { lighthouse } from '@/engine/forge/lighthouse';
import { buildModelParts, forgeKind, forgeModelFile, forgeModelSource, isForgeModel, PLACEABLE_FORGE_OBJECTS } from './forge-models';
import { hasModel, isNaturalModel, MODELS } from './model-catalog';
import { loadModelParts } from './model-parts';
import { modelFiles } from '../preload';

describe('forged objects as world models (spec 18 task 11.1)', () => {
  it('names a placeable forge object as a model file and a recipe kind', () => {
    expect(forgeModelFile('music-box')).toBe('forge_music_box');
    expect(forgeKind('iron-warden')).toBe('recipe:forge_iron_warden');
    expect(forgeModelFile('lion-study')).toBeNull(); // only a carved field, no model
    expect(forgeKind('nope')).toBeNull();
    expect(isForgeModel('forge_cottage')).toBe(true);
    expect(isForgeModel('cottage')).toBe(false);
  });

  it('every placeable object is a natural authored model kind whose file resolves back to its source', () => {
    for (const id of PLACEABLE_FORGE_OBJECTS) {
      const kind = forgeKind(id)!;
      expect(hasModel(kind), kind).toBe(true);
      expect(isNaturalModel(kind), kind).toBe(true);
      expect(forgeModelSource(MODELS[kind]!.file), kind).not.toBeNull();
    }
    expect(forgeModelSource('forge_lion_study')).toBeNull();
    expect(forgeModelSource('whale')).toBeNull();
    expect(forgeModelSource('forge_echo_fox')).toEqual({ type: 'glb', url: '/forge/echo-fox/model.glb' });
  });

  it('never preloads a forged object from /models', () => {
    expect(modelFiles(MODELS).some((f) => f.startsWith('forge_'))).toBe(false);
  });

  it('makes a build object into one coloured part per stage, every part of the build in it', () => {
    const build = cottage();
    const model = buildModelParts(build);
    const stages = new Set(build.parts.map((p) => p.stage));
    expect(model.parts.map((p) => p.name).sort()).toEqual([...stages].sort());
    let triangles = 0;
    for (const part of model.parts) {
      const g = part.geometry;
      expect(g.index).toBeNull();
      expect(g.getAttribute('color').count).toBe(g.getAttribute('position').count);
      expect(g.hasAttribute('normal')).toBe(true);
      expect(g.hasAttribute('uv')).toBe(false);
      triangles += g.getAttribute('position').count / 3;
    }
    const perPart = (p: (typeof build.parts)[number]) => (p.primitive === 'cylinder' ? 64 : 12);
    expect(triangles).toBe(build.parts.reduce((n, p) => n + perPart(p), 0));
  });

  it('keeps the final pose: the lighthouse stands on the ground and is taller than wide', () => {
    const model = buildModelParts(lighthouse());
    let minY = Infinity;
    let maxY = -Infinity;
    let minX = Infinity;
    let maxX = -Infinity;
    for (const part of model.parts) {
      part.geometry.computeBoundingBox();
      const b = part.geometry.boundingBox!;
      minY = Math.min(minY, b.min.y);
      maxY = Math.max(maxY, b.max.y);
      minX = Math.min(minX, b.min.x);
      maxX = Math.max(maxX, b.max.x);
    }
    expect(maxY - minY).toBeGreaterThan((maxX - minX) * 0.9);
  });

  it('loads a build object through the same parts loader as /models, once', async () => {
    const a = await loadModelParts('forge_townhouse');
    expect(a?.parts.length).toBeGreaterThan(1);
    expect(await loadModelParts('forge_townhouse')).toBe(a);
  });

  it('is offered by the editor catalog with a wide landmark stub', () => {
    const object = catalogObjects().find((o) => o.kind === 'recipe:forge_lighthouse');
    expect(object?.authored).toBe(true);
    expect(recipeFor(object!)?.footprint).toBe(1.5);
  });
});
