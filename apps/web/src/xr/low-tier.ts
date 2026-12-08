/**
 * Headset-tier render trims that apply to whole views (16-pico-port task 2.2). three.js draws a transparent double-sided
 * material in two passes (back faces, then front faces) to sort them; at the `low` tier those thin ribbons, rings and
 * glows are drawn in one pass instead: one draw call each, the sorting difference does not show at that resolution.
 */
import type { Material, Object3D } from 'three';
import { DoubleSide } from 'three';

/** Draws every transparent double-sided material under `root` in one pass; returns how many it changed. */
export function singlePassTransparent(root: Object3D): number {
  let changed = 0;
  root.traverse((o) => {
    const m = (o as Object3D & { material?: Material | Material[] }).material;
    if (!m) return;
    for (const mat of Array.isArray(m) ? m : [m]) {
      if (mat.transparent && mat.side === DoubleSide && !mat.forceSinglePass) {
        mat.forceSinglePass = true;
        changed += 1;
      }
    }
  });
  return changed;
}
