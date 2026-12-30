/**
 * The time of the song, smooth enough for a fight. The clock of the sound goes by steps of up to 20 ms on a phone; the clock of the page is smooth, but it is not the one that is heard. So the
 * page's clock is read and led, a little at each picture, to where the sound is.
 * A sound that stands still (no loudspeaker, an incoming call) does not stop the fight: on line the other one would believe that we left.
 */
const FAR = 0.1;
const LEADS = 0.02;
/** Seconds after which the sound is known to stand still: its steps are far shorter. */
const STILL = 0.25;

export class SongClock {
  private apart: number | null = null;
  private heard = -1;
  private heardAt = 0;

  constructor(
    private readonly sound: { readonly currentTime: number },
    private readonly page: () => number = () => performance.now() / 1000,
  ) {}

  now(): number {
    const at = this.page();
    const heard = this.sound.currentTime;
    if (heard !== this.heard) {
      this.heard = heard;
      this.heardAt = at;
    }
    if (this.apart !== null && at - this.heardAt > STILL) return at + this.apart;
    const gone = heard - at;
    this.apart = this.apart === null || Math.abs(gone - this.apart) > FAR ? gone : this.apart + (gone - this.apart) * LEADS;
    return at + this.apart;
  }
}
