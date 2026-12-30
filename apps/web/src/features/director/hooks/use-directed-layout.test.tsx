import { act, renderHook, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { TEST_CITY } from '@/templates/default/test-city';
import { withPlan } from '@/engine/base-plan';
import { NEON_NOCTURNE } from '@/templates/default/test-plate';
import type { Analysis } from '@/templates/generated';
import { useDirectedLayout } from './use-directed-layout';

const calls: { plan: unknown; regenerate: unknown }[] = [];
vi.mock('../api/director.api', () => ({
  directLayout: vi.fn(async (_source: unknown, _template: unknown, options: { plan?: string | null; regenerate?: boolean }) => {
    calls.push({ plan: options.plan, regenerate: options.regenerate });
    const weight = calls.length; // a new layout per call
    return { layout: { inventory: [], patches: [], placed: [], seed: 3, sequence: [{ kind: 'building', patch: null, weight, district: null }] } };
  }),
  saveLayout: vi.fn(async (_id: string, _template: unknown, _plan: unknown, layout: unknown) => ({ layout })),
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

  it('shows a draft at once, discards it, and saves it as the stored layout', async () => {
    const { saveLayout } = await import('../api/director.api');
    const source = { kind: 'project', projectId: 'hook-3' } as const;
    const { result } = renderHook(() => useDirectedLayout(source, withPlan(TEST_CITY, 'ring')));
    await waitFor(() => expect(result.current.directed).toBe(true));
    expect(result.current.editable).toBe(true);
    const stored = result.current.layout!;
    const draft = { ...stored, sequence: [{ ...stored.sequence[0]!, weight: 5 }] };
    act(() => result.current.edit(draft));
    expect(result.current.dirty).toBe(true);
    expect(result.current.template.layout?.sequence[0]?.weight).toBe(5);
    act(() => result.current.discard());
    expect(result.current.template.layout?.sequence[0]?.weight).toBe(stored.sequence[0]!.weight);
    act(() => result.current.edit(draft));
    await act(() => result.current.save());
    expect(saveLayout).toHaveBeenCalledWith('hook-3', expect.anything(), 'ring', draft);
    expect(result.current.dirty).toBe(false);
    expect(result.current.template.layout?.sequence[0]?.weight).toBe(5);
  });

  it('places an object from a drop in the draft', async () => {
    const { result } = renderHook(() => useDirectedLayout({ kind: 'project', projectId: 'hook-4' }, withPlan(TEST_CITY, 'ring')));
    await waitFor(() => expect(result.current.directed).toBe(true));
    act(() => result.current.place('tree', 4, 5));
    expect(result.current.dirty).toBe(true);
    expect(result.current.template.layout?.placed).toEqual([expect.objectContaining({ kind: 'tree', x: 4, z: 5 })]);
  });

  it('keeps the demo song read only', async () => {
    const { result } = renderHook(() => useDirectedLayout({ kind: 'demo', analysis: {} as Analysis }, withPlan(TEST_CITY, 'ring')));
    await waitFor(() => expect(result.current.directed).toBe(true));
    expect(result.current.editable).toBe(false);
  });

  it('leaves an open world alone', () => {
    const { result } = renderHook(() => useDirectedLayout({ kind: 'project', projectId: 'hook-2' }, NEON_NOCTURNE));
    expect(result.current.directed).toBe(false);
    expect(calls).toHaveLength(0);
  });
});
