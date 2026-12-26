/** How long a move really takes on stage, its stops on the blows and its slow motion counted, and when its blows land. Pure. */
import type { AnimationClip } from 'three';
import type { MoveFacts } from '../../engine/making/programme';
import { filmAt } from '../chibi-camera';
import { readBlows, stopOf, type ChibiMove } from '../chibi-player';

const STEP_S = 1 / 60;
/** A lighter touch is not a blow to put on a beat. */
const FELT = 0.35;

export function factsOf(move: ChibiMove, clip: AnimationClip, filmed: boolean): MoveFacts {
  const blows = readBlows(clip);
  const landed: number[] = [];
  let t = 0;
  let held = 0;
  let seconds = 0;
  let next = 0;
  for (let guard = 0; t < clip.duration && guard < 60 * 120; guard++) {
    let left = STEP_S * (filmed ? filmAt(clip, t).pace : 1);
    const still = Math.min(held, left);
    held -= still;
    left -= still;
    const blow = blows[next];
    if (blow && t + left >= blow.t) {
      if (blow.power >= FELT) landed.push(seconds);
      held = stopOf(blow.power);
      t = Math.max(t, blow.t);
      next++;
    } else t += left;
    seconds += STEP_S;
  }
  const strikes = move.kind === 'attack' || move.kind === 'power' || move.kind === 'ultimate';
  return { name: move.name, kind: move.kind, seconds, first: strikes ? (landed[0] ?? null) : null, last: strikes ? (landed.at(-1) ?? null) : null };
}
