'use client';

import { Icon, Segmented } from '@/components/ui';
import { useT } from '@/i18n';
import type { Make } from '../lib/make';

type Kind = 'world' | Make['kind'];

/** What a song builds: a city, a character or one object. */
export function MakeSwitch({ make, onChoose, compact = false }: { make: Make | null; onChoose(make: Make | null): void; /** Icons alone on a phone. */ compact?: boolean }) {
  const t = useT('making');
  const pick = (kind: Kind): void => {
    if (kind !== (make?.kind ?? 'world')) onChoose(kind === 'world' ? null : { kind, id: null });
  };
  return (
    <Segmented<Kind>
      label={t('kind.label')}
      value={make?.kind ?? 'world'}
      onChange={pick}
      optionLabelClassName={compact ? 'max-sm:sr-only' : undefined}
      options={[
        { value: 'world', label: t('kind.world'), leading: <Icon name="world" size={16} /> },
        { value: 'chibi', label: t('kind.chibi'), leading: <Icon name="figure" size={16} /> },
        { value: 'object', label: t('kind.object'), leading: <Icon name="gear" size={16} /> },
      ]}
    />
  );
}
