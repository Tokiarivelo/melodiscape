'use client';

import { Button, buttonClassName } from '@/components/ui';
import { DirectorPanel, LayoutEditor, type DirectedLayoutState, type DirectorState } from '@/features/director';
import { EditCopyLink } from '@/features/template-store';
import { WorldToolsSlot } from '@/features/world-view';
import { useT } from '@/i18n';
import type { Template } from '@/templates/generated';

/** The world of this song: its template, change it, edit a copy, the AI layout of its objects, then colours and layers. */
interface WorldTabProps {
  template: Template;
  onChange(): void;
  /** The AI layout of this song, world and plan. */
  layout?: DirectedLayoutState;
  /** "Generate world with AI": a new template written by the director for this song. */
  director?: DirectorState;
}

export function WorldTab({ template, onChange, layout, director }: WorldTabProps) {
  const t = useT('player');
  return (
    <div className="flex flex-col gap-3 p-3">
      <div>
        <p className="text-xs text-[var(--mw-text-muted)]">{t('world.template')}</p>
        <p className="truncate text-sm font-medium" title={template.name}>
          {template.name}
        </p>
      </div>
      <div className="flex flex-wrap gap-2">
        <Button variant="secondary" size="sm" onClick={onChange}>
          {t('world.change')}
        </Button>
        <EditCopyLink template={template} showLabel className={buttonClassName({ variant: 'ghost', size: 'sm' })} />
      </div>
      {director && <DirectorPanel director={director} template={template} embedded />}
      {layout && <LayoutEditor state={layout} />}
      <WorldToolsSlot />
    </div>
  );
}
