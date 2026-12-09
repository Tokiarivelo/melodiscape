'use client';

import { useState } from 'react';
import { Button, IconButton, Segmented, Skeleton, Slider } from '@/components/ui';
import { OBJECT_DRAG_TYPE } from '@/features/world-view';
import { GripVertical, Trash2 } from 'lucide-react';
import { useT } from '@/i18n';
import { ApiError } from '@/lib/api-error';
import type { DirectedLayoutState } from '../hooks/use-directed-layout';
import {
  isTownLayout,
  kindLabel,
  movePlacedTo,
  PLACED_RANGE_M,
  RADIUS_RANGE,
  removePlacedObject,
  setPatch,
  setStepDistrict,
  setStepWeight,
  WEIGHT_RANGE,
  type District,
} from '../lib/layout-edit';

type DistrictChoice = 'all' | District;

/**
 * The AI layout of this song, world and plan (17-directed-layouts phase 2): how often each object comes back, the
 * district of a town where it stands, the place and size of each patch of a reef or a realm. Every change shows in the
 * world at once; Save keeps it on the server (owner of the song), Undo goes back, New AI layout asks the director again.
 */
export function LayoutEditor({ state }: { state: DirectedLayoutState }) {
  const t = useT('director');
  const [saving, setSaving] = useState(false);
  const [errorKey, setErrorKey] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const { layout, editable } = state;

  if (!state.directed || !layout) {
    return (
      <section aria-label={t('layout.title')} aria-busy="true" className="flex flex-col gap-2">
        <h3 className="text-sm font-semibold">{t('layout.title')}</h3>
        <Skeleton className="h-16 w-full" />
      </section>
    );
  }

  const town = isTownLayout(layout);
  const districts: { value: DistrictChoice; label: string }[] = [
    { value: 'all', label: t('layout.district.all') },
    { value: 'core', label: t('layout.district.core') },
    { value: 'mid', label: t('layout.district.mid') },
    { value: 'edge', label: t('layout.district.edge') },
  ];
  const change = (next: typeof layout): void => {
    setSaved(false);
    setErrorKey(null);
    state.edit(next);
  };
  const save = async (): Promise<void> => {
    setSaving(true);
    setErrorKey(null);
    try {
      await state.save();
      setSaved(true);
    } catch (error) {
      setErrorKey(error instanceof ApiError ? error.code : 'UNKNOWN');
    } finally {
      setSaving(false);
    }
  };

  return (
    <section aria-label={t('layout.title')} data-own-arrows="" className="flex flex-col gap-3">
      <div>
        <h3 className="text-sm font-semibold">{t('layout.title')}</h3>
        <p className="text-xs text-[var(--mw-text-muted)]">{t(editable ? 'layout.hint' : 'layout.readOnly')}</p>
      </div>

      <ul className="flex flex-col gap-3" aria-label={t('layout.objects')}>
        {layout.sequence.map((step, index) => {
          const name = kindLabel(step.kind);
          return (
            <li key={`${step.kind}:${step.patch ?? ''}:${index}`} className="flex flex-col gap-1">
              <div className="flex items-center gap-1">
                {editable && (
                  <span
                    draggable
                    onDragStart={(event) => {
                      event.dataTransfer.setData(OBJECT_DRAG_TYPE, JSON.stringify({ kind: step.kind }));
                      event.dataTransfer.effectAllowed = 'copy';
                    }}
                    title={t('layout.drag', { name })}
                    className="cursor-grab text-[var(--mw-text-muted)] active:cursor-grabbing"
                  >
                    <GripVertical className="h-4 w-4" aria-hidden="true" />
                  </span>
                )}
                <span className="min-w-0 flex-1 truncate text-xs font-medium" title={name}>
                  {step.patch ? t('layout.inPatch', { name, patch: step.patch }) : name}
                </span>
                {editable && (
                  <Button variant="ghost" size="sm" onClick={() => state.place(step.kind, 0, 0)}>
                    {t('layout.placeCentre')}
                  </Button>
                )}
              </div>
              <Slider
                label={t('layout.weight', { name })}
                value={step.weight}
                min={WEIGHT_RANGE.min}
                max={WEIGHT_RANGE.max}
                step={0.1}
                disabled={!editable}
                valueText={step.weight === 0 ? t('layout.weightOff') : t('layout.weightValue', { value: step.weight.toFixed(1) })}
                onChange={(value) => change(setStepWeight(layout, index, value))}
              />
              {town && (
                <fieldset disabled={!editable} className="min-w-0">
                  <Segmented<DistrictChoice>
                    label={t('layout.district', { name })}
                    options={districts}
                    value={step.district ?? 'all'}
                    onChange={(value) => change(setStepDistrict(layout, index, value === 'all' ? null : value))}
                  />
                </fieldset>
              )}
            </li>
          );
        })}
      </ul>

      {layout.patches.length > 0 && (
        <ul className="flex flex-col gap-3" aria-label={t('layout.patches')}>
          {layout.patches.map((patch) => (
            <li key={patch.id} className="flex flex-col gap-1">
              <span className="text-xs font-medium">{t('layout.patch', { id: patch.id, theme: patch.theme })}</span>
              <Slider label={t('layout.patchX', { id: patch.id })} value={patch.x} min={-1} max={1} step={0.01} disabled={!editable} onChange={(x) => change(setPatch(layout, patch.id, { x }))} />
              <Slider label={t('layout.patchZ', { id: patch.id })} value={patch.z} min={-1} max={1} step={0.01} disabled={!editable} onChange={(z) => change(setPatch(layout, patch.id, { z }))} />
              <Slider
                label={t('layout.patchRadius', { id: patch.id })}
                value={patch.radius}
                min={RADIUS_RANGE.min}
                max={RADIUS_RANGE.max}
                step={0.01}
                disabled={!editable}
                onChange={(radius) => change(setPatch(layout, patch.id, { radius }))}
              />
            </li>
          ))}
        </ul>
      )}

      {layout.placed.length > 0 && (
        <ul className="flex flex-col gap-3" aria-label={t('layout.placed')}>
          {layout.placed.map((object) => {
            const name = kindLabel(object.kind);
            return (
              <li key={object.id} className="flex flex-col gap-1">
                <div className="flex items-center gap-1">
                  <span className="min-w-0 flex-1 truncate text-xs font-medium">{name}</span>
                  {editable && (
                    <IconButton label={t('layout.remove', { name })} size="sm" onClick={() => change(removePlacedObject(state.template, layout, object.id))}>
                      <Trash2 className="h-4 w-4" aria-hidden="true" />
                    </IconButton>
                  )}
                </div>
                <Slider label={t('layout.placedX', { name })} value={object.x} min={-PLACED_RANGE_M} max={PLACED_RANGE_M} step={0.5} disabled={!editable} onChange={(x) => change(movePlacedTo(state.template, layout, object.id, { x }))} />
                <Slider label={t('layout.placedZ', { name })} value={object.z} min={-PLACED_RANGE_M} max={PLACED_RANGE_M} step={0.5} disabled={!editable} onChange={(z) => change(movePlacedTo(state.template, layout, object.id, { z }))} />
              </li>
            );
          })}
        </ul>
      )}

      <div className="flex flex-wrap gap-2">
        {editable && (
          <>
            <Button variant="primary" size="sm" disabled={!state.dirty} busy={saving} onClick={() => void save()}>
              {t('layout.save')}
            </Button>
            <Button variant="ghost" size="sm" disabled={!state.dirty || saving} onClick={state.discard}>
              {t('layout.discard')}
            </Button>
          </>
        )}
        <Button variant="secondary" size="sm" busy={state.regenerating} disabled={state.regenerating} onClick={state.regenerate}>
          {t(state.regenerating ? 'layout.regenerating' : 'layout.regenerate')}
        </Button>
      </div>
      {errorKey && (
        <p role="alert" className="text-xs text-[var(--mw-danger)]">
          {t.error(errorKey)}
        </p>
      )}
      {saved && !state.dirty && (
        <p role="status" className="text-xs text-[var(--mw-text-muted)]">
          {t('layout.saved')}
        </p>
      )}
    </section>
  );
}
