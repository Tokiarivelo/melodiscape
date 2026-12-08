'use client';

import { useEffect } from 'react';
import { useEmbedMode } from '../hooks/use-embed-mode';

/**
 * Mirrors the embed mode on `<html data-embed>`, which `globals.css` uses: inside the PICO window the page background
 * is transparent (the window's own material shows where the world is not drawn) and the top bar drops what the window
 * caption already shows (the app name, the bar's frame line). Nothing changes outside a native shell.
 */
export function EmbedRoot() {
  const mode = useEmbedMode();
  useEffect(() => {
    if (mode) document.documentElement.dataset.embed = mode;
    else delete document.documentElement.dataset.embed;
  }, [mode]);
  return null;
}
