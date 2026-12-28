/**
 * Render quality tier (15-render-quality requirement 2, ADR 012). `high`: every model whole, soft shadows and finishing passes; `low`: the light path. The tier is chosen in
 * this order: `?quality=` (not stored), the choice of the person, what was measured on this device the last time, then what the device is (`device-grade.ts`). A probe takes
 * `high` down once when the pictures are too slow; a perfect pace on `low` brings `high` at the next world, never in the middle of a song. View state, never part of the world.
 */
import { isSoftwareRendererName, type Device } from './device-grade';

export { isSoftwareRendererName };
export type RenderQuality = 'high' | 'low';

/** `localStorage` key of the user's choice. */
export const RENDER_QUALITY_STORAGE_KEY = 'music-world.renderQuality';
/** `localStorage` key of what was measured on this device (`Measured`). */
export const RENDER_MEASURED_STORAGE_KEY = 'music-world.renderMeasured';
/** Median fps under this during the probe downgrades `high` to `low`. */
export const AUTO_DOWNGRADE_FPS = 28;
/** Fewest frames the probe needs before judging. */
export const MIN_PROBE_SAMPLES = 20;
/** The probe measures at least this long (first frames compile shaders and upload geometry). */
export const MIN_PROBE_MS = 3000;
/** The probe gives up after this long: too few frames by then means too slow for `high`. */
export const MAX_PROBE_MS = 8000;

export type ProbeVerdict = 'measuring' | 'keep' | 'downgrade';

export interface QualityState {
  readonly quality: RenderQuality;
  /** True when the URL or the user picked the tier: the probe and the renderer check never override it. */
  readonly userChosen: boolean;
}

/** Tier named by a string, or null. */
export function parseQuality(value: string | null | undefined): RenderQuality | null {
  return value === 'high' || value === 'low' ? value : null;
}

/** Tier before the device is known: the URL, the stored choice, else `low` for a finger and `high` for a mouse (pure). */
export function initialQuality(urlOverride: RenderQuality | null, stored: RenderQuality | null, touch = false): QualityState {
  const chosen = urlOverride ?? stored;
  return { quality: chosen ?? (touch ? 'low' : 'high'), userChosen: chosen !== null };
}

/** Median fps of the samples is under the threshold, with enough samples to judge. */
export function shouldAutoDowngrade(fpsSamples: readonly number[], threshold = AUTO_DOWNGRADE_FPS): boolean {
  if (fpsSamples.length < MIN_PROBE_SAMPLES) return false;
  const sorted = [...fpsSamples].sort((a, b) => a - b);
  return (sorted[Math.floor(sorted.length / 2)] ?? 0) < threshold;
}

/** What the fps probe does now (pure): keep measuring, keep `high`, or downgrade. */
export function probeVerdict(fpsSamples: readonly number[], elapsedMs: number, minWindowMs = MIN_PROBE_MS): ProbeVerdict {
  const enough = fpsSamples.length >= MIN_PROBE_SAMPLES;
  if (elapsedMs >= MAX_PROBE_MS && !enough) return 'downgrade';
  if (elapsedMs < minWindowMs || !enough) return 'measuring';
  return shouldAutoDowngrade(fpsSamples) ? 'downgrade' : 'keep';
}

/** What the last visits learnt of a graphics chip. */
export interface Measured {
  readonly gpu: string;
  readonly quality: RenderQuality;
  /** How many times `high` was too slow here: after `HIGH_TRIES` it is not tried again. */
  readonly failed?: number;
  /** Pixels for each point of the page it settled on, with `quality`. */
  readonly ratio?: number;
}

/** A bad moment (models arriving, a busy machine) may be taken for a slow device once, not twice. */
export const HIGH_TRIES = 2;

/** A stored measure, or `null` for anything else. */
export function parseMeasured(text: string | null | undefined): Measured | null {
  try {
    const v = JSON.parse(text ?? 'null') as Partial<Measured> | null;
    const quality = parseQuality(v?.quality);
    if (!v || typeof v.gpu !== 'string' || !quality) return null;
    return { gpu: v.gpu, quality, failed: typeof v.failed === 'number' ? v.failed : 0, ...(typeof v.ratio === 'number' && v.ratio > 0 && v.ratio <= 4 ? { ratio: v.ratio } : {}) };
  } catch {
    return null;
  }
}

type Listener = (state: QualityState) => void;

interface QualityEnv {
  readonly search: string;
  readonly storage: Pick<Storage, 'getItem' | 'setItem' | 'removeItem'> | null;
  /** The main pointer is a finger. */
  readonly touch?: boolean;
}

function browserEnv(): QualityEnv {
  if (typeof window === 'undefined') return { search: '', storage: null };
  let storage: Storage | null = null;
  try {
    storage = window.localStorage;
  } catch {
    // Blocked storage (private mode, sandboxed frame): the choice lasts for the page only.
  }
  return { search: window.location.search, storage, touch: typeof window.matchMedia === 'function' && window.matchMedia('(pointer: coarse)').matches };
}

export class QualityStore {
  private current: QualityState | null = null;
  private device: Device | null = null;
  private measured: Measured | null = null;
  private readonly listeners = new Set<Listener>();

  constructor(private readonly env: () => QualityEnv = browserEnv) {}

  get state(): QualityState {
    if (!this.current) {
      const { search, storage, touch } = this.env();
      let stored: RenderQuality | null = null;
      try {
        stored = parseQuality(storage?.getItem(RENDER_QUALITY_STORAGE_KEY));
      } catch {
        stored = null;
      }
      this.current = initialQuality(parseQuality(new URLSearchParams(search).get('quality')), stored, touch);
    }
    return this.current;
  }

  get quality(): RenderQuality {
    return this.state.quality;
  }

  /** The user picks a tier: stored, and never overridden by the probe. */
  choose(quality: RenderQuality): void {
    try {
      this.env().storage?.setItem(RENDER_QUALITY_STORAGE_KEY, quality);
    } catch {
      // Blocked storage: keep the choice for this page.
    }
    this.update({ quality, userChosen: true });
  }

  /** Back to the tier the page picks for this device. */
  chooseAuto(): void {
    try {
      this.env().storage?.removeItem(RENDER_QUALITY_STORAGE_KEY);
    } catch {
      // Blocked storage: automatic for this page.
    }
    this.update({ quality: this.automatic() ?? initialQuality(null, null, this.env().touch).quality, userChosen: false });
  }

  /** A world is about to be built on this device: the tier it gets, unless the person chose. */
  noteDevice(device: Device): void {
    this.device = device;
    try {
      this.measured = parseMeasured(this.env().storage?.getItem(RENDER_MEASURED_STORAGE_KEY)) ?? this.measured;
    } catch {
      // Blocked storage: what this page has measured.
    }
    if (this.measured?.gpu !== device.gpu) this.measured = null;
    if (!this.state.userChosen) this.update({ quality: this.automatic()!, userChosen: false });
  }

  /** Whether a world was opened, so that the device has been read. */
  get known(): boolean {
    return this.device !== null;
  }

  private automatic(): RenderQuality | null {
    return this.measured?.quality ?? this.device?.start ?? null;
  }

  /** The probe found the device too slow for `high`: `low`, unless the person chose. */
  autoDowngrade(): void {
    const s = this.state;
    if (s.userChosen || s.quality === 'low') return;
    this.remember({ quality: 'low', failed: (this.measured?.failed ?? 0) + 1 });
    this.update({ quality: 'low', userChosen: false });
  }

  /** Whether a perfect pace may bring `high` at the next world. */
  get mayRise(): boolean {
    const s = this.state;
    return !s.userChosen && s.quality === 'low' && this.device?.mayRise === true && (this.measured?.failed ?? 0) < HIGH_TRIES && this.measured?.quality !== 'high';
  }

  /** The pace on `low` was perfect for long: `high` from the next world on. This one is left as it is, a change would hold up the pictures in the middle of the song. */
  riseNextTime(): void {
    if (this.mayRise) this.remember({ quality: 'high', failed: this.measured?.failed });
  }

  /** The sharpness the device settled on with the tier of now. */
  settled(ratio: number): void {
    if (this.measured && this.measured.quality !== this.quality) return; // the next world has another tier
    this.remember({ quality: this.quality, failed: this.measured?.failed, ratio });
  }

  /** The sharpness of the last visit with the tier of now, if any. */
  get lastRatio(): number | null {
    return this.measured?.quality === this.quality ? (this.measured.ratio ?? null) : null;
  }

  private remember(what: Omit<Measured, 'gpu'>): void {
    if (!this.device) return;
    this.measured = { gpu: this.device.gpu, ...what };
    try {
      this.env().storage?.setItem(RENDER_MEASURED_STORAGE_KEY, JSON.stringify(this.measured));
    } catch {
      // Blocked storage: known for this page only.
    }
  }

  subscribe(listener: Listener): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  private update(next: QualityState): void {
    const prev = this.state;
    this.current = next;
    if (prev.quality === next.quality && prev.userChosen === next.userChosen) return;
    for (const listener of this.listeners) listener(next);
  }
}

export const qualityStore = new QualityStore();

/** Frames further apart than this (hidden tab, debugger, long load) are not samples: the probe restarts. */
export const PROBE_GAP_MS = 1000;

/**
 * One-time fps probe: feed it the time of each drawn frame; it answers `measuring` until it can judge. Elapsed time is
 * the sum of the frame gaps it kept, so a hidden tab never counts as a slow device.
 */
export class FpsProbe {
  private last: number | null = null;
  private elapsed = 0;
  private samples: number[] = [];

  frame(nowMs: number): ProbeVerdict {
    const prev = this.last;
    this.last = nowMs;
    if (prev === null) return 'measuring';
    const dt = nowMs - prev;
    if (!(dt > 0) || dt > PROBE_GAP_MS) {
      this.elapsed = 0;
      this.samples = [];
      return 'measuring';
    }
    this.elapsed += dt;
    this.samples.push(1000 / dt);
    return probeVerdict(this.samples, this.elapsed);
  }
}

/** Milliseconds of pictures at full sharpness, and the share of them that must be on time, before `high` is worth a try. */
export const RISE = { ms: 20_000, late: 0.05, onTimeMs: 20 } as const;

/** Watches the pace on `low`: true once, when the device had time to spare for `RISE.ms`. */
export class RiseProbe {
  private last: number | null = null;
  private elapsed = 0;
  private pictures = 0;
  private late = 0;
  private done = false;

  /** `sharpest`: drawn as finely as the screen allows; anything less means there is nothing to spare. */
  frame(nowMs: number, sharpest: boolean): boolean {
    const dt = this.last === null ? 0 : nowMs - this.last;
    this.last = nowMs;
    if (this.done || dt <= 0) return false;
    if (!sharpest || dt > PROBE_GAP_MS) {
      this.elapsed = this.pictures = this.late = 0;
      return false;
    }
    this.elapsed += dt;
    this.pictures += 1;
    if (dt > RISE.onTimeMs) this.late += 1;
    if (this.elapsed < RISE.ms) return false;
    this.done = this.late <= this.pictures * RISE.late;
    this.elapsed = this.pictures = this.late = 0;
    return this.done;
  }
}
