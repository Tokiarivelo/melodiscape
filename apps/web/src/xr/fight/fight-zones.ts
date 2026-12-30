/** What training shows on demand: where the bodies can be struck (blue) and where a blow strikes (red), as plain rectangles on the plane of the fight. */
import { DoubleSide, Group, Mesh, MeshBasicMaterial, PlaneGeometry } from 'three';
import type { Zone } from '../../engine/duel/types';

const COLOURS: Readonly<Record<Zone['kind'], number>> = { body: 0x4aa8ff, blow: 0xff4a4a };
/** Two bodies, and two blows at once. */
const MOST = 4;

export class FightZones {
  readonly group = new Group();
  private readonly square = new PlaneGeometry(1, 1);
  private readonly matters = Object.fromEntries(
    Object.entries(COLOURS).map(([kind, color]) => [kind, new MeshBasicMaterial({ color, transparent: true, opacity: 0.32, depthTest: false, depthWrite: false, side: DoubleSide, toneMapped: false })]),
  ) as Record<Zone['kind'], MeshBasicMaterial>;
  private readonly drawn = Array.from({ length: MOST }, () => new Mesh(this.square, this.matters.body));

  constructor() {
    for (const mesh of this.drawn) {
      mesh.renderOrder = 19;
      mesh.visible = false;
      this.group.add(mesh);
    }
  }

  show(zones: readonly Zone[] | undefined, scale: number): void {
    this.drawn.forEach((mesh, i) => {
      const zone = zones?.[i];
      mesh.visible = zone !== undefined;
      if (!zone) return;
      mesh.material = this.matters[zone.kind];
      mesh.position.set(((zone.left + zone.right) / 2) * scale, ((zone.low + zone.high) / 2) * scale, 0);
      mesh.scale.set((zone.right - zone.left) * scale, (zone.high - zone.low) * scale, 1);
    });
  }

  dispose(): void {
    this.group.removeFromParent();
    this.square.dispose();
    for (const matter of Object.values(this.matters)) matter.dispose();
  }
}
