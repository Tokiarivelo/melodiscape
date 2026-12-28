import type { WorldReadings } from "@/xr/world-host";

/** Seconds of each step: the world settles first, then its pictures are timed. */
export const FLUIDITY = { settle: 3, measure: 7 } as const;

export interface FluidityStep {
  readonly mode: string;
  readonly fps: number;
  /** The slowest picture in a hundred (ms). */
  readonly worst: number;
  readonly readings: WorldReadings;
}

/** Pictures a second and the slow ones, from the time each picture took (ms). */
export function paceOf(times: readonly number[]): { fps: number; worst: number } {
  if (times.length === 0) return { fps: 0, worst: 0 };
  const sorted = [...times].sort((a, b) => a - b);
  return { fps: Math.round((1000 * times.length) / times.reduce((a, b) => a + b, 0)), worst: Math.round(sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.99))]!) };
}

export const verdictOf = (fps: number): "good" | "fair" | "poor" => (fps >= 50 ? "good" : fps >= 30 ? "fair" : "poor");

/** The lines to send: always in the same words, whatever the language of the page. Nothing about the person, nothing about the song. */
export function reportOf(steps: readonly FluidityStep[], page: { width: number; height: number }): string {
  const last = steps[steps.length - 1]?.readings;
  return [
    `Melodiscape fluidity | world ${last?.world || "?"} | page ${page.width}x${page.height} @${last?.screen ?? 1} | ${last?.quality ?? "?"} ${last?.chosen ? "(chosen)" : "(auto)"} | song ${last?.playing ? "playing" : "paused"}`,
    `GPU ${last?.gpu || "?"} | taken for: ${last?.device || "?"}`,
    ...steps.map((s) => `${s.mode}: ${s.fps} fps, slowest ${s.worst} ms, ${Math.round(s.readings.triangles / 1000)}k triangles, ${s.readings.calls} calls, sharpness ${s.readings.sharpness}`),
  ].join("\n");
}
