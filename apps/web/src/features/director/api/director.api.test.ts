import { afterEach, describe, expect, it, vi } from 'vitest';
import { DEMO_ANALYSIS } from '@/engine/__fixtures__/demo-analysis';
import { ApiError } from '@/lib/api-error';
import { PROVIDERS, result } from '../test-fixtures';
import { directLayout, generateWorld, getDirectorProviders, saveLayout } from './director.api';
import { NEON_NOCTURNE } from '@/templates/default';

function mockFetch(status: number, body: unknown) {
  const fn = vi.fn(async () => new Response(JSON.stringify(body), { status }));
  vi.stubGlobal('fetch', fn);
  return fn;
}

afterEach(() => vi.unstubAllGlobals());

const LAYOUT_RESULT = {
  layout: { inventory: [], patches: [], sequence: [{ kind: 'building', patch: null, weight: 1, district: 'core' }], placed: [], seed: 5 },
  provider: 'muse',
  model: 'muse-spark-1.3-contributor',
  requestedProvider: 'muse',
  fallbacks: [],
  stored: true,
  edited: false,
};

describe('director api', () => {
  it('asks for the layout of a template and plan, and regenerates on demand', async () => {
    const fn = mockFetch(200, LAYOUT_RESULT);
    const out = await directLayout({ kind: 'project', projectId: 'p1' }, NEON_NOCTURNE, { plan: 'citadel', regenerate: true });
    expect(out.stored).toBe(true);
    const [url, init] = fn.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe('/api/projects/p1/layout');
    const body = JSON.parse(String(init.body));
    expect(body.plan).toBe('citadel');
    expect(body.regenerate).toBe(true);
    await directLayout({ kind: 'project', projectId: 'p1' }, NEON_NOCTURNE);
    const plain = JSON.parse(String((fn.mock.calls[1] as unknown as [string, RequestInit])[1].body));
    expect('plan' in plain || 'regenerate' in plain).toBe(false);
  });

  it('saves an edited layout with PUT', async () => {
    const fn = mockFetch(200, { ...LAYOUT_RESULT, edited: true });
    const out = await saveLayout('p1', NEON_NOCTURNE, 'ring', LAYOUT_RESULT.layout as never);
    expect(out.edited).toBe(true);
    const [url, init] = fn.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe('/api/projects/p1/layout');
    expect(init.method).toBe('PUT');
    expect(JSON.parse(String(init.body)).plan).toBe('ring');
  });

  it('parses the provider list', async () => {
    mockFetch(200, PROVIDERS);
    expect((await getDirectorProviders()).default).toBe('muse');
  });

  it('posts the provider for a project and validates the result', async () => {
    const fn = mockFetch(200, result('muse', 'ai-muse-1'));
    const out = await generateWorld({ kind: 'project', projectId: 'p/1' }, 'muse');
    expect(out.template.id).toBe('ai-muse-1');
    const [url, init] = fn.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe('/api/projects/p%2F1/director');
    expect(JSON.parse(String(init.body))).toEqual({ provider: 'muse' });
  });

  it('sends the demo analysis to the demo route', async () => {
    const fn = mockFetch(200, result('mock', 'ai-mock-1'));
    await generateWorld({ kind: 'demo', analysis: DEMO_ANALYSIS }, 'mock');
    const [url, init] = fn.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe('/api/director/demo');
    expect(JSON.parse(String(init.body)).analysis.audioHash).toBe(DEMO_ANALYSIS.audioHash);
  });

  it('rejects a result whose template is not valid data', async () => {
    const bad = result('muse', 'ai-muse-1');
    mockFetch(200, { ...bad, template: { ...bad.template, mappings: [{ when: {}, spawn: 'https://evil/x.glb' }] } });
    await expect(generateWorld({ kind: 'project', projectId: 'p' }, 'muse')).rejects.toThrow();
  });

  it('maps API errors to their code', async () => {
    mockFetch(429, { error: { code: 'RATE_LIMITED', message: 'x', details: [] } });
    await expect(generateWorld({ kind: 'project', projectId: 'p' }, 'muse')).rejects.toEqual(
      new ApiError('RATE_LIMITED', 429),
    );
  });
});
