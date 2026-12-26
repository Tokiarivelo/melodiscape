# Skies

`clouds-*.webp`: clouds of our own, computed by `scripts/sky/clouds.cjs` (a march through a volume of noise, `scripts/sky/noise.py`): MIT, like
the rest of the repository. They are data, not photographs: red = light of the sun, green = light of the sky, blue = how much they hide the
sky. `apps/web/src/xr/lighting/air.ts` gives them their colours at each hour. 4096 x 1024, azimuth across, height^0.6 upward, the sun at three quarters of the width.

| File | Sky | Sun |
|---|---|---|
| `clouds-fair-high.webp` | a few fair-weather clouds, thin veil | high |
| `clouds-fair-low.webp` | the same, evening | 7 degrees up |
| `clouds-broken-high.webp` | large clouds and blue between them | high |
| `clouds-broken-low.webp` | the same, evening | 7 degrees up |
| `clouds-heavy.webp` | closed sky, rain and storm | high |
| `clouds-cumulus.webp` | four small clouds over the town (`cumulus.glsl`, 2048 x 512, two rows) | below: behind the viewer's left shoulder; above: behind the cloud |

Again: `python scripts/sky/noise.py OUT/noise.raw && node scripts/sky/clouds.cjs OUT 4096` (about two minutes a sky; 1024 for a try, 4 s).
