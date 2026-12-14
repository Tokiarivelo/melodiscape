import type { ChibiSide } from '@/xr/chibi-viewer';

export const CHIBI_ROUTE = '/chibi';
export const CHIBI_API = '/api/admin/chibi';
/** Fixed views of the 3D stage, in button order. */
export const CHIBI_SIDES: readonly ChibiSide[] = ['front', 'three-quarter', 'side', 'back'];
