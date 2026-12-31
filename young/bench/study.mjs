// Data-only authoring and simulation adapter. Never authorizes hardware.
import { youngProject, validateProject } from "../../platform/project.mjs";
import { compile, equipment } from "./campaign.mjs";
const copy = structuredClone;
function check(ok, message) {
  if (!ok) throw Error(message);
}
function exact(o, keys) {
  check(
    o &&
      Object.getPrototypeOf(o) === Object.prototype &&
      Object.keys(o).length === keys.length &&
      keys.every((k) => Object.hasOwn(o, k)),
    "Unexpected or missing fields",
  );
}
export function ordered(blocks, links) {
  const pending = new Set(blocks.map((b) => b.id)),
    order = [];
  while (pending.size) {
    const next = [...pending]
      .filter(
        (id) =>
          !links.some(
            (l) =>
              l.to.split(":")[0] === id && pending.has(l.from.split(":")[0]),
          ),
      )
      .sort()[0];
    check(next, "Unsupported feedback loop");
    order.push(next);
    pending.delete(next);
  }
  return order;
}
export function candidates() {
  return Object.entries(equipment()).reduce(
    (rows, [k, vs]) =>
      rows.flatMap((row) => vs.map((v) => ({ ...row, [k]: v }))),
    [{}],
  );
}
export function draft(objective, setup) {
  const project = copy(youngProject);
  project.entities[2].position[0] = 0.25 + setup.distance_mm / 1000;
  return {
    schema: "young.study/1",
    objective: copy(objective),
    setup: copy(setup),
    project,
  };
}
export function validate(data) {
  exact(data, ["schema", "objective", "setup", "project"]);
  check(data.schema === "young.study/1", "Unsupported study version");
  const { project: p, setup: s, objective: o } = data;
  validateProject(p);
  exact(s, Object.keys(equipment()));
  for (const [key, values] of Object.entries(equipment()))
    check(values.includes(s[key]), "Unavailable " + key);
  exact(o, [
    "version",
    "objective",
    "wavelengths_nm",
    "budget_detected",
    "batch",
    "minimum_peak_counts",
    "seed",
  ]);
  check(
    o.version === 1 && o.objective === "fringe-spacing-vs-wavelength",
    "Unknown objective",
  );
  check(
    Array.isArray(o.wavelengths_nm) &&
      o.wavelengths_nm.length >= 2 &&
      o.wavelengths_nm.length <= 8 &&
      new Set(o.wavelengths_nm).size === o.wavelengths_nm.length &&
      o.wavelengths_nm.every(
        (w) => Number.isInteger(w) && w >= 400 && w <= 700,
      ),
    "Use 2–8 distinct whole wavelengths between 400 and 700 nm",
  );
  for (const [v, lo, hi] of [
    [o.batch, 100, 1000],
    [o.budget_detected, o.batch * o.wavelengths_nm.length, 100000],
    [o.minimum_peak_counts, 1, 100000],
    [o.seed, 1, 4294967287],
  ])
    check(
      Number.isInteger(v) && v >= lo && v <= hi,
      "Invalid budget, batch, threshold or seed",
    );
  const expected = draft(o, s).project;
  // This adapter accepts only the known device and theory bindings. Disconnected drafts are editable.
  for (const key of ["entities", "blocks", "theory"])
    check(
      canonical(p[key]) === canonical(expected[key]),
      "Unsupported " + key + " or inconsistent geometry",
    );
  ordered(p.blocks, p.links);
  check(
    p.links.every((l) =>
      expected.links.some((e) => l.from === e.from && l.to === e.to),
    ),
    "Unsupported optical path",
  );
  return data;
}
export function canonical(x) {
  if (Array.isArray(x)) return "[" + x.map(canonical).join(",") + "]";
  if (x && typeof x === "object")
    return (
      "{" +
      Object.keys(x)
        .sort()
        .map((k) => JSON.stringify(k) + ":" + canonical(x[k]))
        .join(",") +
      "}"
    );
  return JSON.stringify(x);
}
export function parseStudy(raw) {
  check(
    typeof raw === "string" && raw.length <= 64000,
    "Study exceeds 64k characters",
  );
  return validate(JSON.parse(raw));
}
export function editStudy(data, fn) {
  const d = copy(data);
  fn(d);
  d.project.entities[2].position[0] = 0.25 + d.setup.distance_mm / 1000;
  return validate(d);
}
export function history(initial) {
  const past = [],
    future = [];
  let current = copy(validate(initial));
  return {
    get value() {
      return copy(current);
    },
    get canUndo() {
      return !!past.length;
    },
    get canRedo() {
      return !!future.length;
    },
    commit(d) {
      const next = copy(validate(d));
      if (canonical(current) === canonical(next)) return;
      past.push(current);
      if (past.length > 100) past.shift();
      future.length = 0;
      current = next;
    },
    undo() {
      if (past.length) {
        future.push(current);
        current = past.pop();
      }
    },
    redo() {
      if (future.length) {
        past.push(current);
        current = future.pop();
      }
    },
  };
}
export function survey(module, data) {
  validate(data);
  const r = new WebAssembly.Instance(module).exports;
  return candidates().map((setup) => {
    const { distance_mm: l, separation_um: d, slit_um: a, pitch_um: p } = setup;
    const points = data.objective.wavelengths_nm.map((w) => {
      const blocked = r.configure(w, l, d, a, p, 20, data.objective.seed, 0);
      return {
        w,
        blocked,
        spacing: r.metric(0),
        pixels: r.metric(1),
        periods: r.metric(2),
      };
    });
    return {
      setup,
      points,
      compatible: points.every(
        (x) => !x.blocked && x.pixels >= 8 && x.periods >= 8 && x.periods < 55,
      ),
    };
  });
}
export function preview(module, data) {
  validate(data);
  check(
    data.project.links.length === youngProject.links.length,
    "Reconnect both optical links",
  );
  return compile(module, data.objective, data.setup);
}
export const contracts = [
  [
    "laser",
    "Source",
    "Wavelength limits, tuning and settled state",
    "V5 E1 E5",
  ],
  [
    "slits",
    "Aperture",
    "Slit width, separation and mechanical travel",
    "V1 V5 V7",
  ],
  [
    "ccd",
    "Detector",
    "Pitch, coverage, calibration, exposure and charge",
    "V2 V3 E2 E6",
  ],
  [
    "setup",
    "Design",
    "Preserve intent and refine to Young.robust_design",
    "V1 V2 V3 V4 V5 V6 V7 V8",
  ],
  [
    "execution",
    "Execution",
    "Authorize each batch against live state",
    "E1 E2 E3 E4 E5 E6",
  ],
  [
    "dispatch",
    "Orchestration",
    "Dependencies, leases, recovery and budget",
    "O1 O2 O3 O4 O5 O6",
  ],
];
export function request(module, data) {
  const plan = preview(module, data),
    s = data.setup;
  const range = (lo, delta) => ({ lo, hi: lo + delta });
  return {
    format: "young.review/1",
    mode: "simulation-only",
    study: copy(data),
    plan,
    obligations: contracts.map(([component, label, scope, ids]) => ({
      component,
      label,
      scope,
      claims: ids.split(" "),
      status: "pending",
    })),
    designInputs: data.objective.wavelengths_nm.map((w) => ({
      wave_nm: range(w, 2),
      distance_mm: range(s.distance_mm, 20),
      separation_um: range(s.separation_um, 4),
      slit_um: s.slit_um,
      pitch_um: range(s.pitch_um, 6),
      width_um: range(30000, 100),
      events: plan.cap,
    })),
    assumptions: [
      "Coherent paraxial far-field model",
      "Independent closed tolerance intervals",
      "Predicted period is not evidence of visibility",
      "Events are per-wave caps. Early stopping is a separate host decision.",
    ],
    outsideProof: [
      "Campaign search and estimator",
      "Scene and browser bindings",
      "Sampler and drivers",
      "Physical validity",
      "Statistical power and causal interpretation",
    ],
  };
}
