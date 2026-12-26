import { createMachineViewer } from '../../../../apps/web/src/xr/machine-viewer';
import { createChibiViewer } from '../../../../apps/web/src/xr/chibi-viewer';
import { madeUpSong } from './song';

const box = document.createElement('div');
box.style.cssText = 'position:fixed;inset:0';
document.body.append(box);
const asked = new URLSearchParams(location.search);
const calm = asked.has('calm');
Object.assign(window, { v: asked.has('object') ? createMachineViewer(box, { calm }) : createChibiViewer(box, { calm }), madeUpSong });
