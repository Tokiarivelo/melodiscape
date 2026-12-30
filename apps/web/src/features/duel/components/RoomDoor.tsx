'use client';

import { Button } from '@/components/ui';
import { useT } from '@/i18n';
import { MENU_BODY, MENU_PANEL } from '../consts/panel.consts';

interface RoomDoorProps {
  /** Came by a link: there is a room to join. */
  readonly invited: boolean;
  readonly busy: boolean;
  /** Code of what went wrong. */
  readonly error: string | null;
  onEnter(): void;
  /** Another room than the one of the link, when that one cannot be entered. */
  onMake(): void;
}

/** Before a room: what will happen, and what the other one will be able to see. Nothing is said to anybody before the press. */
export function RoomDoor({ invited, busy, error, onEnter, onMake }: RoomDoorProps) {
  const t = useT('duel');
  return (
    <section aria-label={t('room.title')} className={MENU_PANEL}>
      <div className={MENU_BODY}>
        <h2 className="text-lg font-semibold">{t(invited ? 'room.invited' : 'room.make')}</h2>
        <p>{t(invited ? 'room.joinHelp' : 'room.makeHelp')}</p>
        <p className="text-[var(--mw-text-muted)]">{t('room.address')}</p>
        {error && (
          <p className="text-[var(--mw-danger)]" role="alert">
            {t.error(error)}
          </p>
        )}
      </div>
      <div className="flex flex-wrap gap-2 p-4 pt-2">
        <Button busy={busy} className="h-12 flex-1" onClick={onEnter} variant="primary">
          {t(invited ? 'room.join' : 'room.make')}
        </Button>
        {invited && error && (
          <Button className="h-12" disabled={busy} onClick={onMake}>
            {t('room.another')}
          </Button>
        )}
      </div>
    </section>
  );
}
