/**
 * How far the levels of the models reach (`LOD_REACH` in `shapes/lod-twins.ts`) on the screen of now: their distances are right for a picture where a thing of one metre,
 * one metre away, is `DETAIL_AT` pixels tall. A smaller or softer picture shows less, so the lighter shapes begin nearer, and nobody can see it. `whole`: the same for what
 * changes more than a shape (the levels that leave out whole parts, such as the slats of a shutter): nearer only on a weak device, which needs it to move at all. `card`: the
 * portraits of the trees, never nearer: a flat tree is seen on any screen. (Nearer still was tried, 2026-12-29: a car in pieces at five metres, for a quarter of the triangles.)
 */
export const detail = { value: 1, whole: 1, card: 1 };
const DETAIL_AT = 950;
/** For a picture `pixels` tall (0: a headset, the distances as they are) taken with this lens (`fov` in degrees); by steps, so that a lens that opens slowly does not deal everything out at each picture. */
export function setDetail(pixels: number, fov: number, weak = false): void {
  const tall = pixels > 0 ? pixels / (2 * Math.tan((fov * Math.PI) / 360)) : DETAIL_AT;
  const value = 1.1 ** Math.round(Math.log(Math.min(2, Math.max(0.4, tall / DETAIL_AT))) / Math.log(1.1));
  detail.value = Number.isFinite(value) ? value : 1;
  detail.card = Math.max(1, detail.value);
  detail.whole = weak && pixels > 0 ? Math.min(1, Math.max(0.6, detail.value)) : Math.max(1, detail.value);
}
