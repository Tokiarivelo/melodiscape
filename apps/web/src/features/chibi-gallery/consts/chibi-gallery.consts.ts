import type { ChibiSide } from '@/xr/chibi-viewer';

export const CHIBI_ROUTE = '/chibi';
export const CHIBI_API = '/api/admin/chibi';
/** Fixed views of the 3D stage, in button order. */
export const CHIBI_SIDES: readonly ChibiSide[] = ['front', 'three-quarter', 'side', 'back'];
/** Query parameters of `/chibi` that hold the selection: `?gen=gen4-doom-ai&version=final&view=back&rival=gen3-thor`. */
export const CHIBI_PARAMS = { generation: 'gen', version: 'version', side: 'view', rival: 'rival', wear: 'wear' } as const;
/** The version id of a figure that moves: the one that can stand on the stage as an opponent. */
export const ANIMATED_VERSION = 'anim';
/** `?rival=none`: nobody opposite. */
export const NO_RIVAL = 'none';
/** A slot of the wardrobe left as it is, or left empty. */
export const WEAR_OWN = 'own';
export const WEAR_NONE = 'none';
/** The generation whose hair goes on a skull modelled for its own helmet only. */
export const SPARE_HAIR = 'gen12-voninafo';
/** What the colour picker opens on before a colour is chosen (a value for the input, not a style). */
export const DEFAULT_CLOTH = '#808080';
/** Where the cinema mode is on without being asked: a large screen with a mouse, so most likely a graphics card. */
export const CINEMA_BY_DEFAULT = '(min-width: 1024px) and (pointer: fine)';
