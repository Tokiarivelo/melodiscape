import type { DressRequest } from '@/xr/chibi-viewer';
import type { Generation, GenerationVersion } from '../api/chibi-gallery.api';
import { SPARE_HAIR, WEAR_NONE, WEAR_OWN } from '../consts/chibi-gallery.consts';

export type WearSlot = NonNullable<GenerationVersion['wearItems']>[number]['slot'];
export const WEAR_SLOT_ORDER: readonly WearSlot[] = ['hat', 'hair', 'top', 'cape', 'gloves', 'bottom', 'shoes', 'prop_r', 'prop_l'];
/** Slots a figure can go without. */
export const BARE_SLOTS: readonly WearSlot[] = ['hat', 'hair', 'cape', 'gloves', 'prop_r', 'prop_l'];

/** What goes in a slot: a figure's id, `none` or `own`, and the main colour (`#rrggbb`) or null. */
export interface WearPick {
  from: string;
  colour: string | null;
}
export type OutfitPicks = Partial<Record<WearSlot, WearPick>>;

/** One piece on offer. */
export interface WearOption {
  id: string;
  figure: string;
  title: string;
  titleFr: string;
  url: string;
}
export type Wardrobe = Record<WearSlot, WearOption[]>;

/** Every piece of every figure, by slot. A prop goes in either hand. Pure. */
export function wardrobeOf(generations: readonly Generation[]): Wardrobe {
  const found = Object.fromEntries(WEAR_SLOT_ORDER.map((slot) => [slot, []])) as unknown as Wardrobe;
  for (const g of generations) {
    for (const v of g.versions) {
      if (!v.wearUrl) continue;
      for (const item of v.wearItems ?? []) {
        const option: WearOption = { id: g.id, figure: g.title, title: item.title, titleFr: item.titleFr, url: v.wearUrl };
        const slots: WearSlot[] = item.slot === 'prop_r' || item.slot === 'prop_l' ? ['prop_r', 'prop_l'] : [item.slot];
        for (const slot of slots) if (!found[slot].some((o) => o.id === g.id)) found[slot].push(option);
      }
    }
  }
  return found;
}

/** Only what exists: unknown figures and slots are dropped, and a slot left as the figure's own. Pure. */
export function checkedPicks(picks: OutfitPicks, wardrobe: Wardrobe): OutfitPicks {
  const kept: OutfitPicks = {};
  for (const slot of WEAR_SLOT_ORDER) {
    const pick = picks[slot];
    if (!pick || (pick.from === WEAR_OWN && !pick.colour)) continue;
    if (pick.from === WEAR_NONE ? BARE_SLOTS.includes(slot) : pick.from === WEAR_OWN || wardrobe[slot].some((o) => o.id === pick.from)) kept[slot] = pick;
  }
  return kept;
}

/** What the viewer is asked for; null when the figure keeps its own clothes. Pure. */
export function dressRequest(own: string | null, picks: OutfitPicks, wardrobe: Wardrobe): DressRequest | null {
  const kept = checkedPicks(picks, wardrobe);
  if (!own || Object.keys(kept).length === 0) return null;
  const slots: DressRequest['slots'] = {};
  for (const slot of WEAR_SLOT_ORDER) {
    const pick = kept[slot];
    if (!pick) continue;
    slots[slot] = { from: wardrobe[slot].find((o) => o.id === pick.from)?.url ?? pick.from, colour: pick.colour };
  }
  const hair = wardrobe.hair.find((o) => o.id === SPARE_HAIR) ?? wardrobe.hair[0];
  return { own, slots, hair: hair?.url ?? null };
}

/** Everything another figure wears; a slot it leaves empty is emptied where that is possible, hair stays. Pure. */
export function wholeOutfit(id: string, wardrobe: Wardrobe): OutfitPicks {
  const picks: OutfitPicks = {};
  for (const slot of WEAR_SLOT_ORDER) {
    if (slot === 'hair' || slot === 'prop_l') continue;
    if (wardrobe[slot].some((o) => o.id === id)) picks[slot] = { from: id, colour: null };
    else if (BARE_SLOTS.includes(slot)) picks[slot] = { from: WEAR_NONE, colour: null };
  }
  picks.prop_l = { from: WEAR_NONE, colour: null };
  return picks;
}

/** A surprise: one piece at random in every slot, one hand full. `random`: 0 to 1. Pure for a given `random`. */
export function randomOutfit(wardrobe: Wardrobe, random: () => number): OutfitPicks {
  const picks: OutfitPicks = {};
  for (const slot of WEAR_SLOT_ORDER) {
    const options = wardrobe[slot];
    if (options.length === 0 || slot === 'hair') continue;
    const chance = slot === 'cape' || slot === 'prop_l' ? 0.7 : 0;
    const one = options[Math.min(options.length - 1, Math.floor(random() * options.length))]!;
    picks[slot] = { from: random() < chance ? WEAR_NONE : one.id, colour: null };
  }
  return picks;
}

const COLOUR = /^[0-9a-f]{6}$/i;

/** `hat.gen11-feo.ff0000~top.none`; an unreadable part is dropped. Pure. */
export function readPicks(text: string | null): OutfitPicks {
  const picks: OutfitPicks = {};
  for (const part of (text ?? '').split('~')) {
    const [slot, from, colour] = part.split('.');
    if (!from || !WEAR_SLOT_ORDER.includes(slot as WearSlot)) continue;
    picks[slot as WearSlot] = { from, colour: colour && COLOUR.test(colour) ? `#${colour.toLowerCase()}` : null };
  }
  return picks;
}

/** The address form of an outfit; null for the figure's own clothes. Pure. */
export function writePicks(picks: OutfitPicks): string | null {
  const parts = WEAR_SLOT_ORDER.flatMap((slot) => {
    const pick = picks[slot];
    return pick && (pick.from !== WEAR_OWN || pick.colour) ? [`${slot}.${pick.from}${pick.colour ? `.${pick.colour.slice(1)}` : ''}`] : [];
  });
  return parts.length > 0 ? parts.join('~') : null;
}
