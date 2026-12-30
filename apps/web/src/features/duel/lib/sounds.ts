/** The sounds of a fight, made here from noise and tones: nothing is loaded, nothing belongs to anybody else. Each blow is heard once, even when a state is played again on line. */
import type { BlowKind, FightState, NoteName } from '@/engine/duel/fight';

type Heard = Exclude<BlowKind, 'none'> | 'over' | 'awake' | 'escape' | 'broken';
interface Tone {
  /** Hertz at the start and at the end. */
  readonly from: number;
  readonly to: number;
  readonly seconds: number;
  readonly loud: number;
  readonly shape?: OscillatorType;
}
interface Voice {
  readonly tones: readonly Tone[];
  /** Noise let through round this pitch. */
  readonly noise?: { readonly pitch: number; readonly seconds: number; readonly loud: number };
}
const VOICES: Readonly<Record<Heard, Voice>> = {
  struck: { tones: [{ from: 190, to: 52, seconds: 0.16, loud: 0.7 }], noise: { pitch: 1500, seconds: 0.07, loud: 0.5 } },
  thrown: { tones: [{ from: 130, to: 38, seconds: 0.28, loud: 0.9 }], noise: { pitch: 700, seconds: 0.14, loud: 0.5 } },
  guarded: { tones: [{ from: 420, to: 260, seconds: 0.06, loud: 0.22, shape: 'triangle' }], noise: { pitch: 2600, seconds: 0.05, loud: 0.3 } },
  parried: { tones: [{ from: 1320, to: 1300, seconds: 0.45, loud: 0.2 }, { from: 1980, to: 1960, seconds: 0.3, loud: 0.12 }], noise: { pitch: 5200, seconds: 0.03, loud: 0.3 } },
  burst: { tones: [{ from: 70, to: 240, seconds: 0.35, loud: 0.7 }], noise: { pitch: 900, seconds: 0.3, loud: 0.5 } },
  over: { tones: [{ from: 150, to: 28, seconds: 0.9, loud: 1 }], noise: { pitch: 420, seconds: 0.5, loud: 0.6 } },
  awake: { tones: [{ from: 220, to: 880, seconds: 0.4, loud: 0.25, shape: 'sawtooth' }] },
  escape: { tones: [{ from: 900, to: 300, seconds: 0.12, loud: 0.18, shape: 'triangle' }], noise: { pitch: 3000, seconds: 0.12, loud: 0.25 } },
  broken: { tones: [{ from: 620, to: 90, seconds: 0.4, loud: 0.4, shape: 'square' }], noise: { pitch: 2200, seconds: 0.2, loud: 0.5 } },
};
const NOTES: Readonly<Partial<Record<NoteName, Heard>>> = { awake: 'awake', escape: 'escape', broken: 'broken' };
const VOLUME = 0.5;

/** What is to be heard at a state, and only the first time that moment is played. */
export class Listener {
  private last = -1;
  private over = false;
  hear(state: FightState): { readonly name: Heard; readonly power: number }[] {
    const now = state.tick;
    const heard: { name: Heard; power: number }[] = [];
    if (state.blow !== 'none' && state.blowAge === 0 && now > this.last) heard.push({ name: state.blow, power: state.blowPower / 1000 });
    for (const f of [state.a, state.b]) if (f.noteAge === 0 && now > this.last && NOTES[f.note]) heard.push({ name: NOTES[f.note]!, power: 0.7 });
    if (state.over && !this.over) heard.push({ name: 'over', power: 1 });
    this.over = state.over !== 0;
    if (heard.length) this.last = now;
    return heard;
  }
}

export class Sounds {
  muted = false;
  private readonly listener = new Listener();
  private readonly noise: AudioBuffer;
  private readonly out: GainNode;

  constructor(private readonly ctx: AudioContext) {
    this.noise = ctx.createBuffer(1, ctx.sampleRate / 2, ctx.sampleRate);
    const data = this.noise.getChannelData(0);
    // The same hiss each time: a plain series of numbers, no chance needed.
    let x = 1;
    for (let i = 0; i < data.length; i++) {
      x = (x * 16807) % 2147483647;
      data[i] = (2 * x) / 2147483647 - 1;
    }
    this.out = ctx.createGain();
    this.out.gain.value = VOLUME;
    this.out.connect(ctx.destination);
  }

  hear(state: FightState): void {
    for (const { name, power } of this.listener.hear(state)) if (!this.muted) this.say(VOICES[name], 0.45 + 0.55 * power);
  }

  dispose(): void {
    this.out.disconnect();
  }

  private say({ tones, noise }: Voice, loud: number): void {
    const now = this.ctx.currentTime;
    const fall = (level: number, seconds: number): GainNode => {
      const gain = this.ctx.createGain();
      gain.gain.setValueAtTime(level * loud, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + seconds);
      gain.connect(this.out);
      return gain;
    };
    for (const { from, to, seconds, loud: level, shape = 'sine' } of tones) {
      const tone = this.ctx.createOscillator();
      tone.type = shape;
      tone.frequency.setValueAtTime(from, now);
      tone.frequency.exponentialRampToValueAtTime(to, now + seconds);
      tone.connect(fall(level, seconds));
      tone.start(now);
      tone.stop(now + seconds);
    }
    if (!noise) return;
    const hiss = this.ctx.createBufferSource();
    hiss.buffer = this.noise;
    const band = this.ctx.createBiquadFilter();
    band.type = 'bandpass';
    band.frequency.value = noise.pitch;
    band.Q.value = 0.8;
    hiss.connect(band).connect(fall(noise.loud, noise.seconds));
    hiss.start(now);
    hiss.stop(now + noise.seconds);
  }
}
