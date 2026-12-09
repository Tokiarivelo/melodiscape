'use client';

import { useCallback, useEffect, useRef } from 'react';
import { DOCK_HEIGHT_VAR } from '../consts/dock.consts';

/**
 * Ref callback for the transport dock: publishes its height as `--mw-dock-h` on `<html>` so floating overlays
 * (side panel, tour, hints) stay above it on any screen size. The variable is removed on unmount.
 */
export function useDockHeightVar(): (el: HTMLElement | null) => void {
  const observer = useRef<ResizeObserver | null>(null);
  useEffect(
    () => () => {
      observer.current?.disconnect();
      document.documentElement.style.removeProperty(DOCK_HEIGHT_VAR);
    },
    [],
  );
  return useCallback((el: HTMLElement | null) => {
    observer.current?.disconnect();
    if (!el) return;
    const publish = (): void => document.documentElement.style.setProperty(DOCK_HEIGHT_VAR, `${el.offsetHeight}px`);
    publish();
    if (typeof ResizeObserver !== 'function') return; // jsdom and very old browsers: the first height stays
    observer.current = new ResizeObserver(publish);
    observer.current.observe(el);
  }, []);
}
