/**
 * The time of the song, smooth enough for a fight. The clock of the sound goes by steps of up to 20 ms on a phone; the clock of the page is smooth, but it is not the one that is heard. So the
 * page's clock is read and led, a little at each picture, to where the sound is.
 */
const FAR = 0.1;
const LEADS = 0.02;

export class SongClock {
  private apart: number | null = null;

  constructor(
    private readonly sound: { readonly currentTime: number },
    private readonly page: () => number = () => performance.now() / 1000,
  ) {}

  now(): number {
    const at = this.page();
    const gone = this.sound.currentTime - at;
    this.apart = this.apart === null || Math.abs(gone - this.apart) > FAR ? gone : this.apart + (gone - this.apart) * LEADS;
    return at + this.apart;
  }
}
