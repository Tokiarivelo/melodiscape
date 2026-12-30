import { InstancedMesh, Matrix4, Vector3, type Object3D } from 'three';
import { afterEach, describe, expect, it } from 'vitest';
import { RIDE_EYES } from '@/engine/ride-seats';
import { podBody, podCraft, podPlace, tourOf, tourRoutes, TOUR_SPINNERS, TOUR_VEHICLES, type TourVehicle } from '@/engine/tour';
import { NEON_NOCTURNE } from '@/templates/default/test-plate';
import type { Template } from '@/templates/generated';
import { specOf } from '../shapes/model-catalog';
import { RIDE_CABINS } from './ride-cabins';
import { setRidden } from './ridden';
import { TourView } from './tour-view';

const base = NEON_NOCTURNE as Template;
const world = (id: string, environment: 'land' | 'underwater'): Template => ({ ...base, id, mappings: [], fx: { ...base.fx, environment } }) as Template;
const mesh = (view: TourView, name: string): InstancedMesh => view.object.children.find((o: Object3D) => o.name === name) as InstancedMesh;

afterEach(() => setRidden(null));

describe('the craft of the tour line', () => {
  it('each has its file, its seat inside its own length, and a cabin drawn from the same file', () => {
    for (const [file, v] of Object.entries(TOUR_VEHICLES)) {
      expect(specOf(file)?.file).toBe(file);
      expect(RIDE_CABINS[v.cabin].file).toBe(file);
      expect(Math.abs(RIDE_EYES[v.cabin][0] - v.cx)).toBeLessThan(v.length / 2);
      for (const s of TOUR_SPINNERS[file as TourVehicle]) expect(specOf(s.file)).toBeDefined();
    }
  });

  it('draws every pod on the ring with its span, and leaves out the one that is ridden', () => {
    const tour = tourOf(world('tour-underwater', 'underwater'))!;
    const view = new TourView(tour);
    view.update(12);
    const pods = tour.vehicles.map((file) => mesh(view, file));
    const m = new Matrix4();
    pods.forEach((pod, i) => {
      expect(pod.count).toBe(1);
      pod.getMatrixAt(0, m);
      const body = podBody(tour, i, 12);
      expect(new Vector3().setFromMatrixPosition(m).distanceTo(new Vector3(body.x, body.y, body.z))).toBeLessThan(1e-5);
      expect(new Vector3().setFromMatrixScale(m).x).toBeCloseTo(podCraft(tour, i).span, 5);
    });
    setRidden(tourRoutes(tour)[1]!.cabin!.body);
    view.update(12); // the song waits: boarding must show at once
    expect(pods.map((pod) => pod.count)).toEqual([1, 0, 1]);
    view.dispose();
  });

  it('turns what turns round its hub: the middle of the blades never leaves it', () => {
    const tour = tourOf(world('tour-underwater', 'underwater'))!;
    const pod = tour.vehicles.findIndex((v) => TOUR_SPINNERS[v].length > 0);
    const spinner = TOUR_SPINNERS[tour.vehicles[pod]!][0]!;
    const view = new TourView(tour);
    const m = new Matrix4();
    for (const t of [3, 3.1, 3.27]) {
      view.update(t);
      mesh(view, spinner.file).getMatrixAt(0, m);
      const hub = new Vector3(0, 0.5, 0).applyMatrix4(m); // a copy is one unit wide and stands on its base
      const place = podPlace(tour, pod, t);
      expect(hub.y).toBeCloseTo(place.y + spinner.at[1] * podCraft(tour, pod).metre, 5);
    }
    view.dispose();
  });
});
