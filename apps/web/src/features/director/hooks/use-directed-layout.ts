'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import { worldPlanKind } from '@/engine/world-plan';
import type { Template } from '@/templates/generated';
import { directLayout, saveLayout } from '../api/director.api';
import type { DirectorSource } from '../interfaces/director.interfaces';

type Layout = NonNullable<Template['layout']>;

export interface DirectedLayoutState {
  /** The chosen template with the layout of this song, template and plan (the derived one until it arrives). */
  template: Template;
  /** The layout comes from the server (stored or just written); false while it loads or when unreachable. */
  directed: boolean;
  /** A new layout of the current combination is being written. */
  regenerating: boolean;
  /** Ask the director for a new layout of this song, template and plan; it replaces the stored one. */
  regenerate(): void;
  /** Store an edited layout of this combination (owner of a project only); kept until a regenerate. */
  save(layout: Layout): Promise<void>;
}

/** Layouts already fetched, per (song, template, plan): choosing a combination again does not ask the server again. */
const written = new Map<string, Layout>();

/** The base plan a layout is keyed by: a town or a city stands on its plan, any other world ignores it (spec 17, 1.2). */
function planKey(template: Template): string {
  return worldPlanKind(template) === 'city' ? (template.generators?.plan ?? 'ring') : '';
}

/**
 * The template the user chose, with the layout the AI director wrote for this song, template and base plan. The server
 * stores one layout per combination, so the same choice gives the same world on every play; another template or plan
 * gets its own. Until it arrives, or when the director is unreachable, the engine derives a layout from the inventory,
 * so the world is never blocked on the network. Open worlds (zones only) and hand-made maps need no layout.
 */
export function useDirectedLayout(source: DirectorSource, template: Template): DirectedLayoutState {
  const wanted = !template.layout && ['reef', 'realm', 'city'].includes(worldPlanKind(template));
  const plan = planKey(template);
  const key = `${source.kind === 'project' ? source.projectId : 'demo'}:${template.id}:${plan}`;
  const [fetched, setFetched] = useState<{ key: string; layout: Layout } | null>(null);
  const [regenerating, setRegenerating] = useState(false);
  const apply = useCallback((at: string, layout: Layout) => {
    written.set(at, layout);
    setFetched({ key: at, layout });
  }, []);
  useEffect(() => {
    if (!wanted || written.has(key)) return;
    let live = true;
    directLayout(source, template, { plan: plan || null })
      .then((result) => {
        written.set(key, result.layout);
        if (live) setFetched({ key, layout: result.layout });
      })
      .catch(() => undefined); // the derived layout stays
    return () => {
      live = false;
    };
  }, [wanted, key, plan, source, template]);
  const regenerate = useCallback(() => {
    if (!wanted) return;
    setRegenerating(true);
    directLayout(source, template, { plan: plan || null, regenerate: true })
      .then((result) => apply(key, result.layout))
      .catch(() => undefined)
      .finally(() => setRegenerating(false));
  }, [wanted, source, template, plan, key, apply]);
  const save = useCallback(
    async (layout: Layout) => {
      if (source.kind !== 'project') return; // the demo song's layouts are shared: not editable
      const result = await saveLayout(source.projectId, template, plan || null, layout);
      apply(key, result.layout);
    },
    [source, template, plan, key, apply],
  );
  const layout = wanted ? (written.get(key) ?? (fetched?.key === key ? fetched.layout : undefined)) : undefined;
  const shown = useMemo(() => (layout ? { ...template, layout } : template), [template, layout]);
  return { template: shown, directed: layout !== undefined, regenerating, regenerate, save };
}
