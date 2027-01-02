import { apiJson } from '@/lib/api-client';
import { ChibiCastSchema, type ChibiCast } from '@/templates/generated';
import { CAST_API } from '../consts/making.consts';

export type CastMember = ChibiCast['members'][number];

let asked: Promise<readonly CastMember[]> | null = null;

/** `GET /api/chibi/cast`: the characters anyone may play a song with or fight with. Asked once a visit; again after a failure. */
export function loadCast(): Promise<readonly CastMember[]> {
  asked ??= apiJson(CAST_API).then((body) => ChibiCastSchema.parse(body).members).catch((error: unknown) => {
    asked = null;
    throw error;
  });
  return asked;
}
