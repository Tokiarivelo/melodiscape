import { cottage } from '@/engine/forge/cottage';
import { lighthouse } from '@/engine/forge/lighthouse';
import { townhouse } from '@/engine/forge/townhouse';
import type { MachineMechanics } from '@/engine/forge/mechanics';
import { MUSIC_BOX_MECHANICS, musicBox } from '@/engine/forge/music-box';
import type { Build } from '@/templates/generated';
import type { ForgeObjectId } from '../consts/forge.consts';

/** Procedural objects of the build and assemble families, by catalog id. */
const BUILDERS: Partial<Record<ForgeObjectId, () => Build>> = {
  cottage,
  lighthouse,
  townhouse,
  'music-box': musicBox,
};

export function buildObjectOf(id: ForgeObjectId): Build | null {
  return BUILDERS[id]?.() ?? null;
}

/** Drum, cables and other machine extras of a catalog object (phase 8); none for most objects. */
export function mechanicsOf(id: ForgeObjectId): MachineMechanics {
  return id === 'music-box' ? MUSIC_BOX_MECHANICS : {};
}
