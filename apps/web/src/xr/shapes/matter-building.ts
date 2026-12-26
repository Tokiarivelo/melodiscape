/**
 * A building made with `scripts/blender/arch_kit.py`, ready to be stretched on a lot: its walls (with the rooms drawn behind the panes
 * and the leaves of its garden) and the clear glass of its balconies, each with its material.
 */
import { DoubleSide, MeshStandardMaterial, type BufferGeometry } from 'three';
import { fitBuildingModel } from './model-catalog';
import { ROOM_ATTRIBUTE, addMatter, glassMaterial, splitGlass } from './matter-shading';
import type { TwinLayer } from './lod-twins';

export interface MatterBuilding {
  /** The whole model in a unit box (base at 0, longest side 1, height 1). */
  readonly geometry: BufferGeometry;
  readonly layers: readonly TwinLayer[];
  /** Real length of the longest side and real height, in metres. */
  readonly side: number;
  readonly height: number;
}

/** `raw`: the file as loaded, in metres. `time`: the song's clock, for the wind in the leaves. */
export function matterBuilding(raw: BufferGeometry, time: { value: number }): MatterBuilding {
  raw.computeBoundingBox();
  const box = raw.boundingBox!;
  const side = Math.max(box.max.x - box.min.x, box.max.z - box.min.z);
  const height = box.max.y - box.min.y;
  const geometry = fitBuildingModel(raw);
  const [walls, panes] = splitGlass(geometry);
  const material = new MeshStandardMaterial({ color: 0xffffff, vertexColors: true, side: DoubleSide });
  addMatter(material, { metres: [side, height, side], rooms: geometry.hasAttribute(ROOM_ATTRIBUTE), time });
  const layers: TwinLayer[] = [{ geometry: walls, material }];
  if (panes) layers.push({ geometry: panes, material: glassMaterial(), glass: true });
  return { geometry, layers, side, height };
}
