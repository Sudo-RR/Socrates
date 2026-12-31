// The part catalogue owns port definitions and visual envelopes. Files cannot supply code.
import { validateProject, createStore } from "../../platform/project.mjs";
import { ordered } from "./study.mjs";
export const catalog = {
  laser: ["Laser", "source", null, "nm", [120, 60, 60]],
  slits: ["Double slit", "optic", "nm", "nm", [20, 110, 90]],
  lens: ["Lens", "optic", "nm", "nm", [32, 110, 110]],
  filter: ["Filter", "optic", "nm", "nm", [20, 96, 96]],
  sensor: ["Detector", "detector", "nm", null, [60, 135, 120]],
  drive: ["AC source", "source", null, "V", [100, 80, 80]],
  lowpass: ["RC low-pass", "controller", "V", "V", [130, 35, 88]],
  scope: ["Scope", "scope", "V", null, [128, 92, 75]],
};
export function part(type, n, x) {
  const [label, kind, input, output] = catalog[type];
  const id = type + "_" + n;
  return {
    entity: { id, label, kind, position: [x / 1000, 0, 0] },
    block: {
      id: "b_" + id,
      entity: id,
      inputs: input ? [{ id: "in", unit: input }] : [],
      outputs: output ? [{ id: "out", unit: output }] : [],
    },
  };
}
export const wire = (a, b) => ({
  from: "b_" + a + ":out",
  to: "b_" + b + ":in",
});
export function template(rc = false) {
  const parts = rc
    ? [part("drive", 1, 0), part("lowpass", 2, 300), part("scope", 3, 600)]
    : [part("laser", 1, 0), part("slits", 2, 250), part("sensor", 3, 1000)];
  return {
    version: 1,
    name: rc ? "RC filter" : "Young optical path",
    entities: parts.map((p) => p.entity),
    blocks: parts.map((p) => p.block),
    links: parts.slice(1).map((p, i) => wire(parts[i].entity.id, p.entity.id)),
    theory: [],
  };
}
export const typeOf = (e) => e.id.split("_")[0];
export function validateAssembly(p) {
  validateProject(p);
  if (
    p.theory.length ||
    p.entities.length > 32 ||
    p.entities.length !== p.blocks.length
  )
    throw Error("Expected up to 32 catalogue parts and no attached claims");
  for (const [i, e] of p.entities.entries()) {
    const type = typeOf(e);
    if (
      !Object.hasOwn(catalog, type) ||
      !/^\w+_[1-9]\d{0,4}$/.test(e.id) ||
      e.id.split("_").length !== 2
    )
      throw Error("Unknown part");
    const { block, entity } = part(type, e.id.split("_")[1], 0);
    if (
      e.kind !== entity.kind ||
      !e.label.trim() ||
      e.label.length > 40 ||
      e.position.some(
        (x) =>
          Math.abs(x) > 5 || Math.abs(x * 1000 - Math.round(x * 1000)) > 1e-8,
      )
    )
      throw Error("Use whole mm within ±5000 and a name of 1–40 characters");
    const b = p.blocks[i];
    if (
      b.id !== block.id ||
      b.entity !== e.id ||
      ["inputs", "outputs"].some(
        (k) =>
          b[k].length !== block[k].length ||
          b[k].some(
            (v, j) => v.id !== block[k][j].id || v.unit !== block[k][j].unit,
          ),
      )
    )
      throw Error("Catalogue binding or port mismatch");
  }
  ordered(p.blocks, p.links);
  return p;
}
export function editor() {
  const store = createStore(template());
  return {
    get: store.get,
    subscribe: store.subscribe,
    undo: store.undo,
    redo: store.redo,
    load(p) {
      store.replace(validateAssembly(p));
    },
    edit(fn) {
      store.edit((p) => {
        fn(p);
        validateAssembly(p);
      });
    },
  };
}
export function envelopePairs(p) {
  const hits = [];
  for (const [i, a] of p.entities.entries())
    for (const b of p.entities.slice(i + 1)) {
      if (
        a.position.every(
          (v, j) =>
            Math.abs(v - b.position[j]) * 2000 + 1e-8 <
            catalog[typeOf(a)][4][j] + catalog[typeOf(b)][4][j],
        )
      )
        hits.push([a.id, b.id]);
    }
  return hits;
}
function chain(p, types) {
  validateAssembly(p);
  const parts = types.map((t) => p.entities.find((e) => typeOf(e) === t));
  if (
    parts.some((x) => !x) ||
    p.entities.length !== types.length ||
    p.links.length !== types.length - 1 ||
    parts
      .slice(1)
      .some(
        (e, i) =>
          !p.links.some(
            (l) =>
              l.from === wire(parts[i].id, e.id).from &&
              l.to === wire(parts[i].id, e.id).to,
          ),
      )
  )
    throw Error(
      "Connect exactly " + types.map((t) => catalog[t][0]).join(" → "),
    );
  if (envelopePairs(p).length)
    throw Error("Resolve overlapping part envelopes");
  return parts;
}
export function opticalRail(p) {
  const [laser, mask, sensor] = chain(p, ["laser", "slits", "sensor"]);
  if (
    [laser, mask, sensor].some((e) => e.position[1] || e.position[2]) ||
    laser.position[0] !== 0 ||
    mask.position[0] !== 0.25
  )
    throw Error("Align to X at 0 and 250 mm with Y = Z = 0");
  const distance = Math.round(sensor.position[0] * 1000) - 250;
  if (![200, 750, 990, 3000].includes(distance))
    throw Error("Use detector X = 450, 1000, 1240 or 3250 mm");
  return distance;
}
export function netlist(p, r, c) {
  chain(p, ["drive", "lowpass", "scope"]);
  if (![r, c].every((n) => Number.isInteger(n) && n >= 1 && n <= 1e9))
    throw Error("R and C must be integers in 1–10⁹");
  return [
    "* Virtual RC study - ideal source and unloaded output",
    "V1 vin 0 AC 1",
    "R1 vin vout " + r,
    "C1 vout 0 " + c + "p",
    ".ac dec 50 1 1e9",
    ".print ac vm(vout) vp(vout)",
    ".end",
    "",
  ].join("\n");
}
