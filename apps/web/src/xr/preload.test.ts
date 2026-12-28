import { describe, expect, it } from 'vitest';
import { canPreload, canPreloadModels, modelFiles } from './preload';
import { MODELS } from './shapes/model-catalog';

describe('preload', () => {
  it('lists each GLB file once', () => {
    const files = modelFiles(MODELS);
    expect(files.length).toBeGreaterThan(10);
    expect(new Set(files).size).toBe(files.length);
  });
  it('is off when the user saves data', () => {
    expect(canPreload({ connection: { saveData: true } })).toBe(false);
    expect(canPreload({})).toBe(true);
  });
  it('fetches the whole catalog ahead on a computer only, on a good connection', () => {
    const pc = { userAgent: 'Mozilla/5.0 (X11; Linux x86_64) Chrome/143.0.0.0', hardwareConcurrency: 8, deviceMemory: 8 };
    expect(canPreloadModels(pc)).toBe(true);
    expect(canPreloadModels({ ...pc, connection: { type: 'wifi', effectiveType: '4g' } })).toBe(true);
    expect(canPreloadModels({ ...pc, connection: { saveData: true } })).toBe(false);
    expect(canPreloadModels({ ...pc, connection: { type: 'cellular', effectiveType: '4g' } })).toBe(false);
    expect(canPreloadModels({ ...pc, connection: { effectiveType: '3g' } })).toBe(false);
    expect(canPreloadModels({ ...pc, hardwareConcurrency: 4 })).toBe(false);
    for (const userAgent of [
      'Mozilla/5.0 (Linux; Android 16; Pixel 10) Chrome/143.0.0.0 Mobile Safari/537.36',
      'Mozilla/5.0 (iPhone; CPU iPhone OS 19_0 like Mac OS X) Mobile/15E148 Safari/604.1',
      'Mozilla/5.0 (X11; Linux x86_64; Quest 3) OculusBrowser/40.0',
    ])
      expect(canPreloadModels({ ...pc, userAgent })).toBe(false);
    expect(canPreloadModels({ ...pc, userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Safari/605.1.15', maxTouchPoints: 5 })).toBe(false);
  });
});
