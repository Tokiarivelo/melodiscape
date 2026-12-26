/**
 * Fences round the whole plot of some houses of a town (house, yard, gate on the street side): a run of 4.75 m of rail fence, picket
 * fence, dry-stone wall or clipped hedge (`scripts/blender/build_street.py`), again and again, and a gate of 3.2 m. Filled from the lots
 * that hold a house; each plot has its own tint.
 */
import { Color, Object3D } from 'three';
import { fencedLots, lotFence, MAX_FENCED_PLOTS, townPool, type City, type Lot } from '@/engine/city';
import { MatterSwarm } from './matter-swarm';

/** The kinds of boundary a plot can have: each plot picks one and keeps it on all its sides. */
const FENCE_KINDS = ['recipe:rail_fence', 'recipe:picket_fence', 'recipe:stone_wall', 'recipe:boxwood_hedge'] as const;
const GATE_KIND = 'recipe:village_gate';
const PIECES_PER_PLOT = 28;

const hash = (n: number): number => {
  const v = Math.sin(n * 12.9898 + 78.233) * 43758.5453;
  return v - Math.floor(v);
};

/** The look of the fence in each template: a multiplier on the model's weathered wood (1 = the village's own look). */
function styleOf(templateId: string): readonly [number, number, number] {
  if (/haunted|kiroween|halloween/.test(templateId)) return [0.42, 0.4, 0.5]; // blackened, cold iron-grey wood
  if (/enchanted|realm|fantasy/.test(templateId)) return [1.35, 1.2, 1.5]; // pale, lilac-white timber
  return [1, 1, 1];
}

export class LotFences {
  readonly object = new Object3D();
  private readonly fenced: ReadonlySet<number>;
  private readonly pool: readonly Lot[];
  private readonly fences = new Map<string, MatterSwarm>();
  private gate: MatterSwarm | null = null;
  private signature = '';
  private readonly style: readonly [number, number, number];
  private readonly color = new Color();

  constructor(city: City, templateId = '') {
    this.style = styleOf(templateId);
    this.object.name = 'lot-fences';
    this.pool = townPool(city, 'building') as readonly Lot[];
    this.fenced = fencedLots(city);
    if (this.fenced.size === 0) return;
    const kinds: ReadonlyArray<readonly [string, number]> = [...FENCE_KINDS.map((k) => [k, MAX_FENCED_PLOTS * PIECES_PER_PLOT] as const), [GATE_KIND, MAX_FENCED_PLOTS]];
    for (const [kind, capacity] of kinds) {
      const swarm = new MatterSwarm(this.object, kind, capacity);
      if (kind === GATE_KIND) this.gate = swarm;
      else this.fences.set(kind, swarm);
    }
  }

  drawCalls(): number {
    return this.swarms().reduce((n, swarm) => n + swarm.drawCalls(), 0);
  }

  private swarms(): MatterSwarm[] {
    return [...this.fences.values(), ...(this.gate ? [this.gate] : [])];
  }

  /** Draws the fences of the given lots (indices of the building pool) that are fenced. */
  update(houses: ReadonlySet<number>): void {
    if (this.fences.size === 0 && !this.gate) return;
    const wanted: number[] = [];
    for (const i of houses) if (this.fenced.has(i)) wanted.push(i);
    wanted.sort((a, b) => a - b);
    const signature = wanted.join(',');
    if (signature === this.signature) {
      for (const swarm of this.swarms()) swarm.sync();
      return;
    }
    this.signature = signature;
    const counts = new Map<MatterSwarm, number>();
    for (const i of wanted) {
      const lot = this.pool[i]!;
      lotFence(lot).forEach((seg, k) => {
        // one boundary for the whole plot, drawn on all four sides; the gate always stands on the street side
        const style = FENCE_KINDS[Math.floor(hash(i * 5.3 + 1) * FENCE_KINDS.length)]!;
        const mesh = seg.gate ? this.gate : this.fences.get(style);
        if (!mesh) return;
        const n = counts.get(mesh) ?? 0;
        if (n >= mesh.capacity) return;
        const h = hash(i * 31 + k);
        mesh.place(n, seg.x, 0, seg.z, seg.yaw, { span: seg.length });
        // each plot its own wood or paint: a warm or cool tint, lighter or darker
        const plot = hash(i * 7.7 + 2);
        this.color.setRGB((0.88 + 0.24 * plot) * this.style[0], (0.88 + 0.24 * hash(i * 3.3 + 5)) * this.style[1], (0.88 + 0.24 * hash(i * 9.1 + 8)) * this.style[2]).multiplyScalar(0.9 + 0.2 * h);
        mesh.tint(n, this.color);
        counts.set(mesh, n + 1);
      });
    }
    for (const swarm of this.swarms()) {
      swarm.count = counts.get(swarm) ?? 0;
      swarm.sync();
    }
  }

  dispose(): void {
    for (const swarm of this.swarms()) swarm.dispose();
  }
}
