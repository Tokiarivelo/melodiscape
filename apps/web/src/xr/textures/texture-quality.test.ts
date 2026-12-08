import { Texture } from 'three';
import { describe, expect, it } from 'vitest';
import { QualityStore } from '../quality-tier';
import { ANISOTROPY, anisotropyFor, TextureQuality } from './texture-quality';

const store = (search = ''): QualityStore => new QualityStore(() => ({ search, storage: null }));

describe('texture quality', () => {
  it('uses anisotropy 4 on high and 1 on low', () => {
    expect(anisotropyFor('high')).toBe(4);
    expect(anisotropyFor('low')).toBe(1);
    expect(ANISOTROPY.low).toBeLessThan(ANISOTROPY.high);
  });

  it('sets the current tier on a tracked texture', () => {
    const q = new TextureQuality(store('?quality=low'));
    const texture = q.track(new Texture());
    expect(texture.anisotropy).toBe(1);
  });

  it('follows a tier change, and uploads again only textures that have an image', () => {
    const s = store();
    const q = new TextureQuality(s);
    const loaded = new Texture({ width: 4, height: 4 });
    const pending = new Texture();
    q.track(loaded);
    q.track(pending);
    const loadedVersion = loaded.version;
    const pendingVersion = pending.version;
    expect(loaded.anisotropy).toBe(4);

    s.autoDowngrade();
    expect(loaded.anisotropy).toBe(1);
    expect(pending.anisotropy).toBe(1);
    expect(loaded.version).toBe(loadedVersion + 1);
    expect(pending.version).toBe(pendingVersion);

    s.choose('high');
    expect(loaded.anisotropy).toBe(4);
  });

  it('stops following an untracked texture', () => {
    const s = store();
    const q = new TextureQuality(s);
    const texture = q.track(new Texture());
    q.untrack(texture);
    expect(q.size).toBe(0);
    s.autoDowngrade();
    expect(texture.anisotropy).toBe(4);
  });
});
