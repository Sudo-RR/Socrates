import { Lab } from "../../eac/runtime.mjs";
export const inventory = {
  distance_mm: [200, 750, 990, 3000],
  separation_um: [248, 400],
  slit_um: [40],
  pitch_um: [200, 100, 50],
};
const devices = ["rail", "mask", "laser", "detector"];
export const capabilities = {
  devices,
  inventory,
  range_nm: [400, 700],
  max_detections: 100000,
  screen_um: 30000,
};
function requireThat(ok, why) {
  if (!ok) throw Error(why);
}
function shape(obj, keys) {
  requireThat(
    obj &&
      Object.keys(obj).sort().join("|") === [...keys].sort().join("|") &&
      keys.every((k) => Object.hasOwn(obj, k)),
    "Unexpected or missing fields",
  );
}
function range(n, a, b) {
  return Number.isSafeInteger(n) && n >= a && n <= b;
}
export function equipment(site = "rail") {
  if (site === "rail") return structuredClone(inventory);
  if (site === "fixed")
    return {
      distance_mm: [990],
      separation_um: [248],
      slit_um: [40],
      pitch_um: [50],
    };
  throw Error("Unknown instrument");
}
export function compile(module, spec, proposal, site = "rail") {
  const inventory = equipment(site);
  shape(spec, [
    "version",
    "objective",
    "wavelengths_nm",
    "batch",
    "minimum_peak_counts",
    "seed",
    "budget_detected",
  ]);
  const {
    wavelengths_nm: ws,
    batch,
    budget_detected: budget,
    minimum_peak_counts: peak,
    seed,
  } = spec;
  requireThat(
    spec.version === 1 && spec.objective === "fringe-spacing-vs-wavelength",
    "Unsupported objective",
  );
  requireThat(
    Array.isArray(ws) &&
      range(ws.length, 2, 8) &&
      new Set(ws).size === ws.length &&
      ws.every((w) => range(w, ...capabilities.range_nm)),
    "Unsupported wavelengths",
  );
  requireThat(
    range(batch, 100, 1000) &&
      range(budget, batch * ws.length, capabilities.max_detections) &&
      range(peak, 1, 100000) &&
      range(seed, 1, 4294967287),
    "Invalid batch, budget, threshold or seed",
  );
  const rust = new WebAssembly.Instance(module).exports;
  const keys = Object.keys(inventory);
  const candidates = keys.reduce(
    (xs, k) => xs.flatMap((x) => inventory[k].map((v) => ({ ...x, [k]: v }))),
    [{}],
  );
  if (proposal !== undefined) shape(proposal, keys);
  const valid = candidates.filter((c) =>
    ws.every(
      (w) =>
        rust.configure(w, ...keys.map((k) => c[k]), 20, seed, 0) === 0 &&
        rust.metric(1) >= 8 &&
        rust.metric(2) >= 8 &&
        rust.metric(2) < 55,
    ),
  );
  const setup =
    proposal === undefined
      ? valid[0]
      : valid.find((c) => keys.every((k) => c[k] === proposal[k]));
  requireThat(setup, "No compatible setup for this sweep");
  const steps = [];
  function add(id, uses, i = null) {
    steps.push({ id, uses, i, after: steps.length ? [steps.at(-1).id] : [] });
  }
  add("mount", devices);
  add("calibrate", ["detector", "laser"]);
  ws.forEach((_, i) => {
    add("tune-" + i, ["laser"], i);
    add("collect-" + i, devices, i);
    add("analyse-" + i, ["detector"], i);
  });
  return {
    site,
    source: proposal === undefined ? "local-search" : "external",
    setup,
    steps,
    cap: Math.floor(budget / ws.length / batch) * batch,
  };
}
export function campaign(
  module,
  input,
  proposal,
  { site = "rail", dark = 0, validFor = input.budget_detected } = {},
) {
  const spec = structuredClone(input),
    plan = compile(module, spec, proposal, site),
    lab = new Lab(devices);
  const r = new WebAssembly.Instance(module).exports;
  const { setup, cap } = plan;
  const ok = (n) => requireThat(n === 1, "Instrument interlock");
  requireThat(
    range(dark, 0, 100000) && range(validFor, 1, 100000),
    "Invalid calibration",
  );
  const job = lab.submit("sweep", plan.steps, spec.budget_detected, {
    stop: () => r.disarm(),
    step(s, j, charge) {
      const i = s.i,
        w = spec.wavelengths_nm[i],
        seed = spec.seed + i;
      switch (s.id.split("-")[0]) {
        case "mount":
          if (site === "fixed") ok(r.mount_fixed());
          else ok(r.mount(...Object.values(setup)));
          break;
        case "calibrate":
          ok(r.calibrate(dark, validFor));
          j.events.push({ tick: lab.tick, dark, validFor });
          break;
        case "tune":
          ok(r.tune(w, seed));
          j.current = { w, seed, n: 0, expected_mm: r.metric(0) };
          break;
        case "collect": {
          const c = j.current;
          requireThat(j.spent + spec.batch <= validFor, "Calibration expired");
          charge(spec.batch);
          ok(r.expose(spec.batch));
          c.n += spec.batch;
          c.bins = Array.from({ length: r.metric(3) }, (_, k) => r.count(k));
          const peak = Math.max(...c.bins);
          const action =
            peak >= spec.minimum_peak_counts
              ? "threshold"
              : c.n >= cap
                ? "cap"
                : "continue";
          j.events.push({ tick: lab.tick, w, peak, action, spent: j.spent });
          if (action === "continue") return false;
          c.reason = action;
          break;
        }
        case "analyse":
          j.results.push({ ...j.current, estimated_mm: r.estimate_mm() });
          delete j.current;
          break;
        default:
          throw Error("Unknown operation");
      }
      return true;
    },
  });
  return {
    lab,
    job,
    trace: () => ({
      simulation: true,
      spec,
      plan,
      job,
      online: Object.fromEntries(
        [...lab.devices].map(([k, v]) => [k, v.online]),
      ),
    }),
  };
}
