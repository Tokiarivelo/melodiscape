'use client';

import { useEffect, useState } from 'react';
import { Kbd } from '@/components/ui';
import { useT } from '@/i18n';
import { SHOWN } from '../lib/hands';

interface LayoutMap {
  get(code: string): string | undefined;
}
const PLAIN: Readonly<Record<string, string>> = { ArrowLeft: '←', ArrowRight: '→', ArrowUp: '↑', ArrowDown: '↓' };
const MOVES = [
  ['KeyA', 'KeyD', 'KeyW', 'KeyS'],
  ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'],
] as const;

/** What is written on the key at this place, on the keyboard that is really there (Q on a French one for A). */
function useKeyNames(): (code: string) => string {
  const [layout, setLayout] = useState<LayoutMap | null>(null);
  useEffect(() => {
    const { keyboard } = navigator as Navigator & { keyboard?: { getLayoutMap(): Promise<LayoutMap> } };
    keyboard?.getLayoutMap().then(setLayout, () => undefined);
  }, []);
  return (code) => PLAIN[code] ?? layout?.get(code)?.toUpperCase() ?? code.replace(/^Key/, '');
}

/** The keys of both players, and the moves that take two buttons. */
export function DuelKeys({ two }: { two: boolean }) {
  const t = useT('duel');
  const name = useKeyNames();
  const word = (code: string): string => (code === 'Space' ? t('space') : name(code));
  return (
    <div className="flex flex-col gap-3 text-xs">
      <table className="w-full border-separate border-spacing-y-1 text-left">
        <thead className="text-[var(--mw-text-muted)]">
          <tr>
            <th className="font-normal" scope="col">
              {t('move')}
            </th>
            <th className="font-normal" scope="col">
              {two ? t('player', { number: 1 }) : t('leftHand')}
            </th>
            <th className="font-normal" scope="col">
              {two ? t('player', { number: 2 }) : t('rightHand')}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>{t('directions')}</td>
            {MOVES.map((keys) => (
              <td className="whitespace-nowrap" key={keys[0]}>
                {keys.map((code) => (
                  <Kbd key={code}>{word(code)}</Kbd>
                ))}
              </td>
            ))}
          </tr>
          {SHOWN.map(({ button, keys }) => (
            <tr key={button}>
              <td>{t(`button.${button}`)}</td>
              {keys.map((code) => (
                <td key={code}>
                  <Kbd>{word(code)}</Kbd>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <DuelTips />
    </div>
  );
}

/** What two buttons together do, and when to press them: the same on a keyboard, a gamepad and a screen. */
export function DuelTips() {
  const t = useT('duel');
  return (
    <ul className="flex list-disc flex-col gap-1 pl-4 text-xs text-[var(--mw-text-muted)]">
      {(['guard', 'parry', 'dash', 'chain', 'own', 'throws', 'weave', 'launcher', 'low', 'ultimate', 'awake', 'escape', 'untie'] as const).map((tip) => (
        <li key={tip}>{t(`tip.${tip}`)}</li>
      ))}
    </ul>
  );
}
