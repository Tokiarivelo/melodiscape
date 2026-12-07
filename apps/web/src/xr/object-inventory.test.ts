import { BoxGeometry, Group, InstancedMesh, Matrix4, MeshBasicMaterial } from "three";
import { describe, expect, it } from "vitest";
import { focusOf, inventoryOf, parseStructureName, shownInstances } from "./object-inventory";

function mesh(name: string, positions: readonly (readonly [number, number, number] | null)[]): InstancedMesh {
  const m = new InstancedMesh(new BoxGeometry(2, 2, 2), new MeshBasicMaterial(), positions.length);
  m.name = name;
  positions.forEach((p, k) => m.setMatrixAt(k, p ? new Matrix4().makeTranslation(p[0], p[1], p[2]) : new Matrix4().makeScale(0, 0, 0)));
  return m;
}

describe("object inventory", () => {
  it("reads kind and variant from the structure mesh names", () => {
    expect(parseStructureName("structures:car")).toEqual({ kind: "car", variant: null });
    expect(parseStructureName("structures:car:car_sedan")).toEqual({ kind: "car", variant: "car_sedan" });
    expect(parseStructureName("structures:recipe:shark")).toEqual({ kind: "recipe:shark", variant: null });
    expect(parseStructureName("structures:recipe:shark:look1")).toEqual({ kind: "recipe:shark", variant: "look1" });
    expect(parseStructureName("terrain")).toBeNull();
  });

  it("skips hidden slots (scale 0)", () => {
    const m = mesh("structures:tree", [[0, 0, 0], null, [3, 0, 0]]);
    expect(shownInstances(m.instanceMatrix.array, m.count)).toEqual([0, 2]);
  });

  it("lists every kind with shown instances, sorted, and leaves empty ones out", () => {
    const root = new Group();
    root.add(mesh("structures:tree", [[0, 0, 0], [1, 0, 0]]), mesh("structures:car:car_suv", [[2, 0, 0]]), mesh("structures:car", [null]), mesh("ground", [[0, 0, 0]]));
    expect(inventoryOf(root)).toEqual([
      { id: "structures:car:car_suv", kind: "car", variant: "car_suv", count: 1 },
      { id: "structures:tree", kind: "tree", variant: null, count: 2 },
    ]);
  });

  it("focuses the n-th shown instance in world coordinates, wrapping round, with its size", () => {
    const root = new Group();
    root.position.set(10, 0, 0);
    root.scale.setScalar(2);
    root.add(mesh("structures:tree", [[1, 0, 0], null, [0, 0, 5]]));
    root.updateMatrixWorld(true);
    expect(focusOf(root, "structures:tree", 0)).toMatchObject({ x: 12, y: 0, z: 0 });
    expect(focusOf(root, "structures:tree", 1)).toMatchObject({ x: 10, z: 10 });
    expect(focusOf(root, "structures:tree", 2)).toMatchObject({ x: 12 });
    expect(focusOf(root, "structures:tree", -1)).toMatchObject({ z: 10 });
    expect(focusOf(root, "structures:tree", 0)!.radius).toBeCloseTo(Math.sqrt(3) * 2);
    expect(focusOf(root, "structures:none", 0)).toBeNull();
  });
});
