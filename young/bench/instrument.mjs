// Reference policy for a fictional bench. No physical actuation or rated limits.
export const calibration = Object.freeze({
  online: true,
  mounted: true,
  tuned: true,
  interlock: true,
  settled: true,
  dark: 1,
  remaining: 500,
  filter: 100,
  wavelength: 532,
});
const int = (v, a, b) => Number.isSafeInteger(v) && v >= a && v <= b;
export function guard(cmd, state) {
  const { power: u, divisor: k, ms: t, w, l, d, a } = cmd;
  const flags = [];
  if (
    !int(u, 1, 1000) ||
    ![1, 100].includes(k) ||
    !int(t, 1, 500) ||
    !int(w, 400, 700)
  )
    return { flags: ["domain"] };
  if (!int(l, 100, 3980) || !int(d, 100, 796) || !int(a, 5, 90) || d <= a)
    flags.push("travel");
  if (
    ["online", "mounted", "tuned", "interlock", "settled"].some(
      (x) => state[x] !== true,
    )
  )
    flags.push("interlock");
  if (state.filter !== k || state.wavelength !== w) flags.push("readback");
  if (!int(state.dark, 0, 2) || !int(state.remaining, t, 500))
    flags.push("calibration");
  if (4 * u >= 2000 * k) flags.push("irradiance");
  if (4 * u * t >= 50000 * k) flags.push("dose");
  if (8 * u * t >= 30000 * k) flags.push("full-well");
  return {
    flags,
    peak: (4 * u) / k,
    dose: (4 * u * t) / k,
    charge: (8 * u * t) / k,
  };
}
// Integrate synthetic expected charge across a pixel. The peak responsivity
// bound is independent of pitch for this idealized, gain-normalized sensor.
export function frame(cmd, state, offset_um = 0) {
  const result = guard(cmd, state);
  if (result.flags.length) throw Error(result.flags.join(", "));
  const { w, l, d, a, p } = cmd;
  if (![50, 100, 200].includes(p) || !Number.isFinite(offset_um))
    throw Error("Sensor");
  const bins = Array.from({ length: 30000 / p }, (_, i) => {
    let value = 0;
    for (let j = 0; j < 32; j++) {
      const y = (i + (j + 0.5) / 32) * p - 15000 - offset_um;
      const phase = (Math.PI * y) / (w * l);
      const x = a * phase;
      value +=
        (result.charge *
          ((x ? Math.sin(x) / x : 1) * Math.cos(d * phase)) ** 2) /
        32;
    }
    return value;
  });
  return bins;
}
