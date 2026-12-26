/**
 * Which vehicle of the town the ride view travels in, shared between the host (which knows the route) and the views that draw the traffic,
 * the trains and the fleet: the one at the ridden place is not drawn, its cabin (`ride-cockpit.ts`) stands there. The host gives the
 * function of the place, so every view asks it for its own frame time and they always agree (a fixed point would be one frame late).
 */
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
