import { check } from "./solid.mjs";
export const opticsFields = {
  wave: ["Wavelength · nm", 400, 750, 1],
  split: ["Splitter R · %", 0, 100, 1],
  angle: ["Arm polarisation · °", 0, 90, 1],
  lens: ["Lens focal length · mm", 50, 500, 1],
  aperture: ["Pupil width · µm", 10, 100, 1],
  offset: ["Pupil separation · µm", 110, 500, 1],
  bias: ["Mirror bias · nm", -1000, 1000, 1],
  arm: ["Return path", ["Both", "Reference only", "Moving only"]],
};
export const opticalDefault = {
  wave: 532,
  split: 50,
  angle: 0,
  lens: 150,
  aperture: 40,
  offset: 250,
  bias: 0,
  arm: "Both",
};
// Same-port Michelson amplitudes after two splitter interactions, ideal return mirrors.
// Two laterally separated rectangular pupils in the front focal plane of a thin lens.
export function readout(d, um, y = 0) {
  const R = d.split / 100,
    a = d.arm === "Moving only" ? 0 : R,
    b = d.arm === "Reference only" ? 0 : 1 - R;
  const phase = (4 * Math.PI * (um * 1000 + d.bias)) / d.wave;
  const spatial = (Math.PI * 1000 * y) / (d.lens * d.wave);
  const z = spatial * d.aperture;
  const envelope = z === 0 ? 1 : (Math.sin(z) / z) ** 2;
  const cross = 2 * a * b * Math.cos((d.angle * Math.PI) / 180);
  const intensity =
    envelope *
    (a * a + b * b + cross * Math.cos(phase + 2 * spatial * d.offset));
  return {
    phase,
    intensity: Math.max(0, intensity),
    visibility: a * a + b * b ? cross / (a * a + b * b) : null,
  };
}
export function optics(d, rows) {
  check(opticsFields, d);
  const spacing = (d.lens * d.wave) / (1000 * d.offset);
  const extent = 6 * spacing;
  const series = rows.map((r) => readout(d, r.movement));
  let step = 0;
  for (let i = 1; i < series.length; i++)
    step = Math.max(step, Math.abs(series[i].phase - series[i - 1].phase));
  return {
    spacing,
    extent,
    series,
    step,
    profile(um) {
      return Array.from(
        { length: 601 },
        (_, i) => readout(d, um, (extent * (i - 300)) / 300).intensity,
      );
    },
  };
}
