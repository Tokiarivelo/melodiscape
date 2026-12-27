/**
 * Height of the ground a walker stands on, in plate units: 0 on the plate, the deck of a bridge on a bridge.
 * Pure. The walk camera lifts the eye by this height (scaled to metres by the host) so the walker climbs the
 * humpback of a bridge instead of sinking into its deck.
 */
import { coastHeight, type Coast } from './coast';
import { BRIDGE_WSCALE, bridgeDeckY, keepPlinthHeight, type Bridge, type City } from './city';

/** Deepest one stands in the sea (plate units). */
const WADE = 0.1;

/** Half width of the deck as drawn: the street half width plus the kerb, widened by `BRIDGE_WSCALE`. */
export function bridgeHalfWidth(streetHalf: number): number {
  return (streetHalf + 0.02) * BRIDGE_WSCALE;
}

/** Deck height under (x, z), or `null` when the point is not on this bridge. */
export function bridgeGroundAt(bridge: Bridge, streetHalf: number, x: number, z: number): number | null {
  if (bridge.closed) return null;
  const u = bridge.axis === 'x' ? x : z; // along the bridge
  const v = bridge.axis === 'x' ? z : x; // across it
  if (u < bridge.from || u > bridge.to) return null;
  if (Math.abs(v - bridge.at) > bridgeHalfWidth(streetHalf)) return null;
  return bridgeDeckY(bridge, u);
}

/**
 * Highest walkable surface under (x, z) of the city (0 off every bridge). `built` is how much of the bridges the music
 * has laid (`bridgeBuilt`, 0 to 1, default all): they are laid one after another, so the k-th of N open bridges can be
 * walked once `built` reaches (k + 1) / N; before that its deck is not there and the eye stays at ground level.
 */
export function groundHeightAt(city: Pick<City, 'bridges' | 'streetHalf' | 'avenueHalf'> & { readonly keep?: number; readonly coast?: Coast | null }, x: number, z: number, built = 1): number {
  let y = keepPlinthHeight(city.keep ?? 0, Math.hypot(x, z)); // the stepped plinth of a keep is walked on, not through
  const open = city.bridges.filter((b) => !b.closed);
  for (const b of city.bridges) {
    if (!b.closed && built < (open.indexOf(b) + 1) / open.length - 1e-9) continue;
    const half = b.axis === 'x' ? city.streetHalf : city.avenueHalf;
    const h = bridgeGroundAt(b, half, x, z);
    if (h !== null && h > y) y = h;
  }
  return city.coast && y === 0 ? wadeHeight(city.coast, x, z) : y;
}

/** The deck of a bridge that stands (`built`, as above) under (x, z), or null when there is none. */
export function bridgeBuiltGround(city: Pick<City, 'bridges' | 'streetHalf' | 'avenueHalf'>, x: number, z: number, built = 1): number | null {
  const open = city.bridges.filter((b) => !b.closed);
  for (const [i, b] of open.entries()) {
    if (built < (i + 1) / open.length - 1e-9) continue;
    const h = bridgeGroundAt(b, b.axis === 'x' ? city.streetHalf : city.avenueHalf, x, z);
    if (h !== null) return h;
  }
  return null;
}

/** On an island the walker goes down the beach and into the water up to the waist, then swims at that height. */
function wadeHeight(coast: Coast, x: number, z: number): number {
  return Math.max(coastHeight(coast, x, z), coast.sea - WADE * coast.scale);
}
