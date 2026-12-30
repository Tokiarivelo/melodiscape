'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import { worldPlanKind } from '@/engine/world-plan';
import type { Template } from '@/templates/generated';
import { placeOn } from '../lib/layout-edit';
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
  /** The layout the world shows (the draft while editing), or undefined before the server answered. */
  layout: Layout | undefined;
  /** The layout of a project song can be edited and saved; the demo song's are shared (read only). */
  editable: boolean;
  /** An edit is shown in the world but not saved yet. */
  dirty: boolean;
  /** Ask the director for a new layout of this song, template and plan; it replaces the stored one (and the draft). */
  regenerate(): void;
  /** Show an edited layout in the world without saving it. */
  edit(layout: Layout): void;
  /** Put one object on a spot of the world (plate metres) in the draft: the world view's drop handler. */
  place(kind: string, x: number, z: number): void;
  /** Drop the draft: back to the stored layout. */
  discard(): void;
  /** Store the draft (or `layout`) of this combination (owner of a project only); kept until a regenerate. */
  save(layout?: Layout): Promise<void>;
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
 * `known`: layouts that need no server, by `<template id>:<plan>` (the demo song in the default world): the world is then built once, the same everywhere.
 */
export function useDirectedLayout(source: DirectorSource, template: Template, known?: Readonly<Record<string, Layout>>): DirectedLayoutState {
  const wanted = !template.layout && ['reef', 'realm', 'city'].includes(worldPlanKind(template));
  const plan = planKey(template);
  const key = `${source.kind === 'project' ? source.projectId : 'demo'}:${template.id}:${plan}`;
  const given = known?.[`${template.id}:${plan}`];
  const [fetched, setFetched] = useState<{ key: string; layout: Layout } | null>(null);
  const [regenerating, setRegenerating] = useState(false);
  const [draft, setDraft] = useState<{ key: string; layout: Layout } | null>(null);
  const apply = useCallback((at: string, layout: Layout) => {
    written.set(at, layout);
    setFetched({ key: at, layout });
  }, []);
  useEffect(() => {
    if (!wanted || given || written.has(key)) return;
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
  }, [wanted, given, key, plan, source, template]);
  const regenerate = useCallback(() => {
    if (!wanted) return;
    setRegenerating(true);
    setDraft(null);
    directLayout(source, template, { plan: plan || null, regenerate: true })
      .then((result) => apply(key, result.layout))
      .catch(() => undefined)
      .finally(() => setRegenerating(false));
  }, [wanted, source, template, plan, key, apply]);
  const editing = draft?.key === key ? draft.layout : undefined;
  const save = useCallback(
    async (layout?: Layout) => {
      const next = layout ?? editing;
      if (source.kind !== 'project' || !next) return; // the demo song's layouts are shared: not editable
      const result = await saveLayout(source.projectId, template, plan || null, next);
      apply(key, result.layout);
      setDraft(null);
    },
    [source, template, plan, key, apply, editing],
  );
  const edit = useCallback((layout: Layout) => setDraft({ key, layout }), [key]);
  const discard = useCallback(() => setDraft(null), []);
  const stored = wanted ? (written.get(key) ?? (fetched?.key === key ? fetched.layout : given)) : undefined;
  const layout = stored ? (editing ?? stored) : undefined;
  const place = useCallback(
    (kind: string, x: number, z: number) => {
      if (!layout || source.kind !== 'project') return;
      const next = placeOn(template, layout, kind, x, z);
      if (next) setDraft({ key, layout: next });
    },
    [layout, source.kind, template, key],
  );
  const shown = useMemo(() => (layout ? { ...template, layout } : template), [template, layout]);
  return {
    template: shown,
    directed: stored !== undefined,
    regenerating,
    layout,
    editable: source.kind === 'project',
    dirty: editing !== undefined,
    regenerate,
    edit,
    place,
    discard,
    save,
  };
}
