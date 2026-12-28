/**
 * What the device is worth for a 3D world, read from what the browser tells of it: graphics chip, cores, memory, finger or mouse, headset, size of the screen. A first guess
 * only, so that the first picture is right: the pace that is measured afterwards (`quality-tier.ts`, `sharpness.ts`) has the last word. Nothing of it leaves the page.
 */
import type { RenderQuality } from './quality-tier';

export type DeviceGrade = 'weak' | 'fair' | 'strong';

export interface DeviceHints {
  /** Unmasked name of the WebGL renderer; empty when the browser hides it. */
  readonly gpu: string;
  readonly cores?: number;
  /** Gigabytes, as the browser rounds them (8 at most). */
  readonly memory?: number;
  /** The main pointer is a finger. */
  readonly touch?: boolean;
  readonly userAgent?: string;
}

export interface Device {
  readonly gpu: string;
  readonly grade: DeviceGrade;
  readonly kind: 'computer' | 'handheld' | 'headset';
  /** The tier of the first picture. */
  readonly start: RenderQuality;
  /** Whether a pace that stays perfect on `low` may bring `high` at the next world. */
  readonly mayRise: boolean;
}

/** Does a WebGL renderer string name a CPU rasterizer? */
export function isSoftwareRendererName(renderer: string): boolean {
  return /swiftshader|llvmpipe|softpipe|software|basic render driver|mesa offscreen/i.test(renderer);
}

const above = (n: number, strong: number, fair: number): DeviceGrade => (n >= strong ? 'strong' : n >= fair ? 'fair' : 'weak');

/** The families of graphics chips, first match first; the number of the model is in the first group. */
const CHIPS: readonly (readonly [RegExp, (model: number) => DeviceGrade])[] = [
  [/adreno[^\dx]*(\d{3})/i, (n) => (n === 810 ? 'fair' : above(n, 730, 640))],
  [/adreno[^\dx]*x\d/i, () => 'fair'], // laptops
  [/immortalis/i, () => 'strong'],
  [/mali-g(\d{3})/i, (n) => above(n, 715, 610)],
  [/mali-g(\d{2})\b/i, (n) => above(n, 100, 68)],
  [/mali/i, () => 'weak'],
  [/xclipse\D*(\d{3})/i, (n) => above(n, 900, 500)],
  [/powervr.*\bD[XT]T/i, () => 'fair'],
  [/powervr/i, () => 'weak'],
  [/apple m\d/i, () => 'strong'],
  [/nvidia.*\brtx\b/i, () => 'strong'],
  [/geforce gtx (\d{3,4})/i, (n) => above(n, 1060, 600)],
  [/geforce (?:gt|mx|\d)/i, () => 'fair'],
  [/radeon.*\brx (\d{3,4})/i, (n) => above(n, 5000, 400)],
  [/radeon|\bvega\b/i, () => 'fair'], // inside the processor
  [/intel.*\barc\b(?!.*graphics\s*\()/i, () => 'strong'],
  [/intel.*(?:iris|uhd)/i, () => 'fair'],
  [/intel.*\bhd graphics/i, () => 'weak'],
  [/intel/i, () => 'fair'],
];

/** Grade of a graphics chip by its name; `null` when the name says nothing (hidden, unknown, "or similar" of Firefox, "Apple GPU" of a telephone). */
export function gpuGrade(gpu: string): DeviceGrade | null {
  if (isSoftwareRendererName(gpu)) return 'weak';
  if (/or similar/i.test(gpu)) return null;
  for (const [name, grade] of CHIPS) {
    const found = name.exec(gpu);
    if (found) return grade(Number(found[1] ?? 0));
  }
  return null;
}

const ORDER: readonly DeviceGrade[] = ['weak', 'fair', 'strong'];
const atMost = (grade: DeviceGrade, most: DeviceGrade): DeviceGrade => (ORDER.indexOf(grade) > ORDER.indexOf(most) ? most : grade);

/** Reads a device (pure). A telephone never starts on `high`, however strong: it would grow hot; a headset stays on `low`, it draws two pictures. */
export function readDevice(hints: DeviceHints): Device {
  const { gpu, cores = 8, memory = 8, touch = false, userAgent = '' } = hints;
  // the emulator of development also calls itself a Quest, on the chip of a computer
  const headset = /OculusBrowser|Quest|Pico/i.test(userAgent) && (gpu === '' || /adreno/i.test(gpu));
  const kind = headset ? 'headset' : touch ? 'handheld' : 'computer';
  const known = gpuGrade(gpu);
  let grade = known ?? (kind === 'computer' ? 'strong' : 'fair');
  if (memory <= 2 || cores <= 2) grade = 'weak';
  else if (memory <= 4 || (known === null && cores <= 4)) grade = atMost(grade, 'fair');
  return {
    gpu,
    grade,
    kind,
    start: kind === 'computer' && grade === 'strong' ? 'high' : 'low',
    mayRise: kind === 'computer' ? grade !== 'weak' : kind === 'handheld' && known === 'strong' && grade === 'strong' && memory >= 8,
  };
}

/** The device of this page. */
export function deviceOf(gpu: string): Device {
  const nav = (typeof navigator === 'undefined' ? {} : navigator) as { hardwareConcurrency?: number; deviceMemory?: number; userAgent?: string };
  return readDevice({
    gpu,
    cores: nav.hardwareConcurrency,
    memory: nav.deviceMemory,
    userAgent: nav.userAgent,
    touch: typeof window !== 'undefined' && typeof window.matchMedia === 'function' && window.matchMedia('(pointer: coarse)').matches,
  });
}

/** Millions of pixels a device of this grade is first given. */
const FIRST_PIXELS = { weak: 0.6, fair: 1.05, strong: 5 } as const;
/** A page of so many million points and less is first drawn at least as fine as the page; a larger screen (4K without scaling) with as many pixels. */
const PLAIN = 2.3;

/** Pixels for each point of the page at the first picture, before the limits of the screen (`sharpness.ts`). */
export function firstRatio(grade: DeviceGrade, points: number): number {
  const millions = Math.max(0.05, points / 1e6);
  return Math.max(Math.min(1, Math.sqrt(PLAIN / millions)), Math.sqrt(FIRST_PIXELS[grade] / millions));
}
