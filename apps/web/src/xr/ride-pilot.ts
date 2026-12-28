/**
 * A vehicle of the world in the hands of the viewer: it leaves its route, goes where `engine/pilot.ts` takes it, and is handed to the views of the
 * ride as one more `RideRoute`, whose places no longer depend on the time. The one of the town is not drawn (`ridden.ts`); seen from outside, its
 * views draw it at the driven place.
 */
import { onStreet, type City } from '@/engine/city';
import { drive, kmh, PILOTS, takeOver, type PilotClass, type PilotInput, type PilotState } from '@/engine/pilot';
import { HomeTrip } from '@/engine/pilot-home';
import { pilotWorld, type Solid } from '@/engine/pilot-world';
import { motionOf, type RidePose, type RideRoute } from '@/engine/ride';
import { freeWay, safeRate } from '@/engine/rail-queue';
import { cabinPoint, CRAFT_CABINS, RIDE_EYES, type CabinKind, type CabinPlace } from '@/engine/ride-seats';
import type { Pose } from '@/engine/motion';

export interface PilotGround {
  readonly city: City | null;
  /** Width of the world (plate units). */
  readonly size: number;
  /** Does the town have its metro (its viaducts)? */
  readonly metro: boolean;
  readonly solids: () => readonly Solid[];
  readonly built: () => number;
  /** The other vehicles of the world. */
  readonly routes: readonly RideRoute[];
  /** The instant of its timetable another train has really reached, when it is not on time. */
  readonly wayOf?: (route: RideRoute) => number | undefined;
}

/** The dials of the driver: what the page shows. */
export interface PilotDials {
  readonly class: PilotClass;
  readonly kmh: number;
  /** Metres above the ground, for what flies or dives. */
  readonly altitude: number | null;
  /** The compass, degrees from the north of the map. */
  readonly heading: number;
}

/** Slower than this one may step out (m/s). */
const STILL = 1.5;
/** The trail of a vehicle on the ground: metres between two of its points, and its most. */
const TRAIL = { step: 2.5, most: 1500 } as const;
const TAU = Math.PI * 2;

const seatOf = (kind: CabinKind) => Object.values(CRAFT_CABINS).find((c) => c.cabin === kind);

export class RidePilot {
  readonly route: RideRoute;
  readonly kind: CabinKind;
  readonly class: PilotClass;
  private state: PilotState;
  private now: number;
  private readonly world: ReturnType<typeof pilotWorld>;
  /** The lean of a plane that flies level (its stance on a tail wheel). */
  private readonly level: number;
  private readonly foot: number;
  private readonly solids: () => readonly Solid[];
  private readonly city: City | null;
  /** The way back to its route, when nobody drives it any more. */
  private trip: HomeTrip | null = null;
  private isBack = false;
  private shade = 0;
  /** Where it was driven on the ground, without its loops. */
  private readonly trail: [number, number][] = [];
  private readonly room: ((way: number, sense: 1 | -1) => number) | null;

  constructor(readonly base: RideRoute, t: number, ground: PilotGround) {
    const cabin = base.cabin!;
    const { kind, metre } = cabin;
    const place = cabin.at(t) as CabinPlace & { pitch?: number; roll?: number };
    this.kind = kind;
    this.city = ground.city;
    this.class = PILOTS[kind].class;
    this.now = t;
    this.level = this.class === 'plane' ? (place.pitch ?? 0) : 0;
    this.state = takeOver(kind, place, metre, cabin.at(t - 0.25), 0.25, t);
    const craft = seatOf(kind);
    this.foot = (craft?.up ?? 0) * metre;
    const own = cabin.body;
    const { solids, routes } = ground;
    const { lap } = base;
    const others = lap ? routes.filter((r) => r !== base && r.lap?.line === lap.line) : [];
    const room = lap ? (way: number, sense: 1 | -1): number => freeWay(lap, lap.pos(way), others.map((r) => r.lap!.pos(ground.wayOf?.(r) ?? this.now)), base.size, sense) : null;
    this.room = room;
    let known: readonly Solid[] | null = null;
    let mine: readonly Solid[] = [];
    this.solids = () => {
      const all = solids();
      if (all !== known) {
        known = all;
        const p = own(this.now); // the same vehicle on its route is not in its own way
        mine = all.filter((c) => Math.hypot(c.x - p.x, c.z - p.z) > c.r * 0.5);
      }
      return mine;
    };
    this.world = pilotWorld({
      kind, metre, city: ground.city, size: ground.size, metro: ground.metro, start: { x: this.state.x, y: this.state.y, z: this.state.z }, foot: this.foot, built: ground.built,
      solids: this.solids,
      rail: { moving: (way) => base.at(way).moving, free: (way, from) => { const far = lap && room ? Math.abs(lap.pos(way) - lap.pos(from)) : 0; return far === 0 || far <= room!(from, way > from ? 1 : -1); } },
    });
    const rides = this.class === 'rail';
    const at = (): RidePose => {
      if (rides) return base.at(this.state.way);
      const p = this.place();
      return { ...p, ...cabinPoint(p, RIDE_EYES[kind], metre), moving: this.state.speed !== 0 };
    };
    this.route = {
      ...base, at, stopAt: () => null,
      cabin: { kind, metre, at: rides ? () => cabin.at(this.state.way) : () => this.place(), body: rides ? () => own(this.state.way) : own },
      motion: () => {
        const s = this.state;
        if (rides) { const m = motionOf(base, s.way); return { ...m, bend: m.bend * s.speed, speed: Math.min(1, m.speed * Math.abs(s.speed)) }; }
        return { bend: s.turn, speed: Math.min(1, Math.abs(s.speed) / 14), alt: s.y / metre, climb: s.climb };
      },
    };
  }

  private place(): CabinPlace & { readonly pitch: number; readonly roll: number } {
    const { x, y, z, yaw, pitch, roll } = this.state;
    return { x, y, z, hx: Math.cos(yaw), hz: Math.sin(yaw), pitch, roll };
  }

  /** One picture: `dt` seconds with these hands; `t` is the time of the song, for what the town does meanwhile. */
  step(input: PilotInput, dt: number, t: number, playing = true, passed = dt): void {
    this.now = t;
    if (this.trip) {
      const next = this.trip.step(dt, t, playing, passed);
      this.state = next.state;
      this.isBack = next.arrived;
      this.shade = next.veil ?? 0;
    } else this.state = drive(this.kind, this.state, input, dt, this.world, this.level);
    this.mark();
  }

  /** Leaves a point on its trail; where it crosses the trail, the loop between is forgotten. */
  private mark(): void {
    if (this.class !== 'road' && this.class !== 'boat') return;
    const { trail, state: { x, y, z, yaw } } = this;
    const step = TRAIL.step * this.base.cabin!.metre;
    const last = trail[trail.length - 1];
    if ((last && Math.hypot(x - last[0], z - last[1]) < step) || !this.world.free(x, y, z, yaw)) return;
    const met = trail.findIndex((p) => Math.hypot(x - p[0], z - p[1]) < step);
    if (met >= 0) trail.length = met + 1;
    else trail.push([x, z]);
    if (trail.length > TRAIL.most) trail.shift();
  }

  /** Nobody drives it any more: the autopilot takes it back to its route, from where it is. */
  goHome(t: number, playing: boolean): void {
    if (this.trip) return;
    const { city, room, trail } = this;
    const { lap } = this.base;
    this.trip = new HomeTrip({ kind: this.kind, at: this.base.cabin!.at, trail, rail: lap && room ? { lap, room } : undefined, world: this.world, level: this.level, street: city && this.class === 'road' ? (x, z) => onStreet(city, x, z) : undefined }, this.state, t, playing);
  }

  /** The driver takes the controls again on the way. */
  resume(): void {
    this.trip = null;
    this.isBack = false;
    this.shade = 0;
    if (this.class === 'rail') this.state = { ...this.state, speed: Math.max(-PILOTS[this.kind].back, Math.min(PILOTS[this.kind].top, this.state.speed)) };
  }

  /** On its way back to its route. */
  get returning(): boolean {
    return this.trip !== null;
  }

  /** How dark the picture is for who sits in it (0..1). */
  get veil(): number {
    return this.shade;
  }

  /** On its route again: the town can have it back. */
  get back(): boolean {
    return this.isBack;
  }

  /** The instant of its timetable a train has reached. */
  get way(): number {
    return this.state.way;
  }

  /** Speed in plate units a second. */
  get pace(): number {
    const { metre } = this.base.cabin!;
    return this.class === 'rail' ? motionOf(this.base, this.state.way).speed * 14 * metre * Math.abs(this.state.speed) : Math.abs(this.state.speed) * metre;
  }

  /** It stands on the ground or floats, and hardly moves. */
  get still(): boolean {
    return this.class !== 'rail' && this.state.down && Math.abs(this.state.speed) < STILL;
  }

  /** Middle of the craft as the views of the town draw it: from its cabin back to its own origin. */
  body(): Pose {
    const { metre } = this.base.cabin!;
    const { x, y, z, yaw, pitch, roll } = this.state;
    const craft = seatOf(this.kind);
    const forward = (craft?.forward ?? 0) * metre;
    return { x: x - Math.cos(yaw) * forward, y: y - this.foot, z: z - Math.sin(yaw) * forward, yaw, pitch, roll };
  }

  /** Where one steps out: the nearest dry and free place beside it, first on the left; null while it moves, or when there is none. */
  exit(): { x: number; z: number; yaw: number } | null {
    if (!this.still) return null;
    const { metre } = this.base.cabin!;
    const { x, z, yaw } = this.state;
    const solids = this.solids();
    const near = Math.min(PILOTS[this.kind].wide, 2.5) + 1;
    for (let far = near; far <= near + 14; far += 1.5) {
      for (const side of [-0.25, 0.25, -0.35, 0.35, -0.15, 0.15, 0.5, 0]) {
        const a = yaw + side * TAU;
        const [ex, ez] = [x + Math.cos(a) * far * metre, z + Math.sin(a) * far * metre];
        if (this.world.land(ex, ez) && !solids.some((c) => Math.hypot(ex - c.x, ez - c.z) < c.r + 0.4 * metre)) return { x: ex, z: ez, yaw };
      }
    }
    return null;
  }

  dials(): PilotDials {
    const { metre } = this.base.cabin!;
    const s = this.state;
    const flies = this.class === 'plane' || this.class === 'hover';
    const here = this.class === 'rail' ? this.base.at(s.way) : { hx: Math.cos(s.yaw), hz: Math.sin(s.yaw) };
    return {
      class: this.class,
      kmh: this.class === 'rail' ? kmh(this.pace / metre) : kmh(s.speed),
      altitude: flies ? Math.max(0, Math.round((s.y - this.world.floor(s.x, s.z)) / metre)) : null,
      heading: Math.round(((Math.atan2(here.hx, -here.hz) / TAU) * 360 + 360) % 360),
    };
  }
}

/** The trains on time that come too near one that is not: they must queue behind it. */
export function trainsToHold(routes: readonly RideRoute[], driven: readonly RidePilot[], t: number): RideRoute[] {
  const late = driven.filter((p) => p.base.lap);
  if (late.length === 0) return [];
  return routes.filter(({ lap, size, ...r }) => {
    if (!lap || late.some((p) => p.base.id === r.id)) return false;
    const before = late.filter((p) => p.base.lap!.line === lap.line).map((p) => p.base.lap!.pos(p.way));
    return before.length > 0 && safeRate(lap, t, freeWay(lap, lap.pos(t), before, size, 1)) < 1;
  });
}
