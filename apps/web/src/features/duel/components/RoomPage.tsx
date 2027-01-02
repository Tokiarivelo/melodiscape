'use client';

import { useRouter } from 'next/navigation';
import { useCallback, useEffect, useMemo, useRef } from 'react';
import { Button } from '@/components/ui';
import type { Pair } from '@/engine/duel/types';
import { shortName, useCast } from '@/features/making';
import { useReducedMotion } from '@/features/theme';
import { useT } from '@/i18n';
import { useMediaQuery } from '@/lib/use-media-query';
import type { DeviceGrade } from '@/xr/device-grade';
import { DUEL_ROUTE, GUARD_AT_S } from '../consts/duel.consts';
import { MENU_BODY, MENU_PANEL } from '../consts/panel.consts';
import { useCatalogue } from '../hooks/use-catalogue';
import { useFightStage } from '../hooks/use-fight-stage';
import { useFrame } from '../hooks/use-frame';
import { useRehearsal } from '../hooks/use-rehearsal';
import { useRoom } from '../hooks/use-room';
import { useRoomBout } from '../hooks/use-room-bout';
import { useSeat } from '../hooks/use-seat';
import { fightersOf, type DuelFighter } from '../lib/fighters';
import { useChoices } from '../store/choices.store';
import { DuelFrame } from './DuelFrame';
import { RoomDoor } from './RoomDoor';
import { RoomFight } from './RoomFight';
import { RoomLobby } from './RoomLobby';

interface RoomPageProps {
  /** The room of the link; null: one is to be made. */
  readonly id: string | null;
  /** Draws as a device of this grade would (`?grade=`); null reads the device. */
  readonly grade?: DeviceGrade | null;
}

/** A duel with somebody on another device, in a room one enters by a link. */
export function RoomPage({ id, grade = null }: RoomPageProps) {
  const t = useT('duel');
  const router = useRouter();
  const calm = useReducedMotion();
  const touch = useMediaQuery('(pointer: coarse)', false);
  const cast = useCast(true);
  const songs = useCatalogue();
  const box = useRef<HTMLDivElement>(null);
  const { mine, place: home, choose } = useChoices();
  const { seat, looked, busy, error, make, join, drop } = useSeat(id);

  const all = useMemo(() => fightersOf(cast.members, shortName), [cast.members]);
  const side = seat ? (seat.side === 1 ? 1 : 0) : id ? 1 : 0;
  // Who never chose: the first of the cast for the one who invites, the second for the other, so that they are told apart.
  const mineNow = all.find((f) => f.id === mine) ?? all[side] ?? all[0] ?? null;
  const placeOf = (wanted: string | null): DuelFighter | null => all.find((f) => f.id === wanted && f.place) ?? all.find((f) => f.place) ?? null;
  const { room, seen } = useRoom(seat, mineNow && { fighter: mineNow.id, deal: { place: placeOf(home)?.id ?? null, music: 'demo' } });

  const me = all.find((f) => f.id === seen?.mine) ?? mineNow;
  // Until the other one is there, somebody of the cast stands for them.
  const them = all.find((f) => f.id === seen?.theirs) ?? all.find((f) => f !== me) ?? null;
  const pair = useMemo<Pair<DuelFighter> | null>(() => (me && them ? (side === 0 ? [me, them] : [them, me]) : null), [me, them, side]);
  const place = placeOf(seen?.deal ? seen.deal.place : home);
  const { stage, facts, status, retry } = useFightStage(box, { fighters: pair, place: place?.place ?? null, grade });
  const fight = useRoomBout(room, seen, facts);
  const { bout } = fight;

  useEffect(() => void useChoices.persist.rehydrate(), []);
  useRehearsal(stage, facts, { on: !bout, playing: !calm, start: calm ? GUARD_AT_S : 0, calm });
  useFrame(stage, box, !bout ? 'menu' : seen?.playing ? 'fight' : 'ended', touch);

  // What the line cost the fight, written on the stage when it is asked for by `scripts/duel-line-check.mjs`; nothing of it leaves the page.
  useEffect(() => {
    const at = box.current;
    if (!at || !room) return;
    const tell = (): void => void (at.dataset.line = JSON.stringify({ ...room.seen(), totals: room.totals() }));
    at.addEventListener('duel:tell', tell);
    return () => at.removeEventListener('duel:tell', tell);
  }, [room]);

  const over = useCallback(() => room?.finish(), [room]);
  const leave = (): void => {
    room?.leave();
    drop();
    router.push(DUEL_ROUTE);
  };
  /** Another room in place of one that is over. */
  const again = (): void => {
    drop();
    void make();
  };
  const titles: Pair<string> = [pair?.[0].title ?? '', pair?.[1].title ?? ''];
  // Both may have the same fighter: ours is always told.
  const names: Pair<string> = seat ? [side === 0 ? t('room.you', { name: titles[0] }) : titles[0], side === 1 ? t('room.you', { name: titles[1] }) : titles[1]] : titles;
  const failed = cast.status === 'error' || (pair !== null && status === 'failed');
  const missing = cast.status === 'ready' && !pair;
  const ready = pair !== null && status === 'ready';
  const relays = [...new Set((seat?.iceServers ?? []).map(({ by }) => by))];
  const closed = seen && seen.line !== 'open' && seen.line !== 'opening' && seen.other !== 'here' ? seen.line : null;

  return (
    <DuelFrame
      box={box}
      header={bout ? null : { title: t('room.title'), under: pair && t('versus', { left: titles[0], right: titles[1] }), href: DUEL_ROUTE, back: t('room.back') }}
      names={titles}
      panel
      ready={ready}
      trouble={failed || missing ? { text: t(missing ? 'empty' : cast.status === 'error' ? 'castFailed' : 'failed'), retry: failed ? (cast.status === 'error' ? cast.retry : retry) : null } : null}
    >
      {!failed && !missing && looked && !seat && <RoomDoor busy={busy} error={error} invited={id !== null} onEnter={() => void (id ? join() : make())} onMake={() => void make()} />}
      {!failed && seat && closed && !bout && (
        <section aria-label={t('room.title')} className={MENU_PANEL}>
          <div className={MENU_BODY}>
            <p role="status">{t(closed === 'elsewhere' ? 'room.elsewhere' : 'room.closed')}</p>
          </div>
          <div className="p-4 pt-2">
            <Button busy={busy} className="h-12 w-full" onClick={again} variant="primary">
              {t('room.another')}
            </Button>
          </div>
        </section>
      )}
      {!failed && seat && seen && !closed && !bout && (
        <RoomLobby
          busy={fight.loading}
          calm={calm}
          facts={facts?.[side] ?? null}
          fighters={all}
          host={side === 0}
          id={seat.room}
          keyboard={!touch}
          loaded={ready}
          onChoose={({ fighter, deal }) => {
            if (fighter) choose({ mine: fighter });
            if (deal?.place) choose({ place: deal.place });
            room?.choose({ fighter, deal });
          }}
          onLeave={leave}
          onReady={() => void fight.ready()}
          onRelay={(through) => room?.relay(through)}
          relays={relays}
          seen={seen}
          songs={songs}
        />
      )}
      {bout && stage && seen && (
        <RoomFight
          bout={bout}
          busy={fight.loading}
          calm={calm}
          menu={fight.menu}
          names={names}
          onAgain={() => void fight.ready({ entrances: false })}
          onBack={() => room?.clear()}
          onGiveUp={() => room?.giveUp()}
          onLeave={leave}
          onMenu={fight.setMenu}
          onOver={over}
          seen={seen}
          side={side}
          stage={stage}
          touch={touch}
        />
      )}
    </DuelFrame>
  );
}
