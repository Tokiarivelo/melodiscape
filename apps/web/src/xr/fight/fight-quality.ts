/** What a duel asks of a device, by its grade. Chosen once, before the first picture: a change during a fight would be seen, and felt. */
import type { DeviceGrade } from '../device-grade';

export interface FightQuality {
  /** Level of detail of the bodies, 0 the finest. */
  readonly level: number;
  /** Lamps lit by the powers of each fighter. The card pays for each on every point of the figures, lit or not. */
  readonly lamps: number;
  /** Side of the picture of the shadows; 0: a soft spot under each fighter instead. */
  readonly shadows: number;
}

const QUALITY: Readonly<Record<DeviceGrade, FightQuality>> = {
  strong: { level: 0, lamps: 2, shadows: 1024 },
  fair: { level: 1, lamps: 1, shadows: 512 },
  weak: { level: 1, lamps: 0, shadows: 0 },
};

export const fightQuality = (grade: DeviceGrade): FightQuality => QUALITY[grade];

/** A grade named in the address (`?grade=weak`), to see a duel as another device does; null for anything else. */
export const parseGrade = (value: string | null | undefined): DeviceGrade | null => (value === 'weak' || value === 'fair' || value === 'strong' ? value : null);
