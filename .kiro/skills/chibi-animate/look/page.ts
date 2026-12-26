/** The viewer of /chibi alone on a page: standing still for the pictures of `look.cjs`, moving for the films of `film.cjs` (`window.film`). */
import { createChibiViewer } from '../../../../apps/web/src/xr/chibi-viewer';

const page = window as unknown as { film?: number; v: unknown; move: string | null };
page.move = null;
page.v = createChibiViewer(document.getElementById('s')!, { calm: !page.film, onMove: (name) => (page.move = name) });
