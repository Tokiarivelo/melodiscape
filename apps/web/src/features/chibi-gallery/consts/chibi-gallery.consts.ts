import type { ChibiSide } from '@/xr/chibi-viewer';

export const CHIBI_ROUTE = '/chibi';
export const CHIBI_API = '/api/admin/chibi';
/** Fixed views of the 3D stage, in button order. */
export const CHIBI_SIDES: readonly ChibiSide[] = ['front', 'three-quarter', 'side', 'back'];
/** Query parameters of `/chibi` that hold the selection: `?gen=gen4-doom-ai&version=final&view=back&rival=gen3-thor`. */
export const CHIBI_PARAMS = { generation: 'gen', version: 'version', side: 'view', rival: 'rival' } as const;
/** The version id of a figure that moves: the one that can stand on the stage as an opponent. */
export const ANIMATED_VERSION = 'anim';
/** `?rival=none`: nobody opposite. */
export const NO_RIVAL = 'none';
