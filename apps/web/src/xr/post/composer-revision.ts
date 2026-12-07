/**
 * three.js revision `composer.ts` was checked with (render-diagnosis low vs high, 2026-12-07). The composer relies on a
 * three internal: targets flagged `isXRRenderTarget` get the per-material tone mapping and sRGB output of the screen.
 * A test fails when three changes: recheck the render, then bump this value.
 */
export const COMPOSER_CHECKED_THREE_REVISION = '185';
