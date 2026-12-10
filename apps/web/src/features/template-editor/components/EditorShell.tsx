'use client';

import { useMediaQuery } from '@/lib/use-media-query';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Button, Icon, panelId, tabId, Tabs, toast, type TabOption } from '@/components/ui';
import { useSession } from '@/features/auth';
import { MapCanvas, placedOf, removePlaced, replaceKind, updatePlaced, arrayPlaced, copyPlaced, type MapTool, type PlacedAppear, type PlacedObject } from '@/features/map-creator';
import { useT } from '@/i18n';
import { SURFACE_PANEL } from '@/lib/glass';
import { usePersistedFlag } from '@/lib/persisted-flag';
import { readStashedTemplate, UNSAVED_KEY } from '@/lib/template-stash';
import type { Template } from '@/templates/generated';
import { EDITOR_PANEL_KEY, EDITOR_PATH, WALK_NAV_MODES } from '../consts/workspace.consts';
import { useDraftAutosave, useStoredDraft } from '../hooks/use-browser-draft';
import { useEditorSource } from '../hooks/use-editor-source';
import { useKindLabel } from '../hooks/use-kind-label';
import { usePlacedEditing } from '../hooks/use-placed-editing';
import { useSaveTemplate } from '../hooks/use-save-template';
import { useTemplateDraft } from '../hooks/use-template-draft';
import { placeForgeLandmark, placeKind } from '../lib/placed-edit';
import { zoneColor } from '../lib/zone-model';
import { createDraftStore, type DraftStore } from '../store/template-draft.store';
import { EditorActions } from './EditorActions';
import { EditorForm, type EditorGroup } from './EditorForm';
import { EditorHeader, type EditorStage } from './EditorHeader';
import { InventoryPanel } from './InventoryPanel';
import { ObjectCatalog } from './ObjectCatalog';
import { ObjectWorkspace } from './ObjectWorkspace';
import { PlacedPanel } from './PlacedPanel';
import { StudioThemeHint } from './StudioThemeHint';
import { TabHeader } from './TabHeader';
import { WorldPreview } from './WorldPreview';

const PANEL_ID = 'editor-panel';
const PAGES_ID = 'editor-pages';
type Page = Exclude<EditorGroup, 'all'> | 'map';
/** Inside the shell: the top bar (3.5 rem) is above, and on phones the tab bar (3.5 rem) below. */
const EDITOR_HEIGHT = 'h-[calc(100dvh-7rem)] md:h-[calc(100dvh-3.5rem)]';

interface Start {
  /** The document to open instead of a copy of the source (a restored browser draft, or a saved map being reopened). */
  template: Template | null;
  /** Id of the saved server draft the document is, or null. */
  savedId: string | null;
}

/**
 * The draft store of a new editor. `place` (`/editor?place=forge_<id>`, spec 18 task 11.2) stands a forged object as a
 * landmark at the centre of the world; `landmark` is its placed-object id (null when nothing was placed).
 */
function createStore(source: Template, start: Start, place: string | null): { store: DraftStore; landmark: string | null } {
  const store = createDraftStore(source, start.template ?? undefined);
  if (start.savedId) store.markSaved(start.savedId);
  const unsaved = readStashedTemplate(UNSAVED_KEY); // the document kept across the sign-in round trip
  if (unsaved) store.update(() => unsaved);
  let landmark: string | null = null;
  if (place) {
    store.update((d) => {
      const r = placeForgeLandmark(d, place);
      landmark = r.id;
      return r.template;
    });
  }
  return { store, landmark };
}

interface EditorProps {
  source: Template;
  start: Start;
  projectId: string | null;
  /** Forge model file to stand as a landmark (`forge_<id>`), or null. */
  forgePlace: string | null;
  restored: boolean;
  onDiscard(): void;
}

function Editor({ source, start, projectId: initialProject, forgePlace, restored, onDiscard }: EditorProps) {
  const t = useT('editor');
  const maps = useT('maps');
  const kindLabel = useKindLabel();
  const router = useRouter();
  const [{ store, landmark }] = useState(() => createStore(source, start, forgePlace));
  const [open, setOpen] = usePersistedFlag(EDITOR_PANEL_KEY, true);
  const [selected, setSelected] = useState<string | null>(null);
  const [page, setPage] = useState<Page>('world');
  const [stage, setStage] = useState<EditorStage>('3d');
  const [project, setProject] = useState<string | null>(initialProject);
  const [selection, setSelection] = useState<string[]>(landmark ? [landmark] : []);
  const [preview, setPreview] = useState<Template | null>(null);
  const [tool, setTool] = useState<MapTool>('place');
  const [placing, setPlacing] = useState('tree');
  const [snap, setSnap] = useState(1);
  const [appear, setAppear] = useState<PlacedAppear>('start');
  const [zoneFocus, setZoneFocus] = useState<number | null>(null);
  const wide = useMediaQuery('(min-width: 1024px)', true);
  const state = useTemplateDraft(store);
  const session = useSession();
  const saver = useSaveTemplate(store);
  const editing = usePlacedEditing(store);
  useDraftAutosave(store);

  const pages: TabOption<Page>[] = [
    { value: 'world', label: t('pages.world'), icon: <Icon name="world" size={18} /> },
    { value: 'objects', label: t('pages.objects'), icon: <Icon name="layers" size={18} /> },
    { value: 'map', label: t('pages.map'), icon: <Icon name="map" size={18} /> },
    { value: 'music', label: t('pages.music'), icon: <Icon name="analysis" size={18} /> },
  ];

  const changeProject = useCallback(
    (id: string | null) => {
      setProject(id);
      const query = new URLSearchParams(window.location.search);
      if (id) query.set('project', id);
      else query.delete('project');
      const text = query.toString();
      router.replace(text ? `${EDITOR_PATH}?${text}` : EDITOR_PATH, { scroll: false });
    },
    [router],
  );

  // The forged landmark is in the draft: drop `place` from the address so a reload does not stand a second one.
  useEffect(() => {
    if (!forgePlace) return;
    toast(t(landmark ? 'forgePlaced' : 'forgeNotPlaced'), landmark ? 'status' : 'error');
    const query = new URLSearchParams(window.location.search);
    query.delete('place');
    const text = query.toString();
    router.replace(text ? `${EDITOR_PATH}?${text}` : EDITOR_PATH, { scroll: false });
  }, [forgePlace, landmark, router, t]);

  /** Puts an object on the ground (a drop on the world or the plan, or a click with the place tool) and selects it. */
  const place = (kind: string, x: number, z: number): void => {
    const out: { id: string | null } = { id: null };
    editing.apply((d) => {
      const r = placeKind(d, kind, x, z, { appear, snap });
      out.id = r.id;
      return r.template;
    });
    if (out.id) setSelection([out.id]);
    else toast(maps('full'), 'error');
  };

  const current = state.draft;
  const live = new Set(placedOf(current).map((o) => o.id));
  const sel = selection.filter((id) => live.has(id));
  const edit = (change: Partial<Omit<PlacedObject, 'id'>>): void => editing.apply((m) => sel.reduce((acc, id) => updatePlaced(acc, id, change), m));
  const remove = (): void => {
    editing.apply((m) => removePlaced(m, sel));
    setSelection([]);
  };
  /** "Place on the world": the click and keyboard route of a drag. The plan takes the clicks, so it opens with the place tool. */
  const placeOnWorld = (kind: string): void => {
    setPlacing(kind);
    setTool('place');
    setStage('2d');
    toast(maps('canvas.hint.place', { kind: kindLabel(kind) }));
  };

  const zone = zoneFocus === null ? null : (current.zones[zoneFocus] ?? null);
  const highlight = useMemo(
    () => (zone && zoneFocus !== null ? { xMin: zone.xMin, xMax: zone.xMax, zMin: zone.zMin, zMax: zone.zMax, color: zoneColor(zoneFocus) } : null),
    [zone, zoneFocus],
  );

  const onPage = (next: Page): void => {
    setPage(next);
    setZoneFocus(null);
  };

  return (
    <div className={`relative flex flex-col overflow-hidden ${EDITOR_HEIGHT}`}>
      <EditorHeader panelId={PANEL_ID} panelOpen={open} onTogglePanel={() => setOpen(!open)} stage={stage} onStage={setStage} projectId={project} onProject={changeProject} />
      <div className="relative min-h-0 flex-1">
        <section className="absolute inset-0 [contain:layout_paint]" aria-label={t('previewLabel')}>
          {stage === '3d' && selected === null && (
            // On desktop the open panel would cover the world's Explore / Walk dock: the stage starts right of it.
            // The world canvas is `fixed inset-0`: `contain` makes this box its containing block (not the whole section).
            <div className={`absolute inset-y-0 right-0 [contain:layout_paint] ${open ? 'left-0 max-lg:bottom-[calc(58%+0.5rem)] lg:left-[29.5rem]' : 'left-0'}`}>
              <WorldPreview state={state} projectId={project} navModes={WALK_NAV_MODES} onObjectDrop={(d) => place(d.kind, d.x, d.z)} highlightZone={highlight} />
            </div>
          )}
          {stage === '2d' && (
            <div className={`flex h-full items-center justify-center bg-[var(--mw-bg)] p-3 ${open ? 'max-lg:pb-[calc(58%+0.5rem)] lg:pl-[29rem]' : ''}`}>
              <MapCanvas
                template={preview ?? current}
                selection={sel}
                tool={tool}
                snap={snap}
                label={t('stage.planLabel')}
                zone={highlight}
                onPlace={(x, z) => place(placing, x, z)}
                onDropKind={place}
                onSelect={setSelection}
                onPreview={setPreview}
                onCommit={(next) => editing.apply(() => next)}
                onDelete={remove}
              />
            </div>
          )}
          {state.errors.length > 0 && (
            <p className="absolute right-3 top-3 z-10 rounded-[var(--mw-r-sm)] border border-[var(--mw-border)] bg-[var(--mw-surface)] px-3 py-1 text-xs">{t('previewNote')}</p>
          )}
        </section>
        <aside
          id={PANEL_ID}
          aria-label={t('panel.label')}
          aria-hidden={!open}
          inert={!open}
          className={`${SURFACE_PANEL} absolute bottom-3 left-3 top-3 z-20 flex w-[min(28rem,calc(100%-1.5rem))] flex-col max-lg:inset-x-2 max-lg:bottom-2 max-lg:top-auto max-lg:h-[58%] max-lg:w-auto overflow-hidden text-xs transition-transform duration-300 motion-reduce:transition-none ${open ? 'translate-x-0 translate-y-0' : '-translate-x-[calc(100%+1rem)] max-lg:translate-x-0 max-lg:translate-y-[calc(100%+1rem)]'}`}
        >
          <div className="flex shrink-0 items-center justify-between gap-2 border-b border-[var(--mw-border)] px-3 py-2">
            <Link href="/play/demo" className="text-sm underline">
              {t('back')}
            </Link>
            <p className="min-w-0 truncate text-[var(--mw-text-muted)]">{t('source', { name: state.source.name })}</p>
          </div>
          <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto bg-[var(--mw-bg)] p-3">
            {restored && (
              <p role="status" className="flex flex-wrap items-center gap-2 text-[var(--mw-text-muted)]">
                {maps('draft.restored')}
                <Button variant="ghost" size="sm" onClick={onDiscard}>
                  {maps('draft.discard')}
                </Button>
              </p>
            )}
            <StudioThemeHint />
            <div role="tabpanel" id={panelId(PAGES_ID, page)} aria-labelledby={tabId(PAGES_ID, page)} className="flex flex-col gap-3">
              <TabHeader title={t(`pages.${page}`)} description={t(`pages.${page}.desc`)} />
              {page === 'objects' && (
                <>
                  <InventoryPanel draft={state.draft} selected={selected} onSelect={setSelected} onPlace={placeOnWorld} update={store.update} />
                  <ObjectCatalog draft={state.draft} onSelect={setSelected} onPlace={placeOnWorld} update={store.update} />
                </>
              )}
              {page === 'map' ? (
                <PlacedPanel
                  template={current}
                  tool={tool}
                  kind={placing}
                  snap={snap}
                  appear={appear}
                  editing={editing}
                  selection={sel}
                  onTool={setTool}
                  onKind={setPlacing}
                  onSnap={setSnap}
                  onAppear={setAppear}
                  onSelect={setSelection}
                  onBrowse={() => onPage('objects')}
                  onSelectAll={() => setSelection(placedOf(current).map((o) => o.id))}
                  onDelete={remove}
                  onCopy={() => {
                    let ids: string[] = [];
                    editing.apply((m) => {
                      const c = copyPlaced(m, sel, 1, 1);
                      ids = c.ids;
                      return c.template;
                    });
                    setSelection(ids);
                  }}
                  onArray={(count, step, axis) => {
                    const id = sel[0];
                    if (!id) return;
                    let ids: string[] = [];
                    editing.apply((m) => {
                      const a = arrayPlaced(m, id, count, axis === 'x' ? step : 0, axis === 'z' ? step : 0);
                      ids = a.ids;
                      return a.template;
                    });
                    setSelection([id, ...ids]);
                  }}
                  onEdit={edit}
                  onReplaceKind={(k) => editing.apply((m) => replaceKind(m, sel, k))}
                />
              ) : (
                <EditorForm group={page} draft={state.draft} errors={state.errors} update={store.update} onZoneFocus={setZoneFocus} />
              )}
            </div>
            {/* Phones: the actions scroll with the form so the sheet keeps room for it (the world stays visible above). */}
            {!wide && (
              <div className="-mx-3 border-t border-[var(--mw-border)]">
                <EditorActions state={state} signedIn={session.user !== null} saver={saver} onReset={store.reset} />
              </div>
            )}
          </div>
          <div className="shrink-0 border-t border-[var(--mw-border)] bg-[var(--mw-surface)]">
            {wide && <EditorActions state={state} signedIn={session.user !== null} saver={saver} onReset={store.reset} />}
            <Tabs variant="pages" tabs={pages} value={page} onChange={onPage} label={t('pages.label')} idBase={PAGES_ID} />
          </div>
        </aside>
        {selected && <ObjectWorkspace key={selected.split(':')[0] === 'recipe' ? 'recipe' : selected} draft={state.draft} update={store.update} kind={selected} onSelectKind={setSelected} onClose={() => setSelected(null)} />}
      </div>
    </div>
  );
}

/**
 * `/editor?from=<id>&project=<id>&open=<id>&place=<forge model>`: loads the source (or the reopened saved map, or the
 * document kept in this browser), then the form, the 3D / 2D stage and the actions. `place` stands a forged object of the
 * Music Forge as a landmark in the world (spec 18 task 11.2).
 */
export function EditorShell({
  from,
  open = null,
  projectId,
  place = null,
}: {
  from: string | null;
  open?: string | null;
  projectId: string | null;
  place?: string | null;
}) {
  const t = useT('editor');
  const source = useEditorSource(open ?? from);
  const { stored, discard } = useStoredDraft();
  const [fresh, setFresh] = useState(0);
  if (source.status === 'ready' && stored !== undefined) {
    // The browser draft wins unless a template or another saved map was asked for.
    const restore = stored && !from && (!open || stored.savedId === open) ? stored : null;
    const start: Start = restore ? { template: restore.template, savedId: restore.savedId } : { template: open ? source.source : null, savedId: open };
    return (
      <Editor
        key={`${source.source.id}:${restore ? 'draft' : 'new'}:${fresh}`}
        source={source.source}
        start={start}
        projectId={projectId}
        forgePlace={restore ? null : place}
        restored={restore !== null}
        onDiscard={() => {
          discard();
          setFresh((n) => n + 1);
        }}
      />
    );
  }
  return (
    <div className="flex min-h-dvh flex-col items-center justify-center gap-3 p-6 text-center">
      {source.status === 'error' ? (
        <>
          <p role="alert">{t('loadError')}</p>
          <Button onClick={source.fallbackToDefault}>{t('useDefault')}</Button>
        </>
      ) : (
        <p role="status">{t('loading')}</p>
      )}
    </div>
  );
}
