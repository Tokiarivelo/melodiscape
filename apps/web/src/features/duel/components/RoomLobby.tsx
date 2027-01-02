'use client';

import { Button, Icon } from '@/components/ui';
import type { FighterFacts } from '@/engine/duel/types';
import { useT } from '@/i18n';
import type { CatalogSong } from '@/lib/catalog-api';
import { MENU_BODY, MENU_PANEL, SELECT } from '../consts/panel.consts';
import type { DuelFighter } from '../lib/fighters';
import type { RoomSeen, Through } from '../lib/net/room';
import type { Deal } from '../lib/net/talk';
import { Choice } from './Choice';
import { ComboTip } from './ComboTip';
import { DuelKeys, DuelTips } from './DuelKeys';
import { FighterPick } from './FighterPick';
import { LineQuality } from './LineQuality';
import { PlacePick } from './PlacePick';
import { RoomLink } from './RoomLink';

interface RoomLobbyProps {
  readonly id: string;
  readonly seen: RoomSeen;
  /** We made the room: we choose the place and the song. */
  readonly host: boolean;
  readonly fighters: readonly DuelFighter[];
  readonly songs: readonly CatalogSong[];
  /** Relays the server gave us; a choice is shown when there are two. */
  readonly relays: readonly Through[];
  /** What our fighter can do, once its files are there; `calm`: nothing moves by itself. */
  readonly facts: FighterFacts | null;
  readonly calm: boolean;
  readonly keyboard: boolean;
  /** The fighters are on the stage. */
  readonly loaded: boolean;
  readonly busy: boolean;
  onChoose(choice: { fighter?: string; deal?: Deal }): void;
  onRelay(through: Through): void;
  onReady(): void;
  onLeave(): void;
}

/** In the room, between two matches: who is there, how good the line is, what is chosen, and who is ready. */
export function RoomLobby({ id, seen, host, fighters, songs, relays, facts, calm, keyboard, loaded, busy, onChoose, onRelay, onReady, onLeave }: RoomLobbyProps) {
  const t = useT('duel');
  const { other, trip, path, through, versions, mine, theirs, deal, ready } = seen;
  const here = other === 'here';
  const titleOf = (fighter: string | null): string => fighters.find((f) => f.id === fighter)?.title ?? t('room.unknown');
  const songTitle = (music: string): string => (music === 'demo' || music === 'none' ? t(`music.${music}`) : (songs.find((s) => s.projectId === music)?.title ?? t('room.unknown')));
  const news = versions ? t('room.versions') : here ? t(ready.theirs ? 'room.theyAreReady' : 'room.here') : t(other === 'away' ? (theirs ? 'room.cut' : 'room.wait') : `room.${other}`);
  const places = fighters.filter((f) => f.place);
  return (
    <section aria-label={t('room.title')} className={MENU_PANEL}>
      <div className={MENU_BODY}>
        <div className="flex flex-col gap-1" role="status">
          <p className={versions || other === 'stuck' ? 'text-[var(--mw-danger)]' : ''}>{news}</p>
          {/* A page that loads fighters answers late: the figure would speak of the device, not of the line. */}
          {here && <LineQuality path={path} trip={loaded ? trip : null} />}
        </div>
        {other === 'away' && host && <RoomLink room={id} />}
        <FighterPick fighters={fighters} label={t('fighter')} onChange={(fighter) => onChoose({ fighter })} value={mine} />
        {theirs && (
          <p>
            <span className="text-[var(--mw-text-muted)]">{t('room.theirs')} </span>
            {titleOf(theirs)}
          </p>
        )}
        {deal && host && (
          <>
            {places.length > 1 && deal.place && <PlacePick onChange={(place) => onChoose({ deal: { ...deal, place } })} places={places} value={deal.place} />}
            <label className="flex flex-col gap-1.5">
              <span className="text-xs text-[var(--mw-text-muted)]">{t('music')}</span>
              <select className={SELECT} onChange={(e) => onChoose({ deal: { ...deal, music: e.target.value } })} value={deal.music}>
                <option value="demo">{t('music.demo')}</option>
                {songs.map((s) => (
                  <option key={s.projectId} value={s.projectId}>
                    {s.title}
                  </option>
                ))}
                <option value="none">{t('music.none')}</option>
              </select>
              <span className="text-xs text-[var(--mw-text-muted)]">{t('room.musicHelp')}</span>
            </label>
          </>
        )}
        {deal && !host && (
          <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
            <dt className="text-[var(--mw-text-muted)]">{t('place')}</dt>
            <dd className="truncate">{deal.place && fighters.some((f) => f.id === deal.place) ? t('placeOf', { name: titleOf(deal.place) }) : t('room.unknown')}</dd>
            <dt className="text-[var(--mw-text-muted)]">{t('music')}</dt>
            <dd className="truncate">{songTitle(deal.music)}</dd>
          </dl>
        )}
        {relays.length > 1 && (
          <div className="flex flex-col gap-1.5">
            <Choice label={t('relay')} onChange={onRelay} options={(['auto', ...relays] as const).map((r) => ({ value: r, label: t(`relay.${r}`) }))} value={through} />
            <p className="text-xs text-[var(--mw-text-muted)]">{t('relay.help')}</p>
          </div>
        )}
        <details>
          <summary className="flex h-11 cursor-pointer items-center gap-2">
            <Icon name={keyboard ? 'keyboard' : 'help'} size={18} />
            {t('controls')}
          </summary>
          {keyboard ? <DuelKeys two={false} /> : <DuelTips />}
        </details>
        <p className="text-xs text-[var(--mw-text-muted)]">{t('room.address')}</p>
      </div>
      <div className="px-4 pt-2">
        <ComboTip calm={calm} facts={facts} />
      </div>
      <div className="flex gap-2 p-4 pt-2">
        <Button busy={busy || ready.mine} className="h-12 flex-1" disabled={!here || versions || !loaded || !theirs || !deal} onClick={onReady} variant="primary">
          {t(ready.mine ? 'room.waitReady' : 'room.ready')}
        </Button>
        <Button className="h-12" onClick={onLeave}>
          {t('room.leave')}
        </Button>
      </div>
    </section>
  );
}
