/** The time of the rehearsal. In a fight the song gives it (phase B); here there is no song yet. */
export class Stopwatch {
  private from: number | null = null;
  private kept: number;

  constructor(
    start = 0,
    private readonly clock: () => number = () => performance.now(),
  ) {
    this.kept = start;
  }

  now(): number {
    return this.kept + (this.from === null ? 0 : (this.clock() - this.from) / 1000);
  }

  start(): void {
    this.from ??= this.clock();
  }

  stop(): void {
    this.kept = this.now();
    this.from = null;
  }

  set(seconds: number): void {
    this.kept = seconds;
    if (this.from !== null) this.from = this.clock();
  }
}
