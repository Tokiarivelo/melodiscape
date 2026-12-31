/** The stage and the rules of `/duel` alone on a page, for `duel.cjs`: a fight written as buttons, shown tick by tick. */
import { begin, step, type FightState, type Match } from '../../../../apps/web/src/engine/duel/fight';
import { entrancesOf } from '../../../../apps/web/src/engine/duel/fight-camera';
import { pictureOf, zonesOf } from '../../../../apps/web/src/engine/duel/fight-view';
import { sheetOf } from '../../../../apps/web/src/engine/duel/sheet';
import { createFightStage } from '../../../../apps/web/src/xr/fight/fight-stage';

type Script = readonly (readonly [buttons: number, ticks: number])[];
export interface Scene {
  readonly a?: Script;
  readonly b?: Script;
  /** Where they stand and what they have when it begins. */
  readonly from?: { readonly a?: object; readonly b?: object };
  readonly entrances?: boolean;
  readonly seconds?: number;
}
const at = (script: Script, tick: number): number => {
  let left = tick;
  for (const [buttons, ticks] of script) {
    if (left < ticks) return buttons;
    left -= ticks;
  }
  return 0;
};

const page = window as unknown as Record<string, unknown>;
page.ready = (async () => {
  const box = document.getElementById('s')!;
  const stage = createFightStage(box, { grade: 'strong' });
  const facts = await stage.load([{ url: '/a.glb', yaw: 0, moves: '/a-moves.glb' }, { url: '/b.glb', yaw: 0, moves: '/b-moves.glb' }], '/place.glb');
  if (!facts) throw new Error('a fighter could not be read');
  const sheets = [sheetOf(facts[0]), sheetOf(facts[1])] as const;
  let match: Match;
  let state: FightState;
  let scene: Scene = {};
  let tick = 0;
  page.scene = (next: Scene) => {
    scene = next;
    tick = 0;
    match = { sheets, length: Math.round(60 * (next.seconds ?? 600)), intro: next.entrances ? entrancesOf(sheets).whole : 0 };
    state = begin(match);
    Object.assign(state.a, next.from?.a);
    Object.assign(state.b, next.from?.b);
  };
  /** Plays so many ticks, then draws; the picture and what both do. */
  page.go = (ticks: number, zones: boolean, seconds: number) => {
    for (let i = 0; i < ticks; i++) {
      // The scripts wait with the fight: a number of ticks is the same with and without entrances.
      const idle = state.intro > 0;
      state = step(match, state, idle ? [0, 0] : [at(scene.a ?? [], tick), at(scene.b ?? [], tick)]);
      if (!idle) tick++;
    }
    const picture = pictureOf(match, state);
    stage.still(zones ? { ...picture, zones: zonesOf(match, state) } : picture, seconds);
    const { a, b } = state;
    const seen = document.querySelector('canvas')!;
    const paper = Object.assign(document.createElement('canvas'), { width: seen.width, height: seen.height });
    const ink = paper.getContext('2d')!;
    ink.drawImage(seen, 0, 0);
    // The black bands of a shot are elements of the page.
    const band = 0.075 * seen.height * (picture.shot?.bars ?? 0);
    ink.fillRect(0, 0, seen.width, band);
    ink.fillRect(0, seen.height - band, seen.width, band);
    return { tick, slow: state.over > 0 && state.since < 40, told: `${tick} ${a.act}:${a.t} / ${b.act}:${b.t}${b.comboDamage ? ` ${b.combo}x ${b.comboDamage}` : ''}`, picture: paper.toDataURL('image/jpeg', 0.94).split(',')[1] };
  };
  return sheets.map((s) => Object.fromEntries(Object.entries(s.attacks).map(([n, x]) => [n, [x.strikes[0]?.from, x.strikes.at(-1)?.to, x.length]])));
})();
