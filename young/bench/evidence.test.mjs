import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { review } from "./evidence.mjs";
const read = (name) => JSON.parse(readFileSync(name + ".json")),
  run = (x) => review(read("objective"), read("reference-setup"), x);
test("retain negative controls, uncertainty and synthetic provenance", () => {
  const v = run(read("synthetic-pairs"));
  assert.equal(v.independently_verified, false);
  assert.equal(v.spent, 13500);
  assert.ok(
    Math.abs(
      v.rows[0].u_mm -
        Math.hypot((0.1 / Math.sqrt(3)) * 100, 13.6 * 0.3) / 1000,
    ) < 1e-10,
  );
  assert.deepEqual(v.rows[0].flags, []);
  assert.equal(v.rows[2].flags.length, 2);
});
test("reject invalid acquisition evidence", () => {
  for (const patch of [
    { time_ms: 2000 },
    { interlock_ok: false },
    { calibration: "stale" },
    { source: "fixture-532-0" },
    { pair_detections: 15000 },
    { single_slit_visibility: null },
    { spacing_px: -1 },
  ]) {
    const x = read("synthetic-pairs");
    Object.assign(x.records[0], patch);
    assert.throws(() => run(x));
  }
  const y = read("synthetic-pairs");
  y.records.pop();
  assert.throws(() => run(y));
});
