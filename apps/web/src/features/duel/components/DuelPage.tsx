'use client';

import { useEffect, useMemo, useRef, useState } from 'react';
import { Icon, IconButton } from '@/components/ui';
import type { Kept } from '@/engine/duel/replay';
import type { Pair } from '@/engine/duel/types';
import { shortName, useCast } from '@/features/making';
import { useReducedMotion } from '@/features/theme';
import { useT } from '@/i18n';
import { GLASS_PILL } from '@/lib/glass';
import { useMediaQuery } from '@/lib/use-media-query';
import type { DeviceGrade } from '@/xr/device-grade';
import { GUARD_AT_S, LIBRARY_ROUTE } from '../consts/duel.consts';
import { useBout } from '../hooks/use-bout';
import { useFightStage } from '../hooks/use-fight-stage';
import { useFrame } from '../hooks/use-frame';
import { useRehearsal } from '../hooks/use-rehearsal';
import { CHANCE, fightersOf, pairOf, redrawn } from '../lib/fighters';
import { useChoices } from '../store/choices.store';
import { DuelFight } from './DuelFight';
import { DuelFrame } from './DuelFrame';
import { DuelMenu } from './DuelMenu';

interface DuelPageProps {
  /** Draws as a device of this grade would (`?grade=`); null reads the device. */
  grade?: DeviceGrade | null;
  /** Only looks at the rehearsal, held at this second (`?at=`); null: the game. */
  at?: number | null;
  /** Only the rehearsal, playing, without the menu (`?show=1`): for the measures. */
  show?: boolean;
}

/** The duel: two fighters of the cast in one of their places, seen from the side. The picture fills the page; behind the menu they show what they can do. */
export function DuelPage({ grade = null, at = null, show = false }: DuelPageProps) {
  const t = useT('duel');
  const calm = useReducedMotion();
  const touch = useMediaQuery('(pointer: coarse)', false);
  const cast = useCast(true);
  const box = useRef<HTMLDivElement>(null);
  const { mine, theirs, place: home, choose } = useChoices();
  /** Null until the user decides. */
  const [asked, setAsked] = useState<boolean | null>(null);
  const [kept, setKept] = useState<Kept | null>(null);
  const fight = useBout();
  const { bout } = fight;
  const looked = at !== null || show;
  const playing = asked ?? (at === null && !calm);

  const all = useMemo(() => fightersOf(cast.members, shortName), [cast.members]);
  /** Chance is drawn once a visit, then each time it is asked and after each fight. */
  const [luck, setLuck] = useState(() => Math.random());
  const pair = useMemo(() => pairOf(all, mine, theirs, looked ? null : luck), [all, mine, theirs, looked, luck]);
  const draw = (): void => setLuck((l) => redrawn(l, all.length));
  const places = all.filter((f) => f.place);
  const place = places.find((f) => f.id === home) ?? places[0] ?? null;
  const { stage, facts, status, retry } = useFightStage(box, { fighters: pair, place: place?.place ?? null, grade });
  const names: Pair<string> = [pair?.[0].title ?? '', pair?.[1].title ?? ''];
  const failed = cast.status === 'error' || (pair !== null && status === 'failed');
  const missing = cast.status === 'ready' && !pair;
  const ready = pair !== null && status === 'ready';

  useEffect(() => void useChoices.persist.rehydrate(), []);
  useRehearsal(stage, facts, { on: !bout, playing, start: at ?? (calm ? GUARD_AT_S : 0), calm });
  useFrame(stage, box, looked ? 'watch' : !bout ? 'menu' : fight.ended ? 'ended' : fight.watched ? 'watch' : bout.lesson ? 'lesson' : 'fight', touch);

  return (
    <DuelFrame
      box={box}
      header={
        bout
          ? null
          : {
              title: t('title'),
              under: pair && t('versus', { left: names[0], right: names[1] }),
              href: LIBRARY_ROUTE,
              back: t('back'),
              tools: ready && (
                <div className={GLASS_PILL}>
                  <IconButton label={t(playing ? 'pauseShow' : 'play')} onClick={() => setAsked(!playing)} size="lg">
                    <Icon name={playing ? 'pause' : 'play'} />
                  </IconButton>
                </div>
              ),
            }
      }
      names={names}
      panel={!looked}
      ready={ready}
      trouble={failed || missing ? { text: t(missing ? 'empty' : cast.status === 'error' ? 'castFailed' : 'failed'), retry: failed ? (cast.status === 'error' ? cast.retry : retry) : null } : null}
    >
      {!looked && !bout && pair && !failed && (
        <DuelMenu
          busy={fight.starting}
          calm={calm}
          drawn={names[1]}
          facts={facts?.[0] ?? null}
          fighters={all}
          keyboard={!touch}
          mine={pair[0].id}
          onOpponent={(id) => {
            if (id === CHANCE) draw();
            choose({ theirs: id });
          }}
          onStart={() => facts && void fight.start(facts, { touch })}
          place={place?.id ?? null}
          places={places}
          ready={ready}
          theirs={theirs === CHANCE || !all.some((f) => f.id === theirs) ? CHANCE : theirs}
        />
      )}
      {bout && stage && facts && (
        <DuelFight
          bout={bout}
          calm={calm}
          names={names}
          onAgain={() => void fight.start(facts, { entrances: false, touch })}
          onWatch={() => {
            const again = fight.watched && kept ? kept : bout.kept();
            if (!again) return;
            setKept(again);
            void fight.start(facts, { again });
          }}
          stage={stage}
          state={{
            ...fight,
            leave: () => {
              fight.leave();
              if (theirs === CHANCE) draw();
            },
          }}
          touch={touch}
        />
      )}
    </DuelFrame>
  );
}
