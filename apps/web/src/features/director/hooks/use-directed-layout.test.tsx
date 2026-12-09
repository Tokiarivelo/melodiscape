import { act, renderHook, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { TEST_CITY } from '@/templates/default/test-city';
import { withPlan } from '@/engine/base-plan';
import { NEON_NOCTURNE } from '@/templates/default';
import { useDirectedLayout } from './use-directed-layout';

const calls: { plan: unknown; regenerate: unknown }[] = [];
vi.mock('../api/director.api', () => ({
  directLayout: vi.fn(async (_source: unknown, _template: unknown, options: { plan?: string | null; regenerate?: boolean }) => {
    calls.push({ plan: options.plan, regenerate: options.regenerate });
    const weight = calls.length; // a new layout per call
    return { layout: { inventory: [], patches: [], placed: [], seed: 3, sequence: [{ kind: 'building', patch: null, weight, district: null }] } };
  }),
  saveLayout: vi.fn(),
}));

afterEach(() => {
  calls.length = 0;
});

describe('useDirectedLayout', () => {
  it('asks once per song, template and plan, and regenerate replaces the layout', async () => {
    const source = { kind: 'project', projectId: 'hook-1' } as const;
    const ring = withPlan(TEST_CITY, 'ring');
    const { result, rerender } = renderHook(({ template }) => useDirectedLayout(source, template), { initialProps: { template: ring } });
    await waitFor(() => expect(result.current.directed).toBe(true));
    expect(calls).toEqual([{ plan: 'ring', regenerate: undefined }]);
    rerender({ template: withPlan(TEST_CITY, 'citadel') });
    await waitFor(() => expect(calls).toHaveLength(2));
    expect(calls[1]!.plan).toBe('citadel');
    rerender({ template: ring }); // stored per combination: no new call
    expect(result.current.template.layout?.sequence[0]?.weight).toBe(1);
    act(() => result.current.regenerate());
    await waitFor(() => expect(result.current.template.layout?.sequence[0]?.weight).toBe(3));
    expect(calls[2]).toEqual({ plan: 'ring', regenerate: true });
  });

  it('leaves an open world alone', () => {
    const { result } = renderHook(() => useDirectedLayout({ kind: 'project', projectId: 'hook-2' }, NEON_NOCTURNE));
    expect(result.current.directed).toBe(false);
    expect(calls).toHaveLength(0);
  });
});
