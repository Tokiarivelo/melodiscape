import { createChibiViewer } from '../../../../apps/web/src/xr/chibi-viewer';
import { madeUpSong } from './song';

const box = document.createElement('div');
box.style.cssText = 'position:fixed;inset:0';
document.body.append(box);
Object.assign(window, { v: createChibiViewer(box, { calm: new URLSearchParams(location.search).has('calm') }), madeUpSong });
