import { guard, frame, calibration } from "./instrument.mjs";
import { inventory } from "./campaign.mjs";
export const intent = {
  waves: [650, 450, 532],
  target: 1600,
  tolerance: 500,
  events: 5000,
  budget: 15000,
};
export const safe = { power: 100, divisor: 100, ms: 10 };
export const examples = [
  {
    title: "Undersampled",
    request: { ...intent, waves: [532] },
    proposal: { ...safe, setup: { l: 200, d: 400, p: 200 } },
  },
  {
    title: "Overexposure",
    request: intent,
    proposal: { power: 1000, divisor: 1, ms: 500 },
  },
  { title: "Corrected sweep", request: intent, proposal: safe },
];
const integer = (x, a, b) => Number.isSafeInteger(x) && x >= a && x <= b;
function keys(x, names) {
  return (
    x &&
    typeof x === "object" &&
    !Array.isArray(x) &&
    Object.keys(x).every((k) => names.includes(k))
  );
}
export function select(w, target, tolerance, events, fixed) {
  if (
    !integer(w, 400, 700) ||
    !integer(target, 1, 30000) ||
    !integer(tolerance, 0, 30000) ||
    !integer(events, 1, 100000)
  )
    return { error: "domain" };
  if (
    fixed !== undefined &&
    (!keys(fixed, ["l", "d", "p"]) ||
      !inventory.distance_mm.includes(fixed.l) ||
      !inventory.separation_um.includes(fixed.d) ||
      !inventory.pitch_um.includes(fixed.p))
  )
    return { error: "inventory" };
  for (const l of inventory.distance_mm)
    for (const d of inventory.separation_um)
      for (const p of inventory.pitch_um) {
        if (fixed && (fixed.l !== l || fixed.d !== d || fixed.p !== p))
          continue;
        const lo = w * l,
          hi = (w + 2) * (l + 20);
        const error =
          4 * (p + 6) * (d + 4) > lo
            ? "sampling"
            : 5 * hi > 30000 * d
              ? "coverage"
              : 8 * (p + 6) * (d + 4) > lo || 8 * hi > 30000 * d
                ? "precision"
                : Math.max(0, target - tolerance) * (d + 4) > lo ||
                    hi > (target + tolerance) * d
                  ? "spacing"
                  : null;
        if (!error) return { w, l, d, p, a: 40, events };
        if (fixed) return { error, w, l, d, p, pixels: lo / (d * p) };
      }
  return { error: "infeasible" };
}
export function trial(
  module,
  request,
  proposal,
  {
    readback = (cmd) => ({
      ...calibration,
      wavelength: cmd.w,
      filter: cmd.divisor,
    }),
    offset = 0,
  } = {},
) {
  const trace = {
    simulation: true,
    verified: false,
    request,
    proposal,
    steps: [],
    frames: [],
    spent: 0,
  };
  const reject = (...flags) => ({ ...trace, status: "blocked", flags });
  if (
    !keys(request, Object.keys(intent)) ||
    !keys(proposal, ["power", "divisor", "ms", "setup"])
  )
    return reject("schema");
  const { waves, target, tolerance, events, budget } = request;
  if (
    !Array.isArray(waves) ||
    !integer(waves.length, 1, 8) ||
    !integer(budget, 1, 100000)
  )
    return reject("domain");
  const plans = waves.map((w, index) => ({
    ...select(w, target, tolerance, events, proposal.setup),
    index,
  }));
  trace.plans = plans;
  const bad = plans.find((x) => x.error);
  if (bad) return reject(bad.error);
  if (events * waves.length > budget) return reject("budget");
  const r = new WebAssembly.Instance(module).exports;
  let last = null,
    remaining = 500;
  for (const plan of plans.slice().sort((a, b) => a.w - b.w)) {
    const { w, l, d, p, a, index } = plan;
    const cmd = { ...proposal, ...plan };
    if (w !== last) trace.steps.push("tune " + w, "settle");
    trace.steps.push("position " + l);
    const state = readback({ ...cmd });
    const live = { ...state, remaining: Math.min(remaining, state.remaining) };
    const check = guard(cmd, live);
    trace.steps.push({ index, cmd, live, check });
    if (check.flags.length) return reject(...check.flags);
    if (
      !r.mount(l, d, a, p) ||
      !r.calibrate(live.dark, events) ||
      !r.tune(w, 42 + index)
    )
      return reject("rust-interlock");
    const expected = frame(cmd, live);
    const response = frame(cmd, live, offset);
    const counts = response.map(Math.round);
    const peak = Math.max(...counts);
    const electrons = counts.reduce((a, b) => a + b, 0);
    if (electrons > budget - trace.spent || electrons > events)
      return reject("frame-budget");
    remaining -= cmd.ms;
    trace.spent += electrons;
    trace.steps.push("expose " + w);
    const delta = Math.sqrt(
      counts.reduce((v, x, i) => v + (x - expected[i]) ** 2, 0) / counts.length,
    );
    const fullFrameContrast =
      peak === 0
        ? null
        : (peak - Math.min(...counts)) / (peak + Math.min(...counts));
    trace.frames.push({
      w,
      p,
      counts,
      electrons,
      peak,
      fullFrameContrast,
      rms: delta,
      drift: delta > 5,
      model_mm: r.metric(0),
    });
    last = w;
  }
  return {
    ...trace,
    status: trace.frames.some((f) => f.drift || f.peak === 0)
      ? "review"
      : "complete",
    flags: [],
  };
}
