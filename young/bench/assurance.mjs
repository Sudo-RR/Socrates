import { solid, geometry, blank } from "./solid.mjs";
import { thermalFields, thermalDefault, refinement } from "./thermal.mjs";
import { controlFields, controlDefault, transient } from "./control.mjs";
import { opticsFields, opticalDefault, optics } from "./interference.mjs";
export const groups = {
  CAD: geometry,
  Thermal: thermalFields,
  Control: controlFields,
  Optics: opticsFields,
};
export const initial = {
  ...blank,
  ...thermalDefault,
  ...controlDefault,
  ...opticalDefault,
};
export const format = "lab.interferometer/1";
export function evaluate(d) {
  if (
    !d ||
    Object.keys(d).length !== Object.keys(initial).length ||
    Object.keys(initial).some((k) => !Object.hasOwn(d, k))
  )
    throw Error("Missing or unknown design fields");
  const shape = solid(d),
    thermal = refinement(d),
    control = transient(d),
    light = optics(d, control.rows);
  const warnings = [];
  if (!thermal.within) warnings.push("Steady mesh check outside tolerance");
  if (control.transitions.some((e) => e.to === "Tripped"))
    warnings.push("Temperature trip latched");
  if (light.step >= Math.PI)
    warnings.push(
      "Phase steps reach π. Reduce the sample period or heater power.",
    );
  if (!(light.series[0].visibility > 0.01))
    warnings.push("No usable two-arm modulation");
  if (!d.power) warnings.push("No thermal excitation");
  if (d.target >= d.trip && d.control !== "Constant")
    warnings.push("Setpoint reaches or exceeds trip threshold");
  return { shape, thermal, control, light, warnings };
}
export function project(d) {
  evaluate(d);
  return { format, design: structuredClone(d) };
}
export function parse(raw) {
  if (typeof raw !== "string" || raw.length > 64000)
    throw Error("Project exceeds 64 kB");
  const p = JSON.parse(raw);
  if (p?.format !== format || Object.keys(p).length !== 2)
    throw Error("Expected a design without proof or execution fields");
  return project(p.design).design;
}
const obligations = [
  [
    "G1",
    "Solid",
    [],
    ["CAD"],
    "Accept exactly dimensioned, coaxial stocks with positive lengths and the specified minimum wall and flange projection. Preserve mm to SI scaling without overflow.",
  ],
  [
    "T1",
    "Heat",
    ["G1"],
    ["Thermal"],
    "For positive coefficients and time step show the assembled discrete operator has positive elimination pivots. Bound numerical error separately.",
  ],
  [
    "T2",
    "Expansion",
    ["T1"],
    [],
    "Bound axial displacement from the same temperature field and element lengths under the free expansion assumption.",
  ],
  [
    "C1",
    "Feedback",
    ["T1"],
    ["Control"],
    "Prove causal sampling and bounded output. A latched trip forbids further heater commands through the final tick.",
  ],
  [
    "O1",
    "Interference",
    ["T2", "C1"],
    ["Optics"],
    "Preserve round trip phase scaling and bound normalized intensity in [0,1] including the central sinc limit.",
  ],
  [
    "A1",
    "Study",
    ["O1"],
    [],
    "Bind the exact objective, trajectory and sampling assumptions. Block phase inference on missing contrast, undersampling or interrupted acquisition.",
  ],
];
export async function packet(d, build) {
  const result = evaluate(d),
    claims = [],
    ids = {};
  for (const [id, component, requires, inputs, statement] of obligations) {
    const values = inputs.flatMap((g) =>
      Object.keys(groups[g])
        .concat(g === "Control" ? ["program"] : [])
        .map((k) => [k, d[k]]),
    );
    const bytes = new TextEncoder().encode(
      JSON.stringify([
        format,
        build,
        id,
        statement,
        values,
        requires.map((x) => ids[x]),
      ]),
    );
    const key = Array.from(
      new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
      (x) => x.toString(16).padStart(2, "0"),
    ).join("");
    ids[id] = key;
    claims.push({
      id,
      component,
      requires,
      values,
      statement,
      key,
      status: "pending",
    });
  }
  return {
    format: "lab.review/1",
    build,
    study: project(d),
    claims,
    warnings: result.warnings,
    objective:
      "Predict displacement-dependent optical modulation under thermal feedback",
    authority:
      "None. Synthetic study, no Rust implementation or proof attached.",
    assumptions: [
      "1D conduction with lumped mass and uniform distributed loss",
      "Unrestrained linear axial expansion",
      "Ideal equal-loss mirrors, same-port return, rectangular pupils, paraxial thin lens",
      "Sampled feedback. No hardware, uncertainty model or empirical inference.",
    ],
  };
}
