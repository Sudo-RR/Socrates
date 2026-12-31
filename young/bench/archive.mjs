import { validateAssembly } from "./assembly.mjs";
import { plate, dimensions } from "./plate.mjs";
function exact(o, keys) {
  if (
    !o ||
    typeof o !== "object" ||
    Array.isArray(o) ||
    Object.keys(o).length !== keys.length ||
    keys.some((k) => !Object.hasOwn(o, k))
  )
    throw Error("Unknown or missing assembly field");
}
export function archive(data) {
  exact(data, [
    "format",
    "project",
    "layout",
    "resistance",
    "capacitance",
    "coupon",
  ]);
  if (data.format !== "lab.assembly/1")
    throw Error("Unsupported assembly version");
  validateAssembly(data.project);
  exact(
    data.layout,
    data.project.entities.map((e) => e.id),
  );
  for (const xy of Object.values(data.layout))
    if (
      !Array.isArray(xy) ||
      xy.length !== 2 ||
      xy.some((v, i) => !Number.isFinite(v) || v < 0 || v > (i ? 1800 : 1600))
    )
      throw Error("Invalid graph coordinates");
  if (
    ![data.resistance, data.capacitance].every(
      (n) => Number.isInteger(n) && n >= 1 && n <= 1e9,
    )
  )
    throw Error("Invalid R or C");
  exact(
    data.coupon,
    dimensions.map(([k]) => k),
  );
  plate(data.coupon);
  return data;
}
