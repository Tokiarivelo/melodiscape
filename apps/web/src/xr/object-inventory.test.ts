import { BoxGeometry, Group, InstancedMesh, Matrix4, MeshBasicMaterial } from "three";
import { describe, expect, it } from "vitest";
import { inventoryOf, modelFileOf, parseStructureName, shownInstances } from "./object-inventory";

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
      { id: "structures:car:car_suv", kind: "car", variant: "car_suv", count: 1, file: "car_suv" },
      { id: "structures:tree", kind: "tree", variant: null, count: 2, file: "tree" },
    ]);
  });

  it("finds the model file each mesh draws", () => {
    expect(modelFileOf("car", null, {})).toBe("car");
    expect(modelFileOf("car", "car_sedan", {})).toBe("car_sedan");
    expect(modelFileOf("recipe:shark", null, {})).toBe("shark");
    expect(modelFileOf("recipe:shark", "look1", {})).toBe("shark");
    expect(modelFileOf("building", "3", { 0: "city_glass_tower", 3: "city_shop" })).toBe("city_shop");
    expect(modelFileOf("building", null, { 0: "city_glass_tower" })).toBe("city_glass_tower");
    expect(modelFileOf("building", "5", {})).toBeNull();
    expect(modelFileOf("spike", null, {})).toBeNull();
  });
});
