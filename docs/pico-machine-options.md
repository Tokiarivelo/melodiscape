# PICO toolchain: machine options without a Mac or Windows PC

**Date:** 2026-12-07 · **Status:** Decided (option 1), applied at the end of the render work · Gate G5 of
`docs/pico-migration-plan.md`.

The PICO toolchain (`primer-cli env setup`, the PICO emulator) only supports macOS and Windows, and the emulator needs
hardware virtualization. Building the APK (Gradle, Kotlin, Android SDK) runs on Linux; only the environment setup and the
emulator need another OS. The Mac at hand has 10 GB free, not enough.

## Options compared

| # | Option | Cost | Emulator | Verdict |
|---|---|---|---|---|
| 1 | **Windows on an external USB SSD** booted on the Linux laptop (Rufus, "Windows To Go") | ~€25–35 once (USB 3 SSD, 128 GB; 64 GB minimum); Windows runs unactivated (watermark only) | Yes: the laptop's Intel CPU has VT-x; the Linux disk is untouched | **Chosen**: cheapest, reusable, real hardware |
| 2 | Azure Spot Windows VM, D4s v5 family | ~$0.04/h Linux spot; Windows about double (~$0.10/h spot); billed per hour | Probably (nested virtualization supported on Dsv5, to confirm); no GPU, so WebGL is software-rendered and very slow; spot VMs can be evicted | Fallback for an install-and-launch check, useless for fps |
| 3 | Scaleway Mac mini M4 (bare metal, Apple silicon) | ~€0.22/h, 24 h minimum (Apple licence), ~€5 a session | Yes, full macOS with admin rights | Good fallback if Windows fails |
| 4 | Shadow PC (cloud Windows with a GPU) | ~$30–38/month | Not confirmed (no evidence that Hyper-V / nested virtualization works) | Not recommended |
| 5 | Hetzner dedicated server | from ~€50/month + monthly Windows licence | Yes (bare metal) | Too expensive for the need |
| — | MacinCloud pay-as-you-go | ~$1/h | No admin rights: the toolchain cannot be installed | Excluded |

Prices are as reported by public pricing pages and trackers on 2026-12-07; check the provider before paying.

## Notes

- No emulator measures headset performance: real fps is only verified on a physical PICO headset. The emulator proves
  that the APK installs, starts and behaves (gate G6 functional part).
- Order: build the APK on Linux → boot the Windows SSD for `pico-cli` setup and emulator sessions → option 3 only if the
  emulator does not run on the laptop's hardware.

## Sources

- Azure D4s v5 prices: https://instances.vantage.sh/azure/vm/d4s-v5, https://calculator.holori.com/azure/vm/standard-d4ds-v5
- Scaleway Apple silicon: https://scaleway.com/en/pricing/apple-silicon, https://www.scaleway.com/en/docs/apple-silicon/quickstart/
- Shadow PC 2026 tiers: https://tech-insider.org/how-to-set-up-shadow-pc-cloud-gaming-2026/
- Hetzner: https://www.hetzner.com, https://hetzner.com/add-on-product/show/windows-server-2022-standard-edition
- MacinCloud pay-as-you-go: https://macincloud.freshdesk.com/support/solutions/articles/8000044698-what-is-macincloud-s-pay-as-you-go-server-plan-
