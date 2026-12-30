'use client';

import { useState } from 'react';
import { Button, Icon } from '@/components/ui';
import { useT } from '@/i18n';
import { roomLink } from '../consts/room.consts';

/** The link of the room, to send with the app one likes. */
export function RoomLink({ room }: { room: string }) {
  const t = useT('duel');
  const [copied, setCopied] = useState(false);
  const link = new URL(roomLink(room), window.location.href).href;
  const shares = typeof navigator.share === 'function';
  return (
    <div className="flex flex-col gap-2">
      <label className="flex flex-col gap-1.5">
        <span className="text-xs text-[var(--mw-text-muted)]">{t('room.link')}</span>
        <input className="h-11 min-w-0 select-text rounded-[var(--mw-r-sm)] border border-[var(--mw-border-strong)] bg-transparent px-3 font-mono text-xs" onFocus={(e) => e.target.select()} readOnly value={link} />
      </label>
      <div className="flex gap-2">
        <Button className="h-11 flex-1" onClick={() => void navigator.clipboard?.writeText(link).then(() => setCopied(true), () => setCopied(false))}>
          <Icon name={copied ? 'check' : 'copy'} size={18} />
          {t(copied ? 'room.copied' : 'room.copy')}
        </Button>
        {shares && (
          <Button className="h-11 flex-1" onClick={() => void navigator.share({ url: link, title: t('room.title') }).catch(() => undefined)}>
            <Icon name="upload" size={18} />
            {t('room.share')}
          </Button>
        )}
      </div>
    </div>
  );
}
