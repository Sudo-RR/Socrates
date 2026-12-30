// Offline review of pre-extracted, paired observations. Never issues device commands.
function check(ok, label) {
  if (!ok) throw Error(label);
}
const positive = (x) => Number.isFinite(x) && x > 0;
function stats(xs) {
  const mean = xs.reduce((s, x) => s + x, 0) / xs.length;
  const se = Math.sqrt(
    xs.reduce((s, x) => s + (x - mean) ** 2, 0) / (xs.length * (xs.length - 1)),
  );
  check(Number.isFinite(mean) && Number.isFinite(se), "Nonfinite measurement");
  return { mean, se };
}
export function review(spec, setup, data) {
  const { origin, calibration: c, records } = data;
  check(
    ["synthetic", "declared-physical"].includes(origin),
    "Missing provenance",
  );
  check(
    c &&
      typeof c.id === "string" &&
      c.id.trim() &&
      positive(c.pitch_um) &&
      positive(c.pitch_sd_um) &&
      Number.isSafeInteger(c.start_ms) &&
      Number.isSafeInteger(c.end_ms) &&
      c.start_ms < c.end_ms &&
      Number.isFinite(c.dark_counts) &&
      c.dark_counts >= 0 &&
      c.dark_counts <= 2,
    "Invalid calibration",
  );
  check(c.pitch_um >= setup.pitch_um && c.pitch_um <= setup.pitch_um + 6, "Pitch outside tolerance");
  check(Array.isArray(records) && records.length <= 1000, "Invalid records");
  const ids = new Set();
  let spent = 0;
  for (const r of records) {
    check(
      typeof r.source === "string" && r.source.trim() && !ids.has(r.source),
      "Missing or duplicate acquisition",
    );
    ids.add(r.source);
    check(
      r.calibration === c.id &&
        Number.isSafeInteger(r.time_ms) &&
        r.time_ms >= c.start_ms &&
        r.time_ms < c.end_ms &&
        r.interlock_ok === true,
      "Invalid acquisition state",
    );
    check(
      spec.wavelengths_nm.includes(r.w) &&
        positive(r.spacing_px) &&
        [r.visibility, r.single_slit_visibility].every(
          (x) => Number.isFinite(x) && x >= 0 && x <= 1,
        ),
      "Invalid observation",
    );
    check(
      Number.isSafeInteger(r.pair_detections) && r.pair_detections > 0,
      "Invalid exposure",
    );
    spent += r.pair_detections;
  }
  check(spent <= spec.budget_detected, "Exposure budget exceeded");
  const rows = spec.wavelengths_nm.map((w) => {
    const group = records.filter((r) => r.w === w);
    check(group.length >= 3, "Require three independent pairs per wavelength");
    const s = stats(group.map((r) => r.spacing_px));
    const contrast = stats(
      group.map((r) => r.visibility - r.single_slit_visibility),
    );
    const measured_mm = (s.mean * c.pitch_um) / 1000;
    const expected_mm = (w * setup.distance_mm) / setup.separation_um / 1000;
    const u_mm = Math.hypot(s.se * c.pitch_um, s.mean * c.pitch_sd_um) / 1000;
    check(positive(measured_mm) && positive(u_mm), "Invalid uncertainty");
    return {
      w,
      pairs: group.length,
      measured_mm,
      expected_mm,
      u_mm,
      residual_mm: measured_mm - expected_mm,
      contrast,
      flags: [
        ...(contrast.mean <= 2 * contrast.se
          ? ["weak-control-separation"]
          : []),
        ...(Math.abs(measured_mm - expected_mm) > 2 * u_mm
          ? ["spacing-discrepancy"]
          : []),
      ],
    };
  });
  return { origin, independently_verified: false, spent, rows };
}
