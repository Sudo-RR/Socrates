import { solid, check } from "./solid.mjs";
// Illustrative constant coefficients in SI. Not calibrated material data.
export const materials = {
  Aluminium: { k: 205, rho: 2700, cp: 900, alpha: 23e-6 },
  Steel: { k: 45, rho: 7850, cp: 470, alpha: 12e-6 },
  Copper: { k: 390, rho: 8960, cp: 385, alpha: 17e-6 },
};
export const thermalFields = {
  material: ["Material", Object.keys(materials)],
  base: ["Fixed base · °C", 0, 40, 1],
  power: ["Tip heater · W", 0, 15, 0.1],
  loss: ["Distributed loss · W/(m K)", 0, 5, 0.1],
  elements: ["Elements per segment", 4, 64, 1],
  time: ["Duration · s", 10, 900, 1],
};
export const thermalDefault = {
  material: "Aluminium",
  base: 20,
  power: 6,
  loss: 0.5,
  elements: 12,
  time: 240,
};
// Linear 1D finite elements, lumped heat capacity and sink. Temperature rise above the base.
export function mesh(d, n = d.elements) {
  check(thermalFields, d);
  const { k, rho, cp, alpha } = materials[d.material];
  const segments = solid(d).segments;
  const x = [0],
    g = [],
    mass = [0],
    weights = [0];
  for (const s of segments) {
    const dx = s.length / n;
    for (let i = 0; i < n; i++) {
      const m = rho * cp * s.area * dx * 0.5;
      mass[mass.length - 1] += m;
      mass.push(m);
      weights[weights.length - 1] += dx / 2;
      weights.push(dx / 2);
      x.push(x.at(-1) + dx);
      g.push((k * s.area) / dx);
    }
  }
  function advance(old, power, dt = Infinity) {
    const a = [0],
      b = [0],
      rise = [0];
    for (let i = 1; i < x.length; i++) {
      const left = g[i - 1],
        right = g[i] || 0,
        v = mass[i] / dt;
      const diag = left + right + v + weights[i] * d.loss - left * a[i - 1];
      if (!(diag > 0)) throw Error("Singular thermal system");
      a[i] = right / diag;
      b[i] =
        (left * b[i - 1] + v * old[i] + (i === g.length ? power : 0)) / diag;
    }
    for (let i = g.length; i > 0; i--)
      rise[i] = b[i] + a[i] * (rise[i + 1] || 0);
    if (!rise.every(Number.isFinite)) throw Error("Non-finite thermal result");
    return rise;
  }
  function movement(u) {
    return alpha * 1e6 * u.reduce((sum, v, i) => sum + v * weights[i], 0);
  }
  return { x, g, mass, weights, advance, movement };
}
export function steady(d, n = d.elements) {
  const m = mesh(d, n),
    u = m.advance(
      m.x.map(() => 0),
      d.power,
    );
  const residual =
    d.power -
    m.g[0] * u[1] -
    u.reduce((sum, v, i) => sum + v * d.loss * m.weights[i], 0);
  return {
    x: m.x,
    temperature: u.map((t) => t + d.base),
    tip: u.at(-1) + d.base,
    movement: m.movement(u),
    residual,
  };
}
export function refinement(d) {
  const levels = [1, 2, 4].map((k) => steady(d, d.elements * k));
  const a = levels.at(-1),
    b = levels[1];
  const change = Math.abs(a.tip - b.tip);
  return {
    levels,
    change,
    within: change <= 0.01 && levels.every((l) => Math.abs(l.residual) < 1e-7),
  };
}
