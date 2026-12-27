/**
 * Which vehicle of the town the ride view travels in, shared between the host (which knows the route) and the views that draw the traffic,
 * the trains and the fleet: the one at the ridden place is not drawn, its cabin (`ride-cockpit.ts`) stands there. The host gives the
 * function of the place, so every view asks it for its own frame time and they always agree (a fixed point would be one frame late).
 */
import type { Pose } from '@/engine/motion';

type PlaceAt = (t: number) => { readonly x: number; readonly z: number } | null;
let ridden: PlaceAt | null = null;
let version = 0;

/** Changes whenever the ridden vehicle changes, so a paused view redraws (its traffic is otherwise only drawn when time moves). */
export function riddenVersion(): number {
  return version;
}
/** Plate units: a vehicle whose middle is this close to the ridden one is the ridden one. */
const SAME = 1e-3;

export function setRidden(at: PlaceAt | null): void {
  if (at !== ridden) version += 1;
  ridden = at;
}

export function isRidden(x: number, z: number, t: number): boolean {
  const p = ridden?.(t);
  return !!p && Math.abs(x - p.x) < SAME && Math.abs(z - p.z) < SAME;
}

/** A vehicle somebody drives (`xr/ride-pilot.ts`): where the town would draw it, and where it is instead. */
export interface Driven {
  readonly own: PlaceAt;
  readonly pose: () => Pose;
  /** A train: its route and the instant of its timetable it has reached. */
  readonly rail: { readonly id: string; readonly way: () => number } | null;
}
let driven: readonly Driven[] = [];

/** All the vehicles that are not on their routes: the one somebody drives, and those the autopilot takes back. */
export function setDriven(next: readonly Driven[]): void {
  if (next.length > 0 || driven.length > 0) version += 1;
  driven = next;
}

/** One of them moved: a paused view draws it again. */
export function touchDriven(): void {
  version += 1;
}

/** Where the vehicle whose own place is (x, z) really is; null: it is on its route. */
export function drivenPose(x: number, z: number, t: number): Pose | null {
  for (const d of driven) {
    const p = d.rail ? null : d.own(t);
    if (p && Math.abs(x - p.x) < SAME && Math.abs(z - p.z) < SAME) return d.pose();
  }
  return null;
}

/** The instant of the timetable a train or a cabin is at: the time of the song, or its own when it is off it. */
export function railTime(route: string, index: number, t: number): number {
  const id = index === 0 ? route : `${route}-${index}`;
  return driven.find((d) => d.rail?.id === id)?.rail?.way() ?? t;
}
