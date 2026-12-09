import { describe, expect, it } from 'vitest';
import { loadForgeField, parseFieldMeta } from './forge.api';

const meta = {
  schema: 'music-world.forge-field.v1',
  size: [2, 2, 2],
  bounds: { min: [0, 0, 0], max: [1, 1, 1] },
  block: { min: [0.1, 0.1, 0.1], max: [0.9, 0.9, 0.9] },
  dMax: 0.3,
  carveRadius: 0.7,
  regions: [{ c: [0.5, 0.5, 0.5], n: [0, 1, 0], tau: 0 }],
};

function fetcher(bin: number): typeof fetch {
  return (async (url: string) =>
    url.endsWith('.json')
      ? new Response(JSON.stringify(meta))
      : new Response(new Uint8Array(bin))) as unknown as typeof fetch;
}

describe('forge field loading', () => {
  it('accepts a baked field and its volume', async () => {
    const field = await loadForgeField('lion-study', fetcher(32));
    expect(field.data.length).toBe(32);
  });

  it('refuses a volume of the wrong size and a bad meta', async () => {
    await expect(loadForgeField('lion-study', fetcher(31))).rejects.toThrow('FORGE_FIELD_INVALID');
    expect(() => parseFieldMeta({ ...meta, schema: 'other' })).toThrow();
    expect(() => parseFieldMeta({ ...meta, size: [2, 2] })).toThrow();
  });
});
