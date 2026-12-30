/** Asks the browser for one picture after the other. Stopped, it can always be started again: a picture that was asked for and taken back is forgotten. */
export class PictureLoop {
  private frame = 0;

  /** `draw` says whether it wants another one. */
  constructor(private readonly draw: (at: number) => boolean) {}

  start(): void {
    if (!this.frame) this.frame = requestAnimationFrame(this.tick);
  }
  stop(): void {
    cancelAnimationFrame(this.frame);
    this.frame = 0;
  }

  private readonly tick = (at: number): void => {
    this.frame = 0;
    if (this.draw(at)) this.start();
  };
}
