import { expect, it } from 'vitest';
import { frameButtons, frameEcho, parseTalk, readFrame } from './talk';

it('refuses what another device should not say', () => {
  expect(parseTalk('{"kind":"me","fighter":"ondin","ready":null}')).toEqual({ kind: 'me', fighter: 'ondin', ready: null });
  for (const wrong of ['', '{', 'null', '{"kind":"win"}', '{"kind":"deal","deal":{"place":null,"music":"../../x"}}', '{"kind":"me","fighter":"<b>","ready":null}', JSON.stringify({ kind: 'start', start: { n: 1, length: 1e9, intro: 0, sum: 1 } }), `"${'x'.repeat(5000)}"`])
    expect(parseTalk(wrong)).toBeNull();
});

it('keeps buttons and echoes apart', () => {
  const buttons = readFrame(frameButtons(258, Uint8Array.of(7, 8)).buffer);
  expect(buttons).toMatchObject({ kind: 'buttons', n: 2 });
  expect([...new Uint8Array((buttons as { packet: ArrayBuffer }).packet)]).toEqual([7, 8]);
  expect(readFrame(frameEcho(2, 70_000).buffer)).toEqual({ kind: 'ping', id: 70_000 });
  expect(readFrame(frameEcho(3, 1).buffer)).toEqual({ kind: 'pong', id: 1 });
  for (const wrong of [[], [2], [9, 1, 1], [2, 0, 0, 1]]) expect(readFrame(Uint8Array.from(wrong).buffer)).toBeNull();
});
