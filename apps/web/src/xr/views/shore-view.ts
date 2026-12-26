/**
 * The things of the beach (`engine/beach.ts`): one `MatterSwarm` for each model, placed once. They belong to the land, so they stand there
 * from the first note; only the choice between their near and far drawing follows the visitor.
 */
import { Object3D } from 'three';
import { shoreThingsOf, type ShoreThing } from '@/engine/beach';
import type { City } from '@/engine/city';
import { qualityStore } from '../quality-tier';
import { MatterSwarm } from './matter-swarm';

export class ShoreView {
  readonly object = new Object3D();
  private readonly swarms: MatterSwarm[] = [];

  constructor(city: City, seed: number) {
    this.object.name = 'shore';
    const low = qualityStore.quality === 'low';
    const byFile = new Map<string, ShoreThing[]>();
    shoreThingsOf(city, seed).forEach((thing, i) => {
      if (low && i % 3 !== 0) return; // a headset draws one in three
      const list = byFile.get(thing.file);
      if (list) list.push(thing);
      else byFile.set(thing.file, [thing]);
    });
    for (const [file, things] of byFile) {
      const swarm = new MatterSwarm(this.object, file, things.length);
      things.forEach((t, i) => swarm.place(i, t.x, t.y, t.z, -t.yaw, { size: t.size * city.propScale }));
      swarm.count = things.length;
      this.swarms.push(swarm);
    }
  }

  sync(): void {
    for (const swarm of this.swarms) swarm.sync();
  }

  drawCalls(): number {
    return this.swarms.reduce((n, s) => n + s.drawCalls(), 0);
  }

  dispose(): void {
    for (const swarm of this.swarms) swarm.dispose();
    this.object.removeFromParent();
  }
}
