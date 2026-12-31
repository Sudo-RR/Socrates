import { check } from "./solid.mjs";
import { mesh } from "./thermal.mjs";
export const controlFields = {
  control: ["Controller", ["PI", "Relay", "Constant"]],
  sensor: ["Feedback tap", ["Tip", "Shoulder"]],
  target: ["Setpoint rise · K", 0.5, 30, 0.5],
  kp: ["Kp · W/K", 0.1, 10, 0.1],
  ki: ["Ki · W/(K s)", 0, 0.5, 0.005],
  band: ["Relay band · K", 0.1, 3, 0.1],
  trip: ["Latched stop · K", 1, 60, 0.5],
  period: ["Sample · s", 0.5, 5, 0.5],
};
export const controlDefault = {
  control: "PI",
  sensor: "Tip",
  target: 4,
  kp: 2,
  ki: 0.04,
  band: 0.3,
  trip: 15,
  period: 0.5,
  program: ["Hold"],
};
export const actions = ["Hold", "Ramp", "Cool", "Half"];
export function diagram(d) {
  if (
    !Array.isArray(d.program) ||
    !d.program.length ||
    d.program.length > 8 ||
    d.program.some((a) => !actions.includes(a)) ||
    d.period * d.program.length > d.time
  )
    throw Error("Use 1–8 stages with at least one sample each");
  check(controlFields, d);
  return [
    {
      group: "Regulator",
      nodes: ["Reference", "Error", d.control, "Limiter"],
      units: ["K", "K", "W", "W"],
    },
    {
      group: "Plant",
      nodes: ["Heater", "Conduction", "Expansion"],
      units: ["W", "K", "µm"],
    },
    {
      group: "Feedback",
      nodes: [d.sensor, "Unit delay", "Error"],
      units: ["K", "K", "K"],
      connected: d.control !== "Constant",
    },
  ];
}
// Each tick senses the previous thermal state. The trip always reads the tip.
export function transient(d) {
  const graph = diagram(d),
    m = mesh(d);
  let u = m.x.map(() => 0),
    integral = 0,
    on = false,
    phase = "Idle";
  const rows = [],
    transitions = [];
  for (let t = 0; ; ) {
    const measured = d.sensor === "Tip" ? u.at(-1) : u[d.elements];
    const cursor = (t * d.program.length) / d.time;
    const stage = Math.min(d.program.length - 1, Math.floor(cursor));
    const action = d.program[stage];
    const factor =
      action === "Ramp"
        ? cursor - stage
        : action === "Half"
          ? 0.5
          : action === "Cool"
            ? 0
            : 1;
    const setpoint = d.target * factor;
    const error = setpoint - measured;
    let watts = d.power * factor;
    if (d.control === "PI") {
      const candidate = integral + d.ki * error * d.period;
      const raw = d.kp * error + candidate;
      if ((raw <= d.power || error < 0) && (raw >= 0 || error > 0))
        integral = candidate;
      watts = Math.min(d.power, Math.max(0, d.kp * error + integral));
    } else if (d.control === "Relay") {
      if (Math.abs(error) > d.band) on = error > 0;
      watts = on ? d.power : 0;
    }
    if (action === "Cool") {
      integral = 0;
      on = false;
      watts = 0;
    }
    const next =
      phase === "Tripped" || u.at(-1) >= d.trip
        ? "Tripped"
        : t === d.time
          ? "Complete"
          : watts === 0
            ? "Cooling"
            : Math.abs(error) <= d.band
              ? "Tracking"
              : "Heating";
    if (next !== phase) {
      transitions.push({ t, from: phase, to: next });
      phase = next;
    }
    if (phase === "Tripped" || phase === "Complete") watts = 0;
    rows.push({
      field: u.map((x) => x + d.base),
      t,
      phase,
      watts,
      measured,
      stage,
      action,
      setpoint,
      tip: u.at(-1) + d.base,
      movement: m.movement(u),
    });
    if (t === d.time) break;
    const dt = Math.min(d.period, d.time - t);
    u = m.advance(u, watts, dt);
    t += dt;
  }
  return { graph, rows, transitions, field: u.map((x) => x + d.base), x: m.x };
}
