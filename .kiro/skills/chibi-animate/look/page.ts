/** The viewer of /chibi alone on a page, standing still, for the pictures of `look.cjs`. */
import { createChibiViewer } from '../../../../apps/web/src/xr/chibi-viewer';

Object.assign(window, { v: createChibiViewer(document.getElementById('s')!, { calm: true }) });
