'use client';

import { OWN, type AttackName, type OwnName } from '@/engine/duel/blow';
import type { Style } from '@/engine/duel/own';
import { useT } from '@/i18n';

const isOwn = (name: AttackName): name is OwnName => (OWN as readonly string[]).includes(name);
/** The name of a blow; those only one character has are filed under its way of fighting. */
export function useBlowName(style: Style | null): (name: AttackName) => string {
  const t = useT('duel');
  return (name) => (isOwn(name) ? t(style ? `${style}.${name}` : 'blow.own') : t(`blow.${name}`));
}
