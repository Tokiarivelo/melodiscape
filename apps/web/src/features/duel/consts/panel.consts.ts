import { GLASS_PANEL } from '@/lib/glass';

/** The panel of the choices: beside the fighters on a wide screen, under them on a phone. */
export const MENU_PANEL = `${GLASS_PANEL} absolute inset-x-2 bottom-2 flex max-h-[56%] flex-col text-sm landscape:inset-x-auto landscape:bottom-3 landscape:left-3 landscape:top-16 landscape:max-h-none landscape:w-[min(26rem,46%)] sm:portrait:mx-auto sm:portrait:max-w-xl`;
export const MENU_BODY = 'flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto p-4';
export const SELECT = 'h-11 rounded-[var(--mw-r-sm)] border border-[var(--mw-border-strong)] bg-[var(--mw-surface)] px-3';
