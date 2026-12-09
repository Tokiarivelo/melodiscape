import { cottage } from '@/engine/forge/cottage';
import type { Build } from '@/templates/generated';
import type { ForgeObjectId } from '../consts/forge.consts';

/** Procedural objects of the build and assemble families, by catalog id. */
const BUILDERS: Partial<Record<ForgeObjectId, () => Build>> = {
  cottage,
};

export function buildObjectOf(id: ForgeObjectId): Build | null {
  return BUILDERS[id]?.() ?? null;
}
