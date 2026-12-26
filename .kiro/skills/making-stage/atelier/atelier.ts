/** What the page of the atelier needs from the web app: both viewers, the length of a making, the tune, the ear for a song of one's own. */
import { gunzipSync } from 'three/examples/jsm/libs/fflate.module.js';
import { CHIBI_LENGTH, madeAt, OBJECT_LENGTH, type MakingAnalysis } from '../../../../apps/web/src/engine/making/plan';

export { createChibiViewer } from '../../../../apps/web/src/xr/chibi-viewer';
export { createMachineViewer } from '../../../../apps/web/src/xr/machine-viewer';
export { tune } from './tune';
export { listen } from './listen';

export const unpack = (file: Uint8Array): Uint8Array => (file[0] === 0x1f && file[1] === 0x8b ? gunzipSync(file) : file);
export const doneAt = (song: MakingAnalysis, chibi: boolean): number => madeAt(song, chibi ? CHIBI_LENGTH : OBJECT_LENGTH);
