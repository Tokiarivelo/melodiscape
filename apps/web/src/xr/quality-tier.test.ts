import fc from 'fast-check';
import { describe, expect, it, vi } from 'vitest';
import {
  AUTO_DOWNGRADE_FPS,
  initialQuality,
  isSoftwareRendererName,
  MAX_PROBE_MS,
  MIN_PROBE_MS,
  MIN_PROBE_SAMPLES,
  probeVerdict,
  FpsProbe,
  QualityStore,
  parseMeasured,
  RENDER_MEASURED_STORAGE_KEY,
  RENDER_QUALITY_STORAGE_KEY,
  RISE,
  RiseProbe,
} from './quality-tier';
import { readDevice } from './device-grade';

function memoryStorage(initial: Record<string, string> = {}) {
  const data = new Map(Object.entries(initial));
  return { getItem: (k: string) => data.get(k) ?? null, setItem: (k: string, v: string) => void data.set(k, v), removeItem: (k: string) => void data.delete(k), data };
}

const samples = (min: number, max: number) =>
  fc.array(fc.double({ min, max, noNaN: true }), { minLength: MIN_PROBE_SAMPLES, maxLength: 200 });

describe('probeVerdict', () => {
  it('keeps high when every frame is fast', () => {
    fc.assert(
      fc.property(samples(AUTO_DOWNGRADE_FPS, 240), fc.integer({ min: MIN_PROBE_MS, max: 60_000 }), (fps, ms) => {
        expect(probeVerdict(fps, ms)).toBe('keep');
      }),
    );
  });

  it('downgrades when every frame is slow', () => {
    fc.assert(
      fc.property(samples(0, AUTO_DOWNGRADE_FPS - 0.01), fc.integer({ min: MIN_PROBE_MS, max: 60_000 }), (fps, ms) => {
        expect(probeVerdict(fps, ms)).toBe('downgrade');
      }),
    );
  });

  it('measures until the window and the sample count are reached, then gives up on too few frames', () => {
    expect(probeVerdict([60, 60], MIN_PROBE_MS)).toBe('measuring');
    expect(probeVerdict(new Array(MIN_PROBE_SAMPLES).fill(60), MIN_PROBE_MS - 1)).toBe('measuring');
    expect(probeVerdict([60, 60], MAX_PROBE_MS)).toBe('downgrade');
  });
});

describe('initialQuality and QualityStore', () => {
  it('URL override wins over storage, defaults to high', () => {
    expect(initialQuality('low', 'high')).toEqual({ quality: 'low', userChosen: true });
    expect(initialQuality(null, 'low')).toEqual({ quality: 'low', userChosen: true });
    expect(initialQuality(null, null)).toEqual({ quality: 'high', userChosen: false });
    expect(initialQuality(null, null, true)).toEqual({ quality: 'low', userChosen: false }); // a phone
    expect(initialQuality(null, 'high', true)).toEqual({ quality: 'high', userChosen: true });
  });

  it('reads ?quality= and the stored choice, ignores junk', () => {
    expect(new QualityStore(() => ({ search: '?quality=low', storage: null })).quality).toBe('low');
    const storage = memoryStorage({ [RENDER_QUALITY_STORAGE_KEY]: 'low' });
    expect(new QualityStore(() => ({ search: '', storage })).quality).toBe('low');
    expect(new QualityStore(() => ({ search: '?quality=ultra', storage: null })).state).toEqual({ quality: 'high', userChosen: false });
  });

  it('never overrides a user-chosen tier (probe or software renderer)', () => {
    fc.assert(
      fc.property(fc.constantFrom('high' as const, 'low' as const), fc.array(fc.boolean(), { maxLength: 6 }), (tier, events) => {
        const store = new QualityStore(() => ({ search: '', storage: memoryStorage() }));
        store.choose(tier);
        for (const software of events) (software ? store.noteDevice(readDevice({ gpu: 'SwiftShader' })) : store.autoDowngrade());
        expect(store.state).toEqual({ quality: tier, userChosen: true });
      }),
    );
  });

  it('downgrades once and notifies; stores the user choice', () => {
    const storage = memoryStorage();
    const store = new QualityStore(() => ({ search: '', storage }));
    const listener = vi.fn();
    store.subscribe(listener);
    store.noteDevice(readDevice({ gpu: 'NVIDIA GeForce RTX 3060' }));
    expect(store.quality).toBe('high');
    store.autoDowngrade();
    store.autoDowngrade();
    expect(listener).toHaveBeenCalledTimes(1);
    expect(store.quality).toBe('low');
    store.choose('high');
    expect(storage.data.get(RENDER_QUALITY_STORAGE_KEY)).toBe('high');
    expect(listener).toHaveBeenCalledTimes(2);
  });

  it('names software rasterizers', () => {
    expect(isSoftwareRendererName('ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device))')).toBe(true);
    expect(isSoftwareRendererName('llvmpipe (LLVM 15.0.7, 256 bits)')).toBe(true);
    expect(isSoftwareRendererName('Adreno (TM) 650')).toBe(false);
  });
});

describe('what the page learns of a device', () => {
  const laptop = readDevice({ gpu: 'NVIDIA GeForce GTX 960M' });
  const visit = (storage: ReturnType<typeof memoryStorage>, device = laptop) => {
    const store = new QualityStore(() => ({ search: '', storage }));
    store.noteDevice(device);
    return store;
  };

  it('a perfect pace brings high at the next world, not in the middle of this one', () => {
    const storage = memoryStorage();
    const first = visit(storage);
    expect(first).toMatchObject({ quality: 'low', mayRise: true });
    first.riseNextTime();
    expect(first).toMatchObject({ quality: 'low', mayRise: false });
    first.settled(1.4); // must not undo it
    expect(visit(storage).quality).toBe('high');
    first.noteDevice(laptop); // the next world of the same page
    expect(first.quality).toBe('high');
  });

  it('gives high a second chance, then stops trying', () => {
    const storage = memoryStorage();
    for (const again of [true, false]) {
      visit(storage).riseNextTime();
      visit(storage).autoDowngrade();
      expect(visit(storage)).toMatchObject({ quality: 'low', mayRise: again });
    }
  });

  it('remembers the sharpness of each chip, and nothing of another one', () => {
    const storage = memoryStorage();
    visit(storage).settled(1.35);
    expect(visit(storage).lastRatio).toBe(1.35);
    expect(visit(storage, readDevice({ gpu: 'NVIDIA GeForce RTX 3060' }))).toMatchObject({ quality: 'high', lastRatio: null });
  });

  it('the choice of the person comes first, and automatic comes back to the tier of the device', () => {
    const storage = memoryStorage();
    const store = visit(storage);
    store.choose('high');
    expect(visit(storage).state).toEqual({ quality: 'high', userChosen: true });
    expect(store.mayRise).toBe(false);
    store.chooseAuto();
    expect(store.state).toEqual({ quality: 'low', userChosen: false });
    expect(storage.data.has(RENDER_QUALITY_STORAGE_KEY)).toBe(false);
  });

  it('ignores a damaged memory', () => {
    fc.assert(
      fc.property(fc.oneof(fc.string(), fc.json()), (text) => {
        const storage = memoryStorage({ [RENDER_MEASURED_STORAGE_KEY]: text });
        expect(visit(storage).quality).toBe('low');
      }),
    );
    expect(parseMeasured('{"gpu":"x","quality":"high","ratio":99}')).toEqual({ gpu: 'x', quality: 'high', failed: 0 });
  });
});

describe('RiseProbe', () => {
  const run = (dt: (i: number) => number, sharpest = true) => {
    const probe = new RiseProbe();
    let t = 0;
    for (let i = 0; t < RISE.ms * 3; i += 1) if (probe.frame((t += dt(i)), sharpest)) return true;
    return false;
  };

  it('says yes only to a pace that holds at full sharpness', () => {
    expect(run(() => 16.7)).toBe(true);
    expect(run(() => 8.3)).toBe(true);
    expect(run(() => 16.7, false)).toBe(false);
    expect(run((i) => (i % 8 === 0 ? 33 : 16.7))).toBe(false);
    expect(run(() => 33)).toBe(false);
  });
});

describe('FpsProbe', () => {
  const run = (dt: number, frames: number) => {
    const probe = new FpsProbe();
    let verdict = probe.frame(0);
    for (let i = 1; i <= frames && verdict === 'measuring'; i++) verdict = probe.frame(i * dt);
    return verdict;
  };

  it('keeps high at 60 fps and downgrades at 15 fps', () => {
    expect(run(1000 / 60, 1000)).toBe('keep');
    expect(run(1000 / 15, 1000)).toBe('downgrade');
  });

  it('restarts after a gap instead of judging a hidden tab as slow', () => {
    const probe = new FpsProbe();
    for (let i = 0; i < 10; i++) probe.frame(i * 16);
    expect(probe.frame(60_000)).toBe('measuring');
    let verdict = probe.frame(60_016);
    for (let i = 2; verdict === 'measuring' && i < 1000; i++) verdict = probe.frame(60_000 + i * 16);
    expect(verdict).toBe('keep');
  });
});
