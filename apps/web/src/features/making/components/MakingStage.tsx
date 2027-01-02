'use client';

import { useEffect, useRef, useState } from 'react';
import { Button, StaffLoader } from '@/components/ui';
import { makingObject } from '@/engine/making/objects';
import type { MakingAnalysis } from '@/engine/making/plan';
import { useReducedMotion } from '@/features/theme';
import { useLocale, useT } from '@/i18n';
import type { ChibiMove, ChibiViewer } from '@/xr/chibi-viewer';
import type { MachineViewer } from '@/xr/machine-viewer';
import { AWAKE_MS, chapterKey, POSTER_SHARE } from '../consts/making.consts';
import { shortName } from '../lib/short-name';
import { useSongCast } from '../hooks/use-cast';
import type { Make } from '../lib/make';
import { MakeChoices } from './MakeChoices';

type Stage = { readonly kind: 'chibi'; readonly viewer: ChibiViewer } | { readonly kind: 'object'; readonly viewer: MachineViewer };

interface MakingStageProps {
  make: Make;
  song: MakingAnalysis;
  /** The clock of the player: the only time there is. */
  clock: { now(): number; isPlaying(): boolean };
  onChoose(make: Make): void;
  /** The thing can be seen (or never will): the song may start. */
  onLoaded(): void;
}

/** In place of the world: one character or one object, made by the first part of the song and playing with the rest. Three.js stays in `xr/`. */
export function MakingStage({ make, song, clock, onChoose, onLoaded }: MakingStageProps) {
  const t = useT('making');
  const { locale } = useLocale();
  const calm = useReducedMotion();
  const box = useRef<HTMLDivElement>(null);
  const [stage, setStage] = useState<Stage | null>(null);
  const [shown, setShown] = useState<{ key: string; ok: boolean; moves: readonly ChibiMove[] } | null>(null);
  const [told, setTold] = useState<{ chapter: string | null; percent: number; move: string | null }>({ chapter: null, percent: 0, move: null });
  const [round, setRound] = useState(0);
  const [playing, setPlaying] = useState(false);
  /** The choices stand open until the song plays, then fold to leave the picture free; null until the user decides. */
  const [asked, setAsked] = useState<{ playing: boolean; open: boolean } | null>(null);
  const open = asked?.playing === playing ? asked.open : !playing;
  const cast = useSongCast(make.kind === 'chibi');
  const { kind } = make;
  const member = kind === 'chibi' ? (cast.members.find((m) => m.id === make.id) ?? cast.members[0] ?? null) : null;
  const object = kind === 'object' ? makingObject(make.id) : null;
  const key = `${kind}:${member?.id ?? object?.id ?? ''}:${round}`;
  const ready = shown?.key === key && shown.ok && stage?.kind === kind;
  const failed = shown?.key === key && !shown.ok;

  useEffect(() => {
    const container = box.current;
    if (!container) return;
    let gone = false;
    let made: Stage | null = null;
    const open = async (): Promise<Stage> =>
      kind === 'chibi'
        ? { kind, viewer: (await import('@/xr/chibi-viewer')).createChibiViewer(container, { calm }) }
        : { kind, viewer: (await import('@/xr/machine-viewer')).createMachineViewer(container, { calm }) };
    void open().then((next) => {
      if (gone) {
        next.viewer.dispose();
        return;
      }
      made = next;
      if (next.kind === 'chibi') next.viewer.setCinema(true);
      setStage(next);
    });
    return () => {
      gone = true;
      made?.viewer.dispose();
      setStage(null);
      setShown(null);
    };
  }, [kind, calm]);

  useEffect(() => {
    if (!stage || stage.kind !== kind) return;
    let stale = false;
    const load = async (): Promise<readonly ChibiMove[] | null> => {
      if (stage.kind === 'object') {
        const { id, kind: made, paint } = makingObject(make.id);
        return (await stage.viewer.show(made === 'machine' ? { kind: made, url: `/models/${id}.glb` } : { kind: made, model: id, paint }, song)) ? [] : null;
      }
      if (!member) return null;
      const { viewer } = stage;
      const [ok] = await Promise.all([viewer.show(member.modelUrl, member.yaw ?? 0, member.detailUrl ?? null), viewer.setPlace(member.placeUrl ?? null)]);
      return !stale && ok && viewer.perform(song) ? viewer.moves() : null;
    };
    if (stage.kind === 'chibi' && !member) return;
    void load().catch(() => null).then((moves) => {
      if (stale) return;
      setShown({ key, ok: moves !== null, moves: moves ?? [] });
      onLoaded();
    });
    return () => {
      stale = true;
    };
    // `key` stands for the member or the object.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stage, key, song, onLoaded]);

  // Each picture shows the moment heard; nothing is drawn while the song is paused and nobody turns the thing.
  useEffect(() => {
    const container = box.current;
    if (!stage || !ready || !container) return;
    let frame = 0;
    let last: number | null = null;
    let awakeUntil = performance.now() + AWAKE_MS;
    let line = '';
    const wake = (): void => {
      awakeUntil = performance.now() + AWAKE_MS;
    };
    const tick = (): void => {
      frame = requestAnimationFrame(tick);
      const heard = clock.now();
      setPlaying(clock.isPlaying());
      const at = heard === 0 && !clock.isPlaying() ? POSTER_SHARE * song.durationSec : heard;
      if (at === last && performance.now() > awakeUntil) return;
      if (at !== last && !clock.isPlaying()) wake();
      last = at;
      stage.viewer.at(at);
      const doing = stage.viewer.performing();
      const next = { chapter: doing.chapter, percent: Math.round(doing.share * 100), move: 'move' in doing ? (doing as { move: string | null }).move : null };
      const text = `${next.chapter} ${next.chapter ? next.percent : ''} ${next.move}`;
      if (text !== line) {
        line = text;
        setTold(next);
      }
    };
    tick();
    const signs = ['pointerdown', 'pointermove', 'wheel'] as const;
    for (const sign of signs) container.addEventListener(sign, wake, { passive: true });
    window.addEventListener('resize', wake);
    return () => {
      cancelAnimationFrame(frame);
      for (const sign of signs) container.removeEventListener(sign, wake);
      window.removeEventListener('resize', wake);
    };
  }, [stage, ready, clock, song]);

  const name = (member && shortName(member)) ?? (object ? t(`object.${object.id}`) : '');
  const chapter = told.chapter ? chapterKey(told.chapter) : null;
  const move = shown?.moves.find((m) => m.name === told.move);
  const doing = chapter ? t('progress', { chapter: t(chapter), percent: told.percent }) : move ? (locale === 'en' ? move.title : move.titleFr || move.title) : t(kind === 'chibi' ? 'onStage' : 'running');

  return (
    <>
      {/* The whole screen, raised by half the dock so the thing stands in the middle of what the dock leaves free; back in place when the controls fade. */}
      <div className="absolute inset-0 -translate-y-[calc(var(--mw-dock-h,5rem)/2)] bg-[var(--mw-bg)] transition-transform duration-[var(--mw-dur-slow)] motion-reduce:transition-none in-data-[cinema=true]:translate-y-0">
        <div ref={box} role="img" aria-label={t('stage', { name })} className="h-full w-full touch-none" />
        {!ready && !failed && !(kind === 'chibi' && cast.status === 'error') && (
          <div className="pointer-events-none absolute inset-0 flex items-center justify-center bg-[var(--mw-bg)]/70" aria-busy="true">
            <StaffLoader label={t('loading', { name })} />
          </div>
        )}
        {failed && (
          <div role="alert" className="absolute inset-x-4 top-1/3 flex flex-col items-center gap-3 text-center">
            <p>{t('failed', { name })}</p>
            <Button variant="secondary" onClick={() => setRound((r) => r + 1)}>
              {t('retry')}
            </Button>
          </div>
        )}
      </div>
      <div
        data-cinema-fade
        className={`absolute bottom-[calc(var(--mw-dock-h,5rem)+0.5rem)] left-1/2 z-10 -translate-x-1/2 rounded-[var(--mw-r-lg)] border border-[var(--mw-border)] bg-[var(--mw-surface)]/85 p-2 backdrop-blur ${
          open ? 'w-[min(60rem,calc(100%-1.5rem))]' : 'w-max max-w-[calc(100%-1.5rem)]'
        }`}
      >
        <div className={`flex items-center gap-3 px-1 text-sm ${open ? 'pb-1' : ''}`}>
          <p className="min-w-0 flex-1 truncate">
            <span className="font-medium">{name}</span>
            {ready && <span className="ml-2 tabular-nums text-[var(--mw-text-muted)]">{doing}</span>}
          </p>
          <Button variant="ghost" size="sm" aria-expanded={open} onClick={() => setAsked({ playing, open: !open })}>
            {t(open ? 'choices.close' : 'choices.open')}
          </Button>
        </div>
        {open && <MakeChoices make={make} onChoose={onChoose} layout="strip" />}
      </div>
    </>
  );
}
