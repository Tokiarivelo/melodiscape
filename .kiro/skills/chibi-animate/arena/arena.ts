export { createChibiViewer } from '../../../../apps/web/src/xr/chibi-viewer';
import { gunzipSync } from 'three/examples/jsm/libs/fflate.module.js';

/** A figure as `build.py` packs it, or as it is. In one go: the browser's own stream comes in hundreds of pieces and each waits for a frame while a fight is drawn. */
export const unpack = (file: Uint8Array): Uint8Array => (file[0] === 0x1f && file[1] === 0x8b ? gunzipSync(file) : file);
