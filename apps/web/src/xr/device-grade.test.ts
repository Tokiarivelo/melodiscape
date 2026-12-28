import fc from 'fast-check';
import { describe, expect, it } from 'vitest';
import { firstRatio, gpuGrade, readDevice, type DeviceGrade } from './device-grade';

const QUEST = 'Mozilla/5.0 (X11; Linux x86_64; Quest 3) AppleWebKit/537.36 OculusBrowser/35.0 Chrome/126 VR Safari/537.36';

describe('what a graphics chip is worth', () => {
  it.each<[string, DeviceGrade | null]>([
    ['Adreno (TM) 830', 'strong'],
    ['ANGLE (Qualcomm, Adreno (TM) 740, OpenGL ES 3.2)', 'strong'],
    ['Adreno (TM) 660', 'fair'],
    ['Adreno (TM) 710', 'fair'],
    ['Adreno (TM) 610', 'weak'],
    ['Adreno (TM) 506', 'weak'],
    ['Mali-G720-Immortalis MC12', 'strong'],
    ['Mali-G715', 'strong'],
    ['Mali-G610 MC6', 'fair'],
    ['Mali-G78', 'fair'],
    ['Mali-G57 MC2', 'weak'],
    ['Mali-T830', 'weak'],
    ['Samsung Xclipse 940', 'strong'],
    ['PowerVR Rogue GE8320', 'weak'],
    ['ANGLE (Apple, ANGLE Metal Renderer: Apple M2, Unspecified Version)', 'strong'],
    ['ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0, D3D11)', 'strong'],
    ['ANGLE (NVIDIA, NVIDIA GeForce GTX 1660 Ti Direct3D11, D3D11)', 'strong'],
    ['ANGLE (NVIDIA Corporation, NVIDIA GeForce GTX 960M/PCIe/SSE2, OpenGL 4.5.0)', 'fair'],
    ['ANGLE (AMD, AMD Radeon RX 6700 XT Direct3D11, D3D11)', 'strong'],
    ['ANGLE (AMD, AMD Radeon(TM) Graphics Direct3D11, D3D11)', 'fair'],
    ['ANGLE (Intel, Intel(R) Arc(TM) A750 Graphics Direct3D11, D3D11)', 'strong'],
    ['ANGLE (Intel, Intel(R) UHD Graphics 620 Direct3D11, D3D11)', 'fair'],
    ['ANGLE (Intel, Intel(R) HD Graphics 4000 Direct3D11, D3D11)', 'weak'],
    ['ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero)), SwiftShader driver)', 'weak'],
    ['NVIDIA GeForce GTX 980, or similar', null], // Firefox hides the true one
    ['Apple GPU', null],
    ['', null],
  ])('%s: %s', (name, grade) => expect(gpuGrade(name)).toBe(grade));
});

describe('the first tier of a device', () => {
  it('a strong computer starts on high, one that is not starts light and may rise', () => {
    expect(readDevice({ gpu: 'NVIDIA GeForce RTX 3060', cores: 12, memory: 8 })).toMatchObject({ kind: 'computer', start: 'high' });
    expect(readDevice({ gpu: 'NVIDIA GeForce GTX 960M', cores: 8, memory: 8 })).toMatchObject({ grade: 'fair', start: 'low', mayRise: true });
    expect(readDevice({ gpu: 'llvmpipe', cores: 16, memory: 8 })).toMatchObject({ grade: 'weak', start: 'low', mayRise: false });
    expect(readDevice({ gpu: '' })).toMatchObject({ start: 'high' }); // nothing known: the probe judges
  });

  it('a telephone starts light; only a strong one with memory may rise; a headset never does', () => {
    expect(readDevice({ gpu: 'Adreno (TM) 750', cores: 8, memory: 8, touch: true })).toMatchObject({ kind: 'handheld', grade: 'strong', start: 'low', mayRise: true });
    expect(readDevice({ gpu: 'Adreno (TM) 750', cores: 8, memory: 4, touch: true })).toMatchObject({ grade: 'fair', mayRise: false });
    expect(readDevice({ gpu: 'Apple GPU', cores: 6, touch: true })).toMatchObject({ grade: 'fair', start: 'low', mayRise: false });
    expect(readDevice({ gpu: 'Adreno (TM) 740', userAgent: QUEST })).toMatchObject({ kind: 'headset', start: 'low', mayRise: false });
    expect(readDevice({ gpu: 'NVIDIA GeForce RTX 3060', userAgent: QUEST })).toMatchObject({ kind: 'computer', start: 'high' }); // the emulator of development
  });

  it('little memory or few cores lower any chip', () => {
    fc.assert(
      fc.property(fc.constantFrom('Adreno (TM) 830', 'Apple M2', 'NVIDIA GeForce RTX 4090', ''), fc.boolean(), (gpu, touch) => {
        expect(readDevice({ gpu, touch, memory: 2 }).grade).toBe('weak');
        expect(readDevice({ gpu, touch, cores: 2 }).grade).toBe('weak');
        expect(readDevice({ gpu, touch, memory: 4 }).start).toBe('low');
      }),
    );
  });
});

describe('the sharpness of the first picture', () => {
  it('follows the grade and the size of the page', () => {
    const phone = 412 * 915;
    expect(firstRatio('strong', phone)).toBeGreaterThan(2);
    expect(firstRatio('fair', phone)).toBeCloseTo(1.67, 1);
    expect(firstRatio('weak', phone)).toBeCloseTo(1.26, 1);
    expect(firstRatio('weak', 1920 * 1080)).toBe(1);
    expect(firstRatio('weak', 3840 * 2160)).toBeCloseTo(0.53, 1); // 4K without scaling: as many pixels as a common screen
  });
});
