/**
 * Models with a matter to each surface, ready to stand in the world. A building made with `scripts/blender/arch_kit.py`, ready to be stretched on a lot: its walls (with the rooms drawn behind the panes
 * and the leaves of its garden) and the clear glass of its balconies, each with its material.
 */
import { DoubleSide, MeshStandardMaterial, type BufferGeometry } from 'three';
import { fitBuildingModel, fitModel, type ModelSpec } from './model-catalog';
import { MATTER, MATTER_ATTRIBUTE, ROOM_ATTRIBUTE, addMatter, glassMaterial, leafShadowMaterial, splitCuts, splitGlass, type MatterOptions } from './matter-shading';
import { leafBall, leafBallMaterial } from './leaf-ball';
import { swimGlsl } from './polished-materials';
import { spinGlsl } from './spin';
import { afterItsOutline } from './depth-first';
import { cardGeometry, cardMaterial, cardOutline } from './tree-cards';
import type { TwinCard, TwinLayer } from './lod-twins';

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
  return { geometry, layers: layersOf(geometry, { metres: [side, height, side], time }), side, height };
}

/** What is solid, the leaves and the clear glass of a model, each with its material. */
function layersOf(geometry: BufferGeometry, options: MatterOptions): TwinLayer[] {
  const rooms = geometry.hasAttribute(ROOM_ATTRIBUTE);
  const [body, panes] = splitGlass(geometry);
  const layers: TwinLayer[] = [];
  splitCuts(body).forEach((part, n) => {
    if (!part) return;
    const cut = n === 1;
    const made = (step: MatterOptions['cut']): MeshStandardMaterial => {
      const material = new MeshStandardMaterial({ color: 0xffffff, vertexColors: true, side: DoubleSide, colorWrite: step !== 'outline' });
      addMatter(material, { ...options, rooms, cut: step });
      return material;
    };
    if (cut) layers.push({ geometry: part, outline: made('outline'), material: afterItsOutline(made('seen')), once: made(true), ...(rooms ? { shadow: leafShadowMaterial() } : {}) });
    else layers.push({ geometry: part, material: made(false) });
  });
  if (panes) layers.push({ geometry: panes, material: glassMaterial(), glass: true });
  return layers;
}

/** How many times further than the portrait of a tree a bush becomes a ball: it is then about six pixels. */
const BALL_AT = 2;

export interface MatterProp {
  /** The whole model fitted like any other of its kind (`fitModel`). */
  readonly geometry: BufferGeometry;
  readonly layers: readonly TwinLayer[];
  /** Its portrait for the distance, when it has one (trees). */
  readonly card: Omit<TwinCard, 'from'> | null;
  /** Real length (metres) of one unit of the geometry along x. */
  readonly side: number;
  /** The colour of the instance paints its `livery` faces and nothing else. */
  readonly painted: boolean;
}

/** Any other object with a matter to each surface: a tree, a bench, a boat. `raw` in metres; the rest as for `fitModel`. `flying`: its propellers turn
 * (a craft of the fleet, at its own proportions; what stands on the ground keeps them still). */
export function matterProp(raw: BufferGeometry, spec: Pick<ModelSpec, 'file' | 'forward' | 'flip' | 'scale' | 'lodSide'>, footprint: number, nominalHeight: number, time: { value: number }, kind = '', flying = false): MatterProp {
  raw.computeBoundingBox();
  const box = raw.boundingBox!;
  const k = spec.scale ?? 1;
  const long = Math.max(box.max.x - box.min.x, box.max.z - box.min.z);
  const side = long / k;
  const geometry = fitModel(raw, spec, footprint, nominalHeight);
  const matter = geometry.getAttribute(MATTER_ATTRIBUTE);
  let painted = false;
  for (let i = 0; i < matter.count && !painted; i += 1) painted = Math.round(matter.getX(i)) === MATTER.livery;
  const spin = flying ? spinGlsl(spec.file, { unit: 1 / long, from: [(box.max.x + box.min.x) / 2, box.min.y, (box.max.z + box.min.z) / 2] }) : undefined;
  const layers = layersOf(geometry, { spin, metres: [side, (long * nominalHeight) / (k * footprint), side], liveryOnly: painted, time, motion: swimGlsl(kind, geometry.boundingBox!.max.y, footprint / nominalHeight, k) });
  const portrait = cardGeometry(spec.file, geometry.boundingBox!);
  const ball = portrait ? null : leafBall(geometry);
  return { geometry, layers, card: portrait ? { geometry: portrait, material: cardMaterial(), outline: cardOutline() } : ball && { geometry: ball, material: leafBallMaterial(), further: BALL_AT }, side: Math.max(side, spec.lodSide ?? 0), painted };
}
