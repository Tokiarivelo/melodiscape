# 012. The device is read first, then measured, and remembered
**Date:** 2026-12-28 · **Status:** Accepted · Completes [006](006-render-quality-tiers.md) and [011](011-phones-start-light.md)
## Context
Both tiers existed, but the first choice knew only "finger or mouse": an old laptop loaded the full models before the probe took it down, a strong phone never went up by itself, a 4K screen was given the
pixels of a small one, and each visit started from nothing. The owner asked for the hardware, the resolution "and everything" to be detected so that each device gets the right picture at the right pace.
ADR 006 refused a hardware guess because it was the last word. Here it is only the first one.
## Decision
1. **Read** (`xr/device-grade.ts`, pure): name of the graphics chip, cores, memory, finger or mouse, headset, size of the page and of the screen give a grade (`weak`, `fair`, `strong`). Only a strong
   computer starts on `high`. A chip whose name says nothing (Firefox, iPhone) counts as `strong` on a computer, as before, and `fair` on a phone.
2. **First sharpness** by grade and by the millions of points of the page. The least is the page itself, except on very large screens, where a picture of 1.3 million pixels is the least.
3. **Measure**: the probe of ADR 006 takes `high` down. On `low`, 20 s at full sharpness with 95 % of the pictures on time bring `high` **at the next world**, never in the middle of a song. Weak computers,
   headsets, phones without a chip known as strong or with less than 8 GB never go up by themselves.
4. **Remember** (`localStorage` `music-world.renderMeasured`): chip, tier, sharpness. `high` that fails twice is not tried again. Another chip starts from nothing.
5. The person decides last: Auto / Light / High in the account menu. `?quality=` still forces a page.
## Consequences
Nothing of the device leaves the page: the smoothness report is only copied when the person asks. The list of chips ages: an unknown name falls back to the measure, so it need not be complete.
An iPhone stays on `low`, very sharp, unless its owner picks High: its browser gives neither its chip nor its memory. The grades come from the public ranks of the chips, not from devices we tried.
